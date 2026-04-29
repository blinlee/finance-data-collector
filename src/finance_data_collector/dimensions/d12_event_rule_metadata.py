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
from finance_data_collector.providers.governance import provider_governance_details


D12_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D12",
    route_name="event_rule_metadata",
    provider_id="akshare",
    note="Task-6 public-first adapter stub for event/rule metadata coverage.",
)

_D12_REQUIRED_BLOCKS = (
    "actions",
    "buybacks",
    "share_unlocks",
    "other_corporate_actions",
    "earnings_calendar",
    "trading_rules",
)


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


def _normalize_block_status(value: Any, *, default: str) -> str:
    if isinstance(value, str) and value.strip():
        return value
    return default


def _d12_governance_metrics(
    *,
    actions: Sequence[Mapping[str, Any]],
    buybacks: Sequence[Mapping[str, Any]],
    share_unlocks: Sequence[Mapping[str, Any]],
    other_corporate_actions: Sequence[Mapping[str, Any]],
    earnings_calendar: Mapping[str, Any],
    trading_rules: Mapping[str, Any],
    derived_metrics: Mapping[str, Any] | None,
    source_providers: Sequence[str],
) -> dict[str, Any]:
    normalized = _strip_nat_literals(clean_public_mapping(derived_metrics))
    provider_ids = [provider_id for provider_id in source_providers if isinstance(provider_id, str) and provider_id.strip()]

    existing_block_coverage = normalized.get("block_coverage") if isinstance(normalized.get("block_coverage"), Mapping) else {}
    normalized["block_coverage"] = {
        "actions": _normalize_block_status(
            existing_block_coverage.get("actions"),
            default=CoverageStatus.AVAILABLE.value if actions else CoverageStatus.SOURCE_GAP.value,
        ),
        "buybacks": _normalize_block_status(
            existing_block_coverage.get("buybacks"),
            default=CoverageStatus.AVAILABLE.value if buybacks else CoverageStatus.SOURCE_GAP.value,
        ),
        "share_unlocks": _normalize_block_status(
            existing_block_coverage.get("share_unlocks"),
            default=CoverageStatus.AVAILABLE.value if share_unlocks else CoverageStatus.SOURCE_GAP.value,
        ),
        "other_corporate_actions": _normalize_block_status(
            existing_block_coverage.get("other_corporate_actions"),
            default=CoverageStatus.AVAILABLE.value if other_corporate_actions else CoverageStatus.SOURCE_GAP.value,
        ),
        "earnings_calendar": _normalize_block_status(
            existing_block_coverage.get("earnings_calendar"),
            default=CoverageStatus.AVAILABLE.value if earnings_calendar else CoverageStatus.SOURCE_GAP.value,
        ),
        "trading_rules": _normalize_block_status(
            existing_block_coverage.get("trading_rules"),
            default=CoverageStatus.AVAILABLE.value if trading_rules else CoverageStatus.SOURCE_GAP.value,
        ),
    }

    existing_block_sources = normalized.get("block_sources") if isinstance(normalized.get("block_sources"), Mapping) else {}
    normalized["block_sources"] = {
        "actions": list(existing_block_sources.get("actions") or (list(provider_ids) if actions else [])),
        "buybacks": list(existing_block_sources.get("buybacks") or (list(provider_ids) if buybacks else [])),
        "share_unlocks": list(existing_block_sources.get("share_unlocks") or (list(provider_ids) if share_unlocks else [])),
        "other_corporate_actions": list(
            existing_block_sources.get("other_corporate_actions") or (list(provider_ids) if other_corporate_actions else [])
        ),
        "earnings_calendar": list(existing_block_sources.get("earnings_calendar") or (list(provider_ids) if earnings_calendar else [])),
        "trading_rules": list(existing_block_sources.get("trading_rules") or (["local_market_rules"] if trading_rules else [])),
    }
    normalized["fallback_used"] = bool(normalized.get("fallback_used", False))
    normalized["provider_governance"] = {
        provider_id: provider_governance_details(provider_id, allow_unknown=True)
        for provider_id in provider_ids
    }
    return normalized


def build_d12_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    actions: Sequence[Mapping[str, Any]] | None = None,
    buybacks: Sequence[Mapping[str, Any]] | None = None,
    share_unlocks: Sequence[Mapping[str, Any]] | None = None,
    other_corporate_actions: Sequence[Mapping[str, Any]] | None = None,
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
        buybacks=buybacks,
        share_unlocks=share_unlocks,
        other_corporate_actions=other_corporate_actions,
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
    buybacks: Sequence[Mapping[str, Any]] | None = None,
    share_unlocks: Sequence[Mapping[str, Any]] | None = None,
    other_corporate_actions: Sequence[Mapping[str, Any]] | None = None,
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
        "buybacks": _strip_nat_literals(clean_public_mapping_list(buybacks)),
        "share_unlocks": _strip_nat_literals(clean_public_mapping_list(share_unlocks)),
        "other_corporate_actions": _strip_nat_literals(clean_public_mapping_list(other_corporate_actions)),
        "earnings_calendar": _normalize_earnings_calendar(earnings_calendar),
        "trading_rules": _strip_nat_literals(clean_public_mapping(trading_rules)),
    }

    retained_source_providers = tuple(source_providers or D12_PUBLIC_ADAPTER.source_providers)
    governance_metrics = _d12_governance_metrics(
        actions=projected["actions"],
        buybacks=projected["buybacks"],
        share_unlocks=projected["share_unlocks"],
        other_corporate_actions=projected["other_corporate_actions"],
        earnings_calendar=projected["earnings_calendar"],
        trading_rules=projected["trading_rules"],
        derived_metrics=derived_metrics,
        source_providers=retained_source_providers,
    )

    block_coverage = governance_metrics["block_coverage"]
    block_sources = governance_metrics["block_sources"]
    trading_rule_sources = [source for source in block_sources.get("trading_rules", []) if isinstance(source, str) and source.strip()]
    trading_rules_provider_backed = any(source != "local_market_rules" for source in trading_rule_sources)
    has_provider_payload = any(
        bool([source for source in block_sources.get(block, []) if source != "local_market_rules"])
        for block in _D12_REQUIRED_BLOCKS
    )

    missing_reasons: list[str] = []
    for block in _D12_REQUIRED_BLOCKS:
        status = block_coverage.get(block)
        if block == "trading_rules":
            if status != CoverageStatus.AVAILABLE.value:
                missing_reasons.append("missing_block:trading_rules")
            elif projected["trading_rules"] and not trading_rules_provider_backed:
                missing_reasons.append("local_governance_only:trading_rules")
            continue
        if status != CoverageStatus.AVAILABLE.value:
            missing_reasons.append(f"missing_block:{block}")

    if not has_provider_payload and not trading_rules_provider_backed:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["public event/rule metadata route did not return usable data"]
    elif missing_reasons:
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.AVAILABLE

    return build_structured_artifact(
        dimension_id="D12",
        slug="event_rule_metadata",
        title="Event Rule Metadata",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=retained_source_providers,
        data=projected,
        derived_metrics=governance_metrics,
        missing_reasons=missing_reasons,
    )
