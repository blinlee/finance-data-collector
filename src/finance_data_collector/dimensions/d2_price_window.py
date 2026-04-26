from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import build_decontaminated_structured_artifact, decontamination_reason
from finance_data_collector.models.identity import TargetContext


D2_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D2',
    route_name='price_window',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D2 rebuild entry point.',
)


def build_d2_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    recent_bars: Sequence[Mapping[str, Any]] | None = None,
    history_bars: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d2(target_context, run_id=run_id, as_of=as_of)


def build_d2(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    recent_bars: Sequence[Mapping[str, Any]] | None = None,
    history_bars: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_decontaminated_structured_artifact(
        dimension_id='D2',
        slug='price_window',
        title='Price Window',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            'recent_bars': {'window_meta': {}, 'bars': []},
            'intraday_window': {'window_meta': {}, 'bars': []},
        },
        missing_reasons=[
            decontamination_reason(
                'D2',
                detail='Legacy recent/history window payloads were removed before the price-window rebuild starts.',
            )
        ],
    )
