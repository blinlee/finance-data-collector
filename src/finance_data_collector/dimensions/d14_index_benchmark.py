from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import build_decontaminated_structured_artifact, decontamination_reason
from finance_data_collector.models.identity import TargetContext


D14_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D14',
    route_name='index_benchmark',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D14 rebuild entry point.',
)


def build_d14_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    benchmark_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    relative_strength: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d14(target_context, run_id=run_id, as_of=as_of)


def build_d14(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    benchmark_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    relative_strength: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_decontaminated_structured_artifact(
        dimension_id='D14',
        slug='index_benchmark',
        title='Index Benchmark',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            'broad_market_benchmarks': [],
            'style_benchmarks': [],
            'internal_regime_observation': {},
        },
        missing_reasons=[
            decontamination_reason(
                'D14',
                detail='Legacy benchmark, breadth, and relative-strength payloads were removed before the D14 rebuild starts.',
            )
        ],
    )

def execute_d14_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionOwnerResult

    return DimensionOwnerResult(artifact=build_d14(context.target_context, run_id=context.run_id, as_of=context.as_of))

