from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import StructuredDimensionArtifact, build_structured_artifact
from finance_data_collector.enums import AssetType, CoverageStatus
from finance_data_collector.models.identity import TargetContext


def build_d3(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    basics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    payload = dict(basics or {})

    if target_context.asset_type is AssetType.INDEX:
        return build_structured_artifact(
            dimension_id="D3",
            slug="fundamentals",
            title="Fundamentals",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data={
                "profile_type": "unsupported",
                "issuer_basics": {},
                "product_basics": {},
            },
            missing_reasons=["fundamentals semantics do not apply to index targets in P1"],
        )

    if target_context.asset_type is AssetType.FUND:
        profile_type = "product"
        data = {
            "profile_type": profile_type,
            "issuer_basics": {},
            "product_basics": payload,
        }
    else:
        profile_type = "issuer"
        data = {
            "profile_type": profile_type,
            "issuer_basics": payload,
            "product_basics": {},
        }

    coverage_status = CoverageStatus.AVAILABLE if payload else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public fundamentals route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D3",
        slug="fundamentals",
        title="Fundamentals",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        data=data,
        missing_reasons=missing_reasons,
    )
