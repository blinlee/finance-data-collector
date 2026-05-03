from __future__ import annotations

import io
import json
import math
import os
import re
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore, Event, Lock
from time import perf_counter
from contextlib import contextmanager
from contextlib import redirect_stderr, redirect_stdout
from contextvars import ContextVar, copy_context
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from hashlib import sha1
from typing import Any, Sequence
from zoneinfo import ZoneInfo

import httpx

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ProviderRouteRole
from finance_data_collector.providers.governance import provider_governance_details
from finance_data_collector.providers.jin10 import (
    fetch_jin10_calendar,
    fetch_jin10_etf_dates,
    fetch_jin10_etf_report,
    fetch_jin10_events,
    fetch_jin10_flash,
    fetch_jin10_holidays,
    fetch_jin10_jiedu,
    fetch_jin10_xnews_detail,
    fetch_jin10_xnews_listing,
)

_EASTMONEY_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://quote.eastmoney.com/",
}
_TENCENT_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://gu.qq.com/",
}
_GENERIC_HEADERS = {"User-Agent": "Mozilla/5.0"}

_D17_YFINANCE_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US"},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US"},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US"},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP"},
    {"canonical_id": "index.hk.hsi", "symbol": "^HSI", "display_name": "Hang Seng Index", "target_market": "hk", "region": "HK"},
    {"canonical_id": "index.cn.000300_ss", "symbol": "000300.SS", "display_name": "CSI 300", "target_market": "cn", "region": "CN"},
    {"canonical_id": "index.global.ks11", "symbol": "^KS11", "display_name": "KOSPI", "target_market": "global", "region": "KR"},
)

_D17_FRED_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US", "series": "SP500"},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US", "series": "NASDAQCOM"},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US", "series": "DJIA"},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP", "series": "NIKKEI225"},
)

_D17_AKSHARE_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US", "codes": ("SPX",), "exact_names": ("标普500",)},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US", "codes": ("NDX",), "exact_names": ("纳斯达克",)},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US", "codes": ("DJIA",), "exact_names": ("道琼斯",)},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP", "codes": ("N225",), "exact_names": ("日经225",)},
    {"canonical_id": "index.cn.000300_ss", "symbol": "000300.SS", "display_name": "CSI 300", "target_market": "cn", "region": "CN", "codes": ("000300",), "exact_names": ("沪深300",)},
    {"canonical_id": "index.hk.hsi", "symbol": "^HSI", "display_name": "Hang Seng Index", "target_market": "hk", "region": "HK", "codes": ("HSI",), "exact_names": ("恒生指数",)},
)


@dataclass(frozen=True)
class ExternalRuntimeBundle:
    macro_bundle: dict[str, Any]
    global_inputs: dict[str, Any]
    dimension_attempts: dict[str, list[ProviderAttempt]]
    dimension_sources: dict[str, list[str]]


@dataclass(frozen=True)
class D16RuntimePayload:
    macro_bundle: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


@dataclass(frozen=True)
class D17RuntimePayload:
    global_inputs: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


@dataclass(frozen=True)
class D1RuntimePayload:
    quote: dict[str, Any]
    orderbook_lite: dict[str, Any]
    trading_status: dict[str, Any]
    meta: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


@dataclass(frozen=True)
class D2RuntimePayload:
    recent_bars: dict[str, Any]
    intraday_window: dict[str, Any]
    derived_metrics: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


@dataclass(frozen=True)
class D12RuntimePayload:
    actions: list[dict[str, Any]]
    buybacks: list[dict[str, Any]]
    share_unlocks: list[dict[str, Any]]
    other_corporate_actions: list[dict[str, Any]]
    earnings_calendar: dict[str, Any]
    contract_specs: dict[str, Any]
    rolling_schedule: dict[str, Any]
    delivery_rules: dict[str, Any]
    trading_rules: dict[str, Any]
    derived_metrics: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


@dataclass(frozen=True)
class D10RuntimePayload:
    entries: list[dict[str, Any]]
    source_breakdown: list[dict[str, Any]]
    top_topics: list[dict[str, Any]]
    linked_d9_event_ids: list[str]
    coverage_window: dict[str, str] | None
    uncertainty_flags: list[str]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


@dataclass(frozen=True)
class D7RuntimePayload:
    northbound: dict[str, Any]
    southbound: dict[str, Any]
    margin: dict[str, Any]
    dragon_tiger: list[dict[str, Any]]
    shareholder_changes: list[dict[str, Any]]
    pledge: dict[str, Any]
    seat_or_structure_meta: dict[str, Any]
    derived_metrics: dict[str, Any]
    provider_attempts: list[ProviderAttempt]
    source_providers: list[str]


class LiveFetchError(RuntimeError):
    pass


_PROFILE_SINK: ContextVar[Any | None] = ContextVar("finance_data_collector_runtime_profile_sink", default=None)


@dataclass(frozen=True)
class RouteGovernancePolicy:
    max_attempts: int = 3
    failure_memory_seconds: float = 0.0
    max_concurrent: int = 0
    coalesce_inflight: bool = False
    provider_scope: str | None = None


@contextmanager
def runtime_profile_sink(callback):
    token = _PROFILE_SINK.set(callback)
    try:
        yield
    finally:
        _PROFILE_SINK.reset(token)


def _emit_profile_event(*, provider: str, route: str, outcome: str, elapsed_ms: int, error_type: str | None) -> None:
    sink = _PROFILE_SINK.get()
    if sink is None:
        return
    sink(
        {
            "provider": provider,
            "route": route,
            "outcome": outcome,
            "elapsed_ms": elapsed_ms,
            "error_type": error_type,
        }
    )


_ROUTE_GOVERNANCE = {
    "_fetch_akshare_bid_ask_snapshot": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_cn_a_halt_rows": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_eastmoney_quote": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="eastmoney_public",
    ),
    "_fetch_tencent_quote": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="tencent_quote",
    ),
    "_fetch_a_share_northbound": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_margin": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_dragon_tiger": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_pledge": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_research_digest_entries": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_actions": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_earnings_calendar": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_notice_corporate_actions_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_share_unlocks_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
        provider_scope="akshare_public",
    ),
    "_fetch_a_share_trading_rules_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
        provider_scope="akshare_public",
    ),
    "_fetch_jin10_macro_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=1,
        coalesce_inflight=True,
        provider_scope="jin10_public_macro",
    ),
    "_fetch_yfinance_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=1,
        coalesce_inflight=True,
        provider_scope="yfinance",
    ),
    "_fetch_fred_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=1,
        coalesce_inflight=True,
        provider_scope="fred",
    ),
    "_fetch_akshare_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=4,
        coalesce_inflight=True,
        provider_scope="akshare_public",
    ),
    "_fetch_jin10_etf_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=1,
        coalesce_inflight=True,
        provider_scope="jin10_etf_flows",
    ),
}
_ROUTE_FAILURE_MEMORY: dict[tuple[str, str, str], float] = {}
_ROUTE_SEMAPHORES: dict[str, tuple[int, BoundedSemaphore]] = {}
_ROUTE_SEMAPHORE_LOCK = Lock()
_ROUTE_INFLIGHT_LOCK = Lock()
_ROUTE_INFLIGHT: dict[tuple[str, str], "_InFlightCall"] = {}


@dataclass
class _InFlightCall:
    ready: Event
    result: Any = None
    error: BaseException | None = None


@dataclass(frozen=True)
class _GovernedFetchResult:
    payload: Any
    execution_state: str


class _CoalescedFetchError(RuntimeError):
    def __init__(self, original: BaseException) -> None:
        super().__init__(str(original))
        self.original = original


def runtime_governance_budget_targets() -> dict[str, dict[str, Any]]:
    return {
        route_name: {
            "max_attempts": policy.max_attempts,
            "failure_memory_seconds": policy.failure_memory_seconds,
            "max_concurrent": policy.max_concurrent,
            "coalesce_inflight": policy.coalesce_inflight,
            "provider_scope": policy.provider_scope,
        }
        for route_name, policy in _ROUTE_GOVERNANCE.items()
    }


def runtime_provider_budget_targets() -> dict[str, dict[str, Any]]:
    budgets: dict[str, dict[str, Any]] = {}
    for route_name, policy in _ROUTE_GOVERNANCE.items():
        provider_scope = policy.provider_scope
        if provider_scope is None:
            continue
        budget = budgets.setdefault(
            provider_scope,
            {
                "max_concurrent": policy.max_concurrent,
                "routes": [],
                "coalesced_routes": [],
            },
        )
        budget["routes"].append(route_name)
        if policy.coalesce_inflight:
            budget["coalesced_routes"].append(route_name)
    for budget in budgets.values():
        budget["routes"].sort()
        budget["coalesced_routes"].sort()
    return budgets


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _route_clock_seconds() -> float:
    return perf_counter()


def _route_governance_policy(route_name: str) -> RouteGovernancePolicy:
    return _ROUTE_GOVERNANCE.get(route_name, RouteGovernancePolicy())


def _route_semaphore(governance_scope: str, *, max_concurrent: int) -> BoundedSemaphore | None:
    if max_concurrent <= 0:
        return None
    with _ROUTE_SEMAPHORE_LOCK:
        existing = _ROUTE_SEMAPHORES.get(governance_scope)
        if existing is None or existing[0] != max_concurrent:
            existing = (max_concurrent, BoundedSemaphore(max_concurrent))
            _ROUTE_SEMAPHORES[governance_scope] = existing
        return existing[1]


def _clear_inflight_call(route_name: str, memory_scope: str | None) -> None:
    with _ROUTE_INFLIGHT_LOCK:
        _ROUTE_INFLIGHT.pop((route_name, memory_scope or "__global__"), None)


def _execute_under_route_governance(
    *,
    route_name: str,
    memory_scope: str | None,
    policy: RouteGovernancePolicy,
    fetcher,
):
    governance_scope = policy.provider_scope or route_name
    semaphore = _route_semaphore(governance_scope, max_concurrent=policy.max_concurrent)
    scope_key = memory_scope or "__global__"
    inflight_key = (route_name, scope_key)
    if policy.coalesce_inflight:
        with _ROUTE_INFLIGHT_LOCK:
            inflight = _ROUTE_INFLIGHT.get(inflight_key)
            owner = inflight is None
            if owner:
                inflight = _InFlightCall(ready=Event())
                _ROUTE_INFLIGHT[inflight_key] = inflight
        if not owner:
            inflight.ready.wait()
            if inflight.error is not None:
                raise _CoalescedFetchError(inflight.error)
            return _GovernedFetchResult(payload=inflight.result, execution_state="coalesced")
        try:
            if semaphore is not None:
                with semaphore:
                    inflight.result = fetcher()
            else:
                inflight.result = fetcher()
            return _GovernedFetchResult(payload=inflight.result, execution_state="executed")
        except BaseException as exc:
            inflight.error = exc
            raise
        finally:
            inflight.ready.set()
            if inflight.error is None:
                _clear_inflight_call(route_name, memory_scope)
    if semaphore is not None:
        with semaphore:
            return _GovernedFetchResult(payload=fetcher(), execution_state="executed")
    return _GovernedFetchResult(payload=fetcher(), execution_state="executed")


def _attempt(
    provider: str,
    fetcher,
    *,
    detail: str,
    route: str | None = None,
    memory_scope: str | None = None,
) -> tuple[Any, ProviderAttempt]:
    route_name = route or getattr(fetcher, "__name__", provider)
    policy = _route_governance_policy(route_name)
    failure_memory_key = (provider, route_name, memory_scope or "__global__")
    if policy.failure_memory_seconds > 0:
        last_failed_at = _ROUTE_FAILURE_MEMORY.get(failure_memory_key)
        now_seconds = _route_clock_seconds()
        if last_failed_at is not None and (now_seconds - last_failed_at) <= policy.failure_memory_seconds:
            _emit_profile_event(
                provider=provider,
                route=route_name,
                outcome=ProviderAttemptOutcome.NOT_ATTEMPTED.value,
                elapsed_ms=0,
                error_type=None,
            )
            return None, _not_attempted_public_attempt(
                provider=provider,
                detail=(
                    f"{detail}: skipped by short failure memory after a recent runtime failure "
                    f"({int(policy.failure_memory_seconds)}s window)"
                ),
            )
    last_exc: Exception | None = None
    for _ in range(policy.max_attempts):
        started_at = perf_counter()
        try:
            governed_result = _execute_under_route_governance(
                route_name=route_name,
                memory_scope=memory_scope,
                policy=policy,
                fetcher=fetcher,
            )
            payload = governed_result.payload
            if governed_result.execution_state == "coalesced":
                return payload, _not_attempted_public_attempt(
                    provider=provider,
                    detail=f"{detail}: reused result from an in-flight governed request",
                )
            has_payload = _payload_has_data(payload)
            elapsed_ms = max(0, round((perf_counter() - started_at) * 1000))
            _emit_profile_event(
                provider=provider,
                route=route_name,
                outcome=(ProviderAttemptOutcome.AVAILABLE if has_payload else ProviderAttemptOutcome.INSUFFICIENT).value,
                elapsed_ms=elapsed_ms,
                error_type=None,
            )
            _ROUTE_FAILURE_MEMORY.pop(failure_memory_key, None)
            return payload, ProviderAttempt(
                provider=provider,
                route_role=ProviderRouteRole.MAINLINE_PUBLIC,
                attempted=True,
                outcome=ProviderAttemptOutcome.AVAILABLE if has_payload else ProviderAttemptOutcome.INSUFFICIENT,
                detail=detail if has_payload else f"{detail}: provider returned no usable payload",
            )
        except _CoalescedFetchError as exc:
            return None, _not_attempted_public_attempt(
                provider=provider,
                detail=(
                    f"{detail}: waited on an in-flight governed request that failed "
                    f"({type(exc.original).__name__}: {exc.original})"
                ),
            )
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            last_exc = exc
            elapsed_ms = max(0, round((perf_counter() - started_at) * 1000))
            _emit_profile_event(
                provider=provider,
                route=route_name,
                outcome=ProviderAttemptOutcome.RUNTIME_FAILED.value,
                elapsed_ms=elapsed_ms,
                error_type=type(exc).__name__,
            )

    if policy.failure_memory_seconds > 0:
        _ROUTE_FAILURE_MEMORY[failure_memory_key] = _route_clock_seconds()
    _clear_inflight_call(route_name, memory_scope)
    return None, ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=True,
        outcome=ProviderAttemptOutcome.RUNTIME_FAILED,
        detail=f"{detail}: {type(last_exc).__name__}: {last_exc}",
    )


def _not_attempted_public_attempt(*, provider: str, detail: str) -> ProviderAttempt:
    return ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=False,
        outcome=ProviderAttemptOutcome.NOT_ATTEMPTED,
        detail=detail,
    )


def _payload_has_data(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(_payload_has_data(item) for item in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_payload_has_data(item) for item in value)
    return True


def _http_get_json(
    url: str,
    *,
    headers: dict[str, str],
    timeout: float = 20.0,
    params: dict[str, Any] | None = None,
) -> Any:
    response = httpx.get(url, headers=headers, params=params, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def _http_get_text(url: str, *, headers: dict[str, str], timeout: float = 20.0) -> str:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.text


def _http_post_json(
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: float = 20.0,
) -> Any:
    response = httpx.post(url, headers=headers, json=payload, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def _mx_api_key() -> str | None:
    value = os.getenv("MX_APIKEY")
    if value is None:
        return None
    value = value.strip()
    return value or None


def _mx_flatten_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _mx_ordered_keys(table: dict[str, Any], indicator_order: list[Any]) -> list[Any]:
    data_keys = [key for key in table.keys() if key != "headName"]
    key_map = {str(key): key for key in data_keys}
    ordered: list[Any] = []
    seen: set[str] = set()
    for key in indicator_order:
        key_text = str(key)
        if key_text in key_map and key_text not in seen:
            ordered.append(key_map[key_text])
            seen.add(key_text)
    for key in data_keys:
        key_text = str(key)
        if key_text not in seen:
            ordered.append(key)
            seen.add(key_text)
    return ordered


def _mx_return_code_map(block: dict[str, Any]) -> dict[str, str]:
    for key in ("returnCodeMap", "returnCodeNameMap", "codeMap"):
        data = block.get(key)
        if isinstance(data, dict):
            return {str(item_key): _mx_flatten_value(item_value) for item_key, item_value in data.items()}
    return {}


def _mx_indicator_label(key: str, name_map: dict[str, Any], code_map: dict[str, str]) -> str:
    mapped = name_map.get(key)
    if mapped is None and key.isdigit():
        mapped = name_map.get(int(key))
    if mapped not in (None, ""):
        return _mx_flatten_value(mapped)
    mapped_code = code_map.get(key)
    if mapped_code not in (None, ""):
        return _mx_flatten_value(mapped_code)
    if key.isdigit():
        return ""
    return key


def _mx_table_to_rows(block: dict[str, Any]) -> list[dict[str, str]]:
    table = block.get("table") or {}
    name_map = block.get("nameMap") or {}
    if isinstance(name_map, list):
        name_map = {str(index): value for index, value in enumerate(name_map)}
    elif not isinstance(name_map, dict):
        name_map = {}

    if not isinstance(table, dict):
        return []

    headers = table.get("headName") or []
    if not isinstance(headers, list) or not headers:
        return []
    code_map = _mx_return_code_map(block)
    order = _mx_ordered_keys(table, block.get("indicatorOrder") or [])
    rows: list[dict[str, str]] = []
    for row_index, date_value in enumerate(headers):
        row = {"date": _mx_flatten_value(date_value)}
        for key in order:
            if key == "headName":
                continue
            label = _mx_indicator_label(str(key), name_map, code_map)
            if not label:
                continue
            values = table.get(key, [])
            value = values[row_index] if isinstance(values, list) and row_index < len(values) else ""
            row[label] = _mx_flatten_value(value)
        rows.append(row)
    return rows


def _mx_rows_for_query(query: str) -> list[dict[str, str]]:
    api_key = _mx_api_key()
    if api_key is None:
        return []
    result = _http_post_json(
        "https://mkapi2.dfcfs.com/finskillshub/api/claw/query",
        headers={"Content-Type": "application/json", "apikey": api_key},
        payload={"toolQuery": query},
        timeout=30.0,
    )
    if (result or {}).get("status") != 0:
        return []
    dto_list = (
        (((result or {}).get("data") or {}).get("data") or {})
        .get("searchDataResultDTO", {})
        .get("dataTableDTOList", [])
    )
    for dto in dto_list:
        if not isinstance(dto, dict):
            continue
        rows = _mx_table_to_rows(dto)
        if rows:
            return rows
    return []


def _pledge_mx_rows(query: str) -> tuple[list[dict[str, str]], bool]:
    if _mx_api_key() is None:
        return [], False
    try:
        return _mx_rows_for_query(query), True
    except Exception as exc:
        if _is_known_public_data_route_error(exc):
            return [], False
        raise


def _extract_date_text(value: Any) -> str | None:
    if value is None:
        return None
    match = re.search(r"\d{4}-\d{2}-\d{2}", str(value))
    return match.group(0) if match else _format_date_text(value)


def _apply_assumed_unit(value: float, unit: str | None) -> float:
    if unit is None:
        return value
    unit_map = {
        "万股": 1e4,
        "股": 1.0,
        "万元": 1e4,
        "元": 1.0,
    }
    return value * unit_map.get(unit, 1.0)


def _parse_text_number(value: Any, *, percent: bool = False, assume_unit: str | None = None) -> float | None:
    if value in (None, "", "-", "--", "暂无", "暂无数据", "N/A"):
        return None
    text = str(value).replace(",", "").strip()
    if not text:
        return None
    if percent or text.endswith("%"):
        return _to_float(text, scale=100)

    number = _to_float(text)
    if number is not None:
        return _apply_assumed_unit(number, assume_unit)

    unit_multipliers = {
        "万亿": 1e12,
        "亿元": 1e8,
        "亿": 1e8,
        "万元": 1e4,
        "万股": 1e4,
        "万": 1e4,
        "股": 1.0,
        "次": 1.0,
        "元": 1.0,
    }
    for unit, multiplier in unit_multipliers.items():
        if text.endswith(unit):
            base = _to_float(text[: -len(unit)])
            if base is None:
                return None
            return base * multiplier
    return None


def _to_float(value: Any, *, scale: float = 1.0) -> float | None:
    if value in (None, "", "N/D", "--"):
        return None
    if isinstance(value, str):
        value = value.replace(",", "").replace("%", "").strip()
    try:
        return float(value) / scale
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    number = _to_float(value)
    if number is None:
        return None
    return int(number)


def _fmt_pct(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 4)




def _numeric_code(symbol: str) -> str:
    match = re.search(r"(\d{5,6})", symbol)
    if match is None:
        raise LiveFetchError(f"unable to extract numeric code from symbol: {symbol}")
    return match.group(1)


def _akshare_module():
    import akshare as ak

    return ak


def _run_silently(fetcher):
    sink = io.StringIO()
    with redirect_stdout(sink), redirect_stderr(sink):
        return fetcher()


def _is_missing_scalar(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float):
        return math.isnan(value)
    return False


def _clean_text(value: Any) -> str | None:
    if _is_missing_scalar(value):
        return None
    text = " ".join(str(value).strip().split())
    return text or None


def _clean_metric(value: Any) -> Any:
    if _is_missing_scalar(value):
        return None
    if hasattr(value, "item"):
        try:
            value = value.item()
        except Exception:
            pass
    if isinstance(value, float):
        return round(value, 6)
    return value


def _format_date_text(value: Any) -> str | None:
    if _is_missing_scalar(value):
        return None
    if hasattr(value, "to_pydatetime"):
        try:
            value = value.to_pydatetime()
        except Exception:
            pass
    text = str(value).strip()
    if not text or text.lower() == "nat":
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    match = re.match(r"(\d{4}-\d{2}-\d{2})", text)
    return match.group(1) if match else text


def _format_date_compact(value: Any) -> str | None:
    formatted = _format_date_text(value)
    if formatted is None:
        return None
    digits = re.sub(r"\D", "", formatted)
    return digits[:8] if len(digits) >= 8 else None


def _parse_iso_like_date(value: Any) -> datetime | None:
    formatted = _format_date_text(value)
    if formatted is None:
        return None
    for candidate in (formatted, formatted.replace("/", "-")):
        try:
            return datetime.fromisoformat(candidate)
        except ValueError:
            continue
    return None


def _trade_date_within_days(value: Any, *, max_age_days: int) -> bool:
    parsed = _parse_iso_like_date(value)
    if parsed is None:
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    age = datetime.now(timezone.utc) - parsed.astimezone(timezone.utc)
    return timedelta(days=0) <= age <= timedelta(days=max_age_days)


def _is_known_empty_result_error(exc: Exception) -> bool:
    message = str(exc)
    return any(
        token in message
        for token in (
            "Length mismatch",
            "'NoneType' object is not subscriptable",
            "'NoneType' object cannot be interpreted as an integer",
            "\"result\"",
            "'result'",
        )
    )


def _is_known_public_data_route_error(exc: Exception) -> bool:
    if _is_known_empty_result_error(exc):
        return True
    exc_name = type(exc).__name__
    if exc_name in {
        "ConnectError",
        "ConnectionError",
        "ConnectTimeout",
        "ReadTimeout",
        "Timeout",
        "ProxyError",
        "SSLError",
    }:
        return True
    message = str(exc)
    return any(
        token in message
        for token in (
            "NameResolutionError",
            "Failed to resolve",
            "Temporary failure in name resolution",
            "Max retries exceeded",
            "HTTPSConnectionPool(",
            "Read timed out",
            "timed out",
            "[Errno -2]",
            "[Errno -3]",
        )
    )


def _candidate_trade_dates(*, lookback_days: int = 10) -> list[str]:
    now = datetime.now(timezone.utc)
    dates: list[str] = []
    for offset in range(lookback_days):
        candidate = now - timedelta(days=offset)
        if candidate.weekday() >= 5:
            continue
        dates.append(candidate.strftime("%Y%m%d"))
    return dates


def _recent_date_window(*, lookback_days: int) -> tuple[str, str]:
    dates = _candidate_trade_dates(lookback_days=lookback_days)
    if not dates:
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        return today, today
    return dates[-1], dates[0]


def _row_text(row: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = _clean_text(row.get(key))
        if value is not None:
            return value
    return None


def _row_number(row: dict[str, Any], *keys: str, scale: float = 1.0) -> float | None:
    for key in keys:
        value = _to_float(row.get(key), scale=scale)
        if value is not None:
            return value
    return None


def _row_int(row: dict[str, Any], *keys: str) -> int | None:
    for key in keys:
        value = _to_int(row.get(key))
        if value is not None:
            return value
    return None


def _symbol_variants(symbol: str) -> set[str]:
    numeric = _numeric_code(symbol)
    return {
        numeric,
        numeric.lstrip("0"),
        symbol,
        symbol.upper(),
        symbol.lower(),
    }


def _code_from_row(row: dict[str, Any]) -> str | None:
    for key in ("代码", "股票代码", "证券代码", "标的证券代码", "证券代码", "股票代码", "symbol"):
        raw = row.get(key)
        if raw in (None, ""):
            continue
        digits = re.sub(r"\D", "", str(raw))
        if len(digits) >= 5:
            return digits[-6:].zfill(6)
        normalized = str(raw).strip()
        if normalized:
            return normalized
    return None


def _match_symbol_rows(rows: list[dict[str, Any]], symbol: str) -> list[dict[str, Any]]:
    variants = _symbol_variants(symbol)
    matched: list[dict[str, Any]] = []
    for row in rows:
        code = _code_from_row(row)
        if code is None:
            continue
        if code in variants or code.lstrip("0") in variants:
            matched.append(row)
    return matched


def _dataframe_symbol_rows(df: Any, symbol: str) -> list[dict[str, Any]]:
    if df is None or getattr(df, "empty", True):
        return []

    candidate_code_columns = ("代码", "股票代码", "证券代码", "标的证券代码", "symbol")
    columns = list(getattr(df, "columns", ()))
    variants = _symbol_variants(symbol)
    for column in candidate_code_columns:
        if column not in columns:
            continue
        try:
            filtered_df = df[df[column].astype(str).str.replace(r"\D", "", regex=True).str[-6:].str.zfill(6).isin(variants)]
        except Exception:
            filtered_df = None
        if filtered_df is not None and not getattr(filtered_df, "empty", True):
            return filtered_df.to_dict("records")

    return _match_symbol_rows(df.to_dict("records"), symbol)


def _dataframe_records(df: Any, *, retained_columns: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
    if df is None or getattr(df, "empty", True):
        return []

    trimmed_df = df
    if retained_columns:
        columns = list(getattr(trimmed_df, "columns", ()))
        selected_columns = [column for column in retained_columns if column in columns]
        if selected_columns and hasattr(trimmed_df, "loc"):
            trimmed_df = trimmed_df.loc[:, selected_columns]
    return trimmed_df.to_dict("records")


def _first_dataframe_record(df: Any, *, retained_columns: tuple[str, ...] | None = None) -> dict[str, Any] | None:
    records = _dataframe_records(df, retained_columns=retained_columns)
    if not records:
        return None
    return records[0]


def _market_label_for_margin_ratio(target_context: TargetContext) -> str:
    exchange = (target_context.exchange or "").upper()
    return "沪市" if exchange in {"SSE", "SH"} else "深市"


def _infer_rating_action(*parts: Any) -> str | None:
    text = " ".join(_clean_text(part) or "" for part in parts)
    if not text:
        return None
    for needles, action in (
        (("首次覆盖", "首予", "首次评级"), "initiate"),
        (("上调", "调高", "上修"), "upgrade"),
        (("下调", "调低", "下修"), "downgrade"),
        (("维持", "保持", "持续"), "maintain"),
    ):
        if any(needle in text for needle in needles):
            return action
    return None


_D10_RATING_ACTION_BY_CODE = {0: "upgrade", 1: "downgrade", 2: "initiate", 3: "maintain"}
_D10_RATING_LEVELS = {
    "强烈推荐": 5,
    "强推": 5,
    "买入": 4,
    "推荐": 4,
    "outperform": 4,
    "buy": 4,
    "优于大市": 4,
    "跑赢行业": 4,
    "overweight": 4,
    "增持": 3,
    "审慎增持": 3,
    "hold": 2,
    "持有": 2,
    "中性": 2,
    "neutral": 2,
    "卖出": 1,
    "减持": 1,
    "underperform": 1,
    "sell": 1,
}


def _research_pdf_link_from_row(row: dict[str, Any]) -> str | None:
    pdf_link = _clean_text(row.get("报告PDF链接") or row.get("pdfUrl"))
    if pdf_link:
        return pdf_link
    info_code = _clean_text(row.get("infoCode"))
    if info_code:
        return f"https://pdf.dfcfw.com/pdf/H3_{info_code}_1.pdf"
    return None



def _d10_rating_level(value: Any) -> int | None:
    normalized = (_clean_text(value) or "").lower()
    if not normalized:
        return None
    return _D10_RATING_LEVELS.get(normalized)



def _d10_rating_action_from_levels(current_rating: Any, previous_rating: Any) -> str | None:
    current_level = _d10_rating_level(current_rating)
    previous_level = _d10_rating_level(previous_rating)
    if current_level is None and previous_level is None:
        return None
    if current_level is not None and previous_level is None:
        return "initiate"
    if current_level is None or previous_level is None:
        return None
    if current_level > previous_level:
        return "upgrade"
    if current_level < previous_level:
        return "downgrade"
    return "maintain"



def _d10_rating_action_from_row(row: dict[str, Any]) -> str | None:
    title = _clean_text(row.get("报告名称") or row.get("title"))
    current_rating = _clean_text(row.get("东财评级") or row.get("emRatingName"))
    previous_rating = _clean_text(row.get("前次东财评级") or row.get("lastEmRatingName"))
    title_inferred_action = _infer_rating_action(title, current_rating)
    if title_inferred_action == "initiate":
        return title_inferred_action

    raw_change = row.get("ratingChangeRaw", row.get("ratingChange"))
    try:
        rating_change_code = int(raw_change) if raw_change not in (None, "") else None
    except (TypeError, ValueError):
        rating_change_code = None

    level_inferred_action = _d10_rating_action_from_levels(current_rating, previous_rating)
    if rating_change_code in _D10_RATING_ACTION_BY_CODE:
        mapped_action = _D10_RATING_ACTION_BY_CODE[rating_change_code]
        if mapped_action in {"upgrade", "downgrade"}:
            return level_inferred_action or mapped_action
        if mapped_action == "maintain" and level_inferred_action in {"upgrade", "downgrade"}:
            return level_inferred_action
        return mapped_action

    return level_inferred_action or title_inferred_action



def _report_id_from_row(row: dict[str, Any], *, fallback_index: int) -> str:
    pdf_link = _research_pdf_link_from_row(row)
    if pdf_link:
        filename = pdf_link.rsplit("/", 1)[-1].split("?", 1)[0]
        if filename.lower().endswith(".pdf"):
            filename = filename[:-4]
        if filename:
            return filename
    info_code = _clean_text(row.get("infoCode"))
    if info_code:
        return info_code
    raw = "|".join(
        filter(
            None,
            [
                _format_date_text(row.get("日期")),
                _clean_text(row.get("机构")),
                _clean_text(row.get("报告名称")),
                str(fallback_index),
            ],
        )
    )
    digest = sha1(raw.encode("utf-8")).hexdigest()[:16]
    return f"em-report-{digest}"


def _research_summary_from_row(row: dict[str, Any]) -> str | None:
    summary_parts: list[str] = []
    industry = _clean_text(row.get("行业"))
    if industry:
        summary_parts.append(f"行业={industry}")

    report_count = _clean_metric(row.get("近一月个股研报数"))
    if report_count is not None:
        summary_parts.append(f"近一月个股研报数={report_count}")

    forecast_parts: list[str] = []
    for year in _d10_forecast_years_from_keys(row.keys()):
        eps = _to_float(row.get(f"{year}-盈利预测-收益"))
        pe = _to_float(row.get(f"{year}-盈利预测-市盈率"))
        metrics: list[str] = []
        if eps is not None:
            metrics.append(f"{year}收益={eps}")
        if pe is not None:
            metrics.append(f"{year}PE={pe}")
        if metrics:
            forecast_parts.append(" ".join(metrics))
    if forecast_parts:
        summary_parts.append("; ".join(forecast_parts))

    return " | ".join(summary_parts) or None


def _research_metrics_from_row(row: dict[str, Any]) -> dict[str, Any]:
    metrics = {
        "importance": _clean_metric(row.get("近一月个股研报数")),
    }
    return {key: value for key, value in metrics.items() if value is not None}


def _forecast_profit_pairs_from_row(row: dict[str, Any]) -> list[tuple[str, float]]:
    pairs: list[tuple[str, float]] = []
    for year in _d10_forecast_years_from_keys(row.keys()):
        profit = _to_float(row.get(f"{year}-盈利预测-收益"))
        if profit is not None:
            pairs.append((year, float(profit)))
    return pairs


def _target_price_from_row(row: dict[str, Any]) -> float | None:
    for key in ("目标价", "目标价(元)", "目标价格"):
        direct_target = _to_float(row.get(key))
        if direct_target is not None:
            return float(direct_target)

    upper_target = _to_float(row.get("目标价上限") or row.get("indvAimPriceT"))
    lower_target = _to_float(row.get("目标价下限") or row.get("indvAimPriceL"))
    if upper_target is not None:
        return float(upper_target)
    if lower_target is not None:
        return float(lower_target)
    return None


def _forecast_revision_direction(current_entry: dict[str, Any], previous_entry: dict[str, Any] | None) -> str | None:
    if previous_entry is None:
        return None

    previous_values_by_year = {
        year: float(value)
        for slot in ("fy1", "fy2")
        if (year := _clean_text(previous_entry.get(f"eps_{slot}_year"))) is not None
        and isinstance((value := previous_entry.get(f"eps_{slot}")), (int, float))
    }
    if not previous_values_by_year:
        return None

    saw_comparable_year = False
    for slot in ("fy1", "fy2"):
        year = _clean_text(current_entry.get(f"eps_{slot}_year"))
        current_value = current_entry.get(f"eps_{slot}")
        if year is None or not isinstance(current_value, (int, float)):
            continue
        previous_value = previous_values_by_year.get(year)
        if previous_value is None:
            continue
        saw_comparable_year = True
        if current_value > previous_value:
            return "up"
        if current_value < previous_value:
            return "down"

    if saw_comparable_year:
        return "flat"
    return None


def _apply_research_forecast_revisions(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    previous_by_institution: dict[str, dict[str, Any]] = {}
    for entry in reversed(entries):
        institution = _clean_text(entry.get("institution"))
        if institution is None:
            continue
        entry["forecast_revision_direction"] = _forecast_revision_direction(entry, previous_by_institution.get(institution))
        previous_by_institution[institution] = entry
    return entries


_D10_SYNC_ENTRY_LIMIT = 12
_D10_REPORT_PAGE_SIZE = 100
_D10_MAX_CONTEXT_PAGES = 3


def _d10_forecast_years_from_keys(keys: Any) -> list[str]:
    years: set[str] = set()
    for key in keys:
        match = re.match(r"^(\d{4})-盈利预测-(收益|市盈率)$", str(key))
        if match is not None:
            years.add(match.group(1))
    return sorted(years)



def _normalize_eastmoney_research_row(row: dict[str, Any], *, current_year: int) -> dict[str, Any]:
    normalized = {
        "报告名称": row.get("title"),
        "东财评级": row.get("emRatingName"),
        "前次东财评级": row.get("lastEmRatingName"),
        "机构": row.get("orgSName"),
        "行业": row.get("indvInduName"),
        "日期": row.get("publishDate"),
        "近一月个股研报数": row.get("count"),
        "报告PDF链接": _research_pdf_link_from_row(row),
        "目标价上限": row.get("indvAimPriceT"),
        "目标价下限": row.get("indvAimPriceL"),
        f"{current_year}-盈利预测-收益": row.get("predictThisYearEps"),
        f"{current_year}-盈利预测-市盈率": row.get("predictThisYearPe"),
        f"{current_year + 1}-盈利预测-收益": row.get("predictNextYearEps"),
        f"{current_year + 1}-盈利预测-市盈率": row.get("predictNextYearPe"),
        f"{current_year + 2}-盈利预测-收益": row.get("predictNextTwoYearEps"),
        f"{current_year + 2}-盈利预测-市盈率": row.get("predictNextTwoYearPe"),
        "infoCode": row.get("infoCode"),
        "ratingChangeRaw": row.get("ratingChange"),
        "indvIsNew": row.get("indvIsNew"),
    }
    return normalized



def _fetch_eastmoney_research_report_page(
    symbol: str,
    *,
    page_number: int,
    page_size: int = _D10_REPORT_PAGE_SIZE,
) -> tuple[list[dict[str, Any]], int, int]:
    payload = _http_get_json(
        "https://reportapi.eastmoney.com/report/list",
        headers=_EASTMONEY_HEADERS,
        timeout=30.0,
        params={
            "industryCode": "*",
            "pageSize": str(page_size),
            "industry": "*",
            "rating": "*",
            "ratingChange": "*",
            "beginTime": "2000-01-01",
            "endTime": f"{datetime.now().year + 1}-01-01",
            "pageNo": str(page_number),
            "fields": "",
            "qType": "0",
            "orgCode": "",
            "code": symbol,
            "rcode": "",
            "p": str(page_number),
            "pageNum": str(page_number),
            "pageNumber": str(page_number),
        },
    )
    current_year = int(payload.get("currentYear") or datetime.now().year)
    total_pages = max(int(payload.get("TotalPage") or 0), 1)
    rows = payload.get("data") or []
    return [
        _normalize_eastmoney_research_row(row, current_year=current_year)
        for row in rows
        if isinstance(row, dict)
    ], current_year, total_pages



def _build_d10_entries_from_rows(rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        title = _clean_text(row.get("报告名称"))
        institution = _clean_text(row.get("机构"))
        rating = _clean_text(row.get("东财评级"))
        report_date = _format_date_text(row.get("日期"))
        if title is None or institution is None or rating is None or report_date is None:
            continue

        pdf_link = _research_pdf_link_from_row(row)
        profit_pairs = _forecast_profit_pairs_from_row(row)
        entries.append(
            {
                "report_id": _report_id_from_row(row, fallback_index=idx),
                "date": report_date,
                "institution": institution,
                "rating": rating,
                "rating_action": _d10_rating_action_from_row(row),
                "title": title,
                "source": "Eastmoney Data Center / 个股研报",
                "summary": _research_summary_from_row(row),
                "target_price": _target_price_from_row(row),
                "eps_fy1": profit_pairs[0][1] if len(profit_pairs) >= 1 else None,
                "eps_fy1_year": profit_pairs[0][0] if len(profit_pairs) >= 1 else None,
                "eps_fy2": profit_pairs[1][1] if len(profit_pairs) >= 2 else None,
                "eps_fy2_year": profit_pairs[1][0] if len(profit_pairs) >= 2 else None,
                "forecast_revision_direction": None,
                "derived_metrics": _research_metrics_from_row(row),
                "evidence_refs": [pdf_link] if pdf_link else [],
                "provider_id": "akshare",
            }
        )
    return _apply_research_forecast_revisions(entries)



def _fetch_a_share_research_digest_entries(*args, **kwargs):
    from finance_data_collector.dimensions.d10_research_digest_runtime import _fetch_a_share_research_digest_entries as delegated

    return delegated(*args, **kwargs)

def _sort_key_desc(*values: Any) -> tuple[str, ...]:
    return tuple(_format_date_text(value) or "" for value in values)


def _a_share_price_limit_pct(target_context: TargetContext) -> float | None:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return None

    code = _numeric_code(target_context.symbol)
    if code.startswith(("300", "301", "688", "689")):
        return 0.2
    if code.startswith(("430", "440", "830", "831", "832", "833", "834", "835", "836", "837", "838", "839", "870", "871", "872", "873", "874", "875", "876", "877", "878", "879")):
        return 0.3
    return 0.1


def _a_share_trading_rules(target_context: TargetContext) -> dict[str, Any]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}

    rules = {
        "lot_size": 100,
        "currency": target_context.currency,
        "market": target_context.market.value,
        "price_limit_pct": _a_share_price_limit_pct(target_context),
        "governance_basis": "local_market_rules",
    }
    return {key: value for key, value in rules.items() if value is not None}


def _report_period_to_date(period: str) -> str | None:
    year = period[:4]
    if not year.isdigit():
        return None
    if period.endswith("一季"):
        return f"{year}-03-31"
    if period.endswith("半年报"):
        return f"{year}-06-30"
    if period.endswith("三季"):
        return f"{year}-09-30"
    if period.endswith("年报"):
        return f"{year}-12-31"
    return None


def _current_report_period_candidates() -> list[str]:
    now = datetime.now(timezone.utc)
    current_year = now.year
    previous_year = current_year - 1
    return [
        f"{current_year}一季",
        f"{previous_year}年报",
        f"{previous_year}三季",
        f"{previous_year}半年报",
    ]


_D12_EARNINGS_DISCLOSURE_COLUMNS = (
    "股票代码",
    "实际披露",
    "三次变更",
    "二次变更",
    "初次变更",
    "首次预约",
)

_D12_ACTION_COLUMNS = (
    "股票代码",
    "最新公告日期",
    "预案公告日",
    "除权除息日",
    "股权登记日",
    "报告期",
    "现金分红-现金分红比例描述",
    "方案进度",
    "现金分红-现金分红比例",
    "送转股份-送股比例",
    "送转股份-转股比例",
)

_D12_NOTICE_COLUMNS = (
    "代码",
    "名称",
    "公告标题",
    "公告类型",
    "公告日期",
    "网址",
)

_D1_HALT_COLUMNS = (
    "代码",
    "停牌原因",
)

_D7_SHAREHOLDER_CHANGE_COLUMNS = (
    "股东名称",
    "股东",
    "变动人",
    "变动股东",
    "变动方向",
    "增减",
    "变动类型",
    "变动途径",
    "变动日期",
    "公告日期",
    "变动期间",
    "变动数量",
    "变动股数",
    "增减数量",
    "变动比例",
    "占总股本比例",
    "交易均价",
    "均价",
    "变动后持股数",
    "剩余股数",
    "剩余股份总数",
    "变动后占总股本比例",
    "剩余占总股本比例",
    "变动原因",
    "原因",
)


def _target_local_today(target_context: TargetContext) -> date:
    timezone_name = _clean_text(getattr(target_context, "timezone", None))
    if timezone_name is not None:
        try:
            return datetime.now(ZoneInfo(timezone_name)).date()
        except Exception:
            pass
    return datetime.now(timezone.utc).date()


def _target_recent_window(target_context: TargetContext, *, lookback_days: int) -> tuple[str, str]:
    market_today = _target_local_today(target_context)
    start_date = market_today - timedelta(days=lookback_days)
    return start_date.strftime("%Y%m%d"), market_today.strftime("%Y%m%d")


def _date_is_today_or_future(value: str | None, *, today: date | None = None) -> bool:
    date_text = _format_date_text(value)
    if date_text is None:
        return False
    baseline = today.isoformat() if today is not None else datetime.now(timezone.utc).date().isoformat()
    return date_text >= baseline


def _fetch_a_share_actions(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_actions as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_earnings_calendar(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_earnings_calendar as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_notice_rows(target_context: TargetContext, *, lookback_days: int = 130) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    ak = _akshare_module()
    fetcher = getattr(ak, "stock_individual_notice_report", None)
    if fetcher is None:
        return []

    symbol = _numeric_code(target_context.symbol)
    candidate_windows = []
    for days in (lookback_days, min(lookback_days, 160), 120):
        if days > 0 and days not in candidate_windows:
            candidate_windows.append(days)

    for candidate_days in candidate_windows:
        begin_date, end_date = _target_recent_window(target_context, lookback_days=candidate_days)
        try:
            notice_df = _run_silently(
                lambda: fetcher(
                    security=symbol,
                    symbol="全部",
                    begin_date=begin_date,
                    end_date=end_date,
                )
            )
        except Exception:
            continue
        if notice_df is None or getattr(notice_df, "empty", True):
            continue

        trimmed_df = notice_df
        columns = list(getattr(trimmed_df, "columns", ()))
        retained_columns = [column for column in _D12_NOTICE_COLUMNS if column in columns]
        if retained_columns and hasattr(trimmed_df, "loc"):
            trimmed_df = trimmed_df.loc[:, retained_columns]

        rows = _dataframe_symbol_rows(trimmed_df, symbol)
        if not rows:
            rows = _dataframe_records(trimmed_df)

        return sorted(
            rows,
            key=lambda row: _sort_key_desc(row.get("公告日期"), row.get("公告标题")),
            reverse=True,
        )

    return []


def _d12_buyback_action_type(*, title: str | None, notice_type: str | None) -> str | None:
    text = " ".join(part for part in (_clean_text(notice_type), _clean_text(title)) if part)
    if "回购" not in text:
        return None
    if "回购报告书" in text:
        return "repurchase_report"
    if "回购预案" in text or "回购方案" in text:
        return "repurchase_plan"
    if "首次回购" in text:
        return "initial_repurchase_progress"
    if "实施结果" in text or "注销完成" in text:
        return "repurchase_completion"
    if "价格上限" in text or "方案修订" in text or "调整" in text:
        return "repurchase_plan_adjustment"
    if "通知债权人" in text:
        return "creditor_notification"
    if "前十大股东" in text:
        return "shareholder_snapshot_for_repurchase"
    return "repurchase_progress"


def _d12_other_corporate_action_type(*, title: str | None, notice_type: str | None) -> str | None:
    title_text = _clean_text(title) or ""
    notice_text = _clean_text(notice_type) or ""
    text = f"{notice_text} {title_text}"

    if "回购" in text or "分红" in text or "权益分派" in text or "利润分配" in text:
        return None
    if "停牌" in text or "复牌" in text:
        return "halt_resume"
    if "风险提示" in text:
        return "risk_warning"
    if "股东/实际控制人股份增持" in notice_text or ("增持" in text and "股东" in text):
        return "shareholder_increase"
    if "股东/实际控制人股份减持" in notice_text or ("减持" in text and "股东" in text):
        return "shareholder_decrease"
    if "召开股东大会通知" in notice_text:
        return "shareholder_meeting_notice"
    if "股东大会决议公告" in notice_text:
        return "shareholder_meeting_resolution"
    if "资产重组" in notice_text or "重组" in title_text:
        return "asset_restructuring"
    if "信息变更" in notice_text or "简称变更" in text or "更名" in text:
        return "information_change"
    if "议事规则" in text or "实施细则" in notice_text:
        return "governance_rule_change"
    if "股权激励" in text:
        return "equity_incentive"
    return None


def _fetch_a_share_notice_corporate_actions_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_notice_corporate_actions_bundle as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_share_unlocks_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_share_unlocks_bundle as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_trading_rules_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_trading_rules_bundle as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_northbound(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_northbound as delegated

    return delegated(*args, **kwargs)

def _fetch_sse_margin_detail_row(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_sse_margin_detail_row as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_margin(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_margin as delegated

    return delegated(*args, **kwargs)

def _dragon_tiger_lightweight_structure_meta(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _dragon_tiger_lightweight_structure_meta as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_dragon_tiger(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_dragon_tiger as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_shareholder_changes(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_shareholder_changes as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_top10_shareholders(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_top10_shareholders as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_restricted_unlock_calendar(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_restricted_unlock_calendar as delegated

    return delegated(*args, **kwargs)

def _d7_southbound_boundary(target_context: TargetContext) -> dict[str, Any]:
    if target_context.market is Market.CN_A and target_context.asset_type in {AssetType.EQUITY, AssetType.FUND}:
        return {
            "applicable": False,
            "reason": "southbound holdings apply to Hong Kong targets only",
            "current_target_market": target_context.market.value,
        }
    return {}


def _fetch_eastmoney_pledge_snapshot_row(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_eastmoney_pledge_snapshot_row as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_pledge(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import _fetch_a_share_pledge as delegated

    return delegated(*args, **kwargs)

def fetch_a_share_d7_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d7_market_structure_runtime import fetch_a_share_d7_runtime_payload as delegated

    return delegated(*args, **kwargs)

def _d10_topic_from_entry(*args, **kwargs):
    from finance_data_collector.dimensions.d10_research_digest_runtime import _d10_topic_from_entry as delegated

    return delegated(*args, **kwargs)

def _d10_sync_summary(*args, **kwargs):
    from finance_data_collector.dimensions.d10_research_digest_runtime import _d10_sync_summary as delegated

    return delegated(*args, **kwargs)

def fetch_a_share_d10_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d10_research_digest import fetch_a_share_d10_runtime_payload as delegated

    return delegated(*args, **kwargs)

def fetch_a_share_d12_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata import fetch_a_share_d12_runtime_payload as delegated

    return delegated(*args, **kwargs)

def _tencent_symbol(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "sh" if exchange in {"SSE", "SH"} else "sz"
        return f"{prefix}{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"hk{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for tencent feed: {target_context.market}")


def _eastmoney_secid(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _eastmoney_secid as delegated

    return delegated(*args, **kwargs)

def _price_scale(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _price_scale as delegated

    return delegated(*args, **kwargs)

def _benchmark_symbol(target_context: TargetContext) -> tuple[str, str]:
    if target_context.market is Market.CN_A:
        return "sh000300", "沪深300"
    if target_context.market is Market.HK:
        return "hkHSI", "恒生指数"
    raise LiveFetchError(f"unsupported target market for benchmark feed: {target_context.market}")


def _fetch_eastmoney_quote(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _fetch_eastmoney_quote as delegated

    return delegated(*args, **kwargs)

def _parse_tencent_quote(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _parse_tencent_quote as delegated

    return delegated(*args, **kwargs)

def _fetch_tencent_quote(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _fetch_tencent_quote as delegated

    return delegated(*args, **kwargs)

def _fetch_cn_a_halt_rows(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _fetch_cn_a_halt_rows as delegated

    return delegated(*args, **kwargs)

def _observed_at_local(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _observed_at_local as delegated

    return delegated(*args, **kwargs)

def _trade_date_from_observed_at(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _trade_date_from_observed_at as delegated

    return delegated(*args, **kwargs)

def _cn_a_trade_calendar(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _cn_a_trade_calendar as delegated

    return delegated(*args, **kwargs)

def _resolve_cn_a_snapshot_trade_date(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _resolve_cn_a_snapshot_trade_date as delegated

    return delegated(*args, **kwargs)

def _eastmoney_volume_shares(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _eastmoney_volume_shares as delegated

    return delegated(*args, **kwargs)

def _eastmoney_quote_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _eastmoney_quote_payload as delegated

    return delegated(*args, **kwargs)

def _tencent_quote_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _tencent_quote_payload as delegated

    return delegated(*args, **kwargs)

def _tencent_orderbook_lite(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _tencent_orderbook_lite as delegated

    return delegated(*args, **kwargs)

def _quote_has_truth(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _quote_has_truth as delegated

    return delegated(*args, **kwargs)

def _eastmoney_order_book(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _eastmoney_order_book as delegated

    return delegated(*args, **kwargs)

def _session_phase(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _session_phase as delegated

    return delegated(*args, **kwargs)

def _market_status_from_phase(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _market_status_from_phase as delegated

    return delegated(*args, **kwargs)

def _limit_state(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _limit_state as delegated

    return delegated(*args, **kwargs)

def _akshare_kv_snapshot(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _akshare_kv_snapshot as delegated

    return delegated(*args, **kwargs)

def _fetch_akshare_bid_ask_snapshot(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _fetch_akshare_bid_ask_snapshot as delegated

    return delegated(*args, **kwargs)

def _xq_symbol(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _xq_symbol as delegated

    return delegated(*args, **kwargs)

def _fetch_xq_individual_snapshot(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _fetch_xq_individual_snapshot as delegated

    return delegated(*args, **kwargs)

def _akshare_volume_shares(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _akshare_volume_shares as delegated

    return delegated(*args, **kwargs)

def _akshare_turnover_amount(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _akshare_turnover_amount as delegated

    return delegated(*args, **kwargs)

def _akshare_quote_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _akshare_quote_payload as delegated

    return delegated(*args, **kwargs)

def _akshare_orderbook_lite(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _akshare_orderbook_lite as delegated

    return delegated(*args, **kwargs)

def _trading_status_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import _trading_status_payload as delegated

    return delegated(*args, **kwargs)

def fetch_d1_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d1_quote_snapshot import fetch_d1_runtime_payload as delegated

    return delegated(*args, **kwargs)

def _fetch_tencent_bars(symbol: str, *, limit: int = 65) -> list[dict[str, Any]]:
    raw = _http_get_json(
        f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={symbol},day,,,{limit},qfq",
        headers=_TENCENT_HEADERS,
    )
    data = raw.get("data") or {}
    if not data:
        raise LiveFetchError(f"tencent kline returned empty payload for {symbol}")
    series_root = next(iter(data.values()))
    series = series_root.get("qfqday") or series_root.get("day") or []
    if not series:
        raise LiveFetchError(f"tencent kline returned no day bars for {symbol}")

    normalized: list[dict[str, Any]] = []
    previous_close: float | None = None
    for row in series:
        if len(row) < 6:
            continue
        bar = {
            "date": row[0],
            "open": _to_float(row[1]),
            "close": _to_float(row[2]),
            "high": _to_float(row[3]),
            "low": _to_float(row[4]),
            "volume": _to_float(row[5]),
        }
        if previous_close is not None and bar["close"] is not None:
            change_amount = bar["close"] - previous_close
            bar["prev_close"] = previous_close
            bar["change_amount"] = round(change_amount, 4)
            if previous_close != 0:
                bar["pct_change"] = round(change_amount / previous_close * 100, 4)
        previous_close = bar["close"]
        normalized.append(bar)
    return normalized


def _trailing_return(bars: list[dict[str, Any]], periods: int) -> float | None:
    if len(bars) <= periods:
        return None
    latest = bars[-1].get("close")
    base = bars[-(periods + 1)].get("close")
    if latest in (None, 0) or base in (None, 0):
        return None
    return round((latest - base) / base * 100, 4)


def _moving_average_gap(bars: list[dict[str, Any]], window: int) -> float | None:
    if len(bars) < window:
        return None
    closes = [bar.get("close") for bar in bars[-window:] if bar.get("close") is not None]
    if len(closes) < window:
        return None
    ma = sum(closes) / len(closes)
    latest = bars[-1].get("close")
    if latest in (None, 0):
        return None
    return round((latest - ma) / ma * 100, 4)


def _price_window_metrics(*args, **kwargs):
    from finance_data_collector.dimensions.d2_price_window_runtime import _price_window_metrics as delegated

    return delegated(*args, **kwargs)

def _fetch_akshare_cn_a_daily_price_window(*args, **kwargs):
    from finance_data_collector.dimensions.d2_price_window_runtime import _fetch_akshare_cn_a_daily_price_window as delegated

    return delegated(*args, **kwargs)

def _fetch_akshare_cn_a_intraday_price_window(*args, **kwargs):
    from finance_data_collector.dimensions.d2_price_window_runtime import _fetch_akshare_cn_a_intraday_price_window as delegated

    return delegated(*args, **kwargs)

def fetch_d2_runtime_payload(*args, **kwargs):
    from finance_data_collector.dimensions.d2_price_window import fetch_d2_runtime_payload as delegated

    return delegated(*args, **kwargs)

def _relative_strength(target_bars: list[dict[str, Any]], benchmark_bars: list[dict[str, Any]]) -> dict[str, Any]:
    target_5d = _trailing_return(target_bars, 5)
    benchmark_5d = _trailing_return(benchmark_bars, 5)
    target_20d = _trailing_return(target_bars, 20)
    benchmark_20d = _trailing_return(benchmark_bars, 20)
    vs_benchmark_5d = None
    if target_5d is not None and benchmark_5d is not None:
        vs_benchmark_5d = round(target_5d - benchmark_5d, 4)
    vs_benchmark_20d = None
    if target_20d is not None and benchmark_20d is not None:
        vs_benchmark_20d = round(target_20d - benchmark_20d, 4)

    score_candidates = [value for value in (vs_benchmark_5d, vs_benchmark_20d) if value is not None]
    return {
        "vs_benchmark_5d": vs_benchmark_5d,
        "vs_benchmark_20d": vs_benchmark_20d,
        "excess_return_20d": vs_benchmark_20d,
        "relative_strength_score": round(sum(score_candidates) / len(score_candidates), 4)
        if score_candidates
        else None,
    }


_JIN10_FLASH_KEYWORDS = (
    "fed",
    "ecb",
    "boj",
    "tariff",
    "sanction",
    "opec",
    "oil",
    "cpi",
    "ppi",
    "pmi",
    "payroll",
    "usd",
    "dollar",
    "treasury",
    "yield",
    "geopolit",
    "conflict",
    "war",
    "关税",
    "制裁",
    "原油",
    "油价",
    "地缘",
    "美联储",
    "欧洲央行",
    "日本央行",
    "美元",
    "收益率",
)
_REGION_HINTS = {
    "us": "US",
    "united states": "US",
    "美国": "US",
    "euro": "EU",
    "ecb": "EU",
    "europe": "EU",
    "欧元区": "EU",
    "欧洲": "EU",
    "uk": "UK",
    "britain": "UK",
    "japan": "JP",
    "boj": "JP",
    "日本": "JP",
    "china": "CN",
    "中国": "CN",
    "hong kong": "HK",
    "香港": "HK",
    "middle east": "Middle East",
    "中东": "Middle East",
    "opec": "Global",
}
_JIN10_ETF_SPECS = (
    {
        "attr_id": 1,
        "canonical_id": "etf.us.gld",
        "symbol": "GLD",
        "display_name": "SPDR Gold Shares",
    },
    {
        "attr_id": 2,
        "canonical_id": "etf.us.slv",
        "symbol": "SLV",
        "display_name": "iShares Silver Trust",
    },
)


def _text_blob(*values: Any) -> str:
    return " ".join(str(value) for value in values if isinstance(value, str) and value.strip())


def _region_from_text(*values: Any) -> str:
    blob = _text_blob(*values).lower()
    for needle, region in _REGION_HINTS.items():
        if needle in blob:
            return region
    return "Global"


def _impact_channels(text: str) -> list[str]:
    lowered = text.lower()
    channels: list[str] = []
    for channel, needles in {
        "rates": ("yield", "treasury", "cpi", "ppi", "pmi", "payroll", "利率", "收益率"),
        "fx": ("usd", "dollar", "fx", "汇率", "美元"),
        "commodities": ("oil", "opec", "gold", "silver", "原油", "油价", "黄金", "白银"),
        "equities": ("tariff", "sanction", "export", "关税", "制裁", "股"),
    }.items():
        if any(needle in lowered for needle in needles):
            channels.append(channel)
    return channels or ["equities"]


def _risk_bias(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("tariff", "sanction", "conflict", "war", "opec", "关税", "制裁", "冲突", "战争")):
        return "risk_off"
    if any(token in lowered for token in ("cool", "de-escalat", "ceasefire", "回落", "缓和", "停火")):
        return "risk_on"
    return "mixed"


def _urgency(text: str, *, weight: float = 0.5, star: Any = None) -> float:
    score = weight
    if isinstance(star, (int, float, str)) and _to_float(star) is not None:
        score = max(score, min(1.0, (_to_float(star) or 0) / 5))
    if any(token in text.lower() for token in ("tariff", "sanction", "conflict", "war", "关税", "制裁", "冲突")):
        score = max(score, 0.82)
    return round(min(score, 1.0), 2)


def _d16_event(
    *,
    event_id: str,
    title: str,
    source: str,
    event_time: str | None,
    region: str,
    category: str,
    summary: str | None = None,
    evidence_refs: list[str] | None = None,
    uncertainty_flags: list[str] | None = None,
) -> dict[str, Any]:
    text = _text_blob(title, summary)
    return {
        "event_id": event_id,
        "event_time": event_time,
        "region": region,
        "category": category,
        "title": title,
        "source": source,
        "summary": summary,
        "impact_channels": _impact_channels(text),
        "affected_markets": ["cn_a", "hk"],
        "derived_metrics": {
            "global_risk_bias": _risk_bias(text),
            "urgency_score": _urgency(text),
        },
        "evidence_refs": evidence_refs or [],
        "uncertainty_flags": uncertainty_flags or [],
    }


def _d16_breakdown_type(category: str) -> str:
    if category == "macro_release":
        return "macro_release"
    if category == "holiday":
        return "holiday_time_context"
    if category == "background_explainer":
        return "background_explainer"
    return "policy_or_geopolitical"


def _d16_source_breakdown(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events:
        source = event.get("source")
        if not isinstance(source, str) or not source:
            continue
        entry_type = _d16_breakdown_type(str(event.get("category") or ""))
        key = (source, entry_type)
        bucket = grouped.setdefault(
            key,
            {"source": source, "type": entry_type, "item_count": 0, "effective_item_count": 0},
        )
        bucket["item_count"] += 1
        bucket["effective_item_count"] += 1
    return sorted(grouped.values(), key=lambda item: (-item["effective_item_count"], item["source"], item["type"]))


def _d16_top_topics(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    for event in events:
        category = str(event.get("category") or "")
        topic = {
            "macro_release": "Macro releases",
            "holiday": "Holiday timing",
            "background_explainer": "Background explainers",
        }.get(category, "Policy / geopolitical shocks")
        bucket = grouped.setdefault(
            topic,
            {
                "topic": topic,
                "topic_scope": "market_wide",
                "stance": event.get("derived_metrics", {}).get("global_risk_bias") or "neutral_or_mixed",
                "mention_count": 0,
            },
        )
        bucket["mention_count"] += 1
    return sorted(grouped.values(), key=lambda item: (-item["mention_count"], item["topic"]))[:4]


def _jin10_window_dates(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context_runtime import _jin10_window_dates as delegated

    return delegated(*args, **kwargs)

def _jin10_row_identity(
    row: dict[str, Any],
    *,
    primary_keys: tuple[str, ...],
    fallback_keys: tuple[str, ...],
) -> str | None:
    for key in primary_keys:
        value = row.get(key)
        if value not in (None, ""):
            return f"{key}:{value}"

    fallback_values = [str(row.get(key)).strip() for key in fallback_keys if row.get(key) not in (None, "")]
    if fallback_values:
        return "fallback:" + "|".join(fallback_values)
    return None


def _dedupe_jin10_rows(
    rows: list[dict[str, Any]],
    *,
    primary_keys: tuple[str, ...],
    fallback_keys: tuple[str, ...],
) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        identity = _jin10_row_identity(row, primary_keys=primary_keys, fallback_keys=fallback_keys)
        if identity is not None:
            if identity in seen:
                continue
            seen.add(identity)
        deduped.append(row)
    return deduped


def _submit_with_runtime_context(executor: ThreadPoolExecutor, fetcher):
    context = copy_context()
    return executor.submit(context.run, fetcher)


def _resolve_parallel_results(task_map: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Exception]]:
    results: dict[str, Any] = {}
    errors: dict[str, Exception] = {}
    for task_name, future in task_map.items():
        try:
            results[task_name] = future.result()
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            errors[task_name] = exc
    return results, errors


def _within_d16_coverage_window(
    event_time: Any,
    *,
    coverage_window_start: datetime,
    coverage_window_end: datetime,
) -> bool:
    parsed = _parse_iso_like_date(event_time)
    if parsed is None:
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone(timedelta(hours=8)))
    return coverage_window_start <= parsed.astimezone(timezone.utc) <= coverage_window_end


def _unique_text_values(*values: Any) -> str | None:
    parts: list[str] = []
    for value in values:
        cleaned = _text_blob(value)
        if cleaned and cleaned not in parts:
            parts.append(cleaned)
    return " ".join(parts) if parts else None


def _load_d16_xnews_sync_explainers(
    listing: list[dict[str, Any]],
    *,
    coverage_window_start: datetime,
    coverage_window_end: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
    if not listing:
        return [], [], False

    candidate_listing = list(listing[:8])
    detail_required = [
        item for item in candidate_listing if not _text_blob(item.get("title")) or not item.get("published_at")
    ]
    detail_results: dict[str, dict[str, Any]] = {}
    if detail_required:
        with ThreadPoolExecutor(
            max_workers=min(4, len(detail_required)),
            thread_name_prefix="fdc-d16-xnews-sync",
        ) as executor:
            task_map = {
                str(item.get("article_id")): _submit_with_runtime_context(
                    executor,
                    lambda article_id=str(item.get("article_id")): fetch_jin10_xnews_detail(article_id),
                )
                for item in detail_required
                if item.get("article_id") is not None
            }
            detail_results, _ = _resolve_parallel_results(task_map)

    background_explainers: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    sync_hydrated = False
    for item in candidate_listing:
        article_id = str(item.get("article_id") or "").strip()
        if not article_id:
            continue
        detail = detail_results.get(article_id) or {}
        title = _text_blob(item.get("title"), detail.get("title"))
        summary = _unique_text_values(
            item.get("summary") or item.get("content") or item.get("brief"),
            detail.get("summary") or detail.get("content"),
        )
        published_at = item.get("published_at") or item.get("time") or item.get("created_at") or detail.get("published_at")
        if not title or not published_at:
            continue
        if not _within_d16_coverage_window(
            published_at,
            coverage_window_start=coverage_window_start,
            coverage_window_end=coverage_window_end,
        ):
            continue

        sync_hydrated = sync_hydrated or bool(detail)
        background_explainers.append(
            {
                "text": title if not summary else f"{title} | {summary[:120]}",
                "event_time": published_at,
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-xnews-{article_id}",
                title=title,
                source="jin10_xnews",
                event_time=published_at,
                region=_region_from_text(title, summary),
                category="background_explainer",
                summary=summary[:280] if isinstance(summary, str) else None,
                evidence_refs=list(dict.fromkeys([
                    ref
                    for ref in [item.get("url"), detail.get("url")]
                    if isinstance(ref, str) and ref
                ])),
            )
        )
        if len(background_explainers) >= 3:
            break

    return background_explainers, events, sync_hydrated


def _fetch_jin10_macro_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context_runtime import _fetch_jin10_macro_bundle as delegated

    return delegated(*args, **kwargs)

def _series_last_change_pct(close) -> float | None:
    if len(close) < 2:
        return None
    latest = float(close.iloc[-1])
    prev = float(close.iloc[-2])
    if prev == 0:
        return None
    return round((latest - prev) / prev * 100, 4)


def _price_like_from_series(close) -> dict[str, Any]:
    if close is None or close.empty:
        return {}

    latest = float(close.iloc[-1])

    def trailing(days: int) -> float | None:
        if len(close) <= days:
            return None
        base = float(close.iloc[-days - 1])
        if base == 0:
            return None
        return round((latest - base) / base * 100, 4)

    def gap(window: int) -> float | None:
        if len(close) < window:
            return None
        ma = float(close.tail(window).mean())
        if ma == 0:
            return None
        return round((latest - ma) / ma * 100, 4)

    return {
        "latest_value": latest,
        "change_5d": trailing(5),
        "change_20d": trailing(20),
        "change_60d": trailing(60),
        "vs_ma20_pct": gap(20),
        "vs_ma60_pct": gap(60),
        "provider_observed_at": _now_iso(),
    }


def _fred_history(series_id: str):
    import pandas as pd

    df = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    date_col = "DATE" if "DATE" in df.columns else ("observation_date" if "observation_date" in df.columns else df.columns[0])
    value_col = [column for column in df.columns if column != date_col][0]
    df = df.rename(columns={date_col: "date", value_col: "value"})
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value"])
    if df.empty:
        raise LiveFetchError(f"fred series {series_id} returned no usable rows")
    return df[["date", "value"]]


def _fred_last(series_id: str) -> tuple[float | None, str | None]:
    df = _fred_history(series_id)
    last = df.iloc[-1]
    return float(last["value"]), str(last["date"])


def _fred_equity_entry(spec: dict[str, str]) -> dict[str, Any]:
    df = _fred_history(spec["series"])
    price_like = _price_like_from_series(df["value"])
    if not price_like:
        return {}
    price_like["as_of_date"] = str(df.iloc[-1]["date"])
    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "target_market": spec["target_market"],
        "region": spec["region"],
        "provider": "fred",
        "price_like": price_like,
    }


def _fetch_fred_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_fred_bundle as delegated

    return delegated(*args, **kwargs)

def _yf_download_batch(symbols: list[str]):
    import yfinance as yf

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        hist = yf.download(
            " ".join(symbols),
            period="3mo",
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
            group_by="ticker",
        )
    logs = f"{stdout.getvalue()}\n{stderr.getvalue()}"
    if hist is None or hist.empty:
        if "Too Many Requests" in logs or "YFRateLimitError" in logs:
            raise LiveFetchError("yfinance rate limited")
        raise LiveFetchError("yfinance returned no usable history")
    return hist


def _yf_close_from_history(hist, symbol: str):
    import pandas as pd

    if hist is None or hist.empty:
        return pd.Series(dtype=float)
    frame = None
    if isinstance(hist.columns, pd.MultiIndex):
        if symbol not in hist.columns.get_level_values(0):
            return pd.Series(dtype=float)
        frame = hist[symbol]
    else:
        frame = hist
    if frame is None or "Close" not in frame:
        return pd.Series(dtype=float)
    close = pd.to_numeric(frame["Close"], errors="coerce").dropna()
    return close if not close.empty else pd.Series(dtype=float)


def _yf_equity_entry(spec: dict[str, str], close) -> dict[str, Any]:
    price_like = _price_like_from_series(close)
    if not price_like:
        return {}
    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "target_market": spec["target_market"],
        "region": spec["region"],
        "provider": "yfinance",
        "price_like": price_like,
    }


def _fetch_yfinance_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_yfinance_bundle as delegated

    return delegated(*args, **kwargs)

def _entry_identity_key(entry: dict[str, Any]) -> str:
    for key in ("canonical_id", "display_name", "symbol"):
        value = entry.get(key)
        if isinstance(value, str) and value:
            return value
    raise LiveFetchError("global equity entry missing identity fields")


def _provider_id(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _provider_id as delegated

    return delegated(*args, **kwargs)

def _append_provider_id(value: Any, sink: list[str], seen: set[str]) -> None:
    provider = _provider_id(value)
    if provider is None or provider in seen:
        return
    seen.add(provider)
    sink.append(provider)


def _append_provider_ids_from_metadata(value: Any, sink: list[str], seen: set[str]) -> None:
    if isinstance(value, dict):
        for key in ("primary_provider", "selected_provider", "fallback_provider"):
            _append_provider_id(value.get(key), sink, seen)
        fallback_providers = value.get("fallback_providers")
        if isinstance(fallback_providers, list):
            for provider in fallback_providers:
                _append_provider_id(provider, sink, seen)
        for provider in value.values():
            _append_provider_id(provider, sink, seen)
        return
    if isinstance(value, list):
        for provider in value:
            _append_provider_id(provider, sink, seen)


def _collect_provider_ids(value: Any, sink: list[str], seen: set[str]) -> None:
    if isinstance(value, dict):
        _append_provider_id(value.get("provider"), sink, seen)
        _append_provider_ids_from_metadata(value.get("field_provenance"), sink, seen)
        _append_provider_ids_from_metadata(value.get("provider_resolution"), sink, seen)
        _append_provider_ids_from_metadata(value.get("source_resolution"), sink, seen)
        for child in value.values():
            _collect_provider_ids(child, sink, seen)
        return
    if isinstance(value, list):
        for item in value:
            _collect_provider_ids(item, sink, seen)


def _field_provenance_for_price_like(price_like: dict[str, Any], *, provider: str | None) -> dict[str, str]:
    if provider is None:
        return {}
    return {
        field: provider
        for field, value in price_like.items()
        if field != "field_provenance" and value is not None
    }


def _merge_equity_indices(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _merge_equity_indices as delegated

    return delegated(*args, **kwargs)

def _merge_volatility_blocks(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _merge_volatility_blocks as delegated

    return delegated(*args, **kwargs)

def _prepare_frame_pick_frame(frame):
    if frame is None or getattr(frame, "empty", True):
        return frame

    prepared = frame.copy()
    columns = list(getattr(prepared, "columns", ()))
    if "代码" in columns and "_code_text" not in columns:
        prepared["_code_text"] = prepared["代码"].astype(str)
    if "名称" in columns and "_name_text" not in columns:
        prepared["_name_text"] = prepared["名称"].astype(str)
    if "最新价" in columns and "_latest_num" not in columns:
        prepared["_latest_num"] = prepared["最新价"].apply(_to_float)

    prev_col = "昨结" if "昨结" in columns else ("昨收价" if "昨收价" in columns else None)
    if prev_col is not None and "_prev_num" not in columns:
        prepared["_prev_num"] = prepared[prev_col].apply(_to_float)
    elif "_prev_num" not in columns:
        prepared["_prev_num"] = None

    if "持仓量" in columns and "_open_interest_num" not in columns:
        prepared["_open_interest_num"] = prepared["持仓量"].apply(_to_float)
    elif "_open_interest_num" not in columns:
        prepared["_open_interest_num"] = 0

    return prepared


def _frame_pick(
    frame,
    *,
    codes: tuple[str, ...] = (),
    exact_names: tuple[str, ...] = (),
    name_tokens: tuple[str, ...] = (),
    prefer_liquidity: bool = False,
):
    code_series = frame["_code_text"] if "_code_text" in getattr(frame, "columns", ()) else frame["代码"].astype(str)
    name_series = frame["_name_text"] if "_name_text" in getattr(frame, "columns", ()) else frame["名称"].astype(str)

    subset = frame[code_series.isin(codes)] if codes else frame.iloc[0:0]
    if subset.empty and exact_names:
        subset = frame[name_series.isin(exact_names)]
    if subset.empty and name_tokens:
        mask = name_series.str.contains("|".join(name_tokens), case=False, na=False)
        subset = frame[mask]
    if subset.empty:
        return None
    subset = subset.copy()
    if "_latest_num" not in subset.columns:
        subset["_latest_num"] = subset["最新价"].apply(_to_float)
    if "_prev_num" not in subset.columns:
        prev_col = "昨结" if "昨结" in subset.columns else ("昨收价" if "昨收价" in subset.columns else None)
        subset["_prev_num"] = subset[prev_col].apply(_to_float) if prev_col else None
    if "_open_interest_num" not in subset.columns:
        subset["_open_interest_num"] = subset.get("持仓量", 0).apply(_to_float) if "持仓量" in subset.columns else 0
    sort_columns = ["_latest_num", "_prev_num", "_open_interest_num"]
    if prefer_liquidity:
        sort_columns = ["_open_interest_num", "_latest_num", "_prev_num"]
    subset = subset.sort_values(by=sort_columns, ascending=False, na_position="last")
    return subset.iloc[0]


def _last_with_fallback(row) -> tuple[float | None, str]:
    latest = _to_float(row.get("最新价"))
    if latest is not None:
        return latest, "latest"
    return _to_float(row.get("昨结") if row.get("昨结") is not None else row.get("昨收价")), "latest_close"


def _fetch_akshare_global_index_frame():
    import akshare as ak

    return _prepare_frame_pick_frame(ak.index_global_spot_em())


def _fetch_akshare_global_futures_frame():
    import pandas as pd
    import requests

    url = "https://futsseapi.eastmoney.com/list/COMEX,NYMEX,COBOT,SGX,NYBOT,LME,MDEX,TOCOM,IPE"
    params = {
        "orderBy": "dm",
        "sort": "desc",
        "pageSize": "1000",
        "pageIndex": "0",
        "token": "58b2fa8f54638b60b87d69b31969089c",
        "field": "dm,sc,name,p,zsjd,zde,zdf,f152,o,h,l,zjsj,vol,wp,np,ccl",
        "blockName": "callback",
    }
    response = requests.get(url, params=params, headers=_EASTMONEY_HEADERS, timeout=20)
    response.raise_for_status()
    data_json = response.json()
    rows = data_json.get("list") or []
    if not rows:
        raise LiveFetchError("akshare futures global route returned no usable rows")

    frame = pd.DataFrame(rows)
    frame.reset_index(inplace=True)
    frame["index"] = frame["index"] + 1
    frame.rename(
        columns={
            "index": "序号",
            "np": "卖盘",
            "h": "最高",
            "dm": "代码",
            "zsjd": "-",
            "l": "最低",
            "ccl": "持仓量",
            "o": "今开",
            "p": "最新价",
            "sc": "-",
            "vol": "成交量",
            "name": "名称",
            "wp": "买盘",
            "zde": "涨跌额",
            "zdf": "涨跌幅",
            "zjsj": "昨结",
        },
        inplace=True,
    )
    frame = frame[
        [
            "序号",
            "代码",
            "名称",
            "最新价",
            "涨跌额",
            "涨跌幅",
            "今开",
            "最高",
            "最低",
            "昨结",
            "成交量",
            "买盘",
            "卖盘",
            "持仓量",
        ]
    ]
    for column in ["最新价", "涨跌额", "涨跌幅", "今开", "最高", "最低", "昨结", "成交量", "买盘", "卖盘", "持仓量"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return _prepare_frame_pick_frame(frame)


def _fetch_akshare_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_akshare_bundle as delegated

    return delegated(*args, **kwargs)

def _jin10_etf_entry(spec: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any] | None:
    keys = payload.get("keys") or []
    values = payload.get("values") or []
    if not keys or not values:
        return None

    latest_row = values[0]
    if not isinstance(latest_row, list):
        return None

    headers = [item.get("name") if isinstance(item, dict) else None for item in keys]
    row_map = {
        str(header): latest_row[idx]
        for idx, header in enumerate(headers)
        if isinstance(header, str) and idx < len(latest_row)
    }
    latest_value = _to_float(row_map.get("总库存"))
    if latest_value is None:
        return None

    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "metric": "holdings_ton",
        "latest_value": latest_value,
        "change_1d": _to_float(row_map.get("增持/减持")),
        "as_of_date": str(row_map.get("日期")) if row_map.get("日期") is not None else None,
        "total_value_usd": _to_float(row_map.get("总价值")),
        "provider": "jin10_etf_flows",
    }


def _fetch_jin10_etf_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_jin10_etf_bundle as delegated

    return delegated(*args, **kwargs)

def _derive_global_metrics(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _derive_global_metrics as delegated

    return delegated(*args, **kwargs)

def _global_input_providers(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _global_input_providers as delegated

    return delegated(*args, **kwargs)

def _unique_non_empty_strings(*groups: Any) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for group in groups:
        if not isinstance(group, (list, tuple, set)):
            continue
        for value in group:
            if not isinstance(value, str):
                continue
            stripped = value.strip()
            if not stripped or stripped in seen:
                continue
            seen.add(stripped)
            normalized.append(stripped)
    return normalized


def _provider_attempt_outcome_value(attempt: ProviderAttempt) -> str:
    outcome = getattr(attempt, "outcome", None)
    return outcome.value if hasattr(outcome, "value") else str(outcome)


def _jin10_calendar_data_id(event: dict[str, Any]) -> str | None:
    event_id = event.get("event_id")
    if isinstance(event_id, str) and event_id.startswith("jin10-calendar-"):
        value = event_id.removeprefix("jin10-calendar-").strip()
        if value:
            return value
    for evidence_ref in event.get("evidence_refs") or []:
        if isinstance(evidence_ref, str) and evidence_ref.startswith("jin10://calendar/"):
            value = evidence_ref.removeprefix("jin10://calendar/").strip()
            if value:
                return value
    return None


def _jin10_xnews_article_id(event: dict[str, Any]) -> str | None:
    event_id = event.get("event_id")
    if isinstance(event_id, str) and event_id.startswith("jin10-xnews-"):
        value = event_id.removeprefix("jin10-xnews-").strip()
        if value:
            return value
    for evidence_ref in event.get("evidence_refs") or []:
        if not isinstance(evidence_ref, str):
            continue
        match = re.search(r"/details/(\d+)", evidence_ref)
        if match is not None:
            return match.group(1)
    return None


def _remove_string_flag(values: list[str], flag: str) -> list[str]:
    return [value for value in values if value != flag]


def _apply_d16_jiedu_enrich(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context_runtime import _apply_d16_jiedu_enrich as delegated

    return delegated(*args, **kwargs)

def _apply_d16_xnews_detail_enrich(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context_runtime import _apply_d16_xnews_detail_enrich as delegated

    return delegated(*args, **kwargs)

def enrich_d16_fast_context(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context import enrich_d16_fast_context as delegated

    return delegated(*args, **kwargs)

def fetch_d16_fast_context(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context import fetch_d16_fast_context as delegated

    return delegated(*args, **kwargs)

def fetch_d17_global_core(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board import fetch_d17_global_core as delegated

    return delegated(*args, **kwargs)

def enrich_d17_global_core(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board import enrich_d17_global_core as delegated

    return delegated(*args, **kwargs)

def fetch_external_runtime_bundle(target_context: TargetContext) -> ExternalRuntimeBundle:
    d16_payload = fetch_d16_fast_context(target_context)
    d17_payload = fetch_d17_global_core(target_context)
    dimension_attempts = {
        "D16": list(d16_payload.provider_attempts),
        "D17": list(d17_payload.provider_attempts),
    }
    dimension_sources = {
        "D16": list(d16_payload.source_providers),
        "D17": list(d17_payload.source_providers),
    }
    return ExternalRuntimeBundle(
        macro_bundle=d16_payload.macro_bundle,
        global_inputs=d17_payload.global_inputs,
        dimension_attempts=dimension_attempts,
        dimension_sources=dimension_sources,
    )
