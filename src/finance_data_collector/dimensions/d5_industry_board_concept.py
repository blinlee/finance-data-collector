from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import build_decontaminated_structured_artifact, decontamination_reason
from finance_data_collector.models.identity import TargetContext


D5_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D5',
    route_name='industry_board_concept',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D5 rebuild entry point.',
)


def build_d5_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d5(target_context, run_id=run_id, as_of=as_of)


def build_d5(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_decontaminated_structured_artifact(
        dimension_id='D5',
        slug='industry_board_concept',
        title='Industry Board Concept',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            'industry': {},
            'boards': {'memberships': []},
            'comparative_context': {},
        },
        missing_reasons=[
            decontamination_reason(
                'D5',
                detail='Legacy industry, board, and concept payloads were removed before the classification rebuild starts.',
            )
        ],
    )

def execute_d5_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d5(context.target_context, run_id=context.run_id, as_of=context.as_of))

