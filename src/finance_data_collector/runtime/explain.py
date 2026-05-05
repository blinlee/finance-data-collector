from __future__ import annotations

from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.common import ContractModel, ProviderAttempt
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole
from finance_data_collector.providers.governance import build_fallback_context
from finance_data_collector.providers.registry import provider_meta


class StatusExplanation(ContractModel):
    status: CoverageStatus
    primary_provider: str | None = None
    fallback_provider: str | None = None
    fallback_role: ProviderRole | None = None
    fallback_activation_policy: ActivationPolicy | None = None
    fallback_limitation: str | None = None
    fallback_allowed: bool | None = None
    message: str


def _reason_for_status(status: CoverageStatus) -> str:
    if status is CoverageStatus.PARTIAL:
        return "usable coverage exists, but the frozen coverage floor is still incomplete"
    if status is CoverageStatus.SOURCE_GAP:
        return "primary source did not provide usable coverage"
    if status is CoverageStatus.RUNTIME_FAILED:
        return "primary route failed during runtime execution"
    return "fallback context requested"


def _clean_reasons(missing_reasons: list[str] | None = None) -> list[str]:
    return [reason.strip() for reason in (missing_reasons or []) if reason and reason.strip()]


def _partial_gap_suffix(missing_reasons: list[str] | None = None) -> str:
    reasons = _clean_reasons(missing_reasons)
    concrete_reasons = [
        reason for reason in reasons if reason.startswith("missing_block:") or reason.startswith("local_governance_only:")
    ]
    surfaced_reasons = concrete_reasons or reasons
    if not surfaced_reasons:
        return ""
    label = "gap" if len(surfaced_reasons) == 1 else "gaps"
    return f"; {label}: {', '.join(reason.rstrip('.') for reason in surfaced_reasons)}"


def _not_applicable_message(missing_reasons: list[str] | None = None) -> str:
    reasons = _clean_reasons(missing_reasons)
    if any(
        "convertible bond mapping is not available for this target" in reason
        or "no trusted CN A-share convertible mapping is available in the decontaminated baseline" in reason
        for reason in reasons
    ):
        return (
            "not_applicable: target is CN A-share, but convertible bond mapping is unavailable "
            "for this name, so convertible linkage cannot run in the current decontaminated baseline"
        )
    if any(
        "outside CN A-share equity targets during the V3 decontamination baseline" in reason
        for reason in reasons
    ):
        return (
            "not_applicable: target is outside CN A-share equity scope, so D15 convertible linkage "
            "remains intentionally closed in the V3 decontamination baseline"
        )
    if any(
        "commodity-special semantics are not part of the current A/H runtime scope" in reason
        or "commodity-special semantics are intentionally limited to the applicability_context skeleton during Task 6 decontamination" in reason
        for reason in reasons
    ):
        return (
            "not_applicable: D13 commodity-special semantics remain intentionally closed "
            "during Task 6 decontamination"
        )
    if reasons:
        return f"not_applicable: {reasons[0].rstrip('.')}"
    return "not_applicable: the requested target class does not match this dimension's applicability rules"


def status_payload(
    status: CoverageStatus,
    primary: str | None,
    fallback: str | None,
    *,
    missing_reasons: list[str] | None = None,
) -> StatusExplanation:
    fallback_context = None
    if fallback is not None:
        fallback_context = build_fallback_context(
            primary_provider=primary,
            fallback_provider=fallback,
            reason=_reason_for_status(status),
        )

    if status is CoverageStatus.AVAILABLE:
        if primary is not None:
            primary_policy = provider_meta(primary).activation_policy.value
            message = f"available via {primary} ({primary_policy})"
        else:
            message = "available"
    elif status is CoverageStatus.PARTIAL:
        detail_suffix = _partial_gap_suffix(missing_reasons)
        if primary is not None:
            primary_policy = provider_meta(primary).activation_policy.value
            message = (
                f"partial via {primary} ({primary_policy}): usable coverage exists, "
                f"but the frozen runtime floor remains incomplete{detail_suffix}"
            )
        else:
            message = f"partial: usable coverage exists, but the frozen runtime floor remains incomplete{detail_suffix}"
    elif status is CoverageStatus.NOT_APPLICABLE:
        message = _not_applicable_message(missing_reasons)
    elif status is CoverageStatus.SOURCE_GAP:
        if fallback_context is None:
            message = "source_gap: no approved fallback route is currently available"
        elif fallback_context.fallback_allowed:
            message = (
                "source_gap: "
                f"primary route {primary or 'unknown'} lacked usable coverage; "
                f"fallback {fallback_context.fallback_provider} "
                f"({fallback_context.fallback_role.value}, {fallback_context.fallback_activation_policy.value}) "
                f"applies with limitation: {fallback_context.limitation}"
            )
        else:
            message = (
                "source_gap: "
                f"fallback candidate {fallback_context.fallback_provider} "
                f"({fallback_context.fallback_role.value}, {fallback_context.fallback_activation_policy.value}) "
                f"is not an approved mainline fallback; limitation: {fallback_context.limitation}"
            )
    elif status is CoverageStatus.RUNTIME_FAILED:
        message = (
            "runtime_failed: "
            f"primary route {primary or 'unknown'} failed during execution"
        )
        if fallback_context is not None:
            if fallback_context.fallback_allowed:
                message += (
                    f"; fallback {fallback_context.fallback_provider} "
                    f"({fallback_context.fallback_role.value}, {fallback_context.fallback_activation_policy.value}) "
                    f"limitation: {fallback_context.limitation}"
                )
            else:
                message += (
                    f"; fallback candidate {fallback_context.fallback_provider} "
                    f"({fallback_context.fallback_role.value}, {fallback_context.fallback_activation_policy.value}) "
                    f"is not an approved mainline fallback; limitation: {fallback_context.limitation}"
                )
    else:
        message = (
            "requirement_gap: the requirement has not been frozen enough "
            "to support a responsible runtime path yet"
        )

    return StatusExplanation(
        status=status,
        primary_provider=primary,
        fallback_provider=fallback_context.fallback_provider if fallback_context else None,
        fallback_role=fallback_context.fallback_role if fallback_context else None,
        fallback_activation_policy=(
            fallback_context.fallback_activation_policy if fallback_context else None
        ),
        fallback_limitation=fallback_context.limitation if fallback_context else None,
        fallback_allowed=fallback_context.fallback_allowed if fallback_context else None,
        message=message,
    )


def explain_status(
    status: CoverageStatus,
    primary: str | None,
    fallback: str | None,
    *,
    missing_reasons: list[str] | None = None,
) -> str:
    return status_payload(
        status=status,
        primary=primary,
        fallback=fallback,
        missing_reasons=missing_reasons,
    ).message


def _enum_value(value: object) -> str:
    return value.value if hasattr(value, "value") else str(value)


def explain_runtime_state(
    *,
    runtime_state: str,
    coverage_status: CoverageStatus,
    attempted_providers: list[str],
    provider_attempts: list[ProviderAttempt],
    primary_provider: str | None = None,
    fallback_provider: str | None = None,
    missing_reasons: list[str] | None = None,
) -> str:
    if runtime_state == "not_attempted_yet":
        demo_fixture = next(
            (
                attempt
                for attempt in provider_attempts
                if _enum_value(attempt.outcome) == "demo_fixture"
            ),
            None,
        )
        if demo_fixture is not None:
            return (
                "not_attempted_yet: mainline provider route has not been attempted yet; "
                f"demo fixture retained for scaffold visibility ({demo_fixture.detail or 'demo fixture retained'})"
            )
        return "not_attempted_yet: mainline provider route has not been attempted yet"

    if runtime_state == ActivationPolicy.GATED_BEFORE_ENABLEMENT.value:
        gated = next(
            (
                attempt
                for attempt in provider_attempts
                if _enum_value(attempt.outcome) == ActivationPolicy.GATED_BEFORE_ENABLEMENT.value
            ),
            None,
        )
        return (
            "gated_before_enablement: route remains governance-gated before formal enablement"
            if gated is None or not gated.detail
            else f"gated_before_enablement: {gated.detail}"
        )

    if runtime_state == CoverageStatus.SOURCE_GAP.value and attempted_providers:
        details = [
            f"{attempt.provider} attempted as {_enum_value(attempt.route_role)}"
            for attempt in provider_attempts
            if attempt.attempted
        ]
        detail_suffix = f"; evidence: {', '.join(details)}" if details else ""
        return (
            f"source_gap: attempted providers {', '.join(attempted_providers)} did not return usable coverage"
            f"{detail_suffix}"
        )

    if runtime_state == CoverageStatus.PARTIAL.value and attempted_providers:
        details = [
            f"{attempt.provider}={_enum_value(attempt.outcome)}"
            for attempt in provider_attempts
            if attempt.attempted
            or _enum_value(attempt.outcome) == ActivationPolicy.GATED_BEFORE_ENABLEMENT.value
        ]
        evidence_suffix = f"; evidence: {', '.join(details)}" if details else ""
        gap_suffix = _partial_gap_suffix(missing_reasons)
        return (
            f"partial: attempted providers {', '.join(attempted_providers)} produced usable but incomplete coverage"
            f"{gap_suffix}{evidence_suffix}"
        )

    return explain_status(
        coverage_status,
        primary_provider,
        fallback_provider,
        missing_reasons=missing_reasons,
    )


def explain_identifier_resolution() -> str:
    return (
        "raw targets and target_scope selectors resolve to the latest completed execution through the artifact index; "
        "pass an explicit run_id to inspect historical artifacts"
    )
