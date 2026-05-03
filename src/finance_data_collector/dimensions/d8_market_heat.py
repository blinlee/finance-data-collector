from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import build_decontaminated_structured_artifact, decontamination_reason
from finance_data_collector.models.identity import TargetContext


D8_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D8',
    route_name='market_heat',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D8 rebuild entry point.',
)


def build_d8_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    heat_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    sentiment_proxies: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d8(target_context, run_id=run_id, as_of=as_of)


def build_d8(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    heat_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    sentiment_proxies: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_decontaminated_structured_artifact(
        dimension_id='D8',
        slug='market_heat',
        title='Market Heat',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            'heat_rank': {},
            'market_breadth': {},
            'breadth_governance_meta': {},
        },
        missing_reasons=[
            decontamination_reason(
                'D8',
                detail='Legacy market-heat and breadth payloads were removed before the market-heat rebuild starts.',
            )
        ],
    )

def execute_d8_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d8(context.target_context, run_id=context.run_id, as_of=context.as_of))

