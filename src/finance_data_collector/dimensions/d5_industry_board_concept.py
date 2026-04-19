from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


D5_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D5",
    route_name="industry_board_concept",
    provider_id="akshare",
    note="Task-5 public-first adapter stub for industry/board/concept coverage.",
)


def build_d5_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d5(
        target_context,
        run_id=run_id,
        as_of=as_of,
        context=context,
        derived_metrics=derived_metrics,
    )


def build_d5(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    payload = dict(context or {})
    coverage_status = CoverageStatus.AVAILABLE if payload else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public industry/context route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D5",
        slug="industry_board_concept",
        title="Industry Board Concept",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D5_PUBLIC_ADAPTER.source_providers,
        data={
            "industry": dict(payload.get("industry") or {}),
            "board": dict(payload.get("board") or {}),
            "concepts": list(payload.get("concepts") or []),
            "peers": list(payload.get("peers") or []),
        },
        derived_metrics=derived_metrics,
        missing_reasons=missing_reasons,
    )
