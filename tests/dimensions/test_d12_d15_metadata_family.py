from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from finance_data_collector.dimensions.d12_event_rule_metadata import (
    D12_PUBLIC_ADAPTER,
    build_d12,
    build_d12_from_public,
)
from finance_data_collector.dimensions.d14_index_benchmark import (
    D14_PUBLIC_ADAPTER,
    build_d14,
    build_d14_from_public,
)
from finance_data_collector.dimensions.d15_convertible_linkage import (
    D15_PUBLIC_ADAPTER,
    build_d15,
    build_d15_from_public,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass


@pytest.fixture
def as_of() -> datetime:
    return datetime(2026, 4, 19, 9, 30, tzinfo=timezone.utc)


@pytest.fixture
def fake_a_share_equity() -> TargetContext:
    return TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type=AssetType.EQUITY,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


@pytest.fixture
def fake_convertible_mapping_target(fake_a_share_equity: TargetContext) -> TargetContext:
    return fake_a_share_equity


@pytest.fixture
def fake_a_share_equity_without_cbond(fake_a_share_equity: TargetContext) -> TargetContext:
    return fake_a_share_equity.model_copy(update={"canonical_id": "equity.cn_a.000001", "symbol": "SZ000001", "display_name": "Ping An Bank"})


@pytest.fixture
def fake_hk_equity() -> TargetContext:
    return TargetContext(
        canonical_id="equity.hk.00700",
        symbol="00700.HK",
        display_name="Tencent Holdings",
        asset_type=AssetType.EQUITY,
        market=Market.HK,
        exchange="HK",
        currency="HKD",
        timezone="Asia/Hong_Kong",
    )


@pytest.fixture
def fake_index_target() -> TargetContext:
    return TargetContext(
        canonical_id="index.cn_a.000300",
        symbol="SH000300",
        display_name="CSI 300",
        asset_type=AssetType.INDEX,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


def test_d12_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d12_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        actions=[{"action_type": "dividend", "announcement_date": "2026-04-17", "description": "10派279.93元(含税)"}],
        earnings_calendar={"last_report_period": "2025-12-31", "next_report_period": "2026-03-31"},
        trading_rules={"lot_size": 100},
        source_providers=["akshare"],
    )

    assert D12_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D12_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D12_PUBLIC_ADAPTER.provider_id
    assert artifact.sources[0].role is ProviderRole.PRIMARY
    assert artifact.sources[0].activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert artifact.sources[0].provenance is ProvenanceClass.PUBLIC_API
    assert artifact.coverage_status is CoverageStatus.AVAILABLE


def test_d12_equity_uses_frozen_stock_shape_and_real_payload(fake_a_share_equity: TargetContext, as_of: datetime):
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
        trading_rules={"lot_size": 100},
        derived_metrics={"price_limit_pct": 0.1, "next_report_date": "2026-04-25"},
        source_providers=["akshare"],
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["actions"][0]["action_type"] == "dividend"
    assert artifact.data["earnings_calendar"]["next_disclosure_date"] == "2026-04-25"
    assert artifact.data["contract_specs"] == {
        "contract_multiplier": None,
        "price_tick": None,
        "delivery_month": None,
    }
    assert artifact.data["rolling_schedule"] == {
        "main_contract_switch_date": None,
        "next_main_contract": None,
    }
    assert artifact.data["delivery_rules"] == {"delivery_mode": None, "last_delivery_date": None}
    assert artifact.data["trading_rules"]["lot_size"] == 100
    assert artifact.derived_metrics["price_limit_pct"] == 0.1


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
        trading_rules={"lot_size": 100},
        derived_metrics={"price_limit_pct": 0.1},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public event/rule metadata route did not return usable data"]
    assert artifact.data == {
        "actions": [],
        "earnings_calendar": {},
        "contract_specs": {"contract_multiplier": None, "price_tick": None, "delivery_month": None},
        "rolling_schedule": {"main_contract_switch_date": None, "next_main_contract": None},
        "delivery_rules": {"delivery_mode": None, "last_delivery_date": None},
        "trading_rules": {"lot_size": 100},
    }


def test_d12_futures_target_can_retain_futures_rule_metadata(as_of: datetime):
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

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["contract_specs"]["contract_multiplier"] == 300
    assert artifact.data["rolling_schedule"]["next_main_contract"] == "IF2607"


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


def test_d14_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d14_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        benchmark_snapshot={"benchmark_symbol": "SH000300"},
    )

    assert D14_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D14_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D14_PUBLIC_ADAPTER.provider_id


def test_d14_keeps_internal_benchmark_and_breadth_blocks(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d14(
        fake_index_target,
        run_id="run_demo_001",
        as_of=as_of,
        benchmark_snapshot={"benchmark_symbol": "SH000300", "relative_return_20d": 0.02},
        breadth_snapshot={"advancers": 2800, "decliners": 1700},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["target_market"] == "cn_a"
    assert artifact.data["benchmark_snapshot"]["benchmark_symbol"] == "SH000300"
    assert artifact.data["breadth_snapshot"]["advancers"] == 2800


def test_d15_public_adapter_stub_is_explicit(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d15_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        convertible_mapping={"bond_symbol": "SH110059"},
        linkage_snapshot={"conversion_premium": 0.18},
    )

    assert D15_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D15_PUBLIC_ADAPTER.dimension_id == artifact.metadata.dimension_id
    assert artifact.sources[0].provider_id == D15_PUBLIC_ADAPTER.provider_id


def test_d15_without_mapping_for_cn_a_equity_is_not_applicable(
    fake_a_share_equity_without_cbond: TargetContext,
    as_of: datetime,
):
    artifact = build_d15(fake_a_share_equity_without_cbond, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.uncertainty_flags == []
    assert artifact.sources == []
    assert artifact.data == {
        "convertible_mapping": {},
        "linkage_snapshot": {},
        "arbitrage_context": {},
    }


def test_d15_with_mapping_but_missing_payload_is_source_gap(
    fake_convertible_mapping_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d15(
        fake_convertible_mapping_target,
        run_id="run_demo_001",
        as_of=as_of,
        convertible_mapping={"bond_code": "110000", "bond_symbol": "SH110059", "bond_name": "茅台转债"},
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public convertible linkage route did not return usable data"]
    assert artifact.data["convertible_mapping"]["bond_code"] == "110000"
    assert artifact.data["linkage_snapshot"] == {}


@pytest.mark.parametrize("target_name", ["fake_hk_equity", "fake_index_target"])
def test_d15_nonmatching_targets_are_not_applicable(
    request: pytest.FixtureRequest,
    as_of: datetime,
    target_name: str,
):
    target = request.getfixturevalue(target_name)
    artifact = build_d15(target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
