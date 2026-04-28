from __future__ import annotations

from datetime import datetime, timezone
from time import perf_counter, sleep

import pandas as pd
import pytest

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch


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


def test_fetch_a_share_d7_runtime_payload_adds_southbound_governance_boundary(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(live_fetch, "_fetch_a_share_northbound", lambda _: {"applicable": True, "holding_value": 12000000000})
    monkeypatch.setattr(live_fetch, "_fetch_a_share_margin", lambda _: {"financing_balance": 2800000000, "securities_lending_change_1d": -1000000})
    monkeypatch.setattr(
        live_fetch,
        "_fetch_a_share_dragon_tiger",
        lambda _: ([{"trade_date": "2026-04-17", "net_buy": 95000000}], {"free_float_shares": 987654321}),
    )
    monkeypatch.setattr(live_fetch, "_fetch_a_share_shareholder_changes", lambda _: (_ for _ in ()).throw(AssertionError("shareholder_changes should stay off sync path")))
    monkeypatch.setattr(live_fetch, "_fetch_a_share_pledge", lambda _: {"pledged_share_pct_of_total": 0.0})
    monkeypatch.setattr(live_fetch, "_fetch_a_share_structure_meta", lambda _: (_ for _ in ()).throw(AssertionError("structure_meta should stay off sync path")))

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.southbound == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert payload.shareholder_changes == []
    assert payload.seat_or_structure_meta == {}
    assert payload.derived_metrics["populated_block_count"] == 5
    assert payload.derived_metrics["expected_block_count"] == 7
    assert payload.derived_metrics["provider_backed_block_count"] == 4
    assert payload.derived_metrics["path_governance"] == {
        "sync_path": "available",
        "enrich_path": "not_attempted",
    }
    assert payload.derived_metrics["delivery_governance"]["coverage_status_mapping"] == {
        "internal_partial": "source_gap",
    }
    assert payload.derived_metrics["delivery_governance"]["block_delivery"]["shareholder_changes"]["enrich_pending"] is True
    assert payload.derived_metrics["delivery_governance"]["block_delivery"]["seat_or_structure_meta"]["enrich_pending"] is True
    assert payload.source_providers == ["akshare"]


def test_fetch_a_share_d7_runtime_payload_keeps_cn_a_fund_southbound_boundary_honest(
    fake_etf_target: TargetContext,
) -> None:
    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_etf_target)

    assert payload.southbound == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert payload.provider_attempts == []
    assert payload.source_providers == []


def test_fetch_a_share_pledge_returns_empty_payload_when_current_queries_find_no_live_record(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame()

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_pledge_ratio_em(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_candidate_trade_dates", lambda lookback_days=10: ["20260422", "20260421"])
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(live_fetch, "_mx_api_key", lambda: "test-key")

    payload = live_fetch._fetch_a_share_pledge(fake_a_share_equity)

    assert payload == {}


def test_fetch_a_share_structure_meta_uses_dedicated_structure_routes(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_individual_info_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame([{"item": "流通股", "value": 987654321}])

        @staticmethod
        def stock_main_stock_holder(stock: str) -> pd.DataFrame:
            assert stock == "600519"
            return pd.DataFrame([{"股东名称": "机构专用", "持股比例": 1.23}])

        @staticmethod
        def stock_restricted_release_queue_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame([{"股票代码": "600519", "限售解禁日期": "2026-05-01", "解禁数量": 12345}])

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)

    payload = live_fetch._fetch_a_share_structure_meta(fake_a_share_equity)

    assert payload["free_float_shares"] == 987654321
    assert payload["top10_shareholders"] == [{"holder_name": "机构专用", "holding_pct": pytest.approx(0.0123)}]
    assert payload["restricted_unlock_calendar"] == [{"unlock_date": "2026-05-01", "unlock_shares": 12345}]
    assert payload["provider_variant"] == "akshare_structure_routes"


def test_fetch_a_share_d7_runtime_payload_parallelizes_sync_blocks(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    def sleepy(result):
        def _inner(_target):
            sleep(0.15)
            return result
        return _inner

    monkeypatch.setattr(live_fetch, "_fetch_a_share_northbound", sleepy({"holding_value": 1}))
    monkeypatch.setattr(live_fetch, "_fetch_a_share_margin", sleepy({"financing_balance": 2}))
    monkeypatch.setattr(live_fetch, "_fetch_a_share_dragon_tiger", sleepy(([{"trade_date": "2026-04-17"}], {})))
    monkeypatch.setattr(live_fetch, "_fetch_a_share_pledge", sleepy({"pledged_share_pct_of_total": 0.0}))
    monkeypatch.setattr(live_fetch, "_fetch_a_share_shareholder_changes", lambda _: (_ for _ in ()).throw(AssertionError("shareholder route should not run in sync path")))
    monkeypatch.setattr(live_fetch, "_fetch_a_share_structure_meta", lambda _: (_ for _ in ()).throw(AssertionError("structure route should not run in sync path")))

    started = perf_counter()
    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)
    elapsed = perf_counter() - started

    assert elapsed < 0.35
    assert payload.derived_metrics["provider_backed_block_count"] == 4
    assert [attempt.outcome.value for attempt in payload.provider_attempts] == [
        "available",
        "available",
        "available",
        "not_attempted",
        "available",
        "not_attempted",
    ]


def test_fetch_d7_runtime_payload_surfaces_hk_southbound_deferred_shell() -> None:
    hk_target = TargetContext(
        canonical_id="equity.hk.00700",
        symbol="00700.HK",
        display_name="Tencent Holdings",
        asset_type=AssetType.EQUITY,
        market=Market.HK,
        exchange="HK",
        currency="HKD",
        timezone="Asia/Hong_Kong",
    )

    payload = live_fetch.fetch_a_share_d7_runtime_payload(hk_target)

    assert payload.southbound == {
        "applicable": True,
        "status": "deferred_runtime",
        "reason": "southbound holdings remain in scope for Hong Kong targets, but the live route is not rebuilt in the current phase",
        "current_target_market": "hk",
    }
    assert payload.provider_attempts == []
    assert payload.source_providers == []
