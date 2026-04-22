from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list


D7_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D7",
    route_name="market_structure",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for market-structure coverage.",
)


def build_d7_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    northbound: Mapping[str, Any] | None = None,
    margin: Mapping[str, Any] | None = None,
    dragon_tiger: Sequence[Mapping[str, Any]] | None = None,
    shareholder_changes: Sequence[Mapping[str, Any]] | None = None,
    pledge: Mapping[str, Any] | None = None,
    seat_or_structure_meta: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d7(
        target_context,
        run_id=run_id,
        as_of=as_of,
        northbound=northbound,
        margin=margin,
        dragon_tiger=dragon_tiger,
        shareholder_changes=shareholder_changes,
        pledge=pledge,
        seat_or_structure_meta=seat_or_structure_meta,
        derived_metrics=derived_metrics,
    )


def _d7_is_applicable(target_context: TargetContext) -> bool:
    return target_context.market is Market.CN_A and target_context.asset_type in {AssetType.EQUITY, AssetType.FUND}


def build_d7(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    northbound: Mapping[str, Any] | None = None,
    margin: Mapping[str, Any] | None = None,
    dragon_tiger: Sequence[Mapping[str, Any]] | None = None,
    shareholder_changes: Sequence[Mapping[str, Any]] | None = None,
    pledge: Mapping[str, Any] | None = None,
    seat_or_structure_meta: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    empty_shape = {
        "northbound": {},
        "margin": {},
        "dragon_tiger": [],
        "shareholder_changes": [],
        "pledge": {},
        "seat_or_structure_meta": {},
    }
    if not _d7_is_applicable(target_context):
        return build_structured_artifact(
            dimension_id="D7",
            slug="market_structure",
            title="Market Structure",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data=empty_shape,
            missing_reasons=["market-structure baseline is not a P1 artifact for this target class"],
        )

    projected = {
        "northbound": clean_public_mapping(northbound),
        "margin": clean_public_mapping(margin),
        "dragon_tiger": clean_public_mapping_list(dragon_tiger),
        "shareholder_changes": clean_public_mapping_list(shareholder_changes),
        "pledge": clean_public_mapping(pledge),
        "seat_or_structure_meta": clean_public_mapping(seat_or_structure_meta),
    }
    populated_blocks = [block_name for block_name, block in projected.items() if block]
    coverage_status = CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if len(populated_blocks) == len(projected):
        coverage_status = CoverageStatus.AVAILABLE
    elif populated_blocks:
        coverage_status = CoverageStatus.PARTIAL
        missing_blocks = [block_name for block_name in projected if block_name not in populated_blocks]
        missing_reasons = [f"public market-structure route only populated {len(populated_blocks)}/6 v2 blocks"]
        missing_reasons.extend([f"missing_block:{block_name}" for block_name in missing_blocks])
    else:
        missing_reasons = ["public market-structure route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D7",
        slug="market_structure",
        title="Market Structure",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D7_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
    )
