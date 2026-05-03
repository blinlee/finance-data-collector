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


def _fetch_a_share_research_digest_entries(*args, **kwargs):
    from finance_data_collector.dimensions.d10_research_digest_runtime import _fetch_a_share_research_digest_entries as delegated

    return delegated(*args, **kwargs)


_D1_HALT_COLUMNS = (
    "代码",
    "停牌原因",
)


def _fetch_a_share_actions(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_actions as delegated

    return delegated(*args, **kwargs)

def _fetch_a_share_earnings_calendar(*args, **kwargs):
    from finance_data_collector.dimensions.d12_event_rule_metadata_runtime import _fetch_a_share_earnings_calendar as delegated

    return delegated(*args, **kwargs)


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


def _jin10_window_dates(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context_runtime import _jin10_window_dates as delegated

    return delegated(*args, **kwargs)


def _fetch_jin10_macro_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d16_external_context_runtime import _fetch_jin10_macro_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_fred_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_fred_bundle as delegated

    return delegated(*args, **kwargs)


def _fetch_yfinance_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_yfinance_bundle as delegated

    return delegated(*args, **kwargs)


def _provider_id(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _provider_id as delegated

    return delegated(*args, **kwargs)


def _merge_equity_indices(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _merge_equity_indices as delegated

    return delegated(*args, **kwargs)

def _merge_volatility_blocks(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _merge_volatility_blocks as delegated

    return delegated(*args, **kwargs)


def _fetch_akshare_bundle(*args, **kwargs):
    from finance_data_collector.dimensions.d17_global_regime_factor_board_runtime import _fetch_akshare_bundle as delegated

    return delegated(*args, **kwargs)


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
