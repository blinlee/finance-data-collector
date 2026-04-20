from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping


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
    order_book: Mapping[str, Any] | None = None,
    auction_snapshot: Mapping[str, Any] | None = None,
    microstructure_signals: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d7(
        target_context,
        run_id=run_id,
        as_of=as_of,
        order_book=order_book,
        auction_snapshot=auction_snapshot,
        microstructure_signals=microstructure_signals,
        derived_metrics=derived_metrics,
    )


def _d7_is_applicable(target_context: TargetContext) -> bool:
    return target_context.market is Market.CN_A and target_context.asset_type in {AssetType.EQUITY, AssetType.FUND}


def build_d7(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    order_book: Mapping[str, Any] | None = None,
    auction_snapshot: Mapping[str, Any] | None = None,
    microstructure_signals: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    empty_shape = {
        "order_book": {},
        "auction_snapshot": {},
        "microstructure_signals": {},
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
        "order_book": clean_public_mapping(order_book),
        "auction_snapshot": clean_public_mapping(auction_snapshot),
        "microstructure_signals": clean_public_mapping(microstructure_signals),
    }
    coverage_status = CoverageStatus.AVAILABLE if any(projected.values()) else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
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
