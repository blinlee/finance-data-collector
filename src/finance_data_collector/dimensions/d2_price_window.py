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
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list


_BAR_MEASUREMENT_FIELDS = {
    "open",
    "high",
    "low",
    "close",
    "adj_close",
    "prev_close",
    "volume",
    "amount",
    "turnover",
    "turnover_ratio",
    "pct_change",
    "change_amount",
    "amplitude",
}


D2_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D2",
    route_name="price_window",
    provider_id="akshare",
    note="Task-5 public-first adapter stub for recent/history window coverage.",
)


def build_d2_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    recent_bars: Sequence[Mapping[str, Any]] | None = None,
    history_bars: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d2(
        target_context,
        run_id=run_id,
        as_of=as_of,
        recent_bars=recent_bars,
        history_bars=history_bars,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def _normalize_bars(bars: Sequence[Mapping[str, Any]] | None) -> list[dict[str, Any]]:
    normalized_bars: list[dict[str, Any]] = []
    for bar in clean_public_mapping_list(bars):
        if not any(field in bar for field in _BAR_MEASUREMENT_FIELDS):
            continue
        normalized_bars.append(bar)
    return normalized_bars


def build_d2(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    recent_bars: Sequence[Mapping[str, Any]] | None = None,
    history_bars: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    recent_window_bars = _normalize_bars(recent_bars)
    history_window_bars = _normalize_bars(history_bars)
    coverage_status = (
        CoverageStatus.AVAILABLE if recent_window_bars or history_window_bars else CoverageStatus.SOURCE_GAP
    )
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public price window route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D2",
        slug="price_window",
        title="Price Window",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers or D2_PUBLIC_ADAPTER.source_providers,
        data={
            "recent_window": {"bars": recent_window_bars},
            "history_window": {"bars": history_window_bars},
        },
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
    )
