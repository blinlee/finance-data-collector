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
from finance_data_collector.providers.base import ActivationPolicy, FallbackContext, ProviderRole


D6_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D6",
    route_name="fund_flow",
    provider_id="akshare",
    note="Task-5 public-first adapter stub for fund-flow coverage.",
)


def build_d6_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    flow_snapshot: Mapping[str, Any] | None = None,
    period_flows: Mapping[str, Any] | None = None,
    participant_breakdown: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d6(
        target_context,
        run_id=run_id,
        as_of=as_of,
        flow_snapshot=flow_snapshot,
        period_flows=period_flows,
        participant_breakdown=participant_breakdown,
        derived_metrics=derived_metrics,
    )


def build_d6(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    flow_snapshot: Mapping[str, Any] | None = None,
    period_flows: Mapping[str, Any] | None = None,
    participant_breakdown: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.asset_type is AssetType.INDEX:
        return build_structured_artifact(
            dimension_id="D6",
            slug="fund_flow",
            title="Fund Flow",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data={
                "flow_snapshot": {},
                "period_flows": {},
                "participant_breakdown": {},
            },
            missing_reasons=["fund flow semantics do not apply to index targets in P1"],
        )

    flow_payload = clean_public_mapping(flow_snapshot)
    period_payload = clean_public_mapping(period_flows)
    participant_payload = clean_public_mapping(participant_breakdown)
    has_flow_data = bool(flow_payload or period_payload or participant_payload)

    coverage_status = CoverageStatus.AVAILABLE if has_flow_data else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    uncertainty_flags: list[str] = []
    fallback = None

    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public fund flow route did not return usable data"]
        if target_context.market is Market.HK:
            uncertainty_flags.append("weaker_public_route")
        if target_context.asset_type is AssetType.FUND:
            fallback = FallbackContext(
                primary_provider=D6_PUBLIC_ADAPTER.provider_id,
                fallback_provider="jin10_etf_flows",
                fallback_role=ProviderRole.GATED,
                fallback_activation_policy=ActivationPolicy.GATED_BEFORE_ENABLEMENT,
                limitation="route remains governance-gated before formal enablement",
                reason="ETF flow fallback is dimension-specifically withheld from the default D6 path",
                risk_tags=["dimension_specific_gate", "provider_scope_mismatch"],
                fallback_allowed=False,
            )
            uncertainty_flags.append("gated_fallback_withheld")

    return build_structured_artifact(
        dimension_id="D6",
        slug="fund_flow",
        title="Fund Flow",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D6_PUBLIC_ADAPTER.source_providers,
        data={
            "flow_snapshot": flow_payload,
            "period_flows": period_payload,
            "participant_breakdown": participant_payload,
        },
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
        fallback=fallback,
    )
