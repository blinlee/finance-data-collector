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
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from hashlib import sha1
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import (
    AKSHARE_D1_QUOTE_SOURCE_FAMILY,
    AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY,
    EASTMONEY_D1_QUOTE_SOURCE_FAMILY,
    EASTMONEY_D1_TRADING_STATUS_SOURCE_FAMILY,
    TENCENT_D1_QUOTE_SOURCE_FAMILY,
    TENCENT_D1_TRADING_STATUS_SOURCE_FAMILY,
)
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



def _fetch_a_share_research_digest_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    symbol = _numeric_code(target_context.symbol)
    rows, _current_year, total_pages = _fetch_eastmoney_research_report_page(symbol, page_number=1)
    if not rows:
        return []

    max_pages = min(total_pages, _D10_MAX_CONTEXT_PAGES)
    selected_entries = _build_d10_entries_from_rows(rows)
    for page_number in range(2, max_pages + 1):
        if not any(entry.get("forecast_revision_direction") is None for entry in selected_entries[:_D10_SYNC_ENTRY_LIMIT]):
            break
        additional_rows, _current_year, _ = _fetch_eastmoney_research_report_page(symbol, page_number=page_number)
        if not additional_rows:
            break
        rows.extend(additional_rows)
        selected_entries = _build_d10_entries_from_rows(rows)

    return selected_entries[:_D10_SYNC_ENTRY_LIMIT]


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


def _fetch_a_share_actions(target_context: TargetContext) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    actions_df = _run_silently(lambda: ak.stock_fhps_detail_em(symbol=symbol))
    if actions_df is None or getattr(actions_df, "empty", True):
        return []

    trimmed_df = actions_df
    columns = list(getattr(trimmed_df, "columns", ()))
    retained_columns = [column for column in _D12_ACTION_COLUMNS if column in columns]
    if retained_columns and hasattr(trimmed_df, "loc"):
        trimmed_df = trimmed_df.loc[:, retained_columns]
    symbol_rows = _dataframe_symbol_rows(trimmed_df, symbol)
    if symbol_rows:
        rows = symbol_rows
    else:
        rows = _dataframe_records(trimmed_df)

    entries: list[dict[str, Any]] = []
    rows = sorted(
        rows,
        key=lambda row: _sort_key_desc(
            row.get("最新公告日期"),
            row.get("预案公告日"),
            row.get("除权除息日"),
            row.get("股权登记日"),
            row.get("报告期"),
        ),
        reverse=True,
    )
    for row in rows:
        description = _clean_text(row.get("现金分红-现金分红比例描述"))
        progress = _clean_text(row.get("方案进度"))
        announcement_date = _format_date_text(row.get("预案公告日") or row.get("最新公告日期"))
        effective_date = _format_date_text(row.get("除权除息日") or row.get("股权登记日"))
        report_period = _format_date_text(row.get("报告期"))
        latest_notice_date = _format_date_text(row.get("最新公告日期"))

        cash_dividend = _clean_metric(row.get("现金分红-现金分红比例"))
        stock_bonus = _clean_metric(row.get("送转股份-送股比例"))
        capitalization = _clean_metric(row.get("送转股份-转股比例"))
        action_types: list[str] = []
        if cash_dividend not in (None, 0):
            action_types.append("dividend")
        if stock_bonus not in (None, 0):
            action_types.append("stock_bonus")
        if capitalization not in (None, 0):
            action_types.append("capitalization")
        if not action_types and description and "分红" in description:
            action_types.append("dividend")

        if not action_types and not any([announcement_date, effective_date, report_period, latest_notice_date, description]):
            continue

        entry = {
            "action_type": "+".join(action_types) if action_types else "corporate_action",
            "announcement_date": announcement_date,
            "record_date": _format_date_text(row.get("股权登记日")),
            "effective_date": effective_date,
            "description": description,
            "status": progress,
            "report_period": report_period,
            "latest_notice_date": latest_notice_date,
            "cash_dividend_per_share": (round(cash_dividend / 10.0, 6) if cash_dividend is not None else None),
            "stock_bonus_ratio": stock_bonus,
            "capitalization_ratio": capitalization,
        }
        entries.append({key: value for key, value in entry.items() if value is not None})
        if len(entries) >= 6:
            break

    return entries


def _fetch_a_share_earnings_calendar(target_context: TargetContext) -> dict[str, Any]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    market_today = _target_local_today(target_context)
    schedule: list[dict[str, Any]] = []
    saw_disclosed = False
    saw_scheduled = False
    for period in _current_report_period_candidates():
        disclosure_df = _run_silently(lambda current_period=period: ak.stock_report_disclosure(market="沪深京", period=current_period))
        if disclosure_df is None or getattr(disclosure_df, "empty", True):
            continue
        trimmed_df = disclosure_df
        columns = list(getattr(trimmed_df, "columns", ()))
        retained_columns = [column for column in _D12_EARNINGS_DISCLOSURE_COLUMNS if column in columns]
        if retained_columns and hasattr(trimmed_df, "loc"):
            trimmed_df = trimmed_df.loc[:, retained_columns]
        rows = _dataframe_symbol_rows(trimmed_df, symbol)
        if not rows:
            continue
        row = rows[0]
        actual_disclosure_date = _format_date_text(row.get("实际披露"))
        scheduled_disclosure_date = (
            _format_date_text(row.get("三次变更"))
            or _format_date_text(row.get("二次变更"))
            or _format_date_text(row.get("初次变更"))
            or _format_date_text(row.get("首次预约"))
        )
        final_disclosure_date = actual_disclosure_date or scheduled_disclosure_date
        has_upcoming_schedule = actual_disclosure_date is None and _date_is_today_or_future(
            final_disclosure_date,
            today=market_today,
        )
        schedule.append(
            {
                "report_period": _report_period_to_date(period),
                "calendar_period_label": period,
                "scheduled_disclosure_date": scheduled_disclosure_date,
                "actual_disclosure_date": actual_disclosure_date,
                "final_disclosure_date": final_disclosure_date,
                "status": "disclosed" if actual_disclosure_date else "scheduled",
            }
        )
        saw_disclosed = saw_disclosed or bool(actual_disclosure_date)
        saw_scheduled = saw_scheduled or has_upcoming_schedule
        if saw_disclosed and saw_scheduled:
            break

    if not schedule:
        return {}

    disclosed = [item for item in schedule if item.get("actual_disclosure_date")]
    upcoming = [
        item
        for item in schedule
        if not item.get("actual_disclosure_date")
        and _date_is_today_or_future(item.get("final_disclosure_date"), today=market_today)
    ]
    last_disclosed = max(disclosed, key=lambda item: item.get("report_period") or "") if disclosed else None
    next_scheduled = min(upcoming, key=lambda item: item.get("final_disclosure_date") or "") if upcoming else None
    schedule.sort(key=lambda item: item.get("report_period") or "", reverse=True)

    payload = {
        "last_report_period": last_disclosed.get("report_period") if last_disclosed else None,
        "last_disclosure_date": last_disclosed.get("actual_disclosure_date") if last_disclosed else None,
        "next_report_period": next_scheduled.get("report_period") if next_scheduled else None,
        "next_disclosure_date": next_scheduled.get("final_disclosure_date") if next_scheduled else None,
        "schedule": schedule,
    }
    return {key: value for key, value in payload.items() if value not in (None, [])}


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


def _fetch_a_share_notice_corporate_actions_bundle(target_context: TargetContext) -> dict[str, Any]:
    lookback_days = 130
    rows = _fetch_a_share_notice_rows(target_context, lookback_days=lookback_days)
    buybacks: list[dict[str, Any]] = []
    other_corporate_actions: list[dict[str, Any]] = []
    begin_date, end_date = _target_recent_window(target_context, lookback_days=lookback_days)

    for row in rows:
        title = _row_text(row, "公告标题")
        notice_type = _row_text(row, "公告类型")
        announcement_date = _format_date_text(_row_text(row, "公告日期"))
        source_url = _row_text(row, "网址")

        buyback_type = _d12_buyback_action_type(title=title, notice_type=notice_type)
        if buyback_type is not None:
            buyback_entry = {
                "announcement_date": announcement_date,
                "action_type": buyback_type,
                "title": title,
                "notice_type": notice_type,
                "source_url": source_url,
            }
            buybacks.append({key: value for key, value in buyback_entry.items() if value not in (None, "", [])})
            continue

        other_action_type = _d12_other_corporate_action_type(title=title, notice_type=notice_type)
        if other_action_type is None:
            continue

        other_entry = {
            "announcement_date": announcement_date,
            "action_type": other_action_type,
            "title": title,
            "notice_type": notice_type,
            "source_url": source_url,
        }
        other_corporate_actions.append({key: value for key, value in other_entry.items() if value not in (None, "", [])})
        if len(other_corporate_actions) >= 8:
            break

    return {
        "buybacks": buybacks[:8],
        "other_corporate_actions": other_corporate_actions,
        "notice_window": {"begin_date": begin_date, "end_date": end_date},
        "provider_variant": "stock_individual_notice_report",
    }


def _fetch_a_share_share_unlocks_bundle(target_context: TargetContext) -> dict[str, Any]:
    return {
        "events": _fetch_a_share_restricted_unlock_calendar(target_context),
        "provider_variant": "stock_restricted_release_queue_em",
        "checked_at": _now_iso(),
    }


def _fetch_a_share_trading_rules_bundle(target_context: TargetContext) -> dict[str, Any]:
    rules = _a_share_trading_rules(target_context)
    if not rules:
        return {}

    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    margin_ratio_row: dict[str, Any] | None = None
    margin_trade_date: str | None = None

    ratio_fetcher = getattr(ak, "stock_margin_ratio_pa", None)
    if ratio_fetcher is not None:
        for trade_date in _candidate_trade_dates():
            ratio_df = _run_silently(
                lambda current_date=trade_date: ratio_fetcher(
                    symbol=_market_label_for_margin_ratio(target_context),
                    date=current_date,
                )
            )
            if ratio_df is None or getattr(ratio_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(ratio_df, symbol)
            if not rows:
                continue
            margin_ratio_row = rows[0]
            margin_trade_date = f"{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}"
            break

    display_name = (_clean_text(target_context.display_name) or "").upper()
    risk_warning_board = display_name.startswith(("ST", "*ST", "SST"))
    rules["risk_warning_basis"] = "display_name_heuristic_fallback"

    financing_ratio = _row_number(margin_ratio_row or {}, "融资比例", "融资保证金比例")
    securities_lending_ratio = _row_number(margin_ratio_row or {}, "融券比例", "融券保证金比例")
    provider_backed_fields: list[str] = []
    if financing_ratio is not None:
        rules["marginable"] = True
        rules["financing_ratio"] = financing_ratio
        provider_backed_fields.append("marginable")
    if securities_lending_ratio is not None:
        rules["short_selling_allowed"] = True
        rules["securities_lending_ratio"] = securities_lending_ratio
        provider_backed_fields.append("short_selling_allowed")

    rules["risk_warning_board"] = bool(risk_warning_board)
    rules["applicable_to_current_market"] = True
    rules["provider_observed_at"] = _now_iso()
    rules["provider_variant"] = "stock_margin_ratio_pa"
    rules["provider_backed_fields"] = provider_backed_fields
    if margin_trade_date is not None:
        rules["margin_rule_trade_date"] = margin_trade_date
    return rules


def _fetch_a_share_northbound(target_context: TargetContext) -> dict[str, Any]:
    query_target = _numeric_code(target_context.symbol)
    mx_enabled = _mx_api_key() is not None
    ratio_rows = _mx_rows_for_query(f"{query_target} 北向持股占自由流通股比例 最新")
    share_anchor_rows = _mx_rows_for_query(f"{query_target} 北向持股股数 最新")
    ratio_row = ratio_rows[0] if ratio_rows else {}
    previous_ratio_row = ratio_rows[1] if len(ratio_rows) > 1 else {}
    trade_date = _extract_date_text(ratio_row.get("date"))
    previous_trade_date = _extract_date_text(previous_ratio_row.get("date"))
    holding_ratio = _parse_text_number(ratio_row.get("北向持股占自由流通股比例"), percent=True)
    previous_holding_ratio = _parse_text_number(previous_ratio_row.get("北向持股占自由流通股比例"), percent=True)

    share_anchor_holder_key = next(
        (
            key
            for row in share_anchor_rows
            for key in row
            if key != "date" and "香港中央结算" in str(key)
        ),
        None,
    )
    share_anchor_by_label = {
        _clean_text(row.get("date")): row
        for row in share_anchor_rows
        if _clean_text(row.get("date"))
    }
    anchor_holding_shares = None
    anchor_holding_pct_total = None
    if share_anchor_holder_key:
        anchor_holding_shares = _parse_text_number(
            (share_anchor_by_label.get("持股数(股)") or {}).get(share_anchor_holder_key)
        )
        anchor_holding_pct_total = _parse_text_number(
            (share_anchor_by_label.get("持股占总股本比例") or {}).get(share_anchor_holder_key),
            percent=True,
        )

    holder_disclosure_date = None
    ak = _akshare_module()
    holder_fetcher = getattr(ak, "stock_main_stock_holder", None)
    holder_df = _run_silently(lambda: holder_fetcher(stock=query_target)) if holder_fetcher is not None else None
    if holder_df is not None and not getattr(holder_df, "empty", True):
        holder_rows = _dataframe_records(
            holder_df,
            retained_columns=("股东名称", "持股数量", "持股比例", "截至日期", "公告日期", "股本性质"),
        )
        for row in holder_rows:
            holder_name = _row_text(row, "股东名称") or ""
            if "香港中央结算" not in holder_name:
                continue
            anchor_holding_shares = anchor_holding_shares or _row_number(row, "持股数量")
            anchor_holding_pct_total = anchor_holding_pct_total or _row_number(row, "持股比例", scale=100)
            holder_disclosure_date = _format_date_text(_row_text(row, "公告日期", "截至日期"))
            break

    last_price = None
    try:
        eastmoney_data = _run_silently(lambda: _fetch_eastmoney_quote(target_context))
    except Exception:
        eastmoney_data = None
    if isinstance(eastmoney_data, dict) and eastmoney_data:
        quote_payload = _eastmoney_quote_payload(target_context, eastmoney_data, observed_at=_now_iso())
        last_price = quote_payload.get("last_price")

    if holding_ratio is not None or anchor_holding_shares is not None:
        estimated_free_float_shares = None
        if anchor_holding_shares is not None and holding_ratio not in (None, 0):
            estimated_free_float_shares = anchor_holding_shares / holding_ratio

        holding_change_shares_1d = None
        if (
            estimated_free_float_shares not in (None, 0)
            and holding_ratio is not None
            and previous_holding_ratio is not None
        ):
            holding_change_shares_1d = round(
                (holding_ratio - previous_holding_ratio) * estimated_free_float_shares,
                4,
            )

        holding_value = None
        if anchor_holding_shares is not None and last_price is not None:
            holding_value = round(anchor_holding_shares * last_price, 4)

        holding_change_value_1d = None
        if holding_change_shares_1d is not None and last_price is not None:
            holding_change_value_1d = round(holding_change_shares_1d * last_price, 4)

        payload = {
            "applicable": True,
            "trade_date": trade_date,
            "disclosure_date": trade_date or holder_disclosure_date,
            "previous_trade_date": previous_trade_date,
            "market_scope": "北向",
            "holding_ratio": holding_ratio,
            "holding_pct_total_shares": anchor_holding_pct_total,
            "holding_shares": anchor_holding_shares,
            "holding_value": holding_value,
            "holding_change_shares_1d": holding_change_shares_1d,
            "holding_change_value_1d": holding_change_value_1d,
            "free_float_shares_estimate": estimated_free_float_shares,
            "data_basis": "mx_current_ratio_with_holder_anchor",
            "provider_variant": "mx_data+top_holder_anchor",
            "provider_observed_at": _now_iso(),
        }
        payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
        if payload:
            return payload
    if mx_enabled and share_anchor_holder_key is not None:
        payload = {
            "applicable": True,
            "disclosure_date": holder_disclosure_date,
            "market_scope": "北向",
            "holding_pct_total_shares": anchor_holding_pct_total,
            "holding_shares": anchor_holding_shares,
            "data_basis": "latest_disclosed_holder_anchor",
            "provider_variant": "mx_holder_anchor",
            "provider_observed_at": _now_iso(),
        }
        payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
        if payload:
            return payload
    if mx_enabled:
        # When the fresher MX current-query route is configured and returns no row, do not fall back to
        # known-stale Eastmoney stock routes for this block.
        return {}

    symbol = target_context.symbol
    exchange = (target_context.exchange or "").upper()
    statistics_fetcher = getattr(ak, "stock_hsgt_stock_statistics_em", None)
    if statistics_fetcher is not None:
        statistic_scopes = ["沪股通持股"] if exchange in {"SSE", "SH"} else ["深股通持股"] if exchange in {"SZSE", "SZ"} else []
        statistic_scopes.append("北向持股")
        start_date, end_date = _recent_date_window(lookback_days=10)
        for scope in statistic_scopes:
            try:
                df = _run_silently(
                    lambda current_scope=scope, current_start=start_date, current_end=end_date: statistics_fetcher(
                        symbol=current_scope,
                        start_date=current_start,
                        end_date=current_end,
                    )
                )
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    continue
                raise
            if df is None or getattr(df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(df, symbol)
            if not rows:
                continue
            rows.sort(
                key=lambda current_row: _format_date_compact(_row_text(current_row, "持股日期", "日期", "TRADE_DATE")) or "",
                reverse=True,
            )
            for row in rows:
                trade_date = _row_text(row, "持股日期", "日期", "TRADE_DATE")
                if not _trade_date_within_days(trade_date, max_age_days=31):
                    continue
                payload = {
                    "trade_date": trade_date,
                    "market_scope": scope.removesuffix("持股"),
                    "holding_shares": _row_number(row, "持股数量"),
                    "holding_value": _row_number(row, "持股市值"),
                    "holding_ratio": _row_number(row, "持股数量占发行股百分比", scale=100),
                    "holding_change_value_1d": _row_number(row, "持股市值变化-1日"),
                    "disclosure_date": trade_date,
                    "data_basis": "eastmoney_stock_statistics",
                    "provider_variant": "eastmoney_stock_statistics_em",
                    "provider_observed_at": _now_iso(),
                }
                payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
                if payload:
                    return payload

    markets = ["沪股通"] if exchange in {"SSE", "SH"} else ["深股通"] if exchange in {"SZSE", "SZ"} else []
    markets.append("北向")
    for market in markets:
        for indicator in ("今日排行", "5日排行", "10日排行", "月排行"):
            try:
                df = _run_silently(
                    lambda current_market=market, current_indicator=indicator: ak.stock_hsgt_hold_stock_em(
                        market=current_market,
                        indicator=current_indicator,
                    )
                )
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    continue
                raise
            if df is None or getattr(df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(df, symbol)
            if not rows:
                continue
            row = rows[0]
            trade_date = _row_text(row, "日期", "持股日期", "TRADE_DATE")
            if not _trade_date_within_days(trade_date, max_age_days=31):
                continue
            payload = {
                "trade_date": trade_date,
                "disclosure_date": trade_date,
                "ranking_window": indicator,
                "market_scope": market,
                "holding_shares": _row_number(row, "持股数", "持股股数", "今日持股-股数", "持股数量"),
                "holding_value": _row_number(row, "持股市值", "今日持股-市值", "持仓市值"),
                "holding_ratio": _row_number(
                    row,
                    "持股占流通股比",
                    "持股占流通股比例",
                    "持股占A股百分比",
                    "持股占总股本比",
                    scale=100,
                ),
                "holding_change_shares_1d": _row_number(row, "今日增持股数", "增持股数", "持股变动股数"),
                "holding_change_value_1d": _row_number(row, "今日增持市值", "增持估计市值", "持股市值变化"),
                "holding_change_ratio": _row_number(row, "今日增持占流通股比", "增持占流通股比例", scale=100),
            }
            payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
            if payload:
                payload["provider_observed_at"] = _now_iso()
                return payload
    return {}


def _fetch_sse_margin_detail_row(symbol: str, trade_date: str) -> dict[str, Any] | None:
    payload = _http_get_json(
        "https://query.sse.com.cn/marketdata/tradedata/queryMargin.do",
        headers={
            "Referer": "https://www.sse.com.cn/",
            "User-Agent": "Mozilla/5.0",
        },
        params={
            "isPagination": "true",
            "tabType": "mxtype",
            "detailsDate": trade_date,
            "stockCode": symbol,
            "beginDate": "",
            "endDate": "",
            "pageHelp.pageSize": "50",
            "pageHelp.pageCount": "50",
            "pageHelp.pageNo": "1",
            "pageHelp.beginPage": "1",
            "pageHelp.cacheSize": "1",
            "pageHelp.endPage": "5",
        },
    )
    rows = payload.get("result") or []
    if not rows:
        return None
    row = rows[0]
    return {
        "信用交易日期": row.get("opDate"),
        "标的证券代码": row.get("stockCode"),
        "标的证券简称": row.get("securityAbbr"),
        "融资余额": row.get("rzye"),
        "融资买入额": row.get("rzmre"),
        "融资偿还额": row.get("rzche"),
        "融券余量": row.get("rqyl"),
        "融券卖出量": row.get("rqmcl"),
        "融券偿还量": row.get("rqchl"),
    }



def _fetch_a_share_margin(target_context: TargetContext) -> dict[str, Any]:
    query_target = _numeric_code(target_context.symbol)
    mx_rows = _mx_rows_for_query(f"{query_target} 融资余额 融券余额 最新")
    if mx_rows:
        latest_row = mx_rows[0]
        previous_row = mx_rows[1] if len(mx_rows) > 1 else {}
        financing_balance = _parse_text_number(latest_row.get("融资余额"))
        previous_financing_balance = _parse_text_number(previous_row.get("融资余额"))
        balance_change = None
        if financing_balance is not None and previous_financing_balance is not None:
            balance_change = round(financing_balance - previous_financing_balance, 4)
        payload = {
            "trade_date": _extract_date_text(latest_row.get("date")),
            "financing_balance": financing_balance,
            "securities_lending_balance": _parse_text_number(latest_row.get("融券余额")),
            "balance_change": balance_change,
            "previous_trade_date": _extract_date_text(previous_row.get("date")),
            "data_basis": "mx_data_latest_table",
            "provider_variant": "mx_data",
            "provider_observed_at": _now_iso(),
        }
        payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
        if payload:
            return payload

    ak = _akshare_module()
    symbol = target_context.symbol
    exchange = (target_context.exchange or "SSE").upper()

    latest_row: dict[str, Any] | None = None
    latest_trade_date: str | None = None
    previous_row: dict[str, Any] | None = None
    previous_trade_date: str | None = None
    if exchange in {"SSE", "SH"}:
        for trade_date in _candidate_trade_dates():
            try:
                row = _run_silently(lambda current_date=trade_date: _fetch_sse_margin_detail_row(query_target, current_date))
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if row is None:
                continue
            if latest_row is None:
                latest_row = row
                latest_trade_date = trade_date
                continue
            previous_row = row
            previous_trade_date = trade_date
            break
        if latest_row is None:
            detail_fetcher = ak.stock_margin_detail_sse
            for trade_date in _candidate_trade_dates():
                try:
                    df = _run_silently(lambda current_date=trade_date: detail_fetcher(date=current_date))
                except Exception as exc:
                    if _is_known_empty_result_error(exc):
                        continue
                    raise
                if df is None or getattr(df, "empty", True):
                    continue
                rows = _dataframe_symbol_rows(df, symbol)
                if not rows:
                    continue
                if latest_row is None:
                    latest_row = rows[0]
                    latest_trade_date = trade_date
                    continue
                previous_row = rows[0]
                previous_trade_date = trade_date
                break
    else:
        detail_fetcher = ak.stock_margin_detail_szse
        for trade_date in _candidate_trade_dates():
            try:
                df = _run_silently(lambda current_date=trade_date: detail_fetcher(date=current_date))
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if df is None or getattr(df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(df, symbol)
            if not rows:
                continue
            if latest_row is None:
                latest_row = rows[0]
                latest_trade_date = trade_date
                continue
            previous_row = rows[0]
            previous_trade_date = trade_date
            break

    if latest_row is None:
        ratio_fetcher = getattr(ak, "stock_margin_ratio_pa", None)
        if ratio_fetcher is None:
            return {}
        for trade_date in _candidate_trade_dates():
            try:
                ratio_df = _run_silently(
                    lambda current_date=trade_date: ratio_fetcher(
                        symbol=_market_label_for_margin_ratio(target_context),
                        date=current_date,
                    )
                )
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if ratio_df is None or getattr(ratio_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(ratio_df, symbol)
            if not rows:
                continue
            row = rows[0]
            payload = {
                "trade_date": f"{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}",
                "financing_ratio": _row_number(row, "融资比例", "融资保证金比例"),
                "securities_lending_ratio": _row_number(row, "融券比例", "融券保证金比例"),
                "data_basis": "margin_underlying_ratio",
                "provider_observed_at": _now_iso(),
            }
            payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
            if payload:
                return payload
        return {}

    financing_balance = _row_number(latest_row, "融资余额", "融资余额(元)", "融资余额(人民币元)")
    securities_lending_balance = _row_number(latest_row, "融券余额", "融券余额(元)", "融券余额(人民币元)")
    balance_change = _row_number(latest_row, "融资余额增减", "融资余额变化")
    if balance_change is None and financing_balance is not None and previous_row is not None:
        previous_balance = _row_number(previous_row, "融资余额", "融资余额(元)", "融资余额(人民币元)")
        if previous_balance is not None:
            balance_change = round(financing_balance - previous_balance, 4)

    payload = {
        "trade_date": _format_date_text(_row_text(latest_row, "信用交易日期", "交易日期")) or (
            f"{latest_trade_date[:4]}-{latest_trade_date[4:6]}-{latest_trade_date[6:]}" if latest_trade_date else None
        ),
        "financing_balance": financing_balance,
        "financing_buy_amount": _row_number(latest_row, "融资买入额", "融资买入金额"),
        "financing_repayment_amount": _row_number(latest_row, "融资偿还额", "融资偿还金额"),
        "balance_change": balance_change,
        "securities_lending_balance": securities_lending_balance,
        "securities_lending_volume": _row_number(latest_row, "融券余量", "融券余量(股)", "融券余量(份)"),
        "securities_lending_sell_amount": _row_number(latest_row, "融券卖出量", "融券卖出数量"),
        "previous_trade_date": (
            _format_date_text(_row_text(previous_row or {}, "信用交易日期", "交易日期"))
            or (f"{previous_trade_date[:4]}-{previous_trade_date[4:6]}-{previous_trade_date[6:]}" if previous_trade_date else None)
        ),
    }
    payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
    if payload:
        payload["provider_observed_at"] = _now_iso()
    return payload


def _dragon_tiger_lightweight_structure_meta(
    *,
    summary_entry: dict[str, Any],
    row: dict[str, Any],
    statistics_window: str | None,
    provider_variant: str,
) -> dict[str, Any]:
    seat_meta = {
        "latest_trade_date": summary_entry.get("trade_date"),
        "statistics_window": statistics_window,
        "institution_buy_seat_count": _row_int(row, "买方机构次数", "买入机构次数", "买方机构数"),
        "institution_sell_seat_count": _row_int(row, "卖方机构次数", "卖出机构次数", "卖方机构数"),
        "institution_net_buy": _row_number(row, "机构买入净额", "机构净买额"),
        "institution_buy_amount": _row_number(row, "机构买入总额", "机构买入额"),
        "institution_sell_amount": _row_number(row, "机构卖出总额", "机构卖出额"),
        "buy_seat_count": _row_int(row, "买入席位数"),
        "sell_seat_count": _row_int(row, "卖出席位数"),
        "provider_variant": provider_variant,
        "provider_observed_at": _now_iso(),
    }
    return {key: value for key, value in seat_meta.items() if value not in (None, "", [])}


def _fetch_a_share_dragon_tiger(
    target_context: TargetContext,
    *,
    include_structure_meta: bool = True,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    symbol = _numeric_code(target_context.symbol)
    query_params = {
        "sortColumns": "BILLBOARD_TIMES,LATEST_TDATE,SECURITY_CODE",
        "sortTypes": "-1,-1,1",
        "pageSize": "50",
        "pageNumber": "1",
        "reportName": "RPT_BILLBOARD_TRADEALL",
        "columns": "ALL",
        "source": "WEB",
        "client": "WEB",
        "filter": '(STATISTICS_CYCLE="02")',
    }
    response = _http_get_json(
        "https://datacenter-web.eastmoney.com/api/data/v1/get",
        headers=_EASTMONEY_HEADERS,
        timeout=12.0,
        params=query_params,
    )
    result_rows = ((response or {}).get("result") or {}).get("data") or []
    matched_rows = _match_symbol_rows(result_rows, symbol)
    if not matched_rows:
        observed_at = _now_iso()
        return (
            [
                {
                    "statistics_window": "近三月",
                    "billboard_count": 0,
                    "status": "no_recent_billboard_record",
                    "provider_observed_at": observed_at,
                }
            ],
            {
                "statistics_window": "近三月",
                "institution_buy_seat_count": 0,
                "institution_sell_seat_count": 0,
                "buy_seat_count": 0,
                "sell_seat_count": 0,
                "trading_seats": [],
                "provider_variant": "eastmoney_direct",
                "provider_observed_at": observed_at,
            },
        )

    ak = _akshare_module()
    row: dict[str, Any] | None = None
    statistics_window = None
    for window in ("近一月", "近三月", "近六月", "近一年"):
        try:
            stats_df = _run_silently(lambda current_window=window: ak.stock_lhb_stock_statistic_em(symbol=current_window))
        except Exception as exc:
            if _is_known_empty_result_error(exc):
                continue
            raise
        if stats_df is None or getattr(stats_df, "empty", True):
            continue
        rows = _dataframe_symbol_rows(stats_df, symbol)
        if not rows:
            continue
        row = rows[0]
        statistics_window = window
        break

    if row is None:
        start_date, end_date = _recent_date_window(lookback_days=90)
        detail_overview_fetcher = getattr(ak, "stock_lhb_detail_em", None)
        if detail_overview_fetcher is not None:
            try:
                detail_overview_df = _run_silently(lambda: detail_overview_fetcher(start_date=start_date, end_date=end_date))
            except Exception as exc:
                if not _is_known_empty_result_error(exc):
                    raise
                detail_overview_df = None
            if detail_overview_df is not None and not getattr(detail_overview_df, "empty", True):
                rows = _dataframe_symbol_rows(detail_overview_df, symbol)
                if rows:
                    row = rows[0]
                    statistics_window = "近三月"

    provider_variant = "eastmoney"
    if row is None:
        sina_row = None
        for window, sina_window in (("近一月", "30"), ("近两月", "60")):
            sina_fetcher = getattr(ak, "stock_lhb_ggtj_sina", None)
            if sina_fetcher is None:
                break
            try:
                stats_df = _run_silently(lambda current_window=sina_window: sina_fetcher(symbol=current_window))
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if stats_df is None or getattr(stats_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(stats_df, symbol)
            if not rows:
                continue
            sina_row = rows[0]
            statistics_window = window
            provider_variant = "sina"
            break
        if sina_row is None:
            return [], {}
        row = sina_row

    summary_entry = {
        "trade_date": _row_text(row, "最近上榜日", "上榜日", "最新上榜日"),
        "reason": _row_text(row, "解读", "上榜原因", "龙虎榜原因", "EXPLANATION"),
        "net_buy": _row_number(row, "龙虎榜净买额", "净买额", "买卖净额", "净额"),
        "buy_amount": _row_number(row, "龙虎榜买入额", "买入额", "累积购买额"),
        "sell_amount": _row_number(row, "龙虎榜卖出额", "卖出额", "累积卖出额"),
        "turnover": _row_number(row, "龙虎榜成交额", "成交额", "龙虎榜总成交额"),
        "billboard_count": _row_int(row, "上榜次数", "近1个月上榜次数"),
        "statistics_window": statistics_window,
        "provider_variant": provider_variant,
    }
    summary_entry = {key: value for key, value in summary_entry.items() if value not in (None, "", [])}
    if not include_structure_meta:
        return (
            [summary_entry] if summary_entry else [],
            _dragon_tiger_lightweight_structure_meta(
                summary_entry=summary_entry,
                row=row,
                statistics_window=statistics_window,
                provider_variant=provider_variant,
            ),
        )

    latest_detail_date = None
    if provider_variant == "eastmoney":
        try:
            detail_dates_df = _run_silently(lambda: ak.stock_lhb_stock_detail_date_em(symbol=symbol))
        except Exception as exc:
            if not _is_known_empty_result_error(exc):
                raise
            detail_dates_df = None
        if detail_dates_df is not None and not getattr(detail_dates_df, "empty", True):
            first_detail_date = _first_dataframe_record(
                detail_dates_df,
                retained_columns=("交易日", "日期", "上榜日"),
            )
            if first_detail_date:
                latest_detail_date = _format_date_compact(_row_text(first_detail_date, "交易日", "日期", "上榜日"))

    seat_stats_row: dict[str, Any] | None = None
    if provider_variant == "eastmoney" and statistics_window is not None:
        seat_stats_fetcher = getattr(ak, "stock_lhb_jgstatistic_em", None)
        if seat_stats_fetcher is not None:
            try:
                seat_stats_df = _run_silently(lambda current_window=statistics_window: seat_stats_fetcher(symbol=current_window))
            except Exception as exc:
                if not _is_known_empty_result_error(exc):
                    raise
                seat_stats_df = None
            if seat_stats_df is not None and not getattr(seat_stats_df, "empty", True):
                seat_rows = _dataframe_symbol_rows(seat_stats_df, symbol)
                if seat_rows:
                    seat_stats_row = seat_rows[0]

    if seat_stats_row is None:
        if provider_variant == "eastmoney":
            start_date, end_date = _recent_date_window(lookback_days=90)
            seat_daily_fetcher = getattr(ak, "stock_lhb_jgmmtj_em", None)
            if seat_daily_fetcher is not None:
                try:
                    seat_daily_df = _run_silently(lambda: seat_daily_fetcher(start_date=start_date, end_date=end_date))
                except Exception as exc:
                    if not _is_known_empty_result_error(exc):
                        raise
                    seat_daily_df = None
                if seat_daily_df is not None and not getattr(seat_daily_df, "empty", True):
                    seat_rows = _dataframe_symbol_rows(seat_daily_df, symbol)
                    if seat_rows:
                        seat_stats_row = seat_rows[0]
        else:
            seat_stats_row = row

    seat_rows: list[dict[str, Any]] = []
    if provider_variant == "eastmoney" and latest_detail_date:
        for side in ("买入", "卖出"):
            try:
                detail_df = _run_silently(
                    lambda current_side=side: ak.stock_lhb_stock_detail_em(symbol=symbol, date=latest_detail_date, flag=current_side)
                )
            except Exception as exc:
                if _is_known_empty_result_error(exc):
                    continue
                raise
            if detail_df is None or getattr(detail_df, "empty", True):
                continue
            for entry in _dataframe_records(
                detail_df,
                retained_columns=("营业部名称", "席位名称", "交易营业部名称", "买入金额", "买入额", "卖出金额", "卖出额", "净额", "净买额"),
            ):
                seat_name = _row_text(entry, "营业部名称", "席位名称", "交易营业部名称")
                if seat_name is None:
                    continue
                seat_rows.append(
                    {
                        "seat_name": seat_name,
                        "side": side,
                        "trade_date": f"{latest_detail_date[:4]}-{latest_detail_date[4:6]}-{latest_detail_date[6:]}" if latest_detail_date else None,
                        "buy_amount": _row_number(entry, "买入金额", "买入额"),
                        "sell_amount": _row_number(entry, "卖出金额", "卖出额"),
                        "net_buy": _row_number(entry, "净额", "净买额"),
                    }
                )

    seat_rows = [{key: value for key, value in row.items() if value not in (None, "", [])} for row in seat_rows if row]
    seat_meta = {
        "latest_trade_date": summary_entry.get("trade_date") or (
            f"{latest_detail_date[:4]}-{latest_detail_date[4:6]}-{latest_detail_date[6:]}" if latest_detail_date else None
        ),
        "statistics_window": statistics_window,
        "institution_buy_seat_count": _row_int(seat_stats_row or row, "买方机构次数", "买入机构次数", "买方机构数"),
        "institution_sell_seat_count": _row_int(seat_stats_row or row, "卖方机构次数", "卖出机构次数", "卖方机构数"),
        "institution_net_buy": _row_number(seat_stats_row or row, "机构买入净额", "机构净买额"),
        "institution_buy_amount": _row_number(seat_stats_row or row, "机构买入总额", "机构买入额"),
        "institution_sell_amount": _row_number(seat_stats_row or row, "机构卖出总额", "机构卖出额"),
        "buy_seat_count": _row_int(seat_stats_row or row, "买入席位数"),
        "sell_seat_count": _row_int(seat_stats_row or row, "卖出席位数"),
        "trading_seats": seat_rows[:10],
        "provider_variant": provider_variant,
        "provider_observed_at": _now_iso(),
    }
    seat_meta = {key: value for key, value in seat_meta.items() if value not in (None, "", [])}
    return ([summary_entry] if summary_entry else []), seat_meta


def _fetch_a_share_shareholder_changes(target_context: TargetContext) -> list[dict[str, Any]]:
    query_target = _numeric_code(target_context.symbol)
    mx_rows = _mx_rows_for_query(f"{query_target} 重要股东交易 公告日期 变动数量 变动比例")
    entries: list[dict[str, Any]] = []
    for row in mx_rows:
        entry = {
            "holder_name": _clean_text(row.get("股东名称")),
            "change_type": _clean_text(row.get("变动方向")),
            "change_date": _extract_date_text(row.get("date")),
            "shares_changed": _parse_text_number(row.get("变动数量(万股)"), assume_unit="万股"),
            "change_ratio": _parse_text_number(row.get("变动数量占流通股比(%)"), percent=True),
            "avg_price": _parse_text_number(row.get("交易平均价(元)")),
            "after_holding_shares": _parse_text_number(row.get("变动后持股总数(万股)"), assume_unit="万股"),
            "after_holding_ratio": _parse_text_number(row.get("变动后持股比例(%)"), percent=True),
            "reason": _clean_text(row.get("是否实际控制人")),
            "window_start": _extract_date_text(row.get("变动起始日期")),
            "window_end": _extract_date_text(row.get("变动截止日期")),
            "reference_value": _parse_text_number(row.get("变动部分参考市值(万元)"), assume_unit="万元"),
            "provider_variant": "mx_data",
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if len(entries) >= 10:
            break
    if entries:
        return entries

    ak = _akshare_module()
    symbol = query_target
    df = _run_silently(lambda: ak.stock_shareholder_change_ths(symbol=symbol))
    if df is None or getattr(df, "empty", True):
        return []

    entries: list[dict[str, Any]] = []
    for row in _dataframe_records(df, retained_columns=_D7_SHAREHOLDER_CHANGE_COLUMNS):
        period_text = _row_text(row, "变动期间")
        window_start = None
        window_end = None
        if period_text and "-" in period_text:
            raw_start, raw_end = period_text.split("-", 1)
            window_start = _format_date_text(raw_start.replace(".", "-"))
            window_end = _format_date_text(raw_end.replace(".", "-"))
        raw_change_amount = _clean_text(row.get("变动数量"))
        normalized_change_amount = None
        if raw_change_amount is not None:
            normalized_change_amount = raw_change_amount.replace("增持", "").replace("减持", "")
        entry = {
            "holder_name": _row_text(row, "股东名称", "股东", "变动人", "变动股东"),
            "change_type": _row_text(row, "变动方向", "增减", "变动类型") or (
                "减持" if raw_change_amount and "减持" in raw_change_amount else "增持" if raw_change_amount and "增持" in raw_change_amount else _row_text(row, "变动途径")
            ),
            "change_date": _row_text(row, "变动日期", "公告日期"),
            "shares_changed": _row_number(row, "变动数量", "变动股数", "增减数量") or _parse_text_number(normalized_change_amount, assume_unit="万股"),
            "change_ratio": _row_number(row, "变动比例", "占总股本比例", scale=100),
            "avg_price": _row_number(row, "交易均价", "均价"),
            "after_holding_shares": _row_number(row, "变动后持股数", "剩余股数", "剩余股份总数") or _parse_text_number(row.get("剩余股份总数")),
            "after_holding_ratio": _row_number(row, "变动后占总股本比例", "剩余占总股本比例", scale=100),
            "reason": _row_text(row, "变动原因", "原因"),
            "window_start": window_start,
            "window_end": window_end,
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if len(entries) >= 10:
            break
    return entries


def _fetch_a_share_top10_shareholders(target_context: TargetContext) -> tuple[list[dict[str, Any]], str | None]:
    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    fetcher = getattr(ak, "stock_main_stock_holder", None)
    if fetcher is None:
        return [], None
    df = _run_silently(lambda: fetcher(stock=symbol))
    if df is None or getattr(df, "empty", True):
        return [], None

    entries: list[dict[str, Any]] = []
    disclosure_date = None
    for row in _dataframe_records(
        df,
        retained_columns=("股东名称", "持股数量", "持股比例", "股本性质", "截至日期", "公告日期"),
    ):
        entry = {
            "holder_name": _row_text(row, "股东名称"),
            "holding_shares": _row_number(row, "持股数量"),
            "holding_pct": _row_number(row, "持股比例", scale=100),
            "share_class": _row_text(row, "股本性质"),
            "as_of_date": _format_date_text(_row_text(row, "截至日期")),
            "announcement_date": _format_date_text(_row_text(row, "公告日期")),
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if disclosure_date is None:
            disclosure_date = entry.get("announcement_date") or entry.get("as_of_date")
        if len(entries) >= 10:
            break
    return entries, disclosure_date


def _fetch_a_share_restricted_unlock_calendar(target_context: TargetContext) -> list[dict[str, Any]]:
    ak = _akshare_module()
    symbol = _numeric_code(target_context.symbol)
    fetcher = getattr(ak, "stock_restricted_release_queue_em", None)
    if fetcher is None:
        return []
    queue_df = _run_silently(lambda: fetcher(symbol=symbol))
    if queue_df is None or getattr(queue_df, "empty", True):
        return []

    entries: list[dict[str, Any]] = []
    for row in _dataframe_records(queue_df):
        entry = {
            "unlock_date": _format_date_text(_row_text(row, "解禁时间", "解禁日期", "日期")),
            "restricted_share_type": _row_text(row, "限售股类型"),
            "unlock_shares": _row_number(row, "解禁数量", "实际解禁数量"),
            "unlock_value": _row_number(row, "实际解禁市值"),
            "pre_float_ratio": _row_number(row, "占解禁前流通市值比例", scale=100),
        }
        entry = {key: value for key, value in entry.items() if value not in (None, "", [])}
        if entry:
            entries.append(entry)
        if len(entries) >= 10:
            break
    return entries


def _d7_southbound_boundary(target_context: TargetContext) -> dict[str, Any]:
    if target_context.market is Market.CN_A and target_context.asset_type in {AssetType.EQUITY, AssetType.FUND}:
        return {
            "applicable": False,
            "reason": "southbound holdings apply to Hong Kong targets only",
            "current_target_market": target_context.market.value,
        }
    return {}


def _fetch_eastmoney_pledge_snapshot_row(symbol: str, trade_date: str) -> dict[str, Any] | None:
    payload = _http_get_json(
        "https://datacenter-web.eastmoney.com/api/data/v1/get",
        headers={"User-Agent": "Mozilla/5.0"},
        params={
            "sortColumns": "PLEDGE_RATIO",
            "sortTypes": "-1",
            "pageSize": "50",
            "pageNumber": "1",
            "reportName": "RPT_CSDC_LIST",
            "columns": "ALL",
            "quoteColumns": "",
            "source": "WEB",
            "client": "WEB",
            "filter": f"(TRADE_DATE='{trade_date[:4]}-{trade_date[4:6]}-{trade_date[6:]}')(SECURITY_CODE=\"{symbol}\")",
        },
    )
    rows = ((payload or {}).get("result") or {}).get("data") or []
    return rows[0] if rows else None



def _fetch_a_share_pledge(target_context: TargetContext) -> dict[str, Any]:
    query_target = _numeric_code(target_context.symbol)
    ratio_rows, ratio_query_succeeded = _pledge_mx_rows(f"{query_target} 质押比例 最新")
    share_rows, _ = _pledge_mx_rows(f"{query_target} 质押股数 最新")
    count_rows, _ = _pledge_mx_rows(f"{query_target} 质押笔数 最新")

    latest_ratio_row = ratio_rows[0] if ratio_rows else {}
    latest_share_row = share_rows[0] if share_rows else {}
    latest_count_row = count_rows[0] if count_rows else {}
    mx_payload = {
        "applicable": True,
        "trade_date": (
            _extract_date_text(latest_ratio_row.get("date"))
            or _extract_date_text(latest_count_row.get("date"))
            or _extract_date_text(latest_share_row.get("date"))
        ),
        "pledged_ratio": _parse_text_number(latest_ratio_row.get("质押比例"), percent=True),
        "pledged_shares": _parse_text_number(latest_share_row.get("质押数量")) or _parse_text_number(latest_share_row.get("质押股数")),
        "pledge_count": _parse_text_number(latest_count_row.get("质押笔数")),
        "data_basis": "mx_current_pledge_metrics",
        "provider_variant": "mx_data",
        "provider_observed_at": _now_iso(),
    }
    mx_payload = {key: value for key, value in mx_payload.items() if value not in (None, "", [])}
    if mx_payload.get("pledged_ratio") is not None or mx_payload.get("pledged_shares") is not None:
        return mx_payload

    ak = _akshare_module()
    symbol = query_target
    try:
        detail_df = _run_silently(lambda: ak.stock_gpzy_individual_pledge_ratio_detail_em(symbol=symbol))
    except Exception as exc:
        if _is_known_public_data_route_error(exc):
            detail_df = None
        else:
            raise
    if detail_df is not None and not getattr(detail_df, "empty", True):
        detail_rows = _dataframe_symbol_rows(detail_df, symbol)
        if detail_rows:
            row = detail_rows[0]
            payload = {
                "trade_date": _row_text(row, "交易日", "日期", "质押公告日", "公告日期"),
                "pledged_ratio": _row_number(row, "累计质押占总股本比例", "质押比例", "最新质押比例", "占总股本比例", scale=100),
                "pledged_shares": _row_number(row, "累计质押股数", "质押股数", "质押股份数量"),
                "pledge_count": _row_int(row, "质押笔数", "质押次数"),
                "data_basis": "eastmoney_individual_pledge_detail",
                "provider_observed_at": _now_iso(),
            }
            payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
            if payload:
                return payload

    candidate_trade_dates = _candidate_trade_dates()
    for trade_date in candidate_trade_dates[:3]:
        try:
            cninfo_df = _run_silently(lambda current_date=trade_date: ak.stock_cg_equity_mortgage_cninfo(date=current_date))
        except Exception as exc:
            if _is_known_public_data_route_error(exc):
                continue
            raise
        if cninfo_df is None or getattr(cninfo_df, "empty", True):
            continue
        rows = _dataframe_symbol_rows(cninfo_df, symbol)
        if not rows:
            continue
        row = rows[0]
        payload = {
            "trade_date": _row_text(row, "公告日期", "质押公告日", "日期"),
            "pledged_ratio": _row_number(row, "累计质押占总股本比例", "质押比例", scale=100),
            "pledged_shares": _row_number(row, "累计质押数量", "质押数量", "质押股数"),
            "data_basis": "cninfo_equity_mortgage",
            "provider_observed_at": _now_iso(),
        }
        payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
        if payload:
            return payload

    ratio_fetcher = getattr(ak, "stock_gpzy_pledge_ratio_em", None)
    if ratio_fetcher is not None:
        ratio_candidate_dates = _candidate_trade_dates(lookback_days=10)
        preferred_ratio_dates = [
            *ratio_candidate_dates[3:5],
            *ratio_candidate_dates[:3],
        ]
        seen_ratio_dates: set[str] = set()
        for trade_date in preferred_ratio_dates:
            if trade_date in seen_ratio_dates:
                continue
            seen_ratio_dates.add(trade_date)
            try:
                snapshot_row = _run_silently(lambda current_date=trade_date: _fetch_eastmoney_pledge_snapshot_row(symbol, current_date))
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    snapshot_row = None
                else:
                    raise
            if snapshot_row is not None:
                payload = {
                    "trade_date": _format_date_text(snapshot_row.get("TRADE_DATE")),
                    "pledged_ratio": _to_float(snapshot_row.get("PLEDGE_RATIO"), scale=100),
                    "pledged_shares": _to_float(snapshot_row.get("REPURCHASE_BALANCE")),
                    "pledge_count": _to_int(snapshot_row.get("PLEDGE_DEAL_NUM")),
                    "data_basis": "eastmoney_pledge_ratio_snapshot",
                    "provider_observed_at": _now_iso(),
                }
                payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
                if payload:
                    return payload
            try:
                ratio_df = _run_silently(lambda current_date=trade_date: ratio_fetcher(date=current_date))
            except Exception as exc:
                if _is_known_public_data_route_error(exc):
                    continue
                raise
            if ratio_df is None or getattr(ratio_df, "empty", True):
                continue
            rows = _dataframe_symbol_rows(ratio_df, symbol)
            if not rows:
                continue
            row = rows[0]
            payload = {
                "trade_date": _format_date_text(_row_text(row, "交易日期", "交易日", "日期")),
                "pledged_ratio": _row_number(row, "质押比例", "累计质押占总股本比例", scale=100),
                "pledged_shares": _row_number(row, "质押股数", "累计质押股数"),
                "pledge_count": _row_int(row, "质押笔数", "质押次数"),
                "data_basis": "eastmoney_pledge_ratio_snapshot",
                "provider_observed_at": _now_iso(),
            }
            payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
            if payload:
                return payload

    return {}


def fetch_a_share_d7_runtime_payload(target_context: TargetContext) -> D7RuntimePayload:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return D7RuntimePayload(
            northbound={},
            southbound=_d7_southbound_boundary(target_context),
            margin={},
            dragon_tiger=[],
            shareholder_changes=[],
            pledge={},
            seat_or_structure_meta={},
            derived_metrics={},
            provider_attempts=[],
            source_providers=[],
        )

    def submit_with_context(executor: ThreadPoolExecutor, fetcher):
        context = copy_context()
        return executor.submit(context.run, fetcher)

    with ThreadPoolExecutor(max_workers=5, thread_name_prefix="fdc-d7") as executor:
        northbound_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_northbound(target_context),
                detail="AKShare A-share northbound route executed",
                route="_fetch_a_share_northbound",
            ),
        )
        margin_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_margin(target_context),
                detail="AKShare A-share margin route executed",
                route="_fetch_a_share_margin",
            ),
        )
        dragon_tiger_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_dragon_tiger(target_context, include_structure_meta=True),
                detail="AKShare A-share dragon-tiger route executed",
                route="_fetch_a_share_dragon_tiger",
            ),
        )
        shareholder_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_shareholder_changes(target_context),
                detail="AKShare A-share shareholder-change route executed",
                route="_fetch_a_share_shareholder_changes",
            ),
        )
        pledge_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_pledge(target_context),
                detail="AKShare A-share pledge route executed",
                route="_fetch_a_share_pledge",
            ),
        )

        northbound, northbound_attempt = northbound_future.result()
        margin, margin_attempt = margin_future.result()
        dragon_tiger_bundle, dragon_tiger_attempt = dragon_tiger_future.result()
        shareholder_changes, shareholder_attempt = shareholder_future.result()
        pledge, pledge_attempt = pledge_future.result()

    dragon_tiger: list[dict[str, Any]] = []
    seat_or_structure_meta: dict[str, Any] = {}
    if isinstance(dragon_tiger_bundle, tuple) and len(dragon_tiger_bundle) == 2:
        dragon_tiger, seat_or_structure_meta = dragon_tiger_bundle
    elif isinstance(dragon_tiger_bundle, list):
        dragon_tiger = dragon_tiger_bundle

    top10_shareholders, holder_disclosure_date = _fetch_a_share_top10_shareholders(target_context)
    restricted_unlock_calendar = _fetch_a_share_restricted_unlock_calendar(target_context)

    southbound = _d7_southbound_boundary(target_context)
    if seat_or_structure_meta and "trading_seats" in seat_or_structure_meta and "source_family" not in seat_or_structure_meta:
        seat_or_structure_meta = {
            **seat_or_structure_meta,
            "source_family": "dragon_tiger_public_seat_stats",
        }
    if top10_shareholders:
        seat_or_structure_meta = {
            **seat_or_structure_meta,
            "top10_shareholders": top10_shareholders,
        }
    if restricted_unlock_calendar:
        seat_or_structure_meta = {
            **seat_or_structure_meta,
            "restricted_unlock_calendar": restricted_unlock_calendar,
        }
    if holder_disclosure_date:
        seat_or_structure_meta = {
            **seat_or_structure_meta,
            "latest_disclosure_date": holder_disclosure_date,
        }
    if not seat_or_structure_meta.get("free_float_shares"):
        holding_shares = _to_float((northbound or {}).get("holding_shares"))
        holding_ratio = _to_float((northbound or {}).get("holding_ratio"))
        if holding_shares not in (None, 0) and holding_ratio not in (None, 0):
            seat_or_structure_meta = {
                **seat_or_structure_meta,
                "free_float_shares": round(holding_shares / holding_ratio, 4),
            }

    provider_backed_block_count = sum(
        1
        for block in (
            northbound or {},
            margin or {},
            dragon_tiger or [],
            shareholder_changes or [],
            pledge or {},
            seat_or_structure_meta or {},
        )
        if block
    )
    block_count = provider_backed_block_count + (1 if southbound else 0)

    derived_metrics = {
        "populated_block_count": block_count,
        "expected_block_count": 7,
        "provider_backed_block_count": provider_backed_block_count,
        "sync_deferred_blocks": [],
        "sync_partial_blocks": [],
        "enrich_pending": [],
        "block_coverage": {
            "northbound": "available" if northbound else "source_gap",
            "southbound": "available" if southbound else "source_gap",
            "margin": "available" if margin else "source_gap",
            "dragon_tiger": "available" if dragon_tiger else "source_gap",
            "shareholder_changes": "available" if shareholder_changes else "source_gap",
            "pledge": "available" if pledge else "source_gap",
            "seat_or_structure_meta": "available" if seat_or_structure_meta else "source_gap",
        },
        "block_sources": {
            "northbound": ["akshare"] if northbound else [],
            "southbound": ["local_market_boundary"] if southbound else [],
            "margin": ["akshare"] if margin else [],
            "dragon_tiger": ["akshare"] if dragon_tiger else [],
            "shareholder_changes": ["akshare"] if shareholder_changes else [],
            "pledge": ["akshare"] if pledge else [],
            "seat_or_structure_meta": ["akshare"] if seat_or_structure_meta else [],
        },
        "fallback_used": False,
        "provider_governance": {
            "akshare": provider_governance_details("akshare")
        },
    }

    has_provider_payload = provider_backed_block_count > 0
    return D7RuntimePayload(
        northbound=northbound or {},
        southbound=southbound,
        margin=margin or {},
        dragon_tiger=dragon_tiger or [],
        shareholder_changes=shareholder_changes or [],
        pledge=pledge or {},
        seat_or_structure_meta=seat_or_structure_meta or {},
        derived_metrics=derived_metrics,
        provider_attempts=[
            northbound_attempt,
            margin_attempt,
            dragon_tiger_attempt,
            shareholder_attempt,
            pledge_attempt,
        ],
        source_providers=["akshare"] if has_provider_payload else [],
    )


def _d10_topic_from_entry(entry: dict[str, Any]) -> tuple[str, str] | None:
    title = _clean_text(entry.get("title")) or ""
    rating_action = _clean_text(entry.get("rating_action"))
    rating = _clean_text(entry.get("rating")) or ""
    if "首次覆盖" in title or rating_action == "initiate":
        return ("首次覆盖", "neutral_or_mixed")
    if "买入评级" in title or "买入" in rating:
        return ("买入评级", "bullish")
    if rating_action == "upgrade":
        return ("评级上调", "bullish")
    if rating_action == "downgrade":
        return ("评级下调", "bearish")
    return None


def _d10_sync_summary(entries: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, str] | None]:
    if not entries:
        return [], [], None

    source_counts: dict[str, int] = {}
    topic_counts: dict[tuple[str, str], int] = {}
    dates: list[str] = []
    for entry in entries:
        if date_text := _format_date_text(entry.get("date")):
            dates.append(date_text)
        source = _clean_text(entry.get("source")) or "unknown_source"
        source_counts[source] = source_counts.get(source, 0) + 1
        if topic := _d10_topic_from_entry(entry):
            topic_counts[topic] = topic_counts.get(topic, 0) + 1

    source_breakdown = [
        {
            "source": source,
            "type": "research_report",
            "item_count": count,
            "effective_item_count": count,
        }
        for source, count in source_counts.items()
    ]
    top_topics = [
        {
            "topic": topic,
            "topic_scope": "target_linked",
            "stance": stance,
            "mention_count": count,
        }
        for (topic, stance), count in sorted(topic_counts.items(), key=lambda item: (-item[1], item[0][0]))
    ]
    coverage_window = None
    if dates:
        dates.sort()
        coverage_window = {"start": dates[0], "end": dates[-1]}
    return source_breakdown, top_topics, coverage_window


def fetch_a_share_d10_runtime_payload(target_context: TargetContext) -> D10RuntimePayload:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return D10RuntimePayload(
            entries=[],
            source_breakdown=[],
            top_topics=[],
            linked_d9_event_ids=[],
            coverage_window=None,
            uncertainty_flags=[],
            provider_attempts=[],
            source_providers=[],
        )

    research_entries, d10_attempt = _attempt(
        "akshare",
        lambda: _fetch_a_share_research_digest_entries(target_context),
        detail="AKShare Eastmoney research digest route executed",
        route="_fetch_a_share_research_digest_entries",
        memory_scope=target_context.canonical_id,
    )
    research_entries = research_entries or []
    source_breakdown, top_topics, coverage_window = _d10_sync_summary(research_entries)
    uncertainty_flags = ["linked_d9_event_ids_unavailable"] if research_entries else []
    return D10RuntimePayload(
        entries=research_entries,
        source_breakdown=source_breakdown,
        top_topics=top_topics,
        linked_d9_event_ids=[],
        coverage_window=coverage_window,
        uncertainty_flags=uncertainty_flags,
        provider_attempts=[d10_attempt],
        source_providers=["akshare"] if research_entries else [],
    )


def fetch_a_share_d12_runtime_payload(target_context: TargetContext) -> D12RuntimePayload:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return D12RuntimePayload(
            actions=[],
            buybacks=[],
            share_unlocks=[],
            other_corporate_actions=[],
            earnings_calendar={},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={},
            derived_metrics={},
            provider_attempts=[],
            source_providers=[],
        )

    def submit_with_context(executor: ThreadPoolExecutor, fetcher):
        context = copy_context()
        return executor.submit(context.run, fetcher)

    with ThreadPoolExecutor(max_workers=5, thread_name_prefix="fdc-d12") as executor:
        actions_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_actions(target_context),
                detail="AKShare A-share corporate actions route executed",
                route="_fetch_a_share_actions",
                memory_scope=target_context.canonical_id,
            ),
        )
        earnings_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_earnings_calendar(target_context),
                detail="AKShare A-share earnings calendar route executed",
                route="_fetch_a_share_earnings_calendar",
                memory_scope=target_context.canonical_id,
            ),
        )
        notice_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_notice_corporate_actions_bundle(target_context),
                detail="AKShare A-share corporate notice route executed",
                route="_fetch_a_share_notice_corporate_actions_bundle",
                memory_scope=target_context.canonical_id,
            ),
        )
        share_unlocks_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_share_unlocks_bundle(target_context),
                detail="AKShare A-share share-unlock route executed",
                route="_fetch_a_share_share_unlocks_bundle",
                memory_scope=target_context.canonical_id,
            ),
        )
        trading_rules_future = submit_with_context(
            executor,
            lambda: _attempt(
                "akshare",
                lambda: _fetch_a_share_trading_rules_bundle(target_context),
                detail="AKShare A-share trading-rules route executed",
                route="_fetch_a_share_trading_rules_bundle",
                memory_scope=target_context.canonical_id,
            ),
        )

        actions, actions_attempt = actions_future.result()
        earnings_calendar, earnings_attempt = earnings_future.result()
        notice_bundle, notice_attempt = notice_future.result()
        share_unlocks_bundle, share_unlocks_attempt = share_unlocks_future.result()
        trading_rules, trading_rules_attempt = trading_rules_future.result()

    notice_bundle = notice_bundle or {}
    share_unlocks_bundle = share_unlocks_bundle or {}
    trading_rules = trading_rules or {}
    buybacks = notice_bundle.get("buybacks") or []
    other_corporate_actions = notice_bundle.get("other_corporate_actions") or []
    share_unlocks = share_unlocks_bundle.get("events") or []
    trading_rule_sources = ["local_market_rules"] if trading_rules else []
    provider_backed_fields = trading_rules.get("provider_backed_fields") or []
    if provider_backed_fields:
        trading_rule_sources = ["akshare", "local_market_rules"]

    block_coverage = {
        "actions": "available" if actions else "source_gap",
        "buybacks": "available" if notice_attempt.outcome in {ProviderAttemptOutcome.AVAILABLE, ProviderAttemptOutcome.INSUFFICIENT} else "source_gap",
        "share_unlocks": "available" if share_unlocks_attempt.outcome in {ProviderAttemptOutcome.AVAILABLE, ProviderAttemptOutcome.INSUFFICIENT} else "source_gap",
        "other_corporate_actions": "available" if notice_attempt.outcome in {ProviderAttemptOutcome.AVAILABLE, ProviderAttemptOutcome.INSUFFICIENT} else "source_gap",
        "earnings_calendar": "available" if earnings_calendar else "source_gap",
        "trading_rules": "available" if trading_rules else "source_gap",
    }
    derived_metrics = {
        "next_report_date": (earnings_calendar or {}).get("next_disclosure_date"),
        "block_coverage": block_coverage,
        "block_sources": {
            "actions": ["akshare"] if actions else [],
            "buybacks": ["akshare"] if block_coverage["buybacks"] == "available" else [],
            "share_unlocks": ["akshare"] if block_coverage["share_unlocks"] == "available" else [],
            "other_corporate_actions": ["akshare"] if block_coverage["other_corporate_actions"] == "available" else [],
            "earnings_calendar": ["akshare"] if earnings_calendar else [],
            "trading_rules": trading_rule_sources,
        },
        "fallback_used": False,
        "provider_governance": {"akshare": provider_governance_details("akshare")},
        "notice_window": notice_bundle.get("notice_window"),
    }
    derived_metrics = {key: value for key, value in derived_metrics.items() if value is not None}

    has_provider_payload = any(
        block_coverage[block] == "available"
        for block in ("actions", "buybacks", "share_unlocks", "other_corporate_actions", "earnings_calendar", "trading_rules")
    )
    return D12RuntimePayload(
        actions=actions or [],
        buybacks=buybacks,
        share_unlocks=share_unlocks,
        other_corporate_actions=other_corporate_actions,
        earnings_calendar=earnings_calendar or {},
        contract_specs={},
        rolling_schedule={},
        delivery_rules={},
        trading_rules=trading_rules,
        derived_metrics=derived_metrics,
        provider_attempts=[
            actions_attempt,
            earnings_attempt,
            notice_attempt,
            share_unlocks_attempt,
            trading_rules_attempt,
        ],
        source_providers=["akshare"] if has_provider_payload else [],
    )


def _tencent_symbol(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "sh" if exchange in {"SSE", "SH"} else "sz"
        return f"{prefix}{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"hk{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for tencent feed: {target_context.market}")


def _eastmoney_secid(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "1" if exchange in {"SSE", "SH"} else "0"
        return f"{prefix}.{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"116.{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for eastmoney feed: {target_context.market}")




def _price_scale(target_context: TargetContext) -> float:
    return 1000.0 if target_context.market is Market.HK else 100.0

def _benchmark_symbol(target_context: TargetContext) -> tuple[str, str]:
    if target_context.market is Market.CN_A:
        return "sh000300", "沪深300"
    if target_context.market is Market.HK:
        return "hkHSI", "恒生指数"
    raise LiveFetchError(f"unsupported target market for benchmark feed: {target_context.market}")


def _fetch_eastmoney_quote(target_context: TargetContext) -> dict[str, Any]:
    fields = (
        "f11,f12,f13,f14,f15,f16,f17,f18,f19,f20,"
        "f31,f32,f33,f34,f35,f36,f37,f38,f39,f40,"
        "f43,f44,f45,f46,f47,f48,f51,f52,f57,f58,f60,"
        "f116,f117,f127,f162,f167,f168,f169,f170,f171,f173,f189"
    )
    secid = _eastmoney_secid(target_context)
    payload = _http_get_json(
        f"https://push2delay.eastmoney.com/api/qt/stock/get?secid={secid}&fields={fields}",
        headers=_EASTMONEY_HEADERS,
    )
    data = payload.get("data") or {}
    if not data:
        raise LiveFetchError(f"eastmoney returned empty quote payload for {secid}")
    return data


def _parse_tencent_quote(raw: str) -> dict[str, Any]:
    prefix, _, body = raw.partition('="')
    if not body:
        raise LiveFetchError("tencent quote payload is malformed")
    payload = body.rsplit('"', 1)[0]
    fields = payload.split("~")
    if len(fields) < 35:
        raise LiveFetchError("tencent quote payload is too short")
    timestamp = fields[30] if len(fields[30]) == 14 else fields[30]
    pb_candidates = [_to_float(fields[index]) for index in (46, 58) if len(fields) > index]
    pb = next((value for value in pb_candidates if value not in (None, 0)), None)

    def _book_rows(start_index: int) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for level in range(5):
            price = _to_float(fields[start_index + level * 2]) if len(fields) > start_index + level * 2 else None
            volume_hands = _to_float(fields[start_index + level * 2 + 1]) if len(fields) > start_index + level * 2 + 1 else None
            if price is None or volume_hands is None:
                continue
            rows.append({"level": level + 1, "price": price, "volume_shares": int(volume_hands * 100)})
        return rows

    bids = _book_rows(9)
    asks = _book_rows(19)
    return {
        "name": fields[1],
        "symbol": fields[2],
        "last_price": _to_float(fields[3]),
        "prev_close": _to_float(fields[4]),
        "open": _to_float(fields[5]),
        "volume": _to_float(fields[6]),
        "timestamp": timestamp,
        "change_amount": _to_float(fields[31]),
        "pct_change": _to_float(fields[32]),
        "high": _to_float(fields[33]),
        "low": _to_float(fields[34]),
        "pe_ttm": _to_float(fields[39]) if len(fields) > 39 else None,
        "pb": pb,
        "market_cap_hint": _to_float(fields[44]) if len(fields) > 44 else None,
        "limit_up": _to_float(fields[47]) if len(fields) > 47 else None,
        "limit_down": _to_float(fields[48]) if len(fields) > 48 else None,
        "currency": _clean_text(fields[82]) if len(fields) > 82 else None,
        "bids": bids,
        "asks": asks,
        "best_bid": bids[0]["price"] if bids else None,
        "best_ask": asks[0]["price"] if asks else None,
    }


def _fetch_tencent_quote(symbol: str) -> dict[str, Any]:
    raw = _http_get_text(f"https://qt.gtimg.cn/q={symbol}", headers=_TENCENT_HEADERS)
    return _parse_tencent_quote(raw.strip())


def _fetch_cn_a_halt_rows(trade_date: str) -> list[dict[str, Any]]:
    ak = _akshare_module()
    df = _run_silently(lambda: ak.stock_tfp_em(date=trade_date.replace("-", "")))
    if df is None or df.empty:
        return []
    return _dataframe_records(df, retained_columns=_D1_HALT_COLUMNS)


def _observed_at_local(observed_at: str) -> datetime:
    return datetime.fromisoformat(observed_at).astimezone(timezone(timedelta(hours=8)))


def _trade_date_from_observed_at(observed_at: str) -> str:
    return _observed_at_local(observed_at).date().isoformat()


@lru_cache(maxsize=1)
def _cn_a_trade_calendar() -> tuple[str, ...]:
    ak = _akshare_module()
    df = _run_silently(lambda: ak.tool_trade_date_hist_sina())
    if df is None or getattr(df, "empty", True):
        raise LiveFetchError("akshare tool_trade_date_hist_sina returned empty payload")
    dates: list[str] = []
    for raw in df["trade_date"].tolist():
        formatted = _format_date_text(raw)
        if formatted:
            dates.append(formatted)
    if not dates:
        raise LiveFetchError("akshare tool_trade_date_hist_sina returned no usable trade dates")
    return tuple(dates)


def _resolve_cn_a_snapshot_trade_date(observed_at: str) -> str | None:
    observed_local = _observed_at_local(observed_at)
    calendar = _cn_a_trade_calendar()
    current_date = observed_local.date().isoformat()
    prior_or_same = [trade_date for trade_date in calendar if trade_date <= current_date]
    if not prior_or_same:
        return None
    if current_date not in calendar:
        return prior_or_same[-1]
    if observed_local.timetz().replace(tzinfo=None) < time(9, 15):
        return prior_or_same[-2] if len(prior_or_same) >= 2 else None
    return current_date


def _eastmoney_volume_shares(value: Any) -> int | None:
    volume = _to_float(value)
    if volume is None:
        return None
    return int(volume * 100)


def _eastmoney_quote_payload(target_context: TargetContext, eastmoney_data: dict[str, Any], *, observed_at: str) -> dict[str, Any]:
    price_scale = _price_scale(target_context)
    quote = {
        "last_price": _to_float(eastmoney_data.get("f43"), scale=price_scale),
        "prev_close": _to_float(eastmoney_data.get("f60"), scale=price_scale),
        "open": _to_float(eastmoney_data.get("f46"), scale=price_scale),
        "high": _to_float(eastmoney_data.get("f44"), scale=price_scale),
        "low": _to_float(eastmoney_data.get("f45"), scale=price_scale),
        "change_amount": _to_float(eastmoney_data.get("f169"), scale=price_scale),
        "change_pct": _to_float(eastmoney_data.get("f170"), scale=100),
        "volume_shares": _eastmoney_volume_shares(eastmoney_data.get("f47")),
        "turnover_amount": _to_float(eastmoney_data.get("f48")),
        "quote_timestamp": observed_at,
        "trade_date": _trade_date_from_observed_at(observed_at),
        "currency": target_context.currency,
        "turnover_ratio": _to_float(eastmoney_data.get("f168"), scale=100),
    }
    return {key: value for key, value in quote.items() if value is not None}


def _tencent_quote_payload(target_context: TargetContext, target_quote: dict[str, Any], *, observed_at: str) -> dict[str, Any]:
    quote = {
        "last_price": target_quote.get("last_price"),
        "prev_close": target_quote.get("prev_close"),
        "open": target_quote.get("open"),
        "high": target_quote.get("high"),
        "low": target_quote.get("low"),
        "change_amount": target_quote.get("change_amount"),
        "change_pct": target_quote.get("pct_change"),
        "volume_shares": target_quote.get("volume"),
        "quote_timestamp": observed_at,
        "trade_date": _trade_date_from_observed_at(observed_at),
        "currency": _clean_text(target_quote.get("currency")) or target_context.currency,
    }
    return {key: value for key, value in quote.items() if value is not None}


def _tencent_orderbook_lite(target_quote: dict[str, Any]) -> dict[str, Any]:
    bids = [row for row in target_quote.get("bids") or [] if isinstance(row, dict) and row]
    asks = [row for row in target_quote.get("asks") or [] if isinstance(row, dict) and row]
    payload = {
        "bids": bids,
        "asks": asks,
        "best_bid": target_quote.get("best_bid"),
        "best_ask": target_quote.get("best_ask"),
    }
    return {key: value for key, value in payload.items() if value not in (None, [], {})}


def _quote_has_truth(payload: dict[str, Any]) -> bool:
    return any(
        isinstance(payload.get(field), (int, float)) and float(payload.get(field)) > 0
        for field in ("last_price", "prev_close", "open", "high", "low")
    )


def _eastmoney_order_book(target_context: TargetContext, eastmoney_data: dict[str, Any]) -> dict[str, Any]:
    price_scale = _price_scale(target_context)

    def level_row(*, level: int, price_key: str, volume_key: str) -> dict[str, Any] | None:
        price = _to_float(eastmoney_data.get(price_key), scale=price_scale)
        volume_shares = _eastmoney_volume_shares(eastmoney_data.get(volume_key))
        if price is None or volume_shares is None:
            return None
        return {"level": level, "price": price, "volume_shares": volume_shares}

    bids = [
        row
        for row in (
            level_row(level=1, price_key="f19", volume_key="f20"),
            level_row(level=2, price_key="f17", volume_key="f18"),
            level_row(level=3, price_key="f15", volume_key="f16"),
            level_row(level=4, price_key="f13", volume_key="f14"),
            level_row(level=5, price_key="f11", volume_key="f12"),
        )
        if row is not None
    ]
    asks = [
        row
        for row in (
            level_row(level=1, price_key="f39", volume_key="f40"),
            level_row(level=2, price_key="f37", volume_key="f38"),
            level_row(level=3, price_key="f35", volume_key="f36"),
            level_row(level=4, price_key="f33", volume_key="f34"),
            level_row(level=5, price_key="f31", volume_key="f32"),
        )
        if row is not None
    ]
    order_book = {
        "bids": bids,
        "asks": asks,
        "best_bid": bids[0]["price"] if bids else None,
        "best_ask": asks[0]["price"] if asks else None,
    }
    return {key: value for key, value in order_book.items() if value not in (None, [], {})}


def _session_phase(target_context: TargetContext, observed_at: str) -> str:
    observed_local = _observed_at_local(observed_at)
    current = observed_local.timetz().replace(tzinfo=None)
    market = target_context.market
    if market is Market.HK:
        if current < time(9, 0):
            return "pre_open"
        if current < time(9, 30):
            return "auction"
        if current < time(12, 0):
            return "continuous_auction"
        if current < time(13, 0):
            return "midday_break"
        if current < time(16, 0):
            return "continuous_auction"
        return "closed"

    if current < time(9, 15):
        return "pre_open"
    if current < time(9, 30):
        return "auction"
    if current < time(11, 30):
        return "continuous_auction"
    if current < time(13, 0):
        return "midday_break"
    if current < time(14, 57):
        return "continuous_auction"
    if current < time(15, 0):
        return "auction"
    return "closed"


def _market_status_from_phase(session_phase: str, *, is_halted: bool) -> str:
    if is_halted:
        return "halted"
    if session_phase == "continuous_auction":
        return "trading"
    return session_phase


def _limit_state(last_price: Any, limit_up: Any, limit_down: Any) -> str:
    last = _to_float(last_price)
    upper = _to_float(limit_up)
    lower = _to_float(limit_down)
    if last is not None and upper is not None and abs(last - upper) <= max(0.0001, upper * 0.0001):
        return "limit_up"
    if last is not None and lower is not None and abs(last - lower) <= max(0.0001, lower * 0.0001):
        return "limit_down"
    return "normal"


def _akshare_kv_snapshot(frame: Any) -> dict[str, Any]:
    if frame is None:
        return {}
    try:
        columns = list(frame.columns)
    except Exception:
        return {}
    if len(columns) < 2:
        return {}
    pairs = frame.iloc[:, :2].itertuples(index=False, name=None)
    return {
        str(key).strip(): value
        for key, value in pairs
        if str(key).strip() and value not in (None, "", "--")
    }


def _fetch_akshare_bid_ask_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = _run_silently(lambda: ak.stock_bid_ask_em(symbol=symbol))
    snapshot = _akshare_kv_snapshot(frame)
    if not snapshot:
        raise LiveFetchError(f"akshare stock_bid_ask_em returned empty payload for {symbol}")
    return snapshot


def _xq_symbol(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "SH" if exchange in {"SSE", "SH"} else "SZ"
        return f"{prefix}{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"HK{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for xq feed: {target_context.market}")


def _fetch_xq_individual_snapshot(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    frame = _run_silently(lambda: ak.stock_individual_spot_xq(symbol=_xq_symbol(target_context)))
    snapshot = _akshare_kv_snapshot(frame)
    if not snapshot:
        raise LiveFetchError(f"akshare stock_individual_spot_xq returned empty payload for {target_context.symbol}")
    return snapshot


def _akshare_volume_shares(snapshot: dict[str, Any]) -> int | None:
    total_hands = _to_float(snapshot.get("总手"))
    if total_hands is not None:
        return int(total_hands * 100)
    volume = _to_float(snapshot.get("成交量"))
    if volume is not None:
        return int(volume)
    return None


def _akshare_turnover_amount(snapshot: dict[str, Any]) -> float | None:
    return _to_float(snapshot.get("金额")) or _to_float(snapshot.get("成交额"))


def _akshare_quote_payload(
    target_context: TargetContext,
    snapshot: dict[str, Any],
    *,
    observed_at: str,
    trade_date: str | None,
    currency: str | None,
) -> dict[str, Any]:
    payload = {
        "last_price": _to_float(snapshot.get("最新")) or _to_float(snapshot.get("最新价")),
        "prev_close": _to_float(snapshot.get("昨收")),
        "open": _to_float(snapshot.get("今开")),
        "high": _to_float(snapshot.get("最高")),
        "low": _to_float(snapshot.get("最低")),
        "change_amount": _to_float(snapshot.get("涨跌")) or _to_float(snapshot.get("涨跌额")),
        "change_pct": _to_float(snapshot.get("涨跌幅")),
        "volume_shares": _akshare_volume_shares(snapshot),
        "turnover_amount": _akshare_turnover_amount(snapshot),
        "quote_timestamp": observed_at,
        "trade_date": trade_date,
        "currency": currency,
    }
    return {key: value for key, value in payload.items() if value is not None}


def _akshare_orderbook_lite(snapshot: dict[str, Any]) -> dict[str, Any]:
    numerals = ((1, "一"), (2, "二"), (3, "三"), (4, "四"), (5, "五"))

    def rows(side_prefix: str) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        for level, numeral in numerals:
            price = _to_float(snapshot.get(f"{side_prefix}{numeral}"))
            volume_hands = _to_float(snapshot.get(f"{side_prefix}{numeral}量"))
            if price is None or volume_hands is None:
                continue
            output.append(
                {
                    "level": level,
                    "price": price,
                    "volume_shares": int(volume_hands * 100),
                }
            )
        return output

    bids = rows("买")
    asks = rows("卖")
    payload = {
        "bids": bids,
        "asks": asks,
        "best_bid": bids[0]["price"] if bids else None,
        "best_ask": asks[0]["price"] if asks else None,
    }
    return {key: value for key, value in payload.items() if value not in (None, [], {})}


def _trading_status_payload(
    target_context: TargetContext,
    *,
    observed_at: str,
    last_price: Any,
    limit_up: Any,
    limit_down: Any,
    halt_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    session_phase = _session_phase(target_context, observed_at)
    halt_rows = halt_rows or []
    code = _numeric_code(target_context.symbol)
    halt_row = next((row for row in halt_rows if str(row.get("代码") or "") == code), None)
    is_halted = halt_row is not None
    payload = {
        "market_status": _market_status_from_phase(session_phase, is_halted=is_halted),
        "session_phase": session_phase,
        "is_halted": is_halted,
        "halt_reason": halt_row.get("停牌原因") if halt_row is not None else None,
        "tradable": not is_halted and session_phase == "continuous_auction",
        "limit_state": _limit_state(last_price, limit_up, limit_down),
    }
    return {key: value for key, value in payload.items() if value is not None}


def fetch_d1_runtime_payload(target_context: TargetContext) -> D1RuntimePayload:
    if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
        return D1RuntimePayload(
            quote={},
            orderbook_lite={},
            trading_status={},
            meta={},
            provider_attempts=[],
            source_providers=[],
        )

    observed_at = _now_iso()
    try:
        trade_date = _resolve_cn_a_snapshot_trade_date(observed_at)
    except Exception:
        trade_date = None
    try:
        xq_snapshot = _fetch_xq_individual_snapshot(target_context)
    except Exception:
        xq_snapshot = {}
    currency = _clean_text(xq_snapshot.get("货币")) or _clean_text(target_context.currency)

    bid_ask_snapshot, bid_ask_attempt = _attempt(
        "akshare",
        lambda: _fetch_akshare_bid_ask_snapshot(target_context.symbol),
        detail="AKShare stock_bid_ask_em D1 quote snapshot route executed",
        route="_fetch_akshare_bid_ask_snapshot",
    )

    if trade_date:
        halt_rows, halt_attempt = _attempt(
            "akshare",
            lambda: _fetch_cn_a_halt_rows(trade_date),
            detail="AKShare stock_tfp_em D1 halt registry route executed",
            route="_fetch_cn_a_halt_rows",
        )
        if halt_attempt.outcome is ProviderAttemptOutcome.INSUFFICIENT and halt_rows == []:
            halt_attempt = ProviderAttempt(
                provider="akshare",
                route_role=ProviderRouteRole.MAINLINE_PUBLIC,
                attempted=True,
                outcome=ProviderAttemptOutcome.AVAILABLE,
                detail=(
                    "AKShare stock_tfp_em D1 halt registry route executed: "
                    "provider returned an empty halt registry, proving non-halt by table miss"
                ),
            )
    else:
        halt_rows = []
        halt_attempt = ProviderAttempt(
            provider="akshare",
            route_role=ProviderRouteRole.MAINLINE_PUBLIC,
            attempted=False,
            outcome=ProviderAttemptOutcome.NOT_ATTEMPTED,
            detail="AKShare stock_tfp_em D1 halt registry route skipped: trade date unavailable",
        )

    provider_attempts = [bid_ask_attempt]
    source_providers: list[str] = []
    quote_source_family: str | None = None
    orderbook_source_family: str | None = None
    trading_status_source_family: str | None = None
    trading_status_inputs: tuple[Any, Any, Any] | None = None

    quote_snapshot = bid_ask_snapshot or {}
    quote = (
        _akshare_quote_payload(
            target_context,
            quote_snapshot,
            observed_at=observed_at,
            trade_date=trade_date,
            currency=currency,
        )
        if quote_snapshot
        else {}
    )
    orderbook_lite = _akshare_orderbook_lite(quote_snapshot) if quote_snapshot else {}
    if _quote_has_truth(quote):
        quote_source_family = AKSHARE_D1_QUOTE_SOURCE_FAMILY
        orderbook_source_family = AKSHARE_D1_QUOTE_SOURCE_FAMILY if orderbook_lite else None
        trading_status_source_family = AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY
        trading_status_inputs = (
            quote_snapshot.get("最新") or quote_snapshot.get("最新价"),
            quote_snapshot.get("涨停"),
            quote_snapshot.get("跌停"),
        )
        source_providers.append("akshare")
    else:
        quote = {}
        if orderbook_lite:
            orderbook_source_family = AKSHARE_D1_QUOTE_SOURCE_FAMILY
            trading_status_source_family = AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY
            trading_status_inputs = (None, None, None)

    eastmoney_attempt: ProviderAttempt | None = None
    if not quote:
        eastmoney_snapshot, eastmoney_attempt = _attempt(
            "eastmoney_public",
            lambda: _fetch_eastmoney_quote(target_context),
            detail="Eastmoney push2delay D1 single-target quote route executed",
            route="_fetch_eastmoney_quote",
        )
        provider_attempts.append(eastmoney_attempt)
        eastmoney_quote = (
            _eastmoney_quote_payload(
                target_context,
                eastmoney_snapshot or {},
                observed_at=observed_at,
            )
            if eastmoney_snapshot
            else {}
        )
        if _quote_has_truth(eastmoney_quote):
            quote = eastmoney_quote
            orderbook_lite = _eastmoney_order_book(target_context, eastmoney_snapshot or {}) or orderbook_lite
            quote_source_family = EASTMONEY_D1_QUOTE_SOURCE_FAMILY
            orderbook_source_family = EASTMONEY_D1_QUOTE_SOURCE_FAMILY if orderbook_lite else orderbook_source_family
            trading_status_source_family = EASTMONEY_D1_TRADING_STATUS_SOURCE_FAMILY
            trading_status_inputs = (
                _to_float((eastmoney_snapshot or {}).get("f43"), scale=_price_scale(target_context)),
                _to_float((eastmoney_snapshot or {}).get("f51"), scale=_price_scale(target_context)),
                _to_float((eastmoney_snapshot or {}).get("f52"), scale=_price_scale(target_context)),
            )
            source_providers = ["eastmoney_public"]

    if not quote or not orderbook_lite:
        tencent_symbol = _xq_symbol(target_context).lower()
        tencent_snapshot, tencent_attempt = _attempt(
            "tencent_quote",
            lambda: _fetch_tencent_quote(tencent_symbol),
            detail="Tencent qt.gtimg D1 single-target quote route executed",
            route="_fetch_tencent_quote",
        )
        provider_attempts.append(tencent_attempt)
        tencent_quote = (
            _tencent_quote_payload(
                target_context,
                tencent_snapshot or {},
                observed_at=observed_at,
            )
            if tencent_snapshot
            else {}
        )
        tencent_orderbook = _tencent_orderbook_lite(tencent_snapshot or {}) if tencent_snapshot else {}
        if not quote and _quote_has_truth(tencent_quote):
            quote = tencent_quote
            quote_source_family = TENCENT_D1_QUOTE_SOURCE_FAMILY
            trading_status_source_family = TENCENT_D1_TRADING_STATUS_SOURCE_FAMILY
            trading_status_inputs = (
                (tencent_snapshot or {}).get("last_price"),
                (tencent_snapshot or {}).get("limit_up"),
                (tencent_snapshot or {}).get("limit_down"),
            )
            source_providers = ["tencent_quote"]
            if orderbook_lite:
                orderbook_source_family = orderbook_source_family or AKSHARE_D1_QUOTE_SOURCE_FAMILY
                if "akshare" not in source_providers:
                    source_providers.append("akshare")
        if not orderbook_lite and tencent_orderbook:
            orderbook_lite = tencent_orderbook
            orderbook_source_family = TENCENT_D1_QUOTE_SOURCE_FAMILY
            if quote and quote_source_family == EASTMONEY_D1_QUOTE_SOURCE_FAMILY:
                if "eastmoney_public" not in source_providers:
                    source_providers.insert(0, "eastmoney_public")
                if "tencent_quote" not in source_providers:
                    source_providers.append("tencent_quote")
            elif "tencent_quote" not in source_providers:
                source_providers.append("tencent_quote")
            if trading_status_inputs is None:
                trading_status_source_family = TENCENT_D1_TRADING_STATUS_SOURCE_FAMILY
                trading_status_inputs = (
                    (tencent_snapshot or {}).get("last_price"),
                    (tencent_snapshot or {}).get("limit_up"),
                    (tencent_snapshot or {}).get("limit_down"),
                )

    provider_attempts.append(halt_attempt)
    halt_truth_proven = halt_attempt.outcome is ProviderAttemptOutcome.AVAILABLE
    trading_status = (
        _trading_status_payload(
            target_context,
            observed_at=observed_at,
            last_price=trading_status_inputs[0],
            limit_up=trading_status_inputs[1],
            limit_down=trading_status_inputs[2],
            halt_rows=halt_rows or [],
        )
        if (quote or orderbook_lite) and halt_truth_proven and trading_status_inputs is not None
        else {}
    )

    meta = {}
    if quote or orderbook_lite or trading_status:
        meta = {
            "provider_observed_at": observed_at,
            "quote_source_family": quote_source_family,
            "orderbook_lite_source_family": orderbook_source_family,
            "trading_status_source_family": trading_status_source_family if trading_status else None,
        }
        meta = {key: value for key, value in meta.items() if value is not None}

    deduped_sources = list(dict.fromkeys(source_providers))

    return D1RuntimePayload(
        quote=quote,
        orderbook_lite=orderbook_lite,
        trading_status=trading_status,
        meta=meta,
        provider_attempts=provider_attempts,
        source_providers=deduped_sources,
    )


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


def _price_window_metrics(bars: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "recent_bar_count": len(bars),
        "return_5d": _trailing_return(bars, 5),
        "return_20d": _trailing_return(bars, 20),
        "vs_ma5_pct": _moving_average_gap(bars, 5),
        "vs_ma20_pct": _moving_average_gap(bars, 20),
    }


def _fetch_akshare_cn_a_daily_price_window(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    observed_at = _now_iso()
    end_date = _trade_date_from_observed_at(observed_at).replace("-", "")
    start_date = (_observed_at_local(observed_at) - timedelta(days=120)).date().strftime("%Y%m%d")

    try:
        df = _run_silently(
            lambda: ak.stock_zh_a_hist(
                symbol=_numeric_code(target_context.symbol),
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq",
            )
        )
    except Exception as exc:
        if not _is_known_public_data_route_error(exc):
            raise
        df = _run_silently(
            lambda: ak.stock_zh_a_hist_tx(
                symbol=_tencent_symbol(target_context),
                start_date=start_date,
                end_date=end_date,
                adjust="qfq",
            )
        )
        if df is None or df.empty:
            return {}

        bars: list[dict[str, Any]] = []
        previous_close: float | None = None
        for _, row in df.tail(60).iterrows():
            close = _to_float(row.get("close"))
            bar = {
                "date": _format_date_text(row.get("date")),
                "open": _to_float(row.get("open")),
                "high": _to_float(row.get("high")),
                "low": _to_float(row.get("low")),
                "close": close,
                "volume_shares": int(_to_float(row.get("amount")) * 100) if _to_float(row.get("amount")) is not None else None,
            }
            if previous_close not in (None, 0) and close is not None:
                bar["change_pct"] = round((close - previous_close) / previous_close * 100, 4)
            previous_close = close
            bar = {key: value for key, value in bar.items() if value is not None}
            if bar.get("date") and bar.get("close") is not None:
                bars.append(bar)

        return {"frequency": "1d", "adjustment": "forward", "bars": bars} if bars else {}

    if df is None or df.empty:
        return {}

    bars: list[dict[str, Any]] = []
    for _, row in df.tail(60).iterrows():
        bar = {
            "date": _format_date_text(row.get("日期")),
            "open": _to_float(row.get("开盘")),
            "high": _to_float(row.get("最高")),
            "low": _to_float(row.get("最低")),
            "close": _to_float(row.get("收盘")),
            "volume_shares": _to_int(row.get("成交量")),
            "turnover_cny": _to_float(row.get("成交额")),
            "change_pct": _to_float(row.get("涨跌幅")),
        }
        bar = {key: value for key, value in bar.items() if value is not None}
        if bar.get("date") and bar.get("close") is not None:
            bars.append(bar)

    if not bars:
        return {}
    return {"frequency": "1d", "adjustment": "forward", "bars": bars}


def _fetch_akshare_cn_a_intraday_price_window(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    observed_local = _observed_at_local(_now_iso())
    start_date = (observed_local - timedelta(days=7)).strftime("%Y-%m-%d 09:30:00")
    end_date = observed_local.strftime("%Y-%m-%d 15:00:00")
    try:
        df = _run_silently(
            lambda: ak.stock_zh_a_hist_min_em(
                symbol=_numeric_code(target_context.symbol),
                start_date=start_date,
                end_date=end_date,
                period="1",
                adjust="",
            )
        )
    except Exception as exc:
        if _is_known_public_data_route_error(exc):
            return {}
        raise

    if df is None or df.empty:
        return {}

    normalized_rows: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        timestamp = _clean_text(row.get("时间") or row.get("日期"))
        if timestamp is None:
            continue
        normalized = {
            "timestamp": timestamp.replace(" ", "T") + "+08:00" if "T" not in timestamp and "+" not in timestamp else timestamp,
            "open": _to_float(row.get("开盘")),
            "high": _to_float(row.get("最高")),
            "low": _to_float(row.get("最低")),
            "close": _to_float(row.get("收盘")),
            "volume_shares": _to_int(row.get("成交量")),
            "turnover_cny": _to_float(row.get("成交额")),
        }
        normalized = {key: value for key, value in normalized.items() if value is not None}
        if normalized.get("timestamp") and normalized.get("close") is not None:
            normalized_rows.append(normalized)

    if not normalized_rows:
        return {}

    session_date = normalized_rows[-1]["timestamp"][:10]
    session_rows = [row for row in normalized_rows if str(row.get("timestamp", "")).startswith(session_date)]
    if not session_rows:
        return {}

    return {
        "frequency": "1m",
        "session_date": session_date,
        "bars": session_rows,
        "coverage_note": "latest trading session intraday bars",
    }


def fetch_d2_runtime_payload(target_context: TargetContext) -> D2RuntimePayload:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return D2RuntimePayload(
            recent_bars={},
            intraday_window={},
            derived_metrics={},
            provider_attempts=[],
            source_providers=[],
        )

    recent_bars, daily_attempt = _attempt(
        "akshare",
        lambda: _fetch_akshare_cn_a_daily_price_window(target_context),
        detail="AKShare D2 daily price-window route executed",
        route="_fetch_akshare_cn_a_daily_price_window",
    )
    intraday_window, intraday_attempt = _attempt(
        "akshare",
        lambda: _fetch_akshare_cn_a_intraday_price_window(target_context),
        detail="AKShare D2 intraday price-window route executed",
        route="_fetch_akshare_cn_a_intraday_price_window",
    )

    recent_bars = recent_bars or {}
    intraday_window = intraday_window or {}
    bars = recent_bars.get("bars") or []
    source_providers = ["akshare"] if bars or (intraday_window.get("bars") or []) else []

    return D2RuntimePayload(
        recent_bars=recent_bars,
        intraday_window=intraday_window,
        derived_metrics=_price_window_metrics(bars) if bars else {},
        provider_attempts=[daily_attempt, intraday_attempt],
        source_providers=source_providers,
    )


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


def _jin10_window_dates(*, observed_at: datetime, lookback_hours: int = 72) -> list[str]:
    start_at = observed_at - timedelta(hours=lookback_hours)
    cursor = start_at.date()
    end_date = observed_at.date()
    dates: list[str] = []
    while cursor <= end_date:
        dates.append(cursor.isoformat())
        cursor += timedelta(days=1)
    return dates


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


def _fetch_jin10_macro_bundle(target_context: TargetContext) -> dict[str, Any]:
    observed_at = datetime.now(timezone.utc)
    coverage_window_start = observed_at - timedelta(hours=72)
    window_dates = _jin10_window_dates(observed_at=observed_at, lookback_hours=72)
    events: list[dict[str, Any]] = []
    macro_releases: list[dict[str, Any]] = []
    policy_risk_events: list[dict[str, Any]] = []
    holiday_context: list[dict[str, Any]] = []
    background_explainers: list[dict[str, Any]] = []
    uncertainty_flags: list[str] = []

    with ThreadPoolExecutor(max_workers=min(10, max(2, len(window_dates) * 2 + 3)), thread_name_prefix="fdc-d16-sync") as executor:
        task_map = {
            **{
                f"calendar:{date_str}": _submit_with_runtime_context(
                    executor,
                    lambda date_str=date_str: fetch_jin10_calendar(date_str)[:8],
                )
                for date_str in window_dates
            },
            **{
                f"events:{date_str}": _submit_with_runtime_context(
                    executor,
                    lambda date_str=date_str: fetch_jin10_events(date_str)[:8],
                )
                for date_str in window_dates
            },
            "flash": _submit_with_runtime_context(executor, lambda: fetch_jin10_flash(page=1)[:40]),
            "holidays": _submit_with_runtime_context(executor, fetch_jin10_holidays),
            "xnews_listing": _submit_with_runtime_context(executor, lambda: fetch_jin10_xnews_listing(section_id=53, page=1)),
        }
        task_results, task_errors = _resolve_parallel_results(task_map)

    if any(name.startswith("calendar:") for name in task_errors):
        uncertainty_flags.append("jin10_calendar_partial")
    if any(name.startswith("events:") for name in task_errors):
        uncertainty_flags.append("jin10_event_partial")
    if "flash" in task_errors:
        uncertainty_flags.append("jin10_flash_partial")

    calendar_rows = _dedupe_jin10_rows(
        [row for date_str in window_dates for row in (task_results.get(f"calendar:{date_str}") or [])],
        primary_keys=("data_id", "id"),
        fallback_keys=("country", "indicator_name", "name", "event_name", "pub_time", "time", "public_time"),
    )
    for row in calendar_rows:
        title = _text_blob(row.get("country"), row.get("indicator_name") or row.get("name") or row.get("event_name"), row.get("time_period") or row.get("period"))
        if not title:
            continue
        actual = row.get("actual") or row.get("actual_value")
        forecast = row.get("forecast") or row.get("consensus")
        summary = _text_blob(f"actual={actual}" if actual else None, f"forecast={forecast}" if forecast else None)
        data_id = row.get("data_id") or row.get("id")
        evidence_refs = [f"jin10://calendar/{data_id}"] if data_id else []
        macro_releases.append(
            {
                "text": title if not summary else f"{title} | {summary}",
                "event_time": row.get("pub_time") or row.get("time") or row.get("public_time"),
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-calendar-{data_id or len(events)+1}",
                title=title,
                source="jin10_calendar",
                event_time=row.get("pub_time") or row.get("time") or row.get("public_time"),
                region=_region_from_text(row.get("country"), title),
                category="macro_release",
                summary=summary or None,
                evidence_refs=evidence_refs,
            )
        )

    event_rows = _dedupe_jin10_rows(
        [row for date_str in window_dates for row in (task_results.get(f"events:{date_str}") or [])],
        primary_keys=("id",),
        fallback_keys=("country", "event_content", "title", "content", "event", "name", "event_time", "pub_time", "time"),
    )
    for row in event_rows:
        if target_context.market.value in {"cn_a", "hk"} and row.get("country") in {"中国", "香港"}:
            continue
        title = row.get("event_content") or row.get("title") or row.get("content") or row.get("event") or row.get("name")
        title = title if isinstance(title, str) else _text_blob(row.get("country"), row.get("event_content") or row.get("content"))
        title = " ".join(title.strip().split()) if title else ""
        if not title:
            continue
        policy_risk_events.append(
            {
                "text": title,
                "event_time": row.get("event_time") or row.get("pub_time") or row.get("time"),
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-event-{row.get('id') or len(events)+1}",
                title=title,
                source="jin10_event",
                event_time=row.get("event_time") or row.get("pub_time") or row.get("time"),
                region=_region_from_text(row.get("country"), title),
                category="policy" if any(token in title.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "geopolitical",
                summary=row.get("note") if isinstance(row.get("note"), str) else (row.get("remark") if isinstance(row.get("remark"), str) else None),
                evidence_refs=[f"jin10://event/{row.get('id')}"] if row.get("id") else [],
            )
        )

    for row in task_results.get("flash") or []:
        content = row.get("content") or row.get("data") or row.get("title") or ""
        if isinstance(content, dict):
            text = " ".join(str(content.get(key) or "") for key in ("title", "content", "source") if content.get(key))
        else:
            text = " ".join(str(content).split())
        if not text or not any(keyword in text.lower() for keyword in _JIN10_FLASH_KEYWORDS):
            continue
        policy_risk_events.append(
            {
                "text": text,
                "event_time": row.get("time") or row.get("created_at"),
            }
        )
        events.append(
            _d16_event(
                event_id=f"jin10-flash-{row.get('id') or len(events)+1}",
                title=text[:220],
                source="jin10_flash",
                event_time=row.get("time") or row.get("created_at"),
                region=_region_from_text(text),
                category="policy" if any(token in text.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "risk_event",
                uncertainty_flags=["flash_heuristic_filter"],
            )
        )
        if len(events) >= 12:
            break

    if calendar_rows:
        uncertainty_flags.append("jin10_jiedu_enrich_pending")

    try:
        if "holidays" in task_errors:
            raise task_errors["holidays"]
        holiday_payload = task_results.get("holidays") or {}
        holiday_rows = holiday_payload.get("data") or holiday_payload.get("holiday") or holiday_payload.get("list") or []
        for row in holiday_rows[:10]:
            if target_context.market.value in {"cn_a", "hk"} and row.get("country") in {"中国", "香港"}:
                continue
            title = _text_blob(row.get("country") or row.get("region"), row.get("name") or row.get("holiday_name"), row.get("description"))
            if not title:
                continue
            holiday_context.append(
                {
                    "text": title,
                    "event_time": row.get("date") or row.get("day"),
                }
            )
            events.append(
                _d16_event(
                    event_id=f"jin10-holiday-{row.get('id') or len(events)+1}",
                    title=title,
                    source="jin10_holiday",
                    event_time=row.get("date") or row.get("day"),
                    region=_region_from_text(title),
                    category="holiday",
                    summary=row.get("description") if isinstance(row.get("description"), str) else None,
                    evidence_refs=[f"jin10://holiday/{row.get('id')}"] if row.get("id") else [],
                )
            )
    except Exception:
        uncertainty_flags.append("jin10_holiday_partial")

    try:
        if "xnews_listing" in task_errors:
            raise task_errors["xnews_listing"]
        listing = task_results.get("xnews_listing") or []
        explainers, explainer_events, sync_hydrated = _load_d16_xnews_sync_explainers(
            list(listing),
            coverage_window_start=coverage_window_start,
            coverage_window_end=observed_at,
        )
        background_explainers.extend(explainers)
        events.extend(explainer_events)
        if listing and explainers and not sync_hydrated:
            uncertainty_flags.append("jin10_xnews_detail_enrich_pending")
    except Exception:
        uncertainty_flags.append("jin10_xnews_partial")

    enrich_pending = []
    if calendar_rows:
        enrich_pending.append("jin10_jiedu")
    if background_explainers and "jin10_xnews_detail_enrich_pending" in uncertainty_flags:
        enrich_pending.append("jin10_xnews_detail")

    return {
        "target_context": target_context,
        "overview": "Jin10 public-only macro context highlights scheduled releases, policy / geopolitical shocks, holiday timing, and long-form explainers.",
        "events": events,
        "macro_releases": macro_releases[:6],
        "policy_risk_events": policy_risk_events[:6],
        "holiday_context": holiday_context[:4],
        "background_explainers": background_explainers[:3],
        "source_breakdown": _d16_source_breakdown(events),
        "top_topics": _d16_top_topics(events),
        "linked_d9_event_ids": [],
        "coverage_window": {
            "start": coverage_window_start.isoformat(),
            "end": observed_at.isoformat(),
        },
        "derived_metrics": {
            "global_risk_bias": next((event["derived_metrics"]["global_risk_bias"] for event in events if event.get("derived_metrics")), "mixed"),
            "urgency_score": max((event["derived_metrics"].get("urgency_score") or 0 for event in events if event.get("derived_metrics")), default=0.0),
        },
        "uncertainty_flags": uncertainty_flags,
        "enrich_pending": enrich_pending,
        "fallback_used": False,
        "provider_governance": {
            "jin10_public_macro": provider_governance_details("jin10_public_macro")
        },
        "source_providers": ["jin10_public_macro"],
        "attempted_providers": ["jin10_public_macro"],
    }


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


def _fetch_fred_bundle() -> dict[str, Any]:
    us2y_df = _fred_history("DGS2")
    us10y_df = _fred_history("DGS10")
    broad_usd_df = _fred_history("DTWEXBGS")
    vix_df = _fred_history("VIXCLS")

    us2y_last = us2y_df.iloc[-1]
    us10y_last = us10y_df.iloc[-1]
    broad_usd_last = broad_usd_df.iloc[-1]
    vix_last = vix_df.iloc[-1]

    equity_indices = [entry for entry in (_fred_equity_entry(spec) for spec in _D17_FRED_EQUITY_SPECS) if entry]

    return {
        "equity_indices": equity_indices,
        "rates": {
            "us2y": {"canonical_id": "rate.us.2y", "symbol": "UST2Y", "display_name": "US 2Y Treasury Yield", "series": "DGS2", "last": float(us2y_last["value"]), "unit": "pct", "as_of_date": str(us2y_last["date"]), "provider": "fred"},
            "us10y": {"canonical_id": "rate.us.10y", "symbol": "UST10Y", "display_name": "US 10Y Treasury Yield", "series": "DGS10", "last": float(us10y_last["value"]), "unit": "pct", "as_of_date": str(us10y_last["date"]), "provider": "fred"},
        },
        "fx": {
            "broad_usd_proxy": {"canonical_id": "fx.us.broad_usd_proxy", "symbol": "DTWEXBGS", "display_name": "Broad USD Index Proxy", "series": "DTWEXBGS", "last": float(broad_usd_last["value"]), "as_of_date": str(broad_usd_last["date"]), "is_proxy": True, "provider": "fred"}
        },
        "volatility": {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "VIXCLS",
                "display_name": "CBOE Volatility Index",
                "last": float(vix_last["value"]),
                "change_pct": _series_last_change_pct(vix_df["value"]),
                "as_of_date": str(vix_last["date"]),
                "provider_observed_at": _now_iso(),
                "provider": "fred",
            },
            "vix_backup": {},
        },
    }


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


def _fetch_yfinance_bundle() -> dict[str, Any]:
    symbols = [spec["symbol"] for spec in _D17_YFINANCE_EQUITY_SPECS] + ["^VIX"]
    hist = _yf_download_batch(symbols)

    equity_indices = []
    for spec in _D17_YFINANCE_EQUITY_SPECS:
        close = _yf_close_from_history(hist, spec["symbol"])
        entry = _yf_equity_entry(spec, close)
        if entry:
            equity_indices.append(entry)

    vix_close = _yf_close_from_history(hist, "^VIX")
    volatility = {"vix": {}, "vix_backup": {}}
    if not vix_close.empty:
        volatility = {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "^VIX",
                "display_name": "CBOE Volatility Index",
                "last": float(vix_close.iloc[-1]),
                "change_pct": _series_last_change_pct(vix_close),
                "provider_observed_at": _now_iso(),
                "provider": "yfinance",
            },
            "vix_backup": {},
        }

    if not equity_indices and not volatility.get("vix"):
        raise LiveFetchError("yfinance primary family unavailable")
    return {"equity_indices": equity_indices, "volatility": volatility}


def _entry_identity_key(entry: dict[str, Any]) -> str:
    for key in ("canonical_id", "display_name", "symbol"):
        value = entry.get(key)
        if isinstance(value, str) and value:
            return value
    raise LiveFetchError("global equity entry missing identity fields")


def _provider_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None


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


def _merge_equity_indices(*collections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for collection in collections:
        for entry in collection or []:
            if not isinstance(entry, dict) or not entry:
                continue
            key = _entry_identity_key(entry)
            incoming = dict(entry)
            incoming_provider = _provider_id(incoming.get("provider"))
            incoming_price_like = {
                field: value for field, value in dict(incoming.get("price_like") or {}).items() if field != "field_provenance"
            }
            current = merged.get(key)
            if current is None:
                payload = dict(incoming)
                payload["price_like"] = dict(incoming_price_like)
                payload["price_like"]["field_provenance"] = _field_provenance_for_price_like(
                    payload["price_like"],
                    provider=incoming_provider,
                )
                payload["provider_resolution"] = {
                    "primary_provider": incoming_provider,
                    "selected_provider": incoming_provider,
                    "fallback_providers": [],
                    "fallback_used": False,
                }
                merged[key] = payload
                continue
            current_price_like = {
                field: value for field, value in dict(current.get("price_like") or {}).items() if field != "field_provenance"
            }
            field_provenance = dict((current.get("price_like") or {}).get("field_provenance") or {})
            current_resolution = dict(current.get("provider_resolution") or {})
            fallback_providers = list(current_resolution.get("fallback_providers") or [])
            fallback_seen = set(fallback_providers)
            primary_provider = _provider_id(current_resolution.get("primary_provider")) or _provider_id(current.get("provider"))
            selected_provider = _provider_id(current_resolution.get("selected_provider")) or primary_provider

            for field, value in incoming_price_like.items():
                if current_price_like.get(field) is None and value is not None:
                    current_price_like[field] = value
                    if incoming_provider is not None:
                        field_provenance[field] = incoming_provider
                        if incoming_provider != primary_provider and incoming_provider not in fallback_seen:
                            fallback_providers.append(incoming_provider)
                            fallback_seen.add(incoming_provider)

            for field, value in current_price_like.items():
                if value is not None and field not in field_provenance and selected_provider is not None:
                    field_provenance[field] = selected_provider

            latest_value_provider = _provider_id(field_provenance.get("latest_value"))
            if latest_value_provider is not None:
                selected_provider = latest_value_provider

            current_price_like["field_provenance"] = field_provenance
            current["price_like"] = current_price_like
            for field in ("target_market", "region", "provider"):
                if current.get(field) in {None, ""} and incoming.get(field) not in {None, ""}:
                    current[field] = incoming[field]
            current["provider_resolution"] = {
                "primary_provider": primary_provider,
                "selected_provider": selected_provider,
                "fallback_providers": fallback_providers,
                "fallback_used": bool(fallback_providers),
            }
    return list(merged.values())


def _merge_volatility_blocks(primary: dict[str, Any] | None, backup: dict[str, Any] | None) -> dict[str, Any]:
    primary = primary or {}
    backup = backup or {}
    primary_vix = dict(primary.get("vix") or {})
    primary_backup = dict(primary.get("vix_backup") or {})
    backup_vix = dict(backup.get("vix") or {})
    backup_backup = dict(backup.get("vix_backup") or {})
    selected_vix = primary_vix or backup_vix
    fallback_vix = primary_backup or (backup_vix if primary_vix else backup_backup)
    return {
        "vix": selected_vix,
        "vix_backup": fallback_vix,
        "source_resolution": {
            "primary_provider": "yfinance",
            "fallback_provider": _provider_id(backup_vix.get("provider")) or _provider_id(backup_backup.get("provider")),
            "selected_provider": _provider_id(selected_vix.get("provider")),
            "fallback_used": bool(selected_vix) and _provider_id(selected_vix.get("provider")) != "yfinance",
        },
    }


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


def _fetch_akshare_bundle() -> dict[str, Any]:
    index_df = None
    futures_df = None
    index_exc: Exception | None = None
    futures_exc: Exception | None = None

    try:
        index_df = _fetch_akshare_global_index_frame()
    except Exception as exc:  # pragma: no cover - network/runtime dependent
        index_exc = exc

    try:
        futures_df = _fetch_akshare_global_futures_frame()
    except Exception as exc:  # pragma: no cover - network/runtime dependent
        futures_exc = exc

    if index_df is None and futures_df is None:
        raise index_exc or futures_exc or LiveFetchError("akshare global board route returned no usable payload")

    def spot_entry(spec: dict[str, Any]) -> dict[str, Any] | None:
        if index_df is None:
            return None
        row = _frame_pick(index_df, codes=tuple(spec.get("codes") or ()), exact_names=tuple(spec.get("exact_names") or ()))
        if row is None:
            return None
        return {
            "canonical_id": spec["canonical_id"],
            "symbol": spec["symbol"],
            "display_name": spec["display_name"],
            "target_market": spec["target_market"],
            "region": spec["region"],
            "provider": "akshare",
            "price_like": {"latest_value": _to_float(row.get("最新价")), "provider_observed_at": _now_iso()},
        }

    equity_indices = [entry for entry in (spot_entry(spec) for spec in _D17_AKSHARE_EQUITY_SPECS) if entry is not None]

    dxy_row = _frame_pick(index_df, codes=("UDI",), exact_names=("美元指数",)) if index_df is not None else None
    dxy_last = _to_float(dxy_row.get("最新价")) if dxy_row is not None else None
    dxy_change_pct = _to_float(dxy_row.get("涨跌幅")) if dxy_row is not None else None

    def futures_entry(*, codes: tuple[str, ...], names: tuple[str, ...], symbol: str, display_name: str, canonical_id: str, category: str | None = None, region: str | None = None, history_status: str | None = None):
        if futures_df is None:
            return None
        row = _frame_pick(
            futures_df,
            codes=codes,
            name_tokens=names,
            prefer_liquidity=not bool(codes),
        )
        if row is None:
            return None
        last, observation_type = _last_with_fallback(row)
        payload = {"canonical_id": canonical_id, "symbol": symbol, "display_name": display_name, "last": last, "change_pct": _to_float(row.get("涨跌幅")), "provider": "akshare", "provider_observed_at": _now_iso(), "observation_type": observation_type}
        if category is not None:
            payload["category"] = category
        if region is not None:
            payload["region"] = region
        if history_status is not None:
            payload["history_status"] = history_status
        return payload

    return {
        "equity_indices": equity_indices,
        "fx": {"dxy": {"canonical_id": "fx.us.dxy", "symbol": "DXY", "display_name": "US Dollar Index", "last": dxy_last, "change_pct": dxy_change_pct, "provider_observed_at": _now_iso(), "provider": "akshare"} if dxy_last is not None else {}},
        "index_futures": [item for item in [
            futures_entry(codes=("ES00Y",), names=("E-MINI标普500指数期货连续",), symbol="ES=F", display_name="E-mini S&P 500", canonical_id="futures.us.es_continuous", region="US"),
            futures_entry(codes=("NQ00Y",), names=("E-MINI纳斯达克100指数期货连续",), symbol="NQ=F", display_name="E-mini Nasdaq 100", canonical_id="futures.us.nq_continuous", region="US"),
            futures_entry(codes=("YM00Y",), names=("小型道琼斯指数期货连续",), symbol="YM=F", display_name="Mini Dow Jones", canonical_id="futures.us.ym_continuous", region="US"),
        ] if item is not None],
        "commodities": [item for item in [
            futures_entry(codes=("GC00Y",), names=("COMEX黄金连续",), symbol="GC=F", display_name="Gold", canonical_id="commodity.xauusd.futures", category="precious_metal"),
            futures_entry(codes=("SI00Y",), names=("COMEX白银连续",), symbol="SI=F", display_name="Silver", canonical_id="commodity.xagusd.futures", category="precious_metal"),
            futures_entry(codes=("CL00Y",), names=("NYMEX原油连续",), symbol="CL=F", display_name="WTI", canonical_id="commodity.wti.futures", category="energy", history_status="partial"),
            futures_entry(codes=(), names=("布伦特原油",), symbol="BZ=F", display_name="Brent", canonical_id="commodity.brent.futures", category="energy", history_status="partial"),
        ] if item is not None],
    }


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


def _fetch_jin10_etf_bundle() -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    last_exc: Exception | None = None

    for spec in _JIN10_ETF_SPECS:
        try:
            dates = fetch_jin10_etf_dates(attr_id=spec["attr_id"])
            if not dates:
                continue
            payload = fetch_jin10_etf_report(attr_id=spec["attr_id"], max_date=dates[0])
            entry = _jin10_etf_entry(spec, payload)
            if entry is not None:
                entries.append(entry)
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            last_exc = exc
            continue

    if entries:
        return {"etf_flows": entries}
    if last_exc is not None:
        raise LiveFetchError(f"jin10 etf flow fetch failed: {type(last_exc).__name__}: {last_exc}")
    return {"etf_flows": []}


def _derive_global_metrics(global_inputs: dict[str, Any]) -> dict[str, Any]:
    equities = global_inputs.get("equity_indices") or []
    fx = global_inputs.get("fx") or {}
    rates = global_inputs.get("rates") or {}
    dxy = (fx.get("dxy") or {}).get("last")
    us10y = (rates.get("us10y") or {}).get("last")
    us2y = (rates.get("us2y") or {}).get("last")
    positive = sum(1 for entry in equities if ((entry.get("price_like") or {}).get("change_5d") or 0) > 0)
    negative = sum(1 for entry in equities if ((entry.get("price_like") or {}).get("change_5d") or 0) < 0)
    if negative > positive or (dxy is not None and dxy >= 104.5):
        risk_mode = "risk_off"
    elif positive > negative and (dxy is None or dxy < 103.0):
        risk_mode = "risk_on"
    else:
        risk_mode = "mixed"
    return {
        "global_risk_mode": risk_mode,
        "asia_open_pressure": "watch_usd_and_rates",
        "commodity_shock_signal": "monitor_energy" if len(global_inputs.get("commodities") or []) < 4 else "stable",
        "block_recency": {
            "equity_indices": _now_iso() if equities else None,
            "fx": _now_iso() if fx else None,
            "rates": (rates.get("us10y") or {}).get("as_of_date") or (rates.get("us2y") or {}).get("as_of_date"),
        },
        "curve_10y_2y_bps": round(((us10y - us2y) * 100), 4) if us10y is not None and us2y is not None else None,
    }



def _global_input_providers(global_inputs: dict[str, Any]) -> list[str]:
    providers: list[str] = []
    seen: set[str] = set()

    for block_name in ("equity_indices", "index_futures", "commodities", "etf_flows", "fx", "rates", "volatility"):
        _collect_provider_ids(global_inputs.get(block_name), providers, seen)

    _append_provider_id("local_derived", providers, seen)
    return providers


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


def _apply_d16_jiedu_enrich(macro_bundle: dict[str, Any]) -> dict[str, int]:
    events = list(macro_bundle.get("events") or [])
    macro_releases = list(macro_bundle.get("macro_releases") or [])
    release_event_indexes = [
        idx
        for idx, event in enumerate(events)
        if isinstance(event, dict)
        and event.get("category") == "macro_release"
        and event.get("source") == "jin10_calendar"
    ]
    enriched_count = 0
    detail_results: dict[str, dict[str, Any]] = {}
    candidate_ids = [
        str(data_id)
        for event_idx in release_event_indexes
        if (data_id := _jin10_calendar_data_id(dict(events[event_idx]))) is not None
    ]
    if candidate_ids:
        with ThreadPoolExecutor(max_workers=min(4, len(candidate_ids)), thread_name_prefix="fdc-d16-jiedu-enrich") as executor:
            task_map = {
                data_id: _submit_with_runtime_context(
                    executor,
                    lambda data_id=data_id: fetch_jin10_jiedu(data_id),
                )
                for data_id in candidate_ids
            }
            detail_results, _ = _resolve_parallel_results(task_map)

    for release_idx, event_idx in enumerate(release_event_indexes):
        event = dict(events[event_idx])
        data_id = _jin10_calendar_data_id(event)
        if data_id is None:
            continue
        detail = detail_results.get(str(data_id)) or {}
        detail_text = _text_blob(
            detail.get("paraphrase"),
            detail.get("summary"),
            detail.get("content"),
            detail.get("title"),
        )
        if not detail_text:
            continue

        summary = _text_blob(event.get("summary"))
        if detail_text not in (summary or ""):
            event["summary"] = detail_text if summary is None else _text_blob(summary, f"jiedu={detail_text}")
        evidence_refs = list(event.get("evidence_refs") or [])
        jiedu_ref = f"jin10://jiedu/{data_id}"
        if jiedu_ref not in evidence_refs:
            evidence_refs.append(jiedu_ref)
        event["evidence_refs"] = evidence_refs
        events[event_idx] = event

        if release_idx < len(macro_releases) and isinstance(macro_releases[release_idx], dict):
            release_entry = dict(macro_releases[release_idx])
            release_text = _text_blob(release_entry.get("text"))
            if detail_text not in (release_text or ""):
                release_entry["text"] = (
                    detail_text if release_text is None else _text_blob(release_text, f"jiedu={detail_text}")
                )
            macro_releases[release_idx] = release_entry

        enriched_count += 1

    macro_bundle["events"] = events
    macro_bundle["macro_releases"] = macro_releases
    return {"enriched": enriched_count > 0}


def _apply_d16_xnews_detail_enrich(macro_bundle: dict[str, Any]) -> dict[str, int]:
    events = list(macro_bundle.get("events") or [])
    explainers = list(macro_bundle.get("background_explainers") or [])
    explainer_event_indexes = [
        idx
        for idx, event in enumerate(events)
        if isinstance(event, dict)
        and event.get("category") == "background_explainer"
        and event.get("source") == "jin10_xnews"
    ]
    enriched_count = 0
    detail_results: dict[str, dict[str, Any]] = {}
    candidate_ids = [
        article_id
        for event_idx in explainer_event_indexes
        if (article_id := _jin10_xnews_article_id(dict(events[event_idx]))) is not None
    ]
    if candidate_ids:
        with ThreadPoolExecutor(max_workers=min(4, len(candidate_ids)), thread_name_prefix="fdc-d16-xnews-enrich") as executor:
            task_map = {
                article_id: _submit_with_runtime_context(
                    executor,
                    lambda article_id=article_id: fetch_jin10_xnews_detail(article_id),
                )
                for article_id in candidate_ids
            }
            detail_results, _ = _resolve_parallel_results(task_map)

    for explainer_idx, event_idx in enumerate(explainer_event_indexes):
        event = dict(events[event_idx])
        article_id = _jin10_xnews_article_id(event)
        if article_id is None:
            continue
        detail = detail_results.get(article_id) or {}
        raw_detail_title = _text_blob(detail.get("title"))
        detail_summary = _unique_text_values(detail.get("summary") or detail.get("content"))
        raw_detail_published_at = detail.get("published_at")
        if not any((raw_detail_title, detail_summary, raw_detail_published_at, detail.get("url"))):
            continue
        detail_title = raw_detail_title or _text_blob(event.get("title"))
        detail_published_at = raw_detail_published_at or event.get("event_time")
        if detail_title:
            event["title"] = detail_title
        if detail_summary:
            event["summary"] = detail_summary
        if detail_published_at:
            event["event_time"] = detail_published_at
        evidence_refs = list(event.get("evidence_refs") or [])
        detail_url = detail.get("url")
        if isinstance(detail_url, str) and detail_url not in evidence_refs:
            evidence_refs.append(detail_url)
        event["evidence_refs"] = evidence_refs
        events[event_idx] = event

        if explainer_idx < len(explainers) and isinstance(explainers[explainer_idx], dict):
            text = detail_title or _text_blob(explainers[explainer_idx].get("text"))
            if detail_summary and text:
                text = f"{text} | {detail_summary[:120]}"
            explainers[explainer_idx] = {
                **dict(explainers[explainer_idx]),
                "text": text,
                "event_time": detail_published_at,
            }

        enriched_count += 1

    macro_bundle["events"] = events
    macro_bundle["background_explainers"] = explainers
    return {"enriched": enriched_count > 0}


def enrich_d16_fast_context(target_context: TargetContext, macro_bundle: dict[str, Any]) -> D16RuntimePayload:
    enriched_bundle = deepcopy(macro_bundle)
    pending = _unique_non_empty_strings(enriched_bundle.get("enrich_pending"))
    uncertainty_flags = _unique_non_empty_strings(enriched_bundle.get("uncertainty_flags"))
    provider_attempts: list[ProviderAttempt] = []

    if "jin10_jiedu" in pending:
        _, jiedu_attempt = _attempt(
            "jin10_public_macro",
            lambda: _apply_d16_jiedu_enrich(enriched_bundle),
            detail="Jin10 jiedu staged enrich route executed",
            route="_fetch_d16_jiedu_enrich",
            memory_scope=target_context.canonical_id,
        )
        provider_attempts.append(jiedu_attempt)
        if _provider_attempt_outcome_value(jiedu_attempt) in {
            ProviderAttemptOutcome.AVAILABLE.value,
            ProviderAttemptOutcome.INSUFFICIENT.value,
        }:
            pending = _remove_string_flag(pending, "jin10_jiedu")
            uncertainty_flags = _remove_string_flag(uncertainty_flags, "jin10_jiedu_enrich_pending")
            if _provider_attempt_outcome_value(jiedu_attempt) == ProviderAttemptOutcome.INSUFFICIENT.value:
                uncertainty_flags = _unique_non_empty_strings(uncertainty_flags, ["jin10_jiedu_source_gap"])

    if "jin10_xnews_detail" in pending:
        _, xnews_attempt = _attempt(
            "jin10_public_macro",
            lambda: _apply_d16_xnews_detail_enrich(enriched_bundle),
            detail="Jin10 xnews-detail staged enrich route executed",
            route="_fetch_d16_xnews_detail_enrich",
            memory_scope=target_context.canonical_id,
        )
        provider_attempts.append(xnews_attempt)
        if _provider_attempt_outcome_value(xnews_attempt) in {
            ProviderAttemptOutcome.AVAILABLE.value,
            ProviderAttemptOutcome.INSUFFICIENT.value,
        }:
            pending = _remove_string_flag(pending, "jin10_xnews_detail")
            uncertainty_flags = _remove_string_flag(uncertainty_flags, "jin10_xnews_detail_enrich_pending")
            if _provider_attempt_outcome_value(xnews_attempt) == ProviderAttemptOutcome.INSUFFICIENT.value:
                uncertainty_flags = _unique_non_empty_strings(uncertainty_flags, ["jin10_xnews_detail_source_gap"])

    enriched_bundle["target_context"] = target_context
    enriched_bundle["enrich_pending"] = pending
    enriched_bundle["uncertainty_flags"] = uncertainty_flags
    enriched_bundle["provider_governance"] = {
        "jin10_public_macro": provider_governance_details("jin10_public_macro")
    }
    enriched_bundle["source_providers"] = _unique_non_empty_strings(
        enriched_bundle.get("source_providers"),
        ["jin10_public_macro"],
    )
    enriched_bundle["attempted_providers"] = _unique_non_empty_strings(
        enriched_bundle.get("attempted_providers"),
        ["jin10_public_macro"],
    )

    return D16RuntimePayload(
        macro_bundle=enriched_bundle,
        provider_attempts=provider_attempts,
        source_providers=list(enriched_bundle.get("source_providers") or []),
    )


def fetch_d16_fast_context(target_context: TargetContext) -> D16RuntimePayload:
    macro_bundle, d16_attempt = _attempt(
        "jin10_public_macro",
        lambda: _fetch_jin10_macro_bundle(target_context),
        detail="Jin10 public-only macro context route executed",
        route="_fetch_jin10_macro_bundle",
        memory_scope=target_context.canonical_id,
    )
    macro_bundle = macro_bundle or {
        "target_context": target_context,
        "events": [],
        "macro_releases": [],
        "policy_risk_events": [],
        "holiday_context": [],
        "background_explainers": [],
        "source_breakdown": [],
        "top_topics": [],
        "linked_d9_event_ids": [],
        "coverage_window": {
            "start": (datetime.now(timezone.utc) - timedelta(hours=72)).isoformat(),
            "end": datetime.now(timezone.utc).isoformat(),
        },
        "derived_metrics": {},
        "enrich_pending": [],
        "fallback_used": False,
        "provider_governance": {
            "jin10_public_macro": provider_governance_details("jin10_public_macro")
        },
        "attempted_providers": ["jin10_public_macro"],
    }
    source_providers = list(macro_bundle.get("source_providers") or [])
    if not source_providers and (
        macro_bundle.get("events")
        or macro_bundle.get("macro_releases")
        or macro_bundle.get("policy_risk_events")
        or macro_bundle.get("holiday_context")
        or macro_bundle.get("background_explainers")
    ):
        source_providers = ["jin10_public_macro"]
    return D16RuntimePayload(
        macro_bundle=macro_bundle,
        provider_attempts=[d16_attempt],
        source_providers=source_providers,
    )


def fetch_d17_global_core(target_context: TargetContext) -> D17RuntimePayload:
    yfinance_bundle, yfinance_attempt = _attempt(
        "yfinance",
        _fetch_yfinance_bundle,
        detail="yfinance global regime route executed",
        route="_fetch_yfinance_bundle",
        memory_scope="global_regime_core",
    )
    fred_bundle, fred_attempt = _attempt(
        "fred",
        _fetch_fred_bundle,
        detail="FRED rates / broad USD route executed",
        route="_fetch_fred_bundle",
        memory_scope="global_regime_core",
    )
    akshare_bundle, akshare_attempt = _attempt(
        "akshare",
        _fetch_akshare_bundle,
        detail="AKShare global board route executed",
        route="_fetch_akshare_bundle",
        memory_scope="global_regime_core",
    )
    jin10_etf_bundle = {"etf_flows": []}
    jin10_etf_attempt = _not_attempted_public_attempt(
        provider="jin10_etf_flows",
        detail="Jin10 ETF DataCenter route deferred out of the sync global-core path",
    )

    yfinance_bundle = yfinance_bundle or {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}}
    fred_bundle = fred_bundle or {"equity_indices": [], "rates": {}, "fx": {}, "volatility": {"vix": {}, "vix_backup": {}}}
    akshare_bundle = akshare_bundle or {"equity_indices": [], "fx": {}, "index_futures": [], "commodities": []}
    jin10_etf_bundle = jin10_etf_bundle or {"etf_flows": []}

    fx_payload = {**(fred_bundle.get("fx") or {}), **(akshare_bundle.get("fx") or {})}
    if fx_payload:
        fx_payload["source_resolution"] = {
            "primary_provider": "akshare",
            "fallback_provider": _provider_id(((fred_bundle.get("fx") or {}).get("broad_usd_proxy") or {}).get("provider")),
            "selected_provider": (
                _provider_id((fx_payload.get("dxy") or {}).get("provider"))
                or _provider_id((fx_payload.get("broad_usd_proxy") or {}).get("provider"))
            ),
            "fallback_used": bool(fx_payload.get("broad_usd_proxy")),
            "uses_proxy_history": bool(fx_payload.get("broad_usd_proxy")),
        }

    global_inputs = {
        "target_context": target_context,
        "equity_indices": _merge_equity_indices(
            list(yfinance_bundle.get("equity_indices") or []),
            list(fred_bundle.get("equity_indices") or []),
            list(akshare_bundle.get("equity_indices") or []),
        ),
        "index_futures": list(akshare_bundle.get("index_futures") or []),
        "volatility": _merge_volatility_blocks(
            yfinance_bundle.get("volatility") or {"vix": {}, "vix_backup": {}},
            fred_bundle.get("volatility") or {"vix": {}, "vix_backup": {}},
        ),
        "fx": fx_payload,
        "rates": fred_bundle.get("rates") or {},
        "commodities": list(akshare_bundle.get("commodities") or []),
        "etf_flows": list(jin10_etf_bundle.get("etf_flows") or []),
        "provider_stack": ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
        "derived_metrics": {},
        "uncertainty_flags": ["exact_dxy_history_partial", "sync_deferred_block:etf_flows"],
    }
    if not (global_inputs["volatility"].get("vix") or {}).get("last"):
        global_inputs["uncertainty_flags"].append("vix_primary_unavailable")
    global_inputs["derived_metrics"] = {
        **_derive_global_metrics(global_inputs),
        "sync_deferred_blocks": ["etf_flows"],
    }

    return D17RuntimePayload(
        global_inputs=global_inputs,
        provider_attempts=[yfinance_attempt, fred_attempt, akshare_attempt, jin10_etf_attempt],
        source_providers=_global_input_providers(global_inputs),
    )


def enrich_d17_global_core(target_context: TargetContext, global_inputs: dict[str, Any]) -> D17RuntimePayload:
    enriched_inputs = deepcopy(global_inputs)
    provider_attempts: list[ProviderAttempt] = []
    derived_metrics = dict(enriched_inputs.get("derived_metrics") or {})
    sync_deferred_blocks = _unique_non_empty_strings(derived_metrics.get("sync_deferred_blocks"))
    uncertainty_flags = _unique_non_empty_strings(enriched_inputs.get("uncertainty_flags"))
    should_enrich_etf = (
        "etf_flows" in sync_deferred_blocks
        or "sync_deferred_block:etf_flows" in uncertainty_flags
    )

    if should_enrich_etf:
        etf_bundle, etf_attempt = _attempt(
            "jin10_etf_flows",
            _fetch_jin10_etf_bundle,
            detail="Jin10 ETF DataCenter staged enrich route executed",
            route="_fetch_jin10_etf_bundle",
            memory_scope="global_regime_enrich",
        )
        provider_attempts.append(etf_attempt)
        if etf_bundle is not None:
            enriched_inputs["etf_flows"] = list((etf_bundle or {}).get("etf_flows") or [])
        if _provider_attempt_outcome_value(etf_attempt) in {
            ProviderAttemptOutcome.AVAILABLE.value,
            ProviderAttemptOutcome.INSUFFICIENT.value,
        }:
            sync_deferred_blocks = _remove_string_flag(sync_deferred_blocks, "etf_flows")
            uncertainty_flags = _remove_string_flag(uncertainty_flags, "sync_deferred_block:etf_flows")

    derived_metrics["sync_deferred_blocks"] = sync_deferred_blocks
    enriched_inputs["derived_metrics"] = derived_metrics
    enriched_inputs["uncertainty_flags"] = uncertainty_flags
    enriched_inputs["target_context"] = target_context
    enriched_inputs["provider_stack"] = _unique_non_empty_strings(
        enriched_inputs.get("provider_stack"),
        ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
    )

    return D17RuntimePayload(
        global_inputs=enriched_inputs,
        provider_attempts=provider_attempts,
        source_providers=_global_input_providers(enriched_inputs),
    )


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
