from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import (
    build_decontaminated_structured_artifact,
    build_not_applicable_decontaminated_artifact,
    decontamination_reason,
)
from finance_data_collector.enums import AssetType
from finance_data_collector.models.identity import TargetContext


D6_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D6',
    route_name='fund_flow',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D6 rebuild entry point.',
)


_D6_EMPTY_DATA = {
    'security_flow': {},
    'sector_flow': {},
    'large_order_split': {},
    'window_meta': {},
}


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
    return build_d6(target_context, run_id=run_id, as_of=as_of)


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
        return build_not_applicable_decontaminated_artifact(
            dimension_id='D6',
            slug='fund_flow',
            title='Fund Flow',
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            data=_D6_EMPTY_DATA,
            missing_reason='D6 fund-flow remains not applicable for index targets during the V3 decontamination baseline.',
        )

    return build_decontaminated_structured_artifact(
        dimension_id='D6',
        slug='fund_flow',
        title='Fund Flow',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data=_D6_EMPTY_DATA,
        missing_reasons=[
            decontamination_reason(
                'D6',
                detail='Legacy fund-flow aggregates were removed before the fund-flow rebuild starts.',
            )
        ],
    )

def execute_d6_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d6(context.target_context, run_id=context.run_id, as_of=context.as_of))

