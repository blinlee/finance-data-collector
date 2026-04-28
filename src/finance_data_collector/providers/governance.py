from __future__ import annotations

from typing import Any, Iterable

from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome
from finance_data_collector.providers.base import (
    ActivationPolicy,
    FallbackContext,
    ProviderAttemptEvidence,
    ProviderMeta,
    ProviderRole,
    ProviderRuntimeRoute,
)
from finance_data_collector.providers.registry import provider_meta


_ALLOWED_FALLBACK_ROLES = frozenset({ProviderRole.PRIMARY, ProviderRole.BACKUP})
_ALLOWED_FALLBACK_POLICIES = frozenset(
    {ActivationPolicy.DEFAULT_ENABLED, ActivationPolicy.DEFAULT_PARTIAL}
)


def can_auto_activate(meta_or_provider: ProviderMeta | str) -> bool:
    meta = meta_or_provider if isinstance(meta_or_provider, ProviderMeta) else provider_meta(meta_or_provider)
    return meta.role in _ALLOWED_FALLBACK_ROLES and meta.activation_policy in _ALLOWED_FALLBACK_POLICIES


def activation_limitation(meta_or_provider: ProviderMeta | str) -> str:
    meta = meta_or_provider if isinstance(meta_or_provider, ProviderMeta) else provider_meta(meta_or_provider)
    if meta.activation_policy is ActivationPolicy.DEFAULT_ENABLED:
        return "route is approved for default phase-1 use"
    if meta.activation_policy is ActivationPolicy.DEFAULT_PARTIAL:
        return "fallback route is not fully hardened"
    if meta.activation_policy is ActivationPolicy.DEFAULT_DEGRADED:
        return "route is only approved for degraded or enhancement usage"
    return "route remains governance-gated before formal enablement"


def build_fallback_context(
    *,
    primary_provider: str | None,
    fallback_provider: str,
    reason: str,
) -> FallbackContext:
    meta = provider_meta(fallback_provider)
    return FallbackContext(
        primary_provider=primary_provider,
        fallback_provider=fallback_provider,
        fallback_role=meta.role,
        fallback_activation_policy=meta.activation_policy,
        limitation=activation_limitation(meta),
        reason=reason,
        risk_tags=list(meta.risk_tags),
        fallback_allowed=can_auto_activate(meta),
    )


def _normalize_coverage_status(coverage_status: CoverageStatus | str | None) -> CoverageStatus | None:
    if coverage_status is None or isinstance(coverage_status, CoverageStatus):
        return coverage_status
    return CoverageStatus(coverage_status)


def infer_mainline_execution_from_facts(
    *,
    coverage_status: CoverageStatus | str | None,
    source_providers: Iterable[str],
) -> bool:
    normalized_status = _normalize_coverage_status(coverage_status)
    if normalized_status is None or normalized_status is CoverageStatus.NOT_APPLICABLE:
        return False

    if any(source_providers):
        return True

    return normalized_status in {
        CoverageStatus.PARTIAL,
        CoverageStatus.SOURCE_GAP,
        CoverageStatus.RUNTIME_FAILED,
    }


def _attempt_from_coverage_route(
    route: ProviderRuntimeRoute,
    *,
    coverage_status: CoverageStatus | None,
    mainline_executed: bool,
) -> ProviderAttempt:
    if not mainline_executed:
        outcome = ProviderAttemptOutcome.NOT_ATTEMPTED
        attempted = False
        detail = route.detail or "provider route is defined but was not executed in this build path"
    elif coverage_status is CoverageStatus.AVAILABLE:
        outcome = ProviderAttemptOutcome.AVAILABLE
        attempted = True
        detail = route.detail or "provider route returned usable coverage"
    elif coverage_status is CoverageStatus.SOURCE_GAP:
        outcome = ProviderAttemptOutcome.INSUFFICIENT
        attempted = True
        detail = route.detail or "provider route was attempted but did not return usable coverage"
    elif coverage_status is CoverageStatus.RUNTIME_FAILED:
        outcome = ProviderAttemptOutcome.RUNTIME_FAILED
        attempted = True
        detail = route.detail or "provider route failed during runtime execution"
    elif coverage_status is CoverageStatus.NOT_APPLICABLE:
        outcome = ProviderAttemptOutcome.NOT_APPLICABLE
        attempted = False
        detail = route.detail or "dimension is not applicable for this target class in the mainline runtime"
    else:
        outcome = ProviderAttemptOutcome.NOT_ATTEMPTED
        attempted = False
        detail = route.detail or "provider route has not been attempted yet"

    return ProviderAttempt(
        provider=route.provider,
        route_role=route.route_role,
        attempted=attempted,
        outcome=outcome,
        detail=detail,
    )


def _build_provider_attempts(
    routes: Iterable[ProviderRuntimeRoute],
    *,
    coverage_status: CoverageStatus | str | None,
    mainline_executed: bool,
) -> list[ProviderAttempt]:
    normalized_status = _normalize_coverage_status(coverage_status)
    attempts: list[ProviderAttempt] = []
    for route in routes:
        evidence = ProviderAttemptEvidence(route.attempt_evidence)
        if evidence is ProviderAttemptEvidence.COVERAGE_STATUS:
            attempts.append(
                _attempt_from_coverage_route(
                    route,
                    coverage_status=normalized_status,
                    mainline_executed=mainline_executed,
                )
            )
            continue
        if evidence is ProviderAttemptEvidence.GATED_BEFORE_ENABLEMENT:
            attempts.append(
                ProviderAttempt(
                    provider=route.provider,
                    route_role=route.route_role,
                    attempted=False,
                    outcome=ProviderAttemptOutcome.GATED_BEFORE_ENABLEMENT,
                    detail=route.detail,
                )
            )
            continue
        if evidence is ProviderAttemptEvidence.DEMO_FIXTURE:
            attempts.append(
                ProviderAttempt(
                    provider=route.provider,
                    route_role=route.route_role,
                    attempted=False,
                    outcome=ProviderAttemptOutcome.DEMO_FIXTURE,
                    detail=route.detail,
                )
            )
            continue
        attempts.append(
            ProviderAttempt(
                provider=route.provider,
                route_role=route.route_role,
                attempted=False,
                outcome=ProviderAttemptOutcome.NOT_APPLICABLE,
                detail=route.detail or "dimension is not applicable for this target class in the mainline runtime",
            )
        )
    return attempts


def build_provider_attempts_from_routes(
    routes: Iterable[ProviderRuntimeRoute],
    *,
    coverage_status: CoverageStatus | str | None,
) -> list[ProviderAttempt]:
    return _build_provider_attempts(
        routes,
        coverage_status=coverage_status,
        mainline_executed=True,
    )


def build_provider_attempts_from_execution(
    routes: Iterable[ProviderRuntimeRoute],
    *,
    coverage_status: CoverageStatus | str | None,
    mainline_executed: bool,
) -> list[ProviderAttempt]:
    return _build_provider_attempts(
        routes,
        coverage_status=coverage_status,
        mainline_executed=mainline_executed,
    )


def attempted_providers(attempts: Iterable[ProviderAttempt]) -> list[str]:
    retained: list[str] = []
    seen: set[str] = set()
    for attempt in attempts:
        if not attempt.attempted or attempt.provider in seen:
            continue
        seen.add(attempt.provider)
        retained.append(attempt.provider)
    return retained


def derive_runtime_state(
    coverage_status: CoverageStatus | None,
    attempts: Iterable[ProviderAttempt],
    *,
    missing_reasons: Iterable[str] | None = None,
) -> str:
    attempts = list(attempts)
    missing_reasons = [str(reason) for reason in (missing_reasons or []) if reason]
    attempted = attempted_providers(attempts)
    outcomes = {
        attempt.outcome.value if hasattr(attempt.outcome, "value") else str(attempt.outcome)
        for attempt in attempts
    }
    attempted_outcomes = {
        attempt.outcome.value if hasattr(attempt.outcome, "value") else str(attempt.outcome)
        for attempt in attempts
        if attempt.attempted
    }

    if coverage_status is None:
        return "deferred_runtime"
    if coverage_status is CoverageStatus.PARTIAL and attempted:
        return CoverageStatus.PARTIAL.value
    if attempted_outcomes == {ProviderAttemptOutcome.RUNTIME_FAILED.value}:
        return CoverageStatus.RUNTIME_FAILED.value
    if (
        coverage_status is CoverageStatus.AVAILABLE
        and ProviderAttemptOutcome.AVAILABLE.value in attempted_outcomes
        and ProviderAttemptOutcome.INSUFFICIENT.value in attempted_outcomes
    ):
        return CoverageStatus.PARTIAL.value
    if (
        coverage_status is CoverageStatus.SOURCE_GAP
        and ProviderAttemptOutcome.AVAILABLE.value in attempted_outcomes
        and any(reason.startswith("missing_block:") for reason in missing_reasons)
    ):
        return CoverageStatus.PARTIAL.value
    if ProviderAttemptOutcome.INSUFFICIENT.value in attempted_outcomes:
        return CoverageStatus.SOURCE_GAP.value
    if coverage_status is CoverageStatus.RUNTIME_FAILED:
        return CoverageStatus.RUNTIME_FAILED.value
    if coverage_status is CoverageStatus.SOURCE_GAP and attempted:
        return CoverageStatus.SOURCE_GAP.value
    if coverage_status is CoverageStatus.NOT_APPLICABLE or (
        not attempted and outcomes == {ProviderAttemptOutcome.NOT_APPLICABLE.value}
    ):
        return CoverageStatus.NOT_APPLICABLE.value
    if ProviderAttemptOutcome.GATED_BEFORE_ENABLEMENT.value in outcomes and not attempted:
        return ActivationPolicy.GATED_BEFORE_ENABLEMENT.value
    if ProviderAttemptOutcome.DEMO_FIXTURE.value in outcomes and not attempted:
        return "not_attempted_yet"
    if not attempted:
        return "not_attempted_yet"
    return coverage_status.value


def provider_governance_details(
    meta_or_provider: ProviderMeta | str,
    *,
    allow_unknown: bool = False,
) -> dict[str, Any]:
    try:
        meta = meta_or_provider if isinstance(meta_or_provider, ProviderMeta) else provider_meta(meta_or_provider)
    except KeyError:
        if not allow_unknown:
            raise
        provider_id = meta_or_provider.provider_id if isinstance(meta_or_provider, ProviderMeta) else meta_or_provider
        return {
            "provider_id": provider_id,
            "family_name": None,
            "role": None,
            "activation_policy": None,
            "provenance": None,
            "risk_tags": [],
            "coverage_scope": [],
            "notes": "provider is intentionally retained without formal registry metadata",
            "auto_activate": False,
            "limitation": "provider remains outside the formal governance registry",
            "runtime_guard": {"concurrency_cap": 1, "failure_memory_seconds": 0},
        }

    return {
        "provider_id": meta.provider_id,
        "family_name": meta.family_name,
        "role": meta.role.value,
        "activation_policy": meta.activation_policy.value,
        "provenance": meta.provenance.value,
        "risk_tags": list(meta.risk_tags),
        "coverage_scope": list(meta.coverage_scope),
        "notes": meta.notes,
        "auto_activate": can_auto_activate(meta),
        "limitation": activation_limitation(meta),
        "runtime_guard": {
            "concurrency_cap": meta.concurrency_cap,
            "failure_memory_seconds": meta.failure_memory_seconds,
        },
    }
