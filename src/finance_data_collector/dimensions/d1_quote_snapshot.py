from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping


_QUOTE_MEASUREMENT_FIELDS = {
    "last_price",
    "open",
    "high",
    "low",
    "prev_close",
    "volume",
    "amount",
    "turnover",
    "turnover_ratio",
    "amplitude",
    "pct_change",
    "change_amount",
}


D1_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D1",
    route_name="quote_snapshot",
    provider_id="akshare",
    note="Task-5 public-first adapter stub for quote snapshot coverage.",
)


def build_d1_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    snapshot: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d1(
        target_context,
        run_id=run_id,
        as_of=as_of,
        snapshot=snapshot,
        source_providers=source_providers,
    )


def build_d1(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    snapshot: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    quote_snapshot = clean_public_mapping(snapshot)
    if not any(field in quote_snapshot for field in _QUOTE_MEASUREMENT_FIELDS):
        quote_snapshot = {}

    coverage_status = CoverageStatus.AVAILABLE if quote_snapshot else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public quote snapshot route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D1",
        slug="quote_snapshot",
        title="Quote Snapshot",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers or D1_PUBLIC_ADAPTER.source_providers,
        data={
            "quote_snapshot": quote_snapshot,
            "trading_session": {},
        },
        missing_reasons=missing_reasons,
    )
