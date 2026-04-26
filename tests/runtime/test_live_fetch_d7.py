from __future__ import annotations

from datetime import datetime, timezone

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
    monkeypatch.setattr(live_fetch, "_fetch_a_share_northbound", lambda _: {"holding_value": 12000000000})
    monkeypatch.setattr(live_fetch, "_fetch_a_share_margin", lambda _: {"financing_balance": 2800000000})
    monkeypatch.setattr(
        live_fetch,
        "_fetch_a_share_dragon_tiger",
        lambda _: ([{"trade_date": "2026-04-17", "net_buy": 95000000}], {"trading_seats": [{"seat_name": "机构专用"}]}),
    )
    monkeypatch.setattr(live_fetch, "_fetch_a_share_shareholder_changes", lambda _: [{"holder_name": "Test Holder"}])
    monkeypatch.setattr(live_fetch, "_fetch_a_share_pledge", lambda _: {"pledged_ratio": 0.0})

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.southbound == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }
    assert payload.derived_metrics["populated_block_count"] == 7
    assert payload.derived_metrics["expected_block_count"] == 7
    assert payload.derived_metrics["provider_backed_block_count"] == 6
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
