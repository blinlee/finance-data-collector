from __future__ import annotations

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.base import ProviderAttemptOutcome, ProviderRouteRole


def build_ah_public_attempt(
    *,
    provider: str = "akshare",
    attempted: bool,
    outcome: ProviderAttemptOutcome | str,
    detail: str | None = None,
) -> ProviderAttempt:
    return ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=attempted,
        outcome=outcome,
        detail=detail,
    )


def build_demo_fixture_attempt(
    *,
    provider: str = "representative_fixture",
    detail: str | None = None,
) -> ProviderAttempt:
    return ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.DEMO_FIXTURE,
        attempted=False,
        outcome=ProviderAttemptOutcome.DEMO_FIXTURE,
        detail=detail,
    )
