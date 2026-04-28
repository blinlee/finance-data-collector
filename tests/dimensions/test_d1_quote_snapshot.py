from datetime import datetime

from finance_data_collector.dimensions.d1_quote_snapshot import D1_PUBLIC_ADAPTER, build_d1, build_d1_from_public
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext


FULL_QUOTE = {
    "last_price": 123.45,
    "prev_close": 121.0,
    "open": 122.2,
    "high": 124.0,
    "low": 121.8,
    "change_amount": 2.45,
    "change_pct": 2.0248,
    "volume_shares": 123400,
    "turnover_amount": 15239900.0,
    "quote_timestamp": "2026-04-27T08:30:00+08:00",
    "trade_date": "2026-04-24",
    "currency": "CNY",
}
FULL_ORDERBOOK_LITE = {
    "bids": [{"level": 1, "price": 123.44, "volume_shares": 1200}],
    "asks": [{"level": 1, "price": 123.46, "volume_shares": 900}],
    "best_bid": 123.44,
    "best_ask": 123.46,
}
FULL_TRADING_STATUS = {
    "is_halted": False,
    "tradable": True,
    "limit_state": "normal",
}
FULL_META = {
    "provider_observed_at": "2026-04-27T08:30:00+08:00",
    "quote_source_family": "akshare.stock_bid_ask_em",
    "orderbook_lite_source_family": "akshare.stock_bid_ask_em",
    "trading_status_source_family": "akshare.stock_bid_ask_em+stock_tfp_em",
    "quote_capture_policy": "primary_only_no_sync_fallback",
    "quote_capture_state": "captured_from_bid_ask",
}


def test_d1_public_entry_point_rebuilds_v3_surface_and_removes_legacy_shape(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        quote=FULL_QUOTE,
        orderbook_lite=FULL_ORDERBOOK_LITE,
        trading_status=FULL_TRADING_STATUS,
        meta=FULL_META,
        source_providers=["akshare"],
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data == {
        "quote": FULL_QUOTE,
        "orderbook_lite": FULL_ORDERBOOK_LITE,
        "trading_status": FULL_TRADING_STATUS,
        "meta": FULL_META,
    }
    assert artifact.data["quote"]["quote_timestamp"] == artifact.data["meta"]["provider_observed_at"]
    assert "quote_snapshot" not in artifact.data
    assert "trading_session" not in artifact.data
    assert "order_book" not in artifact.data
    assert "turnover_cny" not in artifact.data["quote"]
    assert "turnover_ratio" not in artifact.data["quote"]
    assert [source.provider_id for source in artifact.sources] == ["akshare"]
    assert D1_PUBLIC_ADAPTER.provider_id == "akshare"



def test_d1_builder_marks_partial_when_quote_truth_exists_but_orderbook_lite_is_missing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        quote={"last_price": 123.45, "quote_timestamp": "2026-04-27T09:35:00+08:00"},
        orderbook_lite={},
        trading_status={"tradable": False},
        meta={"provider_observed_at": "2026-04-27T09:35:00+08:00", "quote_source_family": "akshare.stock_bid_ask_em"},
        source_providers=["akshare"],
    )

    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert artifact.data["quote"] == {"last_price": 123.45, "quote_timestamp": "2026-04-27T09:35:00+08:00"}
    assert artifact.data["orderbook_lite"] == {}
    assert artifact.state.missing_reasons == ["missing_block:orderbook_lite"]
    assert "quote_snapshot" not in artifact.data
    assert "order_book" not in artifact.data



def test_d1_builder_preserves_explicit_empty_source_providers(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d1(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        quote={"last_price": 123.45, "quote_timestamp": "2026-04-27T09:35:00+08:00"},
        orderbook_lite={},
        trading_status={},
        meta={},
        source_providers=[],
    )

    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert artifact.sources == []
