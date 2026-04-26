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
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list


D12_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D12",
    route_name="event_rule_metadata",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for event/rule metadata coverage.",
)


_D12_RETAINED_GAP_REASONS = [
    "public event/rule metadata retained path is only partially rebuilt",
    "missing_block:buybacks",
    "missing_block:share_unlocks",
    "missing_block:other_corporate_actions",
]


def _strip_nat_literals(value: Any) -> Any:
    if isinstance(value, str):
        return None if value.strip().lower() == "nat" else value

    if isinstance(value, Mapping):
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            normalized_item = _strip_nat_literals(item)
            if normalized_item in (None, {}, []):
                continue
            cleaned[str(key)] = normalized_item
        return cleaned

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        cleaned_items: list[Any] = []
        for item in value:
            normalized_item = _strip_nat_literals(item)
            if normalized_item in (None, {}, []):
                continue
            cleaned_items.append(normalized_item)
        return cleaned_items

    return value


def _normalize_earnings_calendar(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = _strip_nat_literals(clean_public_mapping(value))
    if not isinstance(cleaned, dict):
        return {}

    normalized = dict(cleaned)
    schedule_items = normalized.get("schedule")
    if isinstance(schedule_items, list):
        schedule: list[dict[str, Any]] = []
        for item in schedule_items:
            if not isinstance(item, Mapping):
                continue

            row = dict(_strip_nat_literals(dict(item)))
            actual_disclosure_date = row.get("actual_disclosure_date")
            scheduled_disclosure_date = row.get("scheduled_disclosure_date")
            final_disclosure_date = actual_disclosure_date or scheduled_disclosure_date or row.get("final_disclosure_date")

            if actual_disclosure_date:
                row["status"] = "disclosed"
            elif final_disclosure_date:
                row["status"] = "scheduled"
            else:
                row.pop("status", None)

            if final_disclosure_date:
                row["final_disclosure_date"] = final_disclosure_date
            else:
                row.pop("final_disclosure_date", None)

            row = {key: field for key, field in row.items() if field not in (None, {}, [])}
            if row:
                schedule.append(row)

        if schedule:
            normalized["schedule"] = schedule
        else:
            normalized.pop("schedule", None)

    return {key: item for key, item in normalized.items() if item not in (None, {}, [])}


def build_d12_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    actions: Sequence[Mapping[str, Any]] | None = None,
    earnings_calendar: Mapping[str, Any] | None = None,
    contract_specs: Mapping[str, Any] | None = None,
    rolling_schedule: Mapping[str, Any] | None = None,
    delivery_rules: Mapping[str, Any] | None = None,
    trading_rules: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d12(
        target_context,
        run_id=run_id,
        as_of=as_of,
        actions=actions,
        earnings_calendar=earnings_calendar,
        contract_specs=contract_specs,
        rolling_schedule=rolling_schedule,
        delivery_rules=delivery_rules,
        trading_rules=trading_rules,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d12(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    actions: Sequence[Mapping[str, Any]] | None = None,
    earnings_calendar: Mapping[str, Any] | None = None,
    contract_specs: Mapping[str, Any] | None = None,
    rolling_schedule: Mapping[str, Any] | None = None,
    delivery_rules: Mapping[str, Any] | None = None,
    trading_rules: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    del contract_specs, rolling_schedule, delivery_rules

    projected = {
        "actions": _strip_nat_literals(clean_public_mapping_list(actions)),
        "earnings_calendar": _normalize_earnings_calendar(earnings_calendar),
        "trading_rules": _strip_nat_literals(clean_public_mapping(trading_rules)),
    }

    has_provider_payload = bool(projected["actions"] or projected["earnings_calendar"])
    if has_provider_payload:
        coverage_status = CoverageStatus.PARTIAL
        missing_reasons = ["public event/rule metadata retained path is only partially rebuilt"]
        if not projected["actions"]:
            missing_reasons.append("missing_block:actions")
        if not projected["earnings_calendar"]:
            missing_reasons.append("missing_block:earnings_calendar")
        missing_reasons.extend(_D12_RETAINED_GAP_REASONS[1:])
        if projected["trading_rules"]:
            missing_reasons.append("local_governance_only:trading_rules")
        else:
            missing_reasons.append("missing_block:trading_rules")
    else:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["public event/rule metadata route did not return usable data"]

    return build_structured_artifact(
        dimension_id="D12",
        slug="event_rule_metadata",
        title="Event Rule Metadata",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers or D12_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=_strip_nat_literals(clean_public_mapping(derived_metrics)),
        missing_reasons=missing_reasons,
    )
