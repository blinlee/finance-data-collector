from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import StructuredDimensionArtifact, build_structured_artifact
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


def build_d2(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    recent_bars: Sequence[Mapping[str, Any]] | None = None,
    history_bars: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    recent_window_bars = [dict(bar) for bar in recent_bars or []]
    history_window_bars = [dict(bar) for bar in history_bars or []]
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
        data={
            "recent_window": {"bars": recent_window_bars},
            "history_window": {"bars": history_window_bars},
        },
        derived_metrics=derived_metrics,
        missing_reasons=missing_reasons,
    )
