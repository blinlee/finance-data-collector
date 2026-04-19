from __future__ import annotations

from datetime import datetime, timezone

import pytest

from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.dimensions.d5_industry_board_concept import build_d5
from finance_data_collector.dimensions.d6_fund_flow import build_d6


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


@pytest.fixture
def fake_etf_target() -> TargetContext:
    return TargetContext(
        canonical_id="fund.cn_a.510300",
        symbol="SH510300",
        display_name="CSI 300 ETF",
        asset_type=AssetType.FUND,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


def test_d5_builder_retains_context_blocks_and_peer_metrics(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d5(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        context={
            "industry": {"level_1": "Food & Beverage", "level_2": "Liquor"},
            "board": {"name": "SSE Main Board"},
            "concepts": ["Consumer upgrade", "Northbound favorites"],
            "peers": [
                {"symbol": "SZ000858", "display_name": "Wuliangye"},
                {"symbol": "SH600809", "display_name": "Shanxi Fenjiu"},
            ],
        },
        derived_metrics={"peer_count": 2},
    )

    assert artifact.metadata.dimension_id == "D5"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["industry"]["level_2"] == "Liquor"
    assert artifact.data["concepts"][0] == "Consumer upgrade"
    assert artifact.derived_metrics["peer_count"] == 2


def test_d6_index_target_is_not_applicable(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d6(fake_index_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.metadata.dimension_id == "D6"
    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.missing_reasons == ["fund flow semantics do not apply to index targets in P1"]
    assert artifact.data["flow_snapshot"] == {}
    assert artifact.sources[0].provider_id == "akshare"


def test_d6_hk_equity_without_strong_public_route_returns_source_gap(
    fake_hk_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d6(fake_hk_equity, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fund flow route did not return usable data"]
    assert "weaker_public_route" in artifact.state.uncertainty_flags
    assert artifact.data["flow_snapshot"] == {}
    assert artifact.fallback is None


def test_d6_etf_gap_preserves_governance_gated_fallback_context(fake_etf_target: TargetContext, as_of: datetime):
    artifact = build_d6(fake_etf_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public fund flow route did not return usable data"]
    assert artifact.fallback is not None
    assert artifact.fallback.fallback_provider == "jin10_etf_flows"
    assert artifact.fallback.fallback_allowed is False
    assert "gated_fallback_withheld" in artifact.state.uncertainty_flags


def test_d6_a_share_equity_payload_returns_available_artifact(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d6(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        flow_snapshot={"main_force_net_inflow": 98000000, "super_large_order_ratio": 0.18},
        period_flows={"5d": 123000000, "20d": 654000000},
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["flow_snapshot"]["main_force_net_inflow"] == 98000000
    assert artifact.data["period_flows"]["20d"] == 654000000
    assert artifact.data["participant_breakdown"] == {}
