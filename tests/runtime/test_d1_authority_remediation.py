from __future__ import annotations

import pytest

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.registry import resolve_runtime_routes
from finance_data_collector.runtime import live_fetch


@pytest.fixture
def fake_a_share_equity() -> TargetContext:
    return TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type=AssetType.EQUITY,
        market=Market.CN_A,
        exchange="SSE",
        currency="CNY",
        timezone="Asia/Shanghai",
    )


def test_fetch_d1_runtime_payload_uses_single_target_live_fallbacks(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    live_fetch._ROUTE_FAILURE_MEMORY.clear()
    monkeypatch.setattr(live_fetch, "_now_iso", lambda: "2026-04-29T15:05:00+08:00")
    monkeypatch.setattr(live_fetch, "_resolve_cn_a_snapshot_trade_date", lambda _: "2026-04-29")
    monkeypatch.setattr(live_fetch, "_fetch_xq_individual_snapshot", lambda _: {})

    def fail_bid_ask(_symbol: str):
        raise RuntimeError("akshare down")

    monkeypatch.setattr(live_fetch, "_fetch_akshare_bid_ask_snapshot", fail_bid_ask)
    monkeypatch.setattr(
        live_fetch,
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
    monkeypatch.setattr(
        live_fetch,
        "_fetch_tencent_quote",
        lambda _symbol: {
            "last_price": 1401.17,
            "prev_close": 1405.0,
            "open": 1405.0,
            "high": 1409.75,
            "low": 1400.28,
            "change_amount": -3.83,
            "pct_change": -0.27,
            "volume": 3481300,
            "timestamp": "20260429150500",
            "limit_up": 1545.50,
            "limit_down": 1264.50,
            "currency": "CNY",
            "bids": [{"level": 1, "price": 1401.17, "volume_shares": 4200}],
            "asks": [{"level": 1, "price": 1401.18, "volume_shares": 700}],
            "best_bid": 1401.17,
            "best_ask": 1401.18,
        },
    )
    monkeypatch.setattr(live_fetch, "_fetch_cn_a_halt_rows", lambda _trade_date: [])

    payload = live_fetch.fetch_d1_runtime_payload(fake_a_share_equity)

    assert payload.quote["last_price"] == pytest.approx(1401.17)
    assert payload.quote["currency"] == "CNY"
    assert payload.orderbook_lite["best_bid"] == pytest.approx(1401.17)
    assert payload.orderbook_lite["best_ask"] == pytest.approx(1401.18)
    assert payload.trading_status == {
        "market_status": "closed",
        "session_phase": "closed",
        "is_halted": False,
        "tradable": False,
        "limit_state": "normal",
    }
    assert payload.meta == {
        "provider_observed_at": "2026-04-29T15:05:00+08:00",
        "quote_source_family": "eastmoney.push2delay.stock.get",
        "orderbook_lite_source_family": "tencent.qt.gtimg.cn",
        "trading_status_source_family": "eastmoney.push2delay.stock.get+stock_tfp_em",
    }
    assert payload.source_providers == ["eastmoney_public", "tencent_quote"]
    assert [attempt.provider for attempt in payload.provider_attempts] == ["akshare", "eastmoney_public", "tencent_quote", "akshare"]
    assert [attempt.outcome for attempt in payload.provider_attempts] == ["runtime_failed", "available", "available", "available"]
    live_fetch._ROUTE_FAILURE_MEMORY.clear()


def test_d1_runtime_routes_include_single_target_live_fallbacks() -> None:
    routes = resolve_runtime_routes("D1", "a_share_equity")

    assert [route.provider for route in routes] == ["akshare", "eastmoney_public", "tencent_quote"]
