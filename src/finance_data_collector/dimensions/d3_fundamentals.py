from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import (
    build_decontaminated_structured_artifact,
    build_not_applicable_decontaminated_artifact,
    decontamination_reason,
)
from finance_data_collector.enums import AssetType
from finance_data_collector.models.identity import TargetContext


D3_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D3',
    route_name='fundamentals',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D3 rebuild entry point.',
)


_D3_EMPTY_DATA = {
    'issuer_profile': {},
    'core_financials': {},
    'reporting_meta': {},
}


def build_d3_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    basics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d3(target_context, run_id=run_id, as_of=as_of)


def build_d3(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    basics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.asset_type is AssetType.INDEX:
        return build_not_applicable_decontaminated_artifact(
            dimension_id='D3',
            slug='fundamentals',
            title='Fundamentals',
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            data=_D3_EMPTY_DATA,
            missing_reason='D3 fundamentals remain not applicable for index targets during the V3 decontamination baseline.',
        )

    return build_decontaminated_structured_artifact(
        dimension_id='D3',
        slug='fundamentals',
        title='Fundamentals',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data=_D3_EMPTY_DATA,
        missing_reasons=[
            decontamination_reason(
                'D3',
                detail='Legacy issuer/profile reporting mixes were removed before the fundamentals rebuild starts.',
            )
        ],
    )

def execute_d3_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d3(context.target_context, run_id=context.run_id, as_of=context.as_of))

