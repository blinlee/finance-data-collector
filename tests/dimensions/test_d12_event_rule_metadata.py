from __future__ import annotations

import json
from datetime import datetime

import pytest

from finance_data_collector.dimensions.d12_event_rule_metadata import D12_PUBLIC_ADAPTER, build_d12, build_d12_from_public
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


def test_d12_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d12_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        actions=[{"action_type": "dividend", "announcement_date": "2026-04-17", "description": "10派279.93元(含税)"}],
        earnings_calendar={"last_report_period": "2025-12-31", "next_report_period": "2026-03-31"},
        trading_rules={"lot_size": 100, "price_limit_pct": 0.1},
        source_providers=["akshare"],
    )

    assert D12_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D12_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D12_PUBLIC_ADAPTER.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API
    assert artifact.coverage_status is CoverageStatus.PARTIAL


def test_d12_equity_uses_rule_metadata_only_shape_and_partial_real_payload(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d12(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        actions=[{"action_type": "dividend", "announcement_date": "2026-04-17", "description": "10派279.93元(含税)"}],
        earnings_calendar={
            "last_report_period": "2025-12-31",
            "last_disclosure_date": "2026-04-17",
            "next_report_period": "2026-03-31",
            "next_disclosure_date": "2026-04-25",
        },
        trading_rules={"lot_size": 100, "price_limit_pct": 0.1},
        derived_metrics={"next_report_date": "2026-04-25"},
        source_providers=["akshare"],
    )

    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert artifact.data["actions"][0]["action_type"] == "dividend"
    assert artifact.data["earnings_calendar"]["next_disclosure_date"] == "2026-04-25"
    assert artifact.data["trading_rules"]["lot_size"] == 100
    assert artifact.data["trading_rules"]["price_limit_pct"] == 0.1
    assert set(artifact.data) == {"actions", "earnings_calendar", "trading_rules"}
    assert artifact.derived_metrics["next_report_date"] == "2026-04-25"
    assert "price_limit_pct" not in artifact.derived_metrics
    assert "missing_block:buybacks" in artifact.state.missing_reasons
    assert "missing_block:share_unlocks" in artifact.state.missing_reasons
    assert "missing_block:other_corporate_actions" in artifact.state.missing_reasons


def test_d12_normalizes_nat_dates_and_earnings_status_semantics(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d12(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        earnings_calendar={
            "last_report_period": "2025-12-31",
            "last_disclosure_date": "NaT",
            "next_report_period": "2026-03-31",
            "next_disclosure_date": "2026-04-25",
            "schedule": [
                {
                    "report_period": "2026-03-31",
                    "scheduled_disclosure_date": "2026-04-25",
                    "actual_disclosure_date": "NaT",
                    "final_disclosure_date": "NaT",
                    "status": "disclosed",
                },
                {
                    "report_period": "2025-12-31",
                    "scheduled_disclosure_date": "2026-03-31",
                    "actual_disclosure_date": "2026-03-28",
                    "status": "scheduled",
                },
            ],
        },
        source_providers=["akshare"],
    )

    payload = artifact.model_dump(mode="json")
    serialized = json.dumps(payload, ensure_ascii=False)

    assert "NaT" not in serialized
    assert "last_disclosure_date" not in artifact.data["earnings_calendar"]

    schedule = artifact.data["earnings_calendar"]["schedule"]
    assert schedule[0] == {
        "report_period": "2026-03-31",
        "scheduled_disclosure_date": "2026-04-25",
        "final_disclosure_date": "2026-04-25",
        "status": "scheduled",
    }
    assert schedule[1]["actual_disclosure_date"] == "2026-03-28"
    assert schedule[1]["final_disclosure_date"] == "2026-03-28"
    assert schedule[1]["status"] == "disclosed"


def test_d12_equity_trading_rules_only_does_not_claim_provider_backed_coverage(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d12(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        trading_rules={"lot_size": 100, "price_limit_pct": 0.1},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public event/rule metadata route did not return usable data"]
    assert artifact.data == {
        "actions": [],
        "earnings_calendar": {},
        "trading_rules": {"lot_size": 100, "price_limit_pct": 0.1},
    }


def test_d12_futures_contract_scaffolds_no_longer_count_as_d12_payload(as_of: datetime):
    futures_target = TargetContext(
        canonical_id="futures.cn.IF2606",
        symbol="IF2606",
        display_name="CSI 300 Index Futures",
        asset_type=AssetType.FUTURES,
        market=Market.COMMODITY_FUTURES,
        exchange="CFFEX",
        currency="CNY",
        timezone="Asia/Shanghai",
    )

    artifact = build_d12(
        futures_target,
        run_id="run_demo_001",
        as_of=as_of,
        contract_specs={"contract_multiplier": 300, "price_tick": 0.2, "delivery_month": "2026-06"},
        rolling_schedule={"main_contract_switch_date": "2026-05-15", "next_main_contract": "IF2607"},
        delivery_rules={"delivery_mode": "cash_settlement", "last_delivery_date": "2026-06-19"},
        trading_rules={"price_limit_pct": 0.1},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {
        "actions": [],
        "earnings_calendar": {},
        "trading_rules": {"price_limit_pct": 0.1},
    }
    assert artifact.state.missing_reasons == ["public event/rule metadata route did not return usable data"]


@pytest.mark.parametrize(
    "payload",
    [
        {"earnings_calendar": {"status": "temporarily unavailable"}},
        {"trading_rules": {"note": "temporarily unavailable"}},
        {
            "actions": [{"action_type": "Representative event metadata", "description": "sample/demo rule metadata"}],
            "earnings_calendar": {"status": "temporarily unavailable"},
        },
    ],
)
def test_d12_meta_only_or_representative_payloads_degrade_to_honest_source_gap(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    payload: dict[str, object],
):
    artifact = build_d12(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public event/rule metadata route did not return usable data"]
    assert artifact.data["actions"] == []
    assert artifact.data["earnings_calendar"] == {}


@pytest.mark.parametrize(
    ("payload", "missing_active_leg"),
    [
        (
            {"actions": [{"action_type": "dividend", "announcement_date": "2026-04-17"}]},
            "missing_block:earnings_calendar",
        ),
        (
            {"earnings_calendar": {"next_report_period": "2026-03-31", "next_disclosure_date": "2026-04-25"}},
            "missing_block:actions",
        ),
    ],
)
def test_d12_partial_payloads_keep_missing_active_leg_reasons_explicit(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
    payload: dict[str, object],
    missing_active_leg: str,
):
    artifact = build_d12(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        **payload,
    )

    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert missing_active_leg in artifact.state.missing_reasons
    assert "missing_block:buybacks" in artifact.state.missing_reasons
    assert "missing_block:share_unlocks" in artifact.state.missing_reasons
    assert "missing_block:other_corporate_actions" in artifact.state.missing_reasons
    assert "missing_block:trading_rules" in artifact.state.missing_reasons
