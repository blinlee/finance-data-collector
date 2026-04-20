from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.ah_public import has_placeholder_literal
from finance_data_collector.providers.base import (
    ProviderAttemptEvidence,
    ProviderAttemptOutcome,
    ProviderRouteRole,
    ProviderRuntimeRoute,
)


def clean_jin10_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = " ".join(value.strip().split())
    if not normalized or has_placeholder_literal(normalized):
        return None
    return normalized


def clean_jin10_string_list(value: Any) -> list[str]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return []

    normalized: list[str] = []
    for item in value:
        cleaned = clean_jin10_text(item)
        if cleaned is not None:
            normalized.append(cleaned)
    return normalized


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
