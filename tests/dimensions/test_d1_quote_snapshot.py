from __future__ import annotations

from datetime import datetime, timezone

import pytest

from finance_data_collector.dimensions.d1_quote_snapshot import D1_PUBLIC_ADAPTER, build_d1
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext


@pytest.fixture
def as_of() -> datetime:
    return datetime(2026, 4, 27, 9, 30, tzinfo=timezone.utc)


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


def test_d1_builder_emits_v3_schema_and_drops_legacy_surfaces(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "quote": {
                "last_price": 1668.0,
                "prev_close": 1650.0,
                "open": 1652.0,
                "high": 1672.0,
                "low": 1648.0,
                "change_amount": 18.0,
                "change_pct": 1.09,
                "volume_shares": 123456,
                "turnover_amount": 987654321.0,
                "quote_timestamp": "2026-04-27T09:30:00+00:00",
                "trade_date": "2026-04-27",
                "currency": "CNY",
                "pct_change": 999,
                "amount": 111,
            },
            "orderbook_lite": {
                "bids": [{"level": 1, "price": 1667.8, "volume_shares": 1000}],
                "asks": [{"level": 1, "price": 1668.2, "volume_shares": 1200}],
                "best_bid": 1667.8,
                "best_ask": 1668.2,
            },
            "trading_status": {
                "is_halted": False,
                "tradable": True,
                "limit_state": "normal",
            },
            "quote_snapshot": {"last_price": 1.0},
            "trading_session": {"phase": "legacy"},
        },
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert set(artifact.data) == {"quote", "orderbook_lite", "trading_status"}
    assert artifact.data["quote"]["last_price"] == 1668.0
    assert artifact.data["quote"]["change_pct"] == 1.09
    assert artifact.data["quote"]["turnover_amount"] == 987654321.0
    assert artifact.data["quote"]["volume_shares"] == 123456
    assert "pct_change" not in artifact.data["quote"]
    assert "amount" not in artifact.data["quote"]
    assert "quote_snapshot" not in artifact.data
    assert "trading_session" not in artifact.data
    assert artifact.data["orderbook_lite"]["best_bid"] == 1667.8
    assert artifact.data["trading_status"]["limit_state"] == "normal"


def test_d1_builder_rejects_legacy_flat_quote_surface(fake_a_share_equity: TargetContext, as_of: datetime):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        snapshot={
            "last_price": 1668.0,
            "pct_change": 1.2,
            "volume": 123456,
            "amount": 999999.0,
            "provider_observed_at": "2026-04-27T09:30:00+00:00",
        },
    )

    assert artifact.coverage_status is CoverageStatus.SOURCE_GAP
    assert artifact.data == {"quote": {}, "orderbook_lite": {}, "trading_status": {}}
    assert artifact.state.missing_reasons == ["frozen D1 quote route did not return usable V3 quote fields"]


def test_d1_public_adapter_route_truth_stays_on_akshare():
    assert D1_PUBLIC_ADAPTER.dimension_id == "D1"
    assert D1_PUBLIC_ADAPTER.provider_id == "akshare"
    assert D1_PUBLIC_ADAPTER.route_name == "quote_snapshot"
