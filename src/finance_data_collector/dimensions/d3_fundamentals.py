from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping


_FUNDAMENTALS_CONTENT_FIELDS = {
    "aum",
    "benchmark_index",
    "business_scope",
    "employees",
    "fund_manager",
    "fund_size",
    "industry",
    "inception_date",
    "listing_board",
    "manager",
    "registered_capital",
    "tracking_index",
}


D3_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D3",
    route_name="fundamentals",
    provider_id="akshare",
    note="Task-5 public-first adapter stub for issuer/product basics coverage.",
)


def build_d3_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    basics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d3(
        target_context,
        run_id=run_id,
        as_of=as_of,
        basics=basics,
        source_providers=source_providers,
    )


def build_d3(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    basics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    payload = clean_public_mapping(basics)
    if not any(field in payload for field in _FUNDAMENTALS_CONTENT_FIELDS):
        payload = {}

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
        source_providers=source_providers or D3_PUBLIC_ADAPTER.source_providers,
        data=data,
        missing_reasons=missing_reasons,
    )
