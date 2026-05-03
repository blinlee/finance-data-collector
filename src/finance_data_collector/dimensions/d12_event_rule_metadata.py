from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from datetime import datetime
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping, clean_public_mapping_list
from finance_data_collector.providers.governance import provider_governance_details

if TYPE_CHECKING:
    from finance_data_collector.runtime.live_support import D12RuntimePayload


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


def fetch_a_share_d12_runtime_payload(target_context: TargetContext) -> "D12RuntimePayload":
    from finance_data_collector.runtime import live_support as runtime_live_support
    from finance_data_collector.dimensions import d12_event_rule_metadata_runtime as runtime_surface

    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return runtime_live_support.D12RuntimePayload(
            actions=[],
            buybacks=[],
            share_unlocks=[],
            other_corporate_actions=[],
            earnings_calendar={},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={},
            derived_metrics={},
            provider_attempts=[],
            source_providers=[],
        )

    def submit_with_context(executor: ThreadPoolExecutor, fetcher):
        context = copy_context()
        return executor.submit(context.run, fetcher)

    with ThreadPoolExecutor(max_workers=5, thread_name_prefix="fdc-d12") as executor:
        actions_future = submit_with_context(
            executor,
            lambda: runtime_live_support._attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_actions(target_context),
                detail="AKShare A-share corporate actions route executed",
                route="_fetch_a_share_actions",
                memory_scope=target_context.canonical_id,
            ),
        )
        earnings_future = submit_with_context(
            executor,
            lambda: runtime_live_support._attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_earnings_calendar(target_context),
                detail="AKShare A-share earnings calendar route executed",
                route="_fetch_a_share_earnings_calendar",
                memory_scope=target_context.canonical_id,
            ),
        )
        notice_future = submit_with_context(
            executor,
            lambda: runtime_live_support._attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_notice_corporate_actions_bundle(target_context),
                detail="AKShare A-share corporate notice route executed",
                route="_fetch_a_share_notice_corporate_actions_bundle",
                memory_scope=target_context.canonical_id,
            ),
        )
        share_unlocks_future = submit_with_context(
            executor,
            lambda: runtime_live_support._attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_share_unlocks_bundle(target_context),
                detail="AKShare A-share share-unlock route executed",
                route="_fetch_a_share_share_unlocks_bundle",
                memory_scope=target_context.canonical_id,
            ),
        )
        trading_rules_future = submit_with_context(
            executor,
            lambda: runtime_live_support._attempt(
                "akshare",
                lambda: runtime_surface._fetch_a_share_trading_rules_bundle(target_context),
                detail="AKShare A-share trading-rules route executed",
                route="_fetch_a_share_trading_rules_bundle",
                memory_scope=target_context.canonical_id,
            ),
        )

        actions, actions_attempt = actions_future.result()
        earnings_calendar, earnings_attempt = earnings_future.result()
        notice_bundle, notice_attempt = notice_future.result()
        share_unlocks_bundle, share_unlocks_attempt = share_unlocks_future.result()
        trading_rules, trading_rules_attempt = trading_rules_future.result()

    notice_bundle = notice_bundle or {}
    share_unlocks_bundle = share_unlocks_bundle or {}
    trading_rules = trading_rules or {}
    buybacks = notice_bundle.get("buybacks") or []
    other_corporate_actions = notice_bundle.get("other_corporate_actions") or []
    share_unlocks = share_unlocks_bundle.get("events") or []
    trading_rule_sources = ["local_market_rules"] if trading_rules else []
    provider_backed_fields = trading_rules.get("provider_backed_fields") or []
    if provider_backed_fields:
        trading_rule_sources = ["akshare", "local_market_rules"]

    block_coverage = {
        "actions": "available" if actions else "source_gap",
        "buybacks": "available"
        if notice_attempt.outcome in {runtime_live_support.ProviderAttemptOutcome.AVAILABLE, runtime_live_support.ProviderAttemptOutcome.INSUFFICIENT}
        else "source_gap",
        "share_unlocks": "available"
        if share_unlocks_attempt.outcome in {runtime_live_support.ProviderAttemptOutcome.AVAILABLE, runtime_live_support.ProviderAttemptOutcome.INSUFFICIENT}
        else "source_gap",
        "other_corporate_actions": "available"
        if notice_attempt.outcome in {runtime_live_support.ProviderAttemptOutcome.AVAILABLE, runtime_live_support.ProviderAttemptOutcome.INSUFFICIENT}
        else "source_gap",
        "earnings_calendar": "available" if earnings_calendar else "source_gap",
        "trading_rules": "available" if trading_rules else "source_gap",
    }
    derived_metrics = {
        "next_report_date": (earnings_calendar or {}).get("next_disclosure_date"),
        "block_coverage": block_coverage,
        "block_sources": {
            "actions": ["akshare"] if actions else [],
            "buybacks": ["akshare"] if block_coverage["buybacks"] == "available" else [],
            "share_unlocks": ["akshare"] if block_coverage["share_unlocks"] == "available" else [],
            "other_corporate_actions": ["akshare"] if block_coverage["other_corporate_actions"] == "available" else [],
            "earnings_calendar": ["akshare"] if earnings_calendar else [],
            "trading_rules": trading_rule_sources,
        },
        "fallback_used": False,
        "provider_governance": {"akshare": provider_governance_details("akshare")},
        "notice_window": notice_bundle.get("notice_window"),
    }
    derived_metrics = {key: value for key, value in derived_metrics.items() if value is not None}

    has_provider_payload = any(
        block_coverage[block] == "available"
        for block in ("actions", "buybacks", "share_unlocks", "other_corporate_actions", "earnings_calendar", "trading_rules")
    )
    return runtime_live_support.D12RuntimePayload(
        actions=actions or [],
        buybacks=buybacks,
        share_unlocks=share_unlocks,
        other_corporate_actions=other_corporate_actions,
        earnings_calendar=earnings_calendar or {},
        contract_specs={},
        rolling_schedule={},
        delivery_rules={},
        trading_rules=trading_rules,
        derived_metrics=derived_metrics,
        provider_attempts=[
            actions_attempt,
            earnings_attempt,
            notice_attempt,
            share_unlocks_attempt,
            trading_rules_attempt,
        ],
        source_providers=["akshare"] if has_provider_payload else [],
    )

def execute_d12_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
    from finance_data_collector.enums import RuntimeMode

    payload = fetch_a_share_d12_runtime_payload(context.target_context)
    artifact = build_d12(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        actions=payload.actions,
        buybacks=payload.buybacks,
        share_unlocks=payload.share_unlocks,
        other_corporate_actions=payload.other_corporate_actions,
        earnings_calendar=payload.earnings_calendar,
        trading_rules=payload.trading_rules,
        derived_metrics=payload.derived_metrics,
        source_providers=payload.source_providers,
    )
    return DimensionOwnerResult(
        artifact=artifact,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(payload.source_providers),
            provider_attempts=list(payload.provider_attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )

