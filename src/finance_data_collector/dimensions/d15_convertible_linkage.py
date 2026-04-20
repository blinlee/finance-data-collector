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
    missing_reason: str = "convertible linkage semantics are not established for this target in P1",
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
        missing_reasons=[missing_reason],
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

    mapping_payload = clean_public_mapping(convertible_mapping)
    if not mapping_payload:
        return _build_not_applicable_d15(
            target_context,
            run_id=run_id,
            as_of=as_of,
            empty_shape=empty_shape,
            missing_reason="convertible bond mapping is not available for this target, so convertible linkage is not applicable in P1",
        )

    projected = {
        "convertible_mapping": mapping_payload,
        "linkage_snapshot": clean_public_mapping(linkage_snapshot),
        "arbitrage_context": clean_public_mapping(arbitrage_context),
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
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
    )
