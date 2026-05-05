from __future__ import annotations

import json
from datetime import datetime

import pandas as pd
import pytest

from finance_data_collector.dimensions.d12_event_rule_metadata import (
    D12_PUBLIC_ADAPTER,
    build_d12,
    build_d12_from_public,
    fetch_a_share_d12_runtime_payload,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


_D12_AVAILABLE_BLOCK_COVERAGE = {
    "actions": "available",
    "buybacks": "available",
    "share_unlocks": "available",
    "other_corporate_actions": "available",
    "earnings_calendar": "available",
    "trading_rules": "available",
}


_D12_AVAILABLE_BLOCK_SOURCES = {
    "actions": ["akshare"],
    "buybacks": ["akshare"],
    "share_unlocks": ["akshare"],
    "other_corporate_actions": ["akshare"],
    "earnings_calendar": ["akshare"],
    "trading_rules": ["akshare", "local_market_rules"],
}


def test_d12_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d12_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        actions=[{"action_type": "dividend", "announcement_date": "2026-04-17", "description": "10派279.93元(含税)"}],
        buybacks=[{"announcement_date": "2026-04-03", "action_type": "repurchase_progress"}],
        share_unlocks=[],
        other_corporate_actions=[{"announcement_date": "2025-12-30", "action_type": "shareholder_increase"}],
        earnings_calendar={"last_report_period": "2025-12-31", "next_report_period": "2026-03-31"},
        trading_rules={"lot_size": 100, "price_limit_pct": 0.1, "marginable": True, "risk_warning_board": False},
        derived_metrics={"block_coverage": _D12_AVAILABLE_BLOCK_COVERAGE, "block_sources": _D12_AVAILABLE_BLOCK_SOURCES},
        source_providers=["akshare"],
    )

    assert D12_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D12_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D12_PUBLIC_ADAPTER.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API
    assert artifact.coverage_status is CoverageStatus.AVAILABLE


def test_d12_equity_restores_full_block_shape_when_runtime_supplies_block_coverage(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d12(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        actions=[{"action_type": "dividend", "announcement_date": "2026-04-17", "description": "10派279.93元(含税)"}],
        buybacks=[{"announcement_date": "2026-04-03", "action_type": "repurchase_progress"}],
        share_unlocks=[],
        other_corporate_actions=[{"announcement_date": "2025-12-30", "action_type": "shareholder_increase"}],
        earnings_calendar={
            "last_report_period": "2025-12-31",
            "last_disclosure_date": "2026-04-17",
            "next_report_period": "2026-03-31",
            "next_disclosure_date": "2026-04-25",
        },
        trading_rules={
            "lot_size": 100,
            "price_limit_pct": 0.1,
            "marginable": True,
            "short_selling_allowed": True,
            "risk_warning_board": False,
        },
        derived_metrics={
            "next_report_date": "2026-04-25",
            "block_coverage": _D12_AVAILABLE_BLOCK_COVERAGE,
            "block_sources": _D12_AVAILABLE_BLOCK_SOURCES,
        },
        source_providers=["akshare"],
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["actions"][0]["action_type"] == "dividend"
    assert artifact.data["buybacks"][0]["action_type"] == "repurchase_progress"
    assert artifact.data["share_unlocks"] == []
    assert artifact.data["other_corporate_actions"][0]["action_type"] == "shareholder_increase"
    assert artifact.data["earnings_calendar"]["next_disclosure_date"] == "2026-04-25"
    assert artifact.data["trading_rules"]["marginable"] is True
    assert set(artifact.data) == {
        "actions",
        "buybacks",
        "share_unlocks",
        "other_corporate_actions",
        "earnings_calendar",
        "trading_rules",
    }
    assert artifact.derived_metrics["next_report_date"] == "2026-04-25"
    assert artifact.derived_metrics["block_coverage"] == _D12_AVAILABLE_BLOCK_COVERAGE
    assert artifact.derived_metrics["block_sources"] == _D12_AVAILABLE_BLOCK_SOURCES
    assert artifact.derived_metrics["fallback_used"] is False
    assert artifact.derived_metrics["provider_governance"]["akshare"]["provenance"] == ProvenanceClass.PUBLIC_API.value
    assert artifact.state.missing_reasons == []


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
        "buybacks": [],
        "share_unlocks": [],
        "other_corporate_actions": [],
        "earnings_calendar": {},
        "trading_rules": {"lot_size": 100, "price_limit_pct": 0.1},
    }
    assert artifact.derived_metrics["block_coverage"] == {
        "actions": "source_gap",
        "buybacks": "source_gap",
        "share_unlocks": "source_gap",
        "other_corporate_actions": "source_gap",
        "earnings_calendar": "source_gap",
        "trading_rules": "available",
    }
    assert artifact.derived_metrics["block_sources"] == {
        "actions": [],
        "buybacks": [],
        "share_unlocks": [],
        "other_corporate_actions": [],
        "earnings_calendar": [],
        "trading_rules": ["local_market_rules"],
    }
    assert artifact.derived_metrics["provider_governance"]["akshare"]["activation_policy"] == "default_enabled"


def test_d12_trading_rules_skip_empty_holiday_margin_ratio_payload(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    from finance_data_collector.dimensions import d12_event_rule_metadata_runtime as runtime_surface

    class FakeAk:
        @staticmethod
        def stock_margin_ratio_pa(*, symbol: str, date: str):
            assert symbol == "沪市"
            if date == "20260501":
                raise KeyError("None of [Index(['证券代码', '证券简称', '融资比例', '融券比例'], dtype='object')] are in the [columns]")
            return pd.DataFrame(
                [
                    {
                        "证券代码": "600519",
                        "证券简称": "贵州茅台",
                        "融资比例": 1.0,
                        "融券比例": 1.0,
                    }
                ]
            )

    monkeypatch.setattr(runtime_surface, "_akshare_module", lambda: FakeAk())
    monkeypatch.setattr(runtime_surface, "_candidate_trade_dates", lambda lookback_days=None: ["20260501", "20260430"])

    rules = runtime_surface._fetch_a_share_trading_rules_bundle(fake_a_share_equity)

    assert rules["marginable"] is True
    assert rules["short_selling_allowed"] is True
    assert rules["margin_rule_trade_date"] == "2026-04-30"
    assert rules["provider_backed_fields"] == ["marginable", "short_selling_allowed"]



def test_d12_dimension_owned_runtime_entrypoint_preserves_fetch_contract(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    from finance_data_collector.dimensions import d12_event_rule_metadata_runtime as runtime_surface
    from finance_data_collector.runtime.support.governance import reset_runtime_route_failure_memory

    reset_runtime_route_failure_memory()
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_actions",
        lambda _: [{"action_type": "dividend", "effective_date": "2026-04-20"}],
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_earnings_calendar",
        lambda _: {"next_disclosure_date": "2026-04-25", "schedule": [{"report_period": "2026-03-31"}]},
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_notice_corporate_actions_bundle",
        lambda _: {
            "buybacks": [{"announcement_date": "2026-04-03", "action_type": "repurchase_progress"}],
            "other_corporate_actions": [{"announcement_date": "2025-12-30", "action_type": "shareholder_increase"}],
        },
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_share_unlocks_bundle",
        lambda _: {"events": [], "checked_at": "2026-04-29T09:30:00+08:00"},
    )
    monkeypatch.setattr(
        runtime_surface,
        "_fetch_a_share_trading_rules_bundle",
        lambda _: {
            "lot_size": 100,
            "price_limit_pct": 0.1,
            "marginable": True,
            "short_selling_allowed": True,
            "risk_warning_board": False,
            "provider_backed_fields": ["marginable", "short_selling_allowed", "risk_warning_board"],
        },
    )

    payload = fetch_a_share_d12_runtime_payload(fake_a_share_equity)

    assert payload.actions[0]["action_type"] == "dividend"
    assert payload.buybacks[0]["action_type"] == "repurchase_progress"
    assert payload.other_corporate_actions[0]["action_type"] == "shareholder_increase"
    assert payload.share_unlocks == []
    assert payload.earnings_calendar["next_disclosure_date"] == "2026-04-25"
    assert payload.trading_rules["lot_size"] == 100
    assert payload.trading_rules["marginable"] is True
    assert payload.derived_metrics["block_coverage"] == _D12_AVAILABLE_BLOCK_COVERAGE
    assert payload.derived_metrics["block_sources"] == _D12_AVAILABLE_BLOCK_SOURCES
    assert payload.source_providers == ["akshare"]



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
        "buybacks": [],
        "share_unlocks": [],
        "other_corporate_actions": [],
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
            {
                "actions": [{"action_type": "dividend", "announcement_date": "2026-04-17"}],
                "derived_metrics": {
                    "block_coverage": {
                        "actions": "available",
                        "buybacks": "available",
                        "share_unlocks": "available",
                        "other_corporate_actions": "available",
                        "earnings_calendar": "source_gap",
                        "trading_rules": "available",
                    },
                    "block_sources": _D12_AVAILABLE_BLOCK_SOURCES,
                },
            },
            "missing_block:earnings_calendar",
        ),
        (
            {
                "earnings_calendar": {"next_report_period": "2026-03-31", "next_disclosure_date": "2026-04-25"},
                "derived_metrics": {
                    "block_coverage": {
                        "actions": "source_gap",
                        "buybacks": "available",
                        "share_unlocks": "available",
                        "other_corporate_actions": "available",
                        "earnings_calendar": "available",
                        "trading_rules": "available",
                    },
                    "block_sources": _D12_AVAILABLE_BLOCK_SOURCES,
                },
            },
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
