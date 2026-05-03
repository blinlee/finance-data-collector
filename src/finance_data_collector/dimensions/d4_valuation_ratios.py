from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import build_decontaminated_structured_artifact, decontamination_reason
from finance_data_collector.models.identity import TargetContext


D4_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D4',
    route_name='valuation_ratios',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D4 rebuild entry point.',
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
    return build_d4(target_context, run_id=run_id, as_of=as_of)


def build_d4(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    ratios: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_decontaminated_structured_artifact(
        dimension_id='D4',
        slug='valuation_ratios',
        title='Valuation Ratios',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            'valuation': {},
            'profitability': {},
            'growth': {},
            'cashflow_quality': {},
        },
        missing_reasons=[
            decontamination_reason(
                'D4',
                detail='Legacy valuation and ratio payloads were removed before the valuation-ratios rebuild starts.',
            )
        ],
    )

def execute_d4_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d4(context.target_context, run_id=context.run_id, as_of=context.as_of))

