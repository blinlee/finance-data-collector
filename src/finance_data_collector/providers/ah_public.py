from __future__ import annotations

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.base import (
    ProviderAttemptEvidence,
    ProviderAttemptOutcome,
    ProviderRouteRole,
    ProviderRuntimeRoute,
)


def build_ah_public_route(
    *,
    dimension_id: str,
    target_class: str,
    provider: str = "akshare",
    detail: str | None = None,
) -> ProviderRuntimeRoute:
    return ProviderRuntimeRoute(
        dimension_id=dimension_id,
        target_class=target_class,
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempt_evidence=ProviderAttemptEvidence.COVERAGE_STATUS,
        detail=detail,
    )


def build_demo_fixture_route(
    *,
    dimension_id: str,
    target_class: str,
    provider: str = "representative_fixture",
    detail: str | None = None,
) -> ProviderRuntimeRoute:
    return ProviderRuntimeRoute(
        dimension_id=dimension_id,
        target_class=target_class,
        provider=provider,
        route_role=ProviderRouteRole.DEMO_FIXTURE,
        attempt_evidence=ProviderAttemptEvidence.DEMO_FIXTURE,
        detail=detail,
    )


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
