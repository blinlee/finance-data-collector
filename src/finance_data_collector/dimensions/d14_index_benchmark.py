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


_BENCHMARK_SNAPSHOT_FIELDS = {
    "benchmark_last_price",
    "benchmark_name",
    "benchmark_pct_change",
    "benchmark_symbol",
}
_BREADTH_SNAPSHOT_FIELDS = {
    "advance_decline_ratio",
    "advancers",
    "decliners",
    "new_highs",
    "new_lows",
}
_RELATIVE_STRENGTH_FIELDS = {
    "excess_return_20d",
    "relative_strength_score",
    "vs_benchmark_20d",
    "vs_benchmark_5d",
}


D14_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D14",
    route_name="index_benchmark",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for internal benchmark/breadth coverage.",
)


def build_d14_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    benchmark_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    relative_strength: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d14(
        target_context,
        run_id=run_id,
        as_of=as_of,
        benchmark_snapshot=benchmark_snapshot,
        breadth_snapshot=breadth_snapshot,
        relative_strength=relative_strength,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d14(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    benchmark_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    relative_strength: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    projected = {
        "target_market": target_context.market.value,
        "benchmark_snapshot": clean_public_mapping(benchmark_snapshot),
        "breadth_snapshot": clean_public_mapping(breadth_snapshot),
        "relative_strength": clean_public_mapping(relative_strength),
    }
    if not any(field in projected["benchmark_snapshot"] for field in _BENCHMARK_SNAPSHOT_FIELDS):
        projected["benchmark_snapshot"] = {}
    if not any(field in projected["breadth_snapshot"] for field in _BREADTH_SNAPSHOT_FIELDS):
        projected["breadth_snapshot"] = {}
    if not any(field in projected["relative_strength"] for field in _RELATIVE_STRENGTH_FIELDS):
        projected["relative_strength"] = {}
    has_payload = bool(
        projected["benchmark_snapshot"] or projected["breadth_snapshot"] or projected["relative_strength"]
    )
    coverage_status = CoverageStatus.AVAILABLE if has_payload else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public internal benchmark route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D14",
        slug="index_benchmark",
        title="Index Benchmark",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers or D14_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
    )
