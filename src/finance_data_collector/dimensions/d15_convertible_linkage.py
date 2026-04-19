from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
    mapping_or_empty,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext


D15_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D15",
    route_name="convertible_linkage",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for convertible-linkage coverage.",
)


def build_d15_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    convertible_mapping: Mapping[str, Any] | None = None,
    linkage_snapshot: Mapping[str, Any] | None = None,
    arbitrage_context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d15(
        target_context,
        run_id=run_id,
        as_of=as_of,
        convertible_mapping=convertible_mapping,
        linkage_snapshot=linkage_snapshot,
        arbitrage_context=arbitrage_context,
        derived_metrics=derived_metrics,
    )


def _d15_is_target_class_applicable(target_context: TargetContext) -> bool:
    return target_context.asset_type is AssetType.EQUITY and target_context.market is Market.CN_A


def _build_not_applicable_d15(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None,
    empty_shape: Mapping[str, Any],
) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id="D15",
        slug="convertible_bond_linkage",
        title="Convertible Bond Linkage",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        data=empty_shape,
        missing_reasons=["convertible linkage semantics are not established for this target in P1"],
    )



def _build_unresolved_mapping_d15(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None,
    empty_shape: Mapping[str, Any],
) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id="D15",
        slug="convertible_bond_linkage",
        title="Convertible Bond Linkage",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.SOURCE_GAP,
        source_providers=D15_PUBLIC_ADAPTER.source_providers,
        data=empty_shape,
        missing_reasons=["convertible bond mapping could not be resolved for this CN A-share target"],
        uncertainty_flags=["convertible_mapping_unresolved"],
    )


def build_d15(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    convertible_mapping: Mapping[str, Any] | None = None,
    linkage_snapshot: Mapping[str, Any] | None = None,
    arbitrage_context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    empty_shape = {
        "convertible_mapping": {},
        "linkage_snapshot": {},
        "arbitrage_context": {},
    }
    if not _d15_is_target_class_applicable(target_context):
        return _build_not_applicable_d15(
            target_context,
            run_id=run_id,
            as_of=as_of,
            empty_shape=empty_shape,
        )

    mapping_payload = mapping_or_empty(convertible_mapping)
    if not mapping_payload:
        return _build_unresolved_mapping_d15(
            target_context,
            run_id=run_id,
            as_of=as_of,
            empty_shape=empty_shape,
        )

    projected = {
        "convertible_mapping": mapping_payload,
        "linkage_snapshot": mapping_or_empty(linkage_snapshot),
        "arbitrage_context": mapping_or_empty(arbitrage_context),
    }
    has_coverage = bool(projected["linkage_snapshot"] or projected["arbitrage_context"])
    coverage_status = CoverageStatus.AVAILABLE if has_coverage else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public convertible linkage route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D15",
        slug="convertible_bond_linkage",
        title="Convertible Bond Linkage",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D15_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=derived_metrics,
        missing_reasons=missing_reasons,
    )
