from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from threading import BoundedSemaphore, Event, Lock
from time import perf_counter
from typing import Any

from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome
from finance_data_collector.providers.base import ProviderRouteRole
from finance_data_collector.providers.governance import provider_governance_details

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
    "_fetch_d3_issuer_profile": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
        provider_scope="akshare_public",
    ),
    "_fetch_d3_core_financials": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
        provider_scope="akshare_public",
    ),
    "_fetch_d3_reporting_meta": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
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
    "_fetch_exact_dxy_public_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
        provider_scope="eastmoney_public",
    ),
    "_fetch_exact_dxy_stooq_bundle": RouteGovernancePolicy(
        max_attempts=1,
        failure_memory_seconds=30.0,
        max_concurrent=2,
        provider_scope="stooq_public",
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

def reset_runtime_route_failure_memory() -> None:
    _ROUTE_FAILURE_MEMORY.clear()


__all__ = [
    'ProviderAttemptOutcome',
    'RouteGovernancePolicy',
    'runtime_profile_sink',
    'runtime_governance_budget_targets',
    'runtime_provider_budget_targets',
    'reset_runtime_route_failure_memory',
    '_attempt',
    '_not_attempted_public_attempt',
    '_payload_has_data',
]
