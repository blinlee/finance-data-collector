from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
    list_of_mappings_or_empty,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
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


def _project_d5_context(payload: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "industry": mapping_or_empty(payload.get("industry")),
        "board": mapping_or_empty(payload.get("board")),
        "concepts": list_of_non_empty_strings_or_empty(payload.get("concepts")),
        "peers": list_of_mappings_or_empty(payload.get("peers")),
    }


def build_d5(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    projected_context = _project_d5_context(mapping_or_empty(context))
    has_projected_content = any(
        (
            projected_context["industry"],
            projected_context["board"],
            projected_context["concepts"],
            projected_context["peers"],
        )
    )
    coverage_status = CoverageStatus.AVAILABLE if has_projected_content else CoverageStatus.SOURCE_GAP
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
        data=projected_context,
        derived_metrics=derived_metrics,
        missing_reasons=missing_reasons,
    )
