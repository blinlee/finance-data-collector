from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping


_HEAT_SNAPSHOT_FIELDS = {
    "limit_down_count",
    "limit_up_count",
    "northbound_net_inflow",
    "turnover",
    "turnover_ratio",
    "volume",
}
_BREADTH_SNAPSHOT_FIELDS = {
    "advance_decline_ratio",
    "advancers",
    "decliners",
    "new_highs",
    "new_lows",
}
_SENTIMENT_PROXY_FIELDS = {
    "margin_balance_change",
    "put_call_ratio",
    "sentiment_score",
}


D8_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D8",
    route_name="market_heat",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for market-heat coverage.",
)


def build_d8_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    heat_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    sentiment_proxies: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d8(
        target_context,
        run_id=run_id,
        as_of=as_of,
        heat_snapshot=heat_snapshot,
        breadth_snapshot=breadth_snapshot,
        sentiment_proxies=sentiment_proxies,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d8(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    heat_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    sentiment_proxies: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    projected = {
        "heat_snapshot": clean_public_mapping(heat_snapshot),
        "breadth_snapshot": clean_public_mapping(breadth_snapshot),
        "sentiment_proxies": clean_public_mapping(sentiment_proxies),
    }
    if not any(field in projected["heat_snapshot"] for field in _HEAT_SNAPSHOT_FIELDS):
        projected["heat_snapshot"] = {}
    if not any(field in projected["breadth_snapshot"] for field in _BREADTH_SNAPSHOT_FIELDS):
        projected["breadth_snapshot"] = {}
    if not any(field in projected["sentiment_proxies"] for field in _SENTIMENT_PROXY_FIELDS):
        projected["sentiment_proxies"] = {}
    coverage_status = CoverageStatus.AVAILABLE if any(projected.values()) else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public market heat route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D8",
        slug="market_heat",
        title="Market Heat",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers or D8_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
    )
