from __future__ import annotations

from datetime import datetime, timezone

import pytest

from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.dimensions.d1_quote_snapshot import build_d1
from finance_data_collector.dimensions.d2_price_window import build_d2
from finance_data_collector.dimensions.d3_fundamentals import build_d3
from finance_data_collector.dimensions.d4_valuation_ratios import build_d4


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


def test_d1_builder_returns_traceable_artifact(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "last_price": 1668.0,
            "open": 1650.0,
            "high": 1678.0,
            "low": 1648.5,
            "volume": 123456,
        },
    )

    assert artifact.metadata.dimension_id == "D1"
    assert artifact.metadata.artifact_id == "D1.quote_snapshot"
    assert artifact.metadata.path == "dimensions/D1_quote_snapshot.json"
    assert artifact.metadata.ref == "dimensions/D1_quote_snapshot.json"
    assert artifact.metadata.run_id == "run_demo_001"
    assert artifact.metadata.target_context.canonical_id == fake_a_share_equity.canonical_id
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.state.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.sources[0].provider_id == "akshare"
    assert artifact.data["quote_snapshot"]["last_price"] == 1668.0


def test_d2_builder_keeps_window_shape_and_derived_metrics_reserve(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=[
            {"date": "2026-04-17", "close": 1660.0, "volume": 1000},
            {"date": "2026-04-18", "close": 1668.0, "volume": 1200},
        ],
        derived_metrics={"pct_change_2d": 0.48, "average_volume_2d": 1100},
    )

    assert artifact.metadata.dimension_id == "D2"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["recent_window"]["bars"][1]["close"] == 1668.0
    assert artifact.data["history_window"]["bars"] == []
    assert artifact.derived_metrics["pct_change_2d"] == 0.48
    assert artifact.sources[0].provider_id == "akshare"


def test_d3_equity_builder_keeps_issuer_basics(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d3(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        basics={
            "listing_board": "Main Board",
            "industry": "Liquor",
            "employees": 35000,
        },
    )

    assert artifact.metadata.dimension_id == "D3"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["profile_type"] == "issuer"
    assert artifact.data["issuer_basics"]["industry"] == "Liquor"
    assert artifact.data["product_basics"] == {}


def test_d3_etf_builder_switches_to_product_basics(fake_etf_target: TargetContext, as_of: datetime):
    artifact = build_d3(
        fake_etf_target,
        run_id="run_demo_001",
        as_of=as_of,
        basics={
            "fund_manager": "ChinaAMC",
            "tracking_index": "CSI 300",
            "aum": 123000000000,
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["profile_type"] == "product"
    assert artifact.data["product_basics"]["tracking_index"] == "CSI 300"
    assert artifact.data["issuer_basics"] == {}


def test_d3_index_target_is_not_applicable(fake_index_target: TargetContext, as_of: datetime):
    artifact = build_d3(fake_index_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.NOT_APPLICABLE
    assert artifact.state.missing_reasons == ["fundamentals semantics do not apply to index targets in P1"]
    assert artifact.data["profile_type"] == "unsupported"


def test_d4_builder_keeps_ratio_payload_for_equity(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d4(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        ratios={"pe_ttm": 28.5, "pb": 10.2, "dividend_yield": 0.015},
    )

    assert artifact.metadata.dimension_id == "D4"
    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data["valuation_basis"] == "issuer_direct"
    assert artifact.data["ratios"]["pe_ttm"] == 28.5
    assert artifact.derived_metrics == {}


def test_d4_index_without_public_ratio_route_is_source_gap_not_not_applicable(
    fake_index_target: TargetContext,
    as_of: datetime,
):
    artifact = build_d4(fake_index_target, run_id="run_demo_001", as_of=as_of)

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.state.missing_reasons == ["public valuation ratio route did not return usable data"]
    assert artifact.data["valuation_basis"] == "index_aggregate_or_proxy"
    assert artifact.data["ratios"] == {}
