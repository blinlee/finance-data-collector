from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list


D12_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D12",
    route_name="event_rule_metadata",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for event/rule metadata coverage.",
)


_DEFAULT_CONTRACT_SPECS = {
    "contract_multiplier": None,
    "price_tick": None,
    "delivery_month": None,
}
_DEFAULT_ROLLING_SCHEDULE = {
    "main_contract_switch_date": None,
    "next_main_contract": None,
}
_DEFAULT_DELIVERY_RULES = {
    "delivery_mode": None,
    "last_delivery_date": None,
}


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
    is_futures_target = target_context.asset_type is AssetType.FUTURES
    projected_contract_specs = clean_public_mapping(contract_specs)
    projected_rolling_schedule = clean_public_mapping(rolling_schedule)
    projected_delivery_rules = clean_public_mapping(delivery_rules)

    projected = {
        "actions": _strip_nat_literals(clean_public_mapping_list(actions)),
        "earnings_calendar": _normalize_earnings_calendar(earnings_calendar),
        "contract_specs": _strip_nat_literals(projected_contract_specs)
        if is_futures_target or projected_contract_specs
        else dict(_DEFAULT_CONTRACT_SPECS),
        "rolling_schedule": _strip_nat_literals(projected_rolling_schedule)
        if is_futures_target or projected_rolling_schedule
        else dict(_DEFAULT_ROLLING_SCHEDULE),
        "delivery_rules": _strip_nat_literals(projected_delivery_rules)
        if is_futures_target or projected_delivery_rules
        else dict(_DEFAULT_DELIVERY_RULES),
        "trading_rules": _strip_nat_literals(clean_public_mapping(trading_rules)),
    }

    has_provider_payload = bool(
        projected["actions"]
        or projected["earnings_calendar"]
        or projected_contract_specs
        or projected_rolling_schedule
        or projected_delivery_rules
    )
    has_payload = has_provider_payload or (is_futures_target and bool(projected["trading_rules"]))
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
        source_providers=source_providers or D12_PUBLIC_ADAPTER.source_providers,
        data=projected,
        derived_metrics=_strip_nat_literals(clean_public_mapping(derived_metrics)),
        missing_reasons=missing_reasons,
    )
