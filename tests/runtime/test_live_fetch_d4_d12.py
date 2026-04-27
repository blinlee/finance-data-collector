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


def test_fetch_a_share_earnings_calendar_treats_nat_actual_as_missing(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_report_disclosure(market: str, period: str) -> pd.DataFrame:
            assert market == "沪深京"
            if period == "2026一季":
                return pd.DataFrame(
                    [
                        {
                            "股票代码": "600519",
                            "实际披露": pd.NaT,
                            "三次变更": None,
                            "二次变更": None,
                            "初次变更": None,
                            "首次预约": "2026-04-25",
                        }
                    ]
                )
            if period == "2025年报":
                return pd.DataFrame(
                    [
                        {
                            "股票代码": "600519",
                            "实际披露": datetime(2026, 3, 28, 9, 30, tzinfo=timezone.utc),
                            "三次变更": None,
                            "二次变更": None,
                            "初次变更": None,
                            "首次预约": "2026-03-31",
                        }
                    ]
                )
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_current_report_period_candidates", lambda: ["2026一季", "2025年报"])

    payload = live_fetch._fetch_a_share_earnings_calendar(fake_a_share_equity)

    assert payload["last_report_period"] == "2025-12-31"
    assert payload["last_disclosure_date"] == "2026-03-28"
    assert payload["next_report_period"] == "2026-03-31"
    assert payload["next_disclosure_date"] == "2026-04-25"

    assert payload["schedule"][0]["report_period"] == "2026-03-31"
    assert payload["schedule"][0]["actual_disclosure_date"] is None
    assert payload["schedule"][0]["final_disclosure_date"] == "2026-04-25"
    assert payload["schedule"][0]["status"] == "scheduled"

    assert payload["schedule"][1]["report_period"] == "2025-12-31"
    assert payload["schedule"][1]["actual_disclosure_date"] == "2026-03-28"
    assert payload["schedule"][1]["final_disclosure_date"] == "2026-03-28"
    assert payload["schedule"][1]["status"] == "disclosed"


def test_fetch_a_share_d12_runtime_payload_keeps_local_rule_governance_inside_trading_rules(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(live_fetch, "_fetch_a_share_actions", lambda _: [{"action_type": "dividend", "effective_date": "2026-04-20"}])
    monkeypatch.setattr(
        live_fetch,
        "_fetch_a_share_earnings_calendar",
        lambda _: {"next_disclosure_date": "2026-04-25", "schedule": [{"report_period": "2026-03-31"}]},
    )

    payload = live_fetch.fetch_a_share_d12_runtime_payload(fake_a_share_equity)

    assert payload.actions[0]["action_type"] == "dividend"
    assert payload.earnings_calendar["next_disclosure_date"] == "2026-04-25"
    assert payload.trading_rules["lot_size"] == 100
    assert payload.trading_rules["price_limit_pct"] == pytest.approx(0.1)
    assert payload.derived_metrics == {"next_report_date": "2026-04-25"}


def test_fetch_ah_runtime_bundle_does_not_mislabel_eastmoney_f173_as_dividend_yield(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    def fake_eastmoney_quote(_: TargetContext) -> dict[str, object]:
        return {
            "f43": 141201,
            "f44": 141700,
            "f45": 140800,
            "f46": 141000,
            "f47": 123456,
            "f48": 789012345,
            "f57": "600519",
            "f58": "贵州茅台",
            "f60": 141000,
            "f116": 1768218000000,
            "f117": 1768218000000,
            "f127": "酿酒行业",
            "f162": 2148,
            "f167": 723,
            "f168": 17,
            "f169": 101,
            "f170": 8,
            "f171": 70,
            "f173": 32.53,
            "f189": 20010827,
        }

    def fake_tencent_quote(symbol: str) -> dict[str, object]:
        if symbol == "sh000300":
            return {
                "symbol": symbol,
                "name": "沪深300",
                "last_price": 3500.0,
                "pct_change": 0.5,
                "high": 3510.0,
                "low": 3490.0,
                "timestamp": "20260422093000",
            }
        return {
            "symbol": symbol,
            "name": "贵州茅台",
            "last_price": 1412.01,
            "open": 1410.0,
            "high": 1417.0,
            "low": 1408.0,
            "prev_close": 1411.0,
            "volume": 123456,
            "pct_change": 0.08,
            "change_amount": 1.01,
            "pe_ttm": 22.0,
            "pb": 7.1,
            "timestamp": "20260422093000",
        }

    def fake_tencent_bars(symbol: str) -> list[dict[str, object]]:
        closes = [100, 101, 102, 103, 104, 105] if symbol == "sh000300" else [10, 10.2, 10.4, 10.6, 10.8, 11.0]
        return [
            {
                "date": f"2026-04-{day:02d}",
                "open": close - 0.1,
                "close": close,
                "high": close + 0.1,
                "low": close - 0.2,
                "volume": 1000 + day,
            }
            for day, close in enumerate(closes, start=16)
        ]

    monkeypatch.setattr(live_fetch, "_fetch_eastmoney_quote", fake_eastmoney_quote)
    monkeypatch.setattr(live_fetch, "_fetch_tencent_quote", fake_tencent_quote)
    monkeypatch.setattr(live_fetch, "_fetch_tencent_bars", fake_tencent_bars)
    monkeypatch.setattr(live_fetch, "_fetch_a_share_research_digest_entries", lambda _: [])

    bundle = live_fetch.fetch_ah_runtime_bundle(fake_a_share_equity)

    assert bundle.ratios["pe_ttm"] == 21.48
    assert bundle.ratios["pb"] == 7.23
    assert "dividend_yield" not in bundle.ratios
    assert bundle.dimension_sources["D4"] == ["eastmoney_public"]


def test_fetch_d1_runtime_payload_surfaces_spot_fallback_attempt_and_degrades_unprovable_status(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(live_fetch, "_now_iso", lambda: "2026-04-27T09:35:00+08:00")
    monkeypatch.setattr(live_fetch, "_fetch_akshare_bid_ask_snapshot", lambda _: {})
    monkeypatch.setattr(
        live_fetch,
        "_fetch_akshare_spot_snapshot",
        lambda _: {
            "最新价": 1688.0,
            "昨收": 1672.3,
            "今开": 1675.0,
            "最高": 1692.5,
            "最低": 1668.2,
            "涨跌额": 15.7,
            "涨跌幅": 0.939,
            "成交量": 3520180,
            "成交额": 5943000000,
        },
    )
    monkeypatch.setattr(live_fetch, "_fetch_cn_a_halt_rows", lambda _: [{"代码": "000001", "停牌原因": "例行停牌"}])

    payload = live_fetch.fetch_d1_runtime_payload(fake_a_share_equity)

    assert payload.quote["last_price"] == pytest.approx(1688.0)
    assert payload.meta == {
        "provider_observed_at": "2026-04-27T09:35:00+08:00",
        "quote_source_family": "akshare.stock_zh_a_spot_em",
    }
    assert payload.orderbook_lite == {}
    assert payload.trading_status == {}
    assert [attempt.outcome for attempt in payload.provider_attempts] == ["insufficient", "available", "available"]


def test_fetch_d1_runtime_payload_drops_halt_provenance_when_halt_truth_fails(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    monkeypatch.setattr(live_fetch, "_now_iso", lambda: "2026-04-27T09:35:00+08:00")
    monkeypatch.setattr(
        live_fetch,
        "_fetch_akshare_bid_ask_snapshot",
        lambda _: {
            "最新": 1688.0,
            "昨收": 1672.3,
            "今开": 1675.0,
            "最高": 1692.5,
            "最低": 1668.2,
            "涨跌": 15.7,
            "涨跌幅": 0.939,
            "总手": 35201.8,
            "金额": 5943000000,
            "买一": 1687.9,
            "买一量": 32,
            "卖一": 1688.1,
            "卖一量": 21,
        },
    )

    def fail_halt(_: str) -> list[dict[str, object]]:
        raise RuntimeError("halt registry unavailable")

    monkeypatch.setattr(live_fetch, "_fetch_cn_a_halt_rows", fail_halt)

    payload = live_fetch.fetch_d1_runtime_payload(fake_a_share_equity)

    assert payload.quote["last_price"] == pytest.approx(1688.0)
    assert payload.orderbook_lite["best_bid"] == pytest.approx(1687.9)
    assert payload.trading_status == {}
    assert payload.meta == {
        "provider_observed_at": "2026-04-27T09:35:00+08:00",
        "quote_source_family": "akshare.stock_bid_ask_em",
        "orderbook_lite_source_family": "akshare.stock_bid_ask_em",
    }
    assert [attempt.outcome for attempt in payload.provider_attempts] == ["available", "runtime_failed"]


def test_fetch_a_share_d7_runtime_payload_restores_provider_backed_v2_blocks(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_hsgt_stock_statistics_em(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
            assert symbol in {"沪股通持股", "北向持股"}
            assert start_date <= end_date
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "持股日期": "2026-04-21",
                        "持股数量": 7285123,
                        "持股市值": 12000000000,
                        "持股数量占发行股百分比": 7.3,
                        "持股市值变化-1日": 300000000,
                    }
                ]
            )

        @staticmethod
        def stock_hsgt_hold_stock_em(market: str, indicator: str) -> pd.DataFrame:
            raise AssertionError("ranking fallback should not run when stock statistics already returned a fresh row")

        @staticmethod
        def stock_margin_detail_sse(date: str) -> pd.DataFrame:
            if date == "20260422":
                return pd.DataFrame()
            if date == "20260421":
                return pd.DataFrame(
                    [
                        {
                            "标的证券代码": "600519",
                            "信用交易日期": "2026-04-21",
                            "融资余额": 2800000000,
                            "融资买入额": 160000000,
                            "融资偿还额": 80000000,
                            "融券余额": 0,
                        }
                    ]
                )
            return pd.DataFrame(
                [
                    {
                        "标的证券代码": "600519",
                        "信用交易日期": "2026-04-18",
                        "融资余额": 2680000000,
                        "融券余额": 0,
                    }
                ]
            )

        @staticmethod
        def stock_lhb_stock_statistic_em(symbol: str) -> pd.DataFrame:
            assert symbol == "近一月"
            return pd.DataFrame(
                [
                    {
                        "代码": "600519",
                        "最近上榜日": "2026-04-17",
                        "龙虎榜净买额": 95000000,
                        "龙虎榜买入额": 180000000,
                        "龙虎榜卖出额": 85000000,
                        "上榜次数": 1,
                        "买方机构次数": 2,
                        "卖方机构次数": 1,
                        "机构买入净额": 45000000,
                    }
                ]
            )

        @staticmethod
        def stock_lhb_stock_detail_date_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame([{"日期": "2026-04-17"}])

        @staticmethod
        def stock_lhb_stock_detail_em(symbol: str, date: str, flag: str) -> pd.DataFrame:
            assert symbol == "600519"
            assert date == "20260417"
            return pd.DataFrame(
                [
                    {
                        "营业部名称": f"{flag}席位A",
                        "买入金额": 120000000 if flag == "买入" else 0,
                        "卖出金额": 0 if flag == "买入" else 25000000,
                        "净额": 120000000 if flag == "买入" else -25000000,
                    }
                ]
            )

        @staticmethod
        def stock_shareholder_change_ths(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame(
                [
                    {
                        "股东名称": "Test Holder",
                        "变动方向": "减持",
                        "变动日期": "2026-04-16",
                        "变动数量": 1200000,
                        "变动比例": 0.12,
                    }
                ]
            )

        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "日期": "2026-04-15",
                        "累计质押占总股本比例": 0.0,
                        "累计质押股数": 0,
                    }
                ]
            )

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_candidate_trade_dates", lambda lookback_days=10: ["20260422", "20260421", "20260418"])
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(live_fetch, "_mx_api_key", lambda: None)
    monkeypatch.setattr(
        live_fetch,
        "_http_get_json",
        lambda *args, **kwargs: {"result": {"data": [{"SECURITY_CODE": "600519"}]}},
    )

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.source_providers == ["akshare"]
    assert payload.northbound["data_basis"] == "eastmoney_stock_statistics"
    assert payload.northbound["holding_value"] == 12000000000
    assert payload.margin["financing_balance"] == 2800000000
    assert payload.margin["balance_change"] == 120000000
    assert payload.dragon_tiger
    assert payload.shareholder_changes[0]["holder_name"] == "Test Holder"
    assert payload.pledge["pledged_ratio"] == 0.0
    assert payload.seat_or_structure_meta
    assert payload.derived_metrics["populated_block_count"] == 6
    assert len(payload.provider_attempts) == 5


def test_fetch_a_share_d7_runtime_payload_filters_stale_northbound_rows(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_hsgt_stock_statistics_em(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
            assert symbol in {"沪股通持股", "北向持股"}
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "持股日期": "2024-08-16",
                        "持股市值": 11786565.59,
                    }
                ]
            )

        @staticmethod
        def stock_hsgt_hold_stock_em(market: str, indicator: str) -> pd.DataFrame:
            assert market in {"沪股通", "北向"}
            if market == "沪股通":
                return pd.DataFrame(
                    [
                        {
                            "股票代码": "600519",
                            "日期": "2024-08-16",
                            "持股市值": 11786565.59,
                        }
                    ]
                )
            if indicator == "今日排行":
                return pd.DataFrame()
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "日期": "2026-04-21",
                        "持股市值": 12000000000,
                    }
                ]
            )

        @staticmethod
        def stock_margin_detail_sse(date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_stock_statistic_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_stock_detail_date_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_stock_detail_em(symbol: str, date: str, flag: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_shareholder_change_ths(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(live_fetch, "_mx_api_key", lambda: None)
    monkeypatch.setattr(live_fetch, "_http_get_json", lambda *args, **kwargs: {"result": {"data": []}})

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.northbound["trade_date"] == "2026-04-21"
    assert payload.northbound["market_scope"] == "北向"


def test_fetch_a_share_d7_runtime_payload_does_not_mix_stale_akshare_northbound_when_mx_current_query_is_empty(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_hsgt_stock_statistics_em(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
            raise AssertionError("statistics fallback should not run after an empty current MX query")

        @staticmethod
        def stock_hsgt_hold_stock_em(market: str, indicator: str) -> pd.DataFrame:
            raise AssertionError("stale ranking fallback should not run after an empty current MX query")

        @staticmethod
        def stock_margin_detail_sse(date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_stock_statistic_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_stock_detail_date_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_stock_detail_em(symbol: str, date: str, flag: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_shareholder_change_ths(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_mx_api_key", lambda: "mx-live-key")
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.northbound == {}


def test_fetch_a_share_d7_runtime_payload_handles_known_margin_and_pledge_provider_shape_errors(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_hsgt_hold_stock_em(market: str, indicator: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_margin_detail_sse(date: str) -> pd.DataFrame:
            if date == "20260422":
                raise ValueError("Length mismatch: Expected axis has 0 elements, new values have 13 elements")
            return pd.DataFrame()

        @staticmethod
        def stock_margin_ratio_pa(symbol: str, date: str) -> pd.DataFrame:
            assert symbol == "沪市"
            if date == "20260422":
                return pd.DataFrame()
            return pd.DataFrame([{"证券代码": "600519", "融资比例": 0.8, "融券比例": 0.9}])

        @staticmethod
        def stock_lhb_stock_statistic_em(symbol: str) -> pd.DataFrame:
            if symbol == "近一月":
                return pd.DataFrame()
            return pd.DataFrame(
                [
                    {
                        "代码": "600519",
                        "最近上榜日": "2026-03-17",
                        "上榜次数": 1,
                    }
                ]
            )

        @staticmethod
        def stock_lhb_stock_detail_date_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame([{"交易日": "2026-03-17"}])

        @staticmethod
        def stock_lhb_stock_detail_em(symbol: str, date: str, flag: str) -> pd.DataFrame:
            return pd.DataFrame([{"交易营业部名称": f"{flag}席位A", "净额": 1000000}])

        @staticmethod
        def stock_shareholder_change_ths(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            raise TypeError("'NoneType' object is not subscriptable")

        @staticmethod
        def stock_gpzy_pledge_ratio_detail_em() -> pd.DataFrame:
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "公告日期": "2026-04-21",
                        "占总股本比例": 0.0,
                        "质押股份数量": 0,
                    }
                ]
            )

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_candidate_trade_dates", lambda lookback_days=10: ["20260422", "20260421"])
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(
        live_fetch,
        "_http_get_json",
        lambda *args, **kwargs: {"result": {"data": [{"SECURITY_CODE": "600519"}]}},
    )

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.margin["trade_date"] == "2026-04-21"
    assert payload.margin["data_basis"] == "margin_underlying_ratio"
    assert payload.margin["financing_ratio"] == 0.8
    assert payload.pledge["pledged_ratio"] == 0.0
    assert payload.pledge["data_basis"] == "mx_data_empty_current_pledge_query"
    assert payload.dragon_tiger[0]["statistics_window"] == "近三月"
    assert payload.seat_or_structure_meta["statistics_window"] == "近三月"


def test_fetch_a_share_d7_runtime_payload_uses_honest_zero_activity_blocks_when_recent_dragon_tiger_is_empty(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_hsgt_hold_stock_em(market: str, indicator: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_margin_detail_sse(date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_stock_statistic_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_detail_em(start_date: str, end_date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_lhb_ggtj_sina(symbol: str) -> pd.DataFrame:
            assert symbol in {"30", "60"}
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "上榜次数": 1,
                        "累积购买额": 180000000,
                        "累积卖出额": 85000000,
                        "净额": 95000000,
                        "买入席位数": 2,
                        "卖出席位数": 1,
                    }
                ]
            )

        @staticmethod
        def stock_shareholder_change_ths(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_pledge_ratio_detail_em() -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(live_fetch, "_http_get_json", lambda *args, **kwargs: {"result": {"data": []}})

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.dragon_tiger[0]["statistics_window"] == "近三月"
    assert payload.dragon_tiger[0]["billboard_count"] == 0
    assert payload.dragon_tiger[0]["status"] == "no_recent_billboard_record"
    assert payload.seat_or_structure_meta["provider_variant"] == "eastmoney_direct"
    assert payload.seat_or_structure_meta["buy_seat_count"] == 0
    assert payload.seat_or_structure_meta["sell_seat_count"] == 0


def test_fetch_a_share_d7_runtime_payload_uses_mx_fallbacks_and_zero_pledge_block(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    def fake_mx_rows(query: str) -> list[dict[str, str]]:
        if "北向持股占自由流通股比例" in query:
            return [{"date": "2026-04-21", "北向持股占自由流通股比例": "9.38%"}]
        if "融资余额 融券余额" in query:
            return [
                {"date": "2026-04-21(日)", "融资余额": "173.8亿元", "融券余额": "1.377亿元"},
                {"date": "2026-04-20(日)", "融资余额": "174.5亿元", "融券余额": "1.345亿元"},
            ]
        if "重要股东交易" in query:
            return [
                {
                    "date": "2025-12-30",
                    "股东名称": "中国贵州茅台酒厂(集团)有限责任公司",
                    "变动方向": "增持",
                    "变动数量(万股)": "127.42",
                    "变动数量占流通股比(%)": "0.1018",
                    "变动后持股总数(万股)": "68128.29",
                    "变动后持股比例(%)": "54.4038",
                    "交易平均价(元)": "1443.14",
                    "变动起始日期": "2025-10-21",
                    "变动截止日期": "2025-12-26",
                    "变动部分参考市值(万元)": "183277.84",
                }
            ]
        if "股票质押" in query:
            return []
        return []

    class StubAkshare:
        @staticmethod
        def stock_hsgt_hold_stock_em(market: str, indicator: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_margin_detail_sse(date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_margin_ratio_pa(symbol: str, date: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_shareholder_change_ths(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_gpzy_pledge_ratio_detail_em() -> pd.DataFrame:
            return pd.DataFrame()

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            return pd.DataFrame()

    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", fake_mx_rows)
    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_http_get_json", lambda *args, **kwargs: {"result": {"data": []}})

    payload = live_fetch.fetch_a_share_d7_runtime_payload(fake_a_share_equity)

    assert payload.northbound["trade_date"] == "2026-04-21"
    assert payload.northbound["holding_ratio"] == pytest.approx(0.0938)
    assert payload.margin["trade_date"] == "2026-04-21"
    assert payload.margin["financing_balance"] == 17380000000.0
    assert payload.margin["balance_change"] == -70000000.0
    assert payload.dragon_tiger[0]["status"] == "no_recent_billboard_record"
    assert payload.shareholder_changes[0]["holder_name"] == "中国贵州茅台酒厂(集团)有限责任公司"
    assert payload.pledge["pledged_ratio"] == 0.0
    assert payload.pledge["data_basis"] == "mx_data_empty_current_pledge_query"
    assert payload.seat_or_structure_meta["institution_buy_seat_count"] == 0
    assert payload.derived_metrics["populated_block_count"] == 6


def test_fetch_a_share_pledge_prefers_fast_symbol_and_cninfo_routes_over_slow_full_scan(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            raise TypeError("'NoneType' object is not subscriptable")

        @staticmethod
        def stock_gpzy_pledge_ratio_detail_em() -> pd.DataFrame:
            raise AssertionError("slow full-scan pledge detail route should not run in default validation path")

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            assert date == "20260422"
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "公告日期": "2026-04-21",
                        "累计质押占总股本比例": 4.32,
                        "质押数量": 123456789,
                    }
                ]
            )

        @staticmethod
        def stock_gpzy_pledge_ratio_em(date: str) -> pd.DataFrame:
            raise AssertionError("ratio snapshot fallback should not run when cninfo already returned a match")

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(live_fetch, "_mx_api_key", lambda: None)
    monkeypatch.setattr(live_fetch, "_candidate_trade_dates", lambda lookback_days=10: ["20260422", "20260421"])

    payload = live_fetch._fetch_a_share_pledge(fake_a_share_equity)

    assert payload["trade_date"] == "2026-04-21"
    assert payload["pledged_ratio"] == pytest.approx(0.0432)
    assert payload["pledged_shares"] == 123456789
    assert payload["data_basis"] == "cninfo_equity_mortgage"


def test_fetch_a_share_pledge_continues_after_symbol_route_connection_error(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            raise ConnectionError("HTTPSConnectionPool(host='datacenter-web.eastmoney.com'): Max retries exceeded")

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            assert date == "20260422"
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "公告日期": "2026-04-21",
                        "累计质押占总股本比例": 1.25,
                        "质押数量": 987654321,
                    }
                ]
            )

        @staticmethod
        def stock_gpzy_pledge_ratio_em(date: str) -> pd.DataFrame:
            raise AssertionError("ratio snapshot fallback should not run when cninfo already returned a match")

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", lambda query: [])
    monkeypatch.setattr(live_fetch, "_mx_api_key", lambda: None)
    monkeypatch.setattr(live_fetch, "_candidate_trade_dates", lambda lookback_days=10: ["20260422", "20260421"])

    payload = live_fetch._fetch_a_share_pledge(fake_a_share_equity)

    assert payload["trade_date"] == "2026-04-21"
    assert payload["pledged_ratio"] == pytest.approx(0.0125)
    assert payload["pledged_shares"] == 987654321
    assert payload["data_basis"] == "cninfo_equity_mortgage"


def test_fetch_a_share_pledge_falls_through_when_mx_query_errors(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    class StubAkshare:
        @staticmethod
        def stock_gpzy_individual_pledge_ratio_detail_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            raise TypeError("'NoneType' object is not subscriptable")

        @staticmethod
        def stock_gpzy_pledge_ratio_detail_em() -> pd.DataFrame:
            raise AssertionError("slow full-scan pledge detail route should not run in default validation path")

        @staticmethod
        def stock_cg_equity_mortgage_cninfo(date: str) -> pd.DataFrame:
            assert date == "20260422"
            return pd.DataFrame(
                [
                    {
                        "股票代码": "600519",
                        "公告日期": "2026-04-21",
                        "累计质押占总股本比例": 2.5,
                        "质押数量": 123456,
                    }
                ]
            )

        @staticmethod
        def stock_gpzy_pledge_ratio_em(date: str) -> pd.DataFrame:
            raise AssertionError("ratio snapshot fallback should not run when cninfo already returned a match")

    monkeypatch.setattr(live_fetch, "_akshare_module", lambda: StubAkshare)
    monkeypatch.setattr(live_fetch, "_candidate_trade_dates", lambda lookback_days=10: ["20260422", "20260421"])
    monkeypatch.setattr(live_fetch, "_mx_api_key", lambda: "test-key")

    def raising_mx_rows(query: str) -> list[dict[str, str]]:
        assert "股票质押" in query
        raise ConnectionError("Temporary failure in name resolution")

    monkeypatch.setattr(live_fetch, "_mx_rows_for_query", raising_mx_rows)

    payload = live_fetch._fetch_a_share_pledge(fake_a_share_equity)

    assert payload["trade_date"] == "2026-04-21"
    assert payload["pledged_ratio"] == pytest.approx(0.025)
    assert payload["pledged_shares"] == 123456
    assert payload["data_basis"] == "cninfo_equity_mortgage"


def test_fetch_ah_runtime_bundle_carries_d7_payload_into_bundle(
    monkeypatch: pytest.MonkeyPatch,
    fake_a_share_equity: TargetContext,
) -> None:
    attempted = live_fetch.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare A-share D7 route executed",
    )

    monkeypatch.setattr(live_fetch, "_fetch_eastmoney_quote", lambda _: {})
    monkeypatch.setattr(live_fetch, "_fetch_tencent_quote", lambda _: {})
    monkeypatch.setattr(live_fetch, "_fetch_tencent_bars", lambda _: [])
    monkeypatch.setattr(live_fetch, "_fetch_a_share_research_digest_entries", lambda _: [])
    monkeypatch.setattr(
        live_fetch,
        "fetch_a_share_d7_runtime_payload",
        lambda _: live_fetch.D7RuntimePayload(
            northbound={"holding_value": 1},
            margin={"financing_balance": 2},
            dragon_tiger=[{"trade_date": "2026-04-17"}],
            shareholder_changes=[{"holder_name": "Test Holder"}],
            pledge={"pledged_ratio": 0.0},
            seat_or_structure_meta={"trading_seats": [{"seat_name": "机构专用"}]},
            derived_metrics={"populated_block_count": 6, "expected_block_count": 6},
            provider_attempts=[attempted],
            source_providers=["akshare"],
        ),
    )

    bundle = live_fetch.fetch_ah_runtime_bundle(fake_a_share_equity)

    assert bundle.d7_northbound["holding_value"] == 1
    assert bundle.d7_margin["financing_balance"] == 2
    assert bundle.d7_dragon_tiger[0]["trade_date"] == "2026-04-17"
    assert bundle.d7_shareholder_changes[0]["holder_name"] == "Test Holder"
    assert bundle.d7_pledge["pledged_ratio"] == 0.0
    assert bundle.d7_seat_or_structure_meta["trading_seats"][0]["seat_name"] == "机构专用"
    assert bundle.d7_metrics["populated_block_count"] == 6
    assert bundle.dimension_sources["D7"] == ["akshare"]
    assert bundle.dimension_attempts["D7"][0].provider == "akshare"
