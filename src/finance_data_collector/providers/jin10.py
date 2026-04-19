from __future__ import annotations

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.base import ProviderAttemptOutcome, ProviderRouteRole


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
