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


_VALUATION_BASIS = {
    AssetType.EQUITY: "issuer_direct",
    AssetType.FUND: "fund_proxy_or_product_level",
    AssetType.INDEX: "index_aggregate_or_proxy",
}
_VALUATION_RATIO_FIELDS = {
    "dividend_yield",
    "ev_ebitda",
    "float_market_cap",
    "market_cap",
    "pb",
    "pcf",
    "pe_lyr",
    "pe_ttm",
    "ps_ttm",
}

D4_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D4",
    route_name="valuation_ratios",
    provider_id="akshare",
    note="Task-5 public-first adapter stub for valuation ratio coverage.",
)


def build_d4_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    ratios: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d4(
        target_context,
        run_id=run_id,
        as_of=as_of,
        ratios=ratios,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d4(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    ratios: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    valuation_basis = _VALUATION_BASIS.get(target_context.asset_type)
    if valuation_basis is None:
        return build_structured_artifact(
            dimension_id="D4",
            slug="valuation_ratios",
            title="Valuation Ratios",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data={"valuation_basis": "unsupported", "ratios": {}},
            missing_reasons=["valuation ratios are not defined for this target class in P1"],
        )

    ratio_payload = clean_public_mapping(ratios)
    if not any(field in ratio_payload for field in _VALUATION_RATIO_FIELDS):
        ratio_payload = {}
    coverage_status = CoverageStatus.AVAILABLE if ratio_payload else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public valuation ratio route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D4",
        slug="valuation_ratios",
        title="Valuation Ratios",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers or D4_PUBLIC_ADAPTER.source_providers,
        data={
            "valuation_basis": valuation_basis,
            "ratios": ratio_payload,
        },
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
    )
