from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import PublicDimensionAdapterStub, StructuredDimensionArtifact
from finance_data_collector.dimensions.decontaminated import build_decontaminated_structured_artifact, decontamination_reason
from finance_data_collector.models.identity import TargetContext


D1_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id='D1',
    route_name='quote_snapshot',
    provider_id='decontaminated',
    note='Task-6 decontaminated placeholder for the D1 rebuild entry point.',
)


def build_d1_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    snapshot: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d1(target_context, run_id=run_id, as_of=as_of)


def build_d1(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    snapshot: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_decontaminated_structured_artifact(
        dimension_id='D1',
        slug='quote_snapshot',
        title='Quote Snapshot',
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        data={
            'quote': {},
            'order_book': {},
            'trading_status': {},
            'meta': {},
        },
        missing_reasons=[
            decontamination_reason(
                'D1',
                detail='Legacy quote, order-book, and trading-session payloads were removed before the quote-snapshot rebuild starts.',
            )
        ],
    )
