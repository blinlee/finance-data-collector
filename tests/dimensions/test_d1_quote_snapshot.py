from datetime import datetime

from finance_data_collector.dimensions import d1_quote_snapshot as dimension_module
from finance_data_collector.dimensions.d1_quote_snapshot import (
    D1_PUBLIC_ADAPTER,
    build_d1,
    build_d1_from_public,
    fetch_d1_runtime_payload,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch as runtime_live_fetch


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
    "market_status": "trading",
    "session_phase": "continuous_auction",
    "is_halted": False,
    "tradable": True,
    "limit_state": "normal",
}
FULL_META = {
    "provider_observed_at": "2026-04-27T08:30:00+08:00",
    "quote_source_family": "akshare.stock_bid_ask_em",
    "orderbook_lite_source_family": "akshare.stock_bid_ask_em",
    "trading_status_source_family": "akshare.stock_bid_ask_em+stock_tfp_em",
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
        trading_status={"market_status": "closed", "tradable": False},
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


def test_d1_dimension_owned_runtime_entrypoint_preserves_fetch_contract(
    monkeypatch,
    fake_a_share_equity: TargetContext,
):
    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()
    monkeypatch.setattr(dimension_module, "_now_iso", lambda: "2026-04-27T09:35:00+08:00")
    monkeypatch.setattr(dimension_module, "_resolve_cn_a_snapshot_trade_date", lambda _: "2026-04-27")
    monkeypatch.setattr(dimension_module, "_fetch_xq_individual_snapshot", lambda _: {"货币": "CNY"})
    monkeypatch.setattr(
        dimension_module,
        "_fetch_akshare_bid_ask_snapshot",
        lambda _: {
            "最新": 1688.0,
            "涨跌额": 15.7,
            "涨跌幅": 0.939,
            "总手": 35201.8,
            "金额": 5943000000.0,
            "买一": 1687.9,
            "买一量": 32,
            "卖一": 1688.1,
            "卖一量": 21,
        },
    )
    monkeypatch.setattr(dimension_module, "_fetch_cn_a_halt_rows", lambda _: [])

    payload = fetch_d1_runtime_payload(fake_a_share_equity)

    assert payload.quote["last_price"] == 1688.0
    assert payload.orderbook_lite["best_bid"] == 1687.9
    assert payload.orderbook_lite["best_ask"] == 1688.1
    assert payload.trading_status["market_status"] == "trading"
    assert payload.meta["quote_source_family"] == "akshare.stock_bid_ask_em"
    assert payload.source_providers == ["akshare"]
    assert [attempt.provider for attempt in payload.provider_attempts] == ["akshare", "akshare"]
    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()


def test_d1_runtime_entry_keeps_resolved_cn_a_trade_date_on_non_trading_day_fallback(
    monkeypatch,
    fake_a_share_equity: TargetContext,
):
    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()
    monkeypatch.setattr(dimension_module, "_now_iso", lambda: "2026-05-02T11:05:00+08:00")
    monkeypatch.setattr(dimension_module, "_resolve_cn_a_snapshot_trade_date", lambda _: "2026-04-30")
    monkeypatch.setattr(dimension_module, "_fetch_xq_individual_snapshot", lambda _: {})
    monkeypatch.setattr(
        dimension_module,
        "_fetch_akshare_bid_ask_snapshot",
        lambda _symbol: (_ for _ in ()).throw(RuntimeError("akshare boom")),
    )
    monkeypatch.setattr(
        dimension_module,
        "_fetch_eastmoney_quote",
        lambda _target_context: {
            "f43": 140117,
            "f44": 140975,
            "f45": 140028,
            "f46": 140500,
            "f47": 34813,
            "f48": 4881691348.0,
            "f51": 154550,
            "f52": 126450,
            "f60": 140500,
            "f169": -383,
            "f170": -27,
        },
    )
    monkeypatch.setattr(dimension_module, "_fetch_cn_a_halt_rows", lambda _trade_date: [])

    payload = fetch_d1_runtime_payload(fake_a_share_equity)

    assert payload.quote["quote_timestamp"] == "2026-05-02T11:05:00+08:00"
    assert payload.quote["trade_date"] == "2026-04-30"
    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()
