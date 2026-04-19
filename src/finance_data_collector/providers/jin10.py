from __future__ import annotations

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.base import (
    ProviderAttemptEvidence,
    ProviderAttemptOutcome,
    ProviderRouteRole,
    ProviderRuntimeRoute,
)


def build_jin10_gated_route(
    *,
    dimension_id: str,
    target_class: str,
    provider: str = "jin10_etf_flows",
    detail: str | None = None,
) -> ProviderRuntimeRoute:
    return ProviderRuntimeRoute(
        dimension_id=dimension_id,
        target_class=target_class,
        provider=provider,
        route_role=ProviderRouteRole.GATED_FALLBACK,
        attempt_evidence=ProviderAttemptEvidence.GATED_BEFORE_ENABLEMENT,
        detail=detail,
    )


def build_jin10_gated_attempt(
    *,
    provider: str = "jin10_etf_flows",
    detail: str | None = None,
) -> ProviderAttempt:
    return ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.GATED_FALLBACK,
        attempted=False,
        outcome=ProviderAttemptOutcome.GATED_BEFORE_ENABLEMENT,
        detail=detail,
    )
