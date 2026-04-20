from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping


D12_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D12",
    route_name="event_rule_metadata",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for event/rule metadata coverage.",
)


def build_d12_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    event_metadata: Mapping[str, Any] | None = None,
    rule_metadata: Mapping[str, Any] | None = None,
    futures_rule_metadata: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d12(
        target_context,
        run_id=run_id,
        as_of=as_of,
        event_metadata=event_metadata,
        rule_metadata=rule_metadata,
        futures_rule_metadata=futures_rule_metadata,
        derived_metrics=derived_metrics,
    )


def build_d12(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    event_metadata: Mapping[str, Any] | None = None,
    rule_metadata: Mapping[str, Any] | None = None,
    futures_rule_metadata: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    is_futures_target = target_context.asset_type is AssetType.FUTURES
    projected = {
        "event_metadata": clean_public_mapping(event_metadata),
        "rule_metadata": clean_public_mapping(rule_metadata),
        "futures_rule_metadata": clean_public_mapping(futures_rule_metadata) if is_futures_target else {},
    }
    has_payload = any(projected.values())
    coverage_status = CoverageStatus.AVAILABLE if has_payload else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["public event/rule metadata route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D12",
        slug="event_rule_metadata",
        title="Event Rule Metadata",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D12_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=clean_public_mapping(derived_metrics),
        missing_reasons=missing_reasons,
    )
