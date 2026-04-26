from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch as runtime_live_fetch

ROOT = Path(__file__).resolve().parents[2]
CLI = [sys.executable, "-m", "finance_data_collector.cli"]
BASE_ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
TENCENT_HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://gu.qq.com/"}


def _cli_json(tmp_path: Path, *args: str) -> dict[str, object]:
    result = subprocess.run(
        [*CLI, *args, "--out", str(tmp_path)],
        cwd=ROOT,
        env=BASE_ENV,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def _run_and_load_dimensions(tmp_path: Path, target: str, *dimension_ids: str) -> tuple[dict[str, object], list[dict[str, object]]]:
    _cli_json(tmp_path, "run", target, "--packet", "--packet-master-id", "technical_analyst")
    status_payload = _cli_json(tmp_path, "status", target)
    run_id = status_payload["run_id"]
    payloads: list[dict[str, object]] = []
    for dimension_id in dimension_ids:
        dimension_path = tmp_path / f"runs/{run_id}/dimensions/{dimension_id}"
        payloads.append(json.loads(dimension_path.read_text()))
    return status_payload, payloads


def _tencent_symbol(target: str) -> str:
    if target.endswith(".HK"):
        return f"hk{target.split('.')[0]}"
    return f"sh{target[-6:]}"


def _fetch_tencent_quote(symbol: str) -> dict[str, float]:
    response = httpx.get(f"https://qt.gtimg.cn/q={symbol}", headers=TENCENT_HEADERS, timeout=20)
    response.raise_for_status()
    payload = response.text.strip().partition('="')[2].rsplit('"', 1)[0]
    fields = payload.split("~")
    return {
        "last_price": float(fields[3]),
        "pct_change": float(fields[32]),
    }


def _assert_recent_iso(timestamp: str, *, max_age_minutes: int = 30) -> None:
    observed_at = datetime.fromisoformat(timestamp)
    age = datetime.now(timezone.utc) - observed_at.astimezone(timezone.utc)
    assert age <= timedelta(minutes=max_age_minutes)


def _assert_recent_trade_date(date_text: str, *, max_age_days: int = 10) -> None:
    observed_date = datetime.fromisoformat(date_text).date()
    age = datetime.now().date() - observed_date
    assert age <= timedelta(days=max_age_days)


def _fetch_akshare_daily_bar(target: str) -> dict[str, float | str]:
    import akshare as ak
    import requests

    try:
        df = ak.stock_zh_a_hist(symbol=target, period="daily", adjust="qfq")
        latest = df.iloc[-1]
        return {
            "date": str(latest["日期"])[:10],
            "close": float(latest["收盘"]),
            "volume_shares": float(latest["成交量"]),
        }
    except requests.RequestException:
        df = ak.stock_zh_a_hist_tx(symbol=f"sh{target}", start_date="19700101", end_date="20500101", adjust="qfq")
        latest = df.iloc[-1]
        return {
            "date": str(latest["date"]),
            "close": float(latest["close"]),
            "volume_shares": float(latest["amount"]) * 100,
        }


def _window_dates(start: datetime, end: datetime) -> list[str]:
    cursor = start.date()
    end_date = end.date()
    dates: list[str] = []
    while cursor <= end_date:
        dates.append(cursor.isoformat())
        cursor += timedelta(days=1)
    return dates


@pytest.mark.e2e
@pytest.mark.parametrize("target", ["600519"])
def test_external_truth_validation_against_tencent_and_freshness_guard(tmp_path: Path, target: str) -> None:
    status_payload, (d1_payload,) = _run_and_load_dimensions(
        tmp_path,
        target,
        "D1_quote_snapshot.json",
    )

    d1_status = status_payload["dimension_matrix"]["D1"]
    assert d1_status["runtime_mode"] == "real_fetch"
    assert d1_status["coverage_status"] in {"available", "partial"}

    assert "quote_snapshot" not in d1_payload["data"]
    assert "trading_session" not in d1_payload["data"]
    quote = d1_payload["data"]["quote"]
    external_quote = _fetch_tencent_quote(_tencent_symbol(target))
    assert quote["last_price"] == pytest.approx(external_quote["last_price"], rel=0.01)
    assert quote["change_pct"] == pytest.approx(external_quote["pct_change"], rel=0.05, abs=0.05)
    _assert_recent_iso(d1_payload["data"]["meta"]["provider_observed_at"])
    assert d1_payload["data"]["trading_status"]["market_status"]
    if d1_status["coverage_status"] == "available":
        assert d1_payload["data"]["order_book"]


@pytest.mark.e2e
@pytest.mark.parametrize("target", ["600519"])
def test_d2_external_truth_validation_against_akshare_and_window_freshness(tmp_path: Path, target: str) -> None:
    status_payload, (d2_payload,) = _run_and_load_dimensions(
        tmp_path,
        target,
        "D2_price_window.json",
    )

    d2_status = status_payload["dimension_matrix"]["D2"]
    assert d2_status["runtime_mode"] == "real_fetch"
    assert d2_status["coverage_status"] in {"available", "partial"}

    recent_bars = d2_payload["data"]["recent_bars"]
    assert recent_bars["frequency"] == "1d"
    assert recent_bars["adjustment"] == "forward"
    assert recent_bars["bars"]
    assert "history_bars" not in d2_payload["data"]
    assert "window_meta" not in recent_bars
    assert [source["provider_id"] for source in d2_payload["sources"]] == ["akshare"]

    external_bar = _fetch_akshare_daily_bar(target)
    latest_bar = recent_bars["bars"][-1]
    assert latest_bar["date"] == external_bar["date"]
    assert latest_bar["close"] == pytest.approx(external_bar["close"], rel=0.01)
    assert latest_bar["volume_shares"] == pytest.approx(external_bar["volume_shares"], rel=0.05)
    _assert_recent_trade_date(latest_bar["date"], max_age_days=10)
    assert d2_payload["derived_metrics"]["return_5d"] is not None

    intraday_window = d2_payload["data"]["intraday_window"]
    if d2_status["coverage_status"] == "available":
        assert intraday_window["frequency"] == "1m"
        assert intraday_window["session_date"]
        assert intraday_window["bars"]
        assert intraday_window["bars"][-1]["timestamp"].startswith(intraday_window["session_date"])
        _assert_recent_trade_date(intraday_window["session_date"], max_age_days=10)
    else:
        assert intraday_window == {}
        assert "missing_block:intraday_window" in d2_payload["state"]["missing_reasons"]



def _fred_last(series_id: str) -> tuple[float, str]:
    import pandas as pd

    df = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    date_col = "DATE" if "DATE" in df.columns else "observation_date"
    value_col = [column for column in df.columns if column != date_col][0]
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df.dropna(subset=[value_col])
    last = df.iloc[-1]
    return float(last[value_col]), str(last[date_col])


@pytest.mark.e2e
@pytest.mark.parametrize("target", ["600519", "00700.HK"])
def test_d16_external_truth_validation_against_jin10_calendar_and_event_timing(tmp_path: Path, target: str) -> None:
    from finance_data_collector.providers.jin10 import fetch_jin10_calendar, fetch_jin10_events

    status_payload, (d16_payload,) = _run_and_load_dimensions(tmp_path, target, "D16_external_macro_events_index.json")
    d16_status = status_payload["dimension_matrix"]["D16"]
    assert d16_status["runtime_mode"] == "real_fetch"
    assert d16_status["coverage_status"] in {"available", "partial"}
    assert d16_payload["source_providers"] == ["jin10_public_macro"]
    assert d16_payload["linked_d9_event_ids"] == []
    assert "linked_d9_event_ids_unavailable_d9_digest" in d16_payload["uncertainty_flags"]

    coverage_window = d16_payload["coverage_window"]
    _assert_recent_iso(coverage_window["end"], max_age_minutes=120)
    window_start = datetime.fromisoformat(coverage_window["start"].replace("Z", "+00:00"))
    window_end = datetime.fromisoformat(coverage_window["end"].replace("Z", "+00:00"))
    assert timedelta(hours=71) <= (window_end - window_start) <= timedelta(hours=73)

    source_breakdown = d16_payload["source_breakdown"]
    assert source_breakdown
    assert any(item["source"] in {"jin10_calendar", "jin10_event", "jin10_flash"} for item in source_breakdown)

    entries = d16_payload["entries"]
    assert entries
    window_dates = _window_dates(window_start, window_end)
    calendar_ids = {
        f"jin10-calendar-{row['data_id']}"
        for date_str in window_dates
        for row in fetch_jin10_calendar(date_str)
        if row.get("data_id")
    }
    event_ids = {
        f"jin10-event-{row['id']}"
        for date_str in window_dates
        for row in fetch_jin10_events(date_str)
        if row.get("id")
    }
    observed_ids = {entry["event_id"] for entry in entries}
    assert observed_ids & (calendar_ids | event_ids)

    calendar_entries = [entry for entry in entries if entry["event_id"].startswith("jin10-calendar-")]
    if calendar_entries:
        assert any(any(ref.startswith("jin10://jiedu/") for ref in entry.get("evidence_refs", [])) for entry in calendar_entries)

    xnews_entries = [entry for entry in entries if entry.get("source") == "jin10_xnews"]
    if xnews_entries:
        assert all(entry.get("event_time") for entry in xnews_entries)

    timed_entries = [entry for entry in entries if entry.get("event_time")]
    assert timed_entries
    for entry in timed_entries[:5]:
        event_time = entry["event_time"]
        if len(event_time) == 10:
            observed_at = datetime.fromisoformat(event_time)
        else:
            observed_at = datetime.fromisoformat(event_time.replace("Z", "+00:00"))
        assert observed_at.date() >= datetime.now().date() - timedelta(days=10)


@pytest.mark.e2e
def test_d7_external_truth_validation_avoids_fake_zero_pledge_and_surfaces_market_boundary() -> None:
    target_context = TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type=AssetType.EQUITY,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )

    payload = runtime_live_fetch.fetch_a_share_d7_runtime_payload(target_context)

    assert payload.source_providers == ["akshare"]
    assert payload.southbound == {
        "applicable": False,
        "reason": "southbound holdings apply to Hong Kong targets only",
        "current_target_market": "cn_a",
    }

    northbound = payload.northbound or {}
    if northbound.get("provider_observed_at"):
        _assert_recent_iso(northbound["provider_observed_at"], max_age_minutes=120)
    if northbound.get("trade_date"):
        trade_date = datetime.fromisoformat(northbound["trade_date"])
        assert trade_date >= datetime.now() - timedelta(days=10)

    pledge = payload.pledge or {}
    assert pledge.get("data_basis") not in {
        "mx_data_empty_current_pledge_query",
        "cross_source_empty_current_pledge_query",
    }


@pytest.mark.e2e
def test_d10_external_truth_validation_against_akshare_research_and_window(monkeypatch: pytest.MonkeyPatch) -> None:
    import pandas as pd

    target_context = TargetContext(
        canonical_id="equity.cn_a.600519",
        symbol="SH600519",
        display_name="Kweichow Moutai",
        asset_type=AssetType.EQUITY,
        market=Market.CN_A,
        exchange="SH",
        currency="CNY",
        timezone="Asia/Shanghai",
    )

    class StubAkshare:
        @staticmethod
        def stock_research_report_em(symbol: str) -> pd.DataFrame:
            assert symbol == "600519"
            return pd.DataFrame(
                [
                    {
                        "报告名称": "维持买入评级：主动调整释放压力，2026年改善趋势明确",
                        "东财评级": "买入",
                        "机构": "开源证券",
                        "目标价": 1920.0,
                        "近一月个股研报数": 12,
                        "2026-盈利预测-收益": 68.02,
                        "2027-盈利预测-收益": 71.6,
                        "日期": "2026-04-21",
                        "报告PDF链接": "https://pdf.dfcfw.com/pdf/H3_AP202604211821393446_1.pdf",
                    },
                    {
                        "报告名称": "首次覆盖：改革破局后的稳增长路径",
                        "东财评级": "增持",
                        "机构": "国信证券",
                        "近一月个股研报数": 9,
                        "2026-盈利预测-收益": 67.6,
                        "2027-盈利预测-收益": 72.15,
                        "日期": "2026-04-18",
                        "报告PDF链接": None,
                    },
                ]
            )

    monkeypatch.setattr(runtime_live_fetch, "_akshare_module", lambda: StubAkshare)

    payload = runtime_live_fetch.fetch_a_share_d10_runtime_payload(target_context)

    assert payload.source_providers == ["akshare"]
    assert payload.coverage_window == {"start": "2026-04-18", "end": "2026-04-21"}
    assert payload.source_breakdown == [
        {
            "source": "Eastmoney Data Center / 个股研报",
            "type": "research_report",
            "item_count": 2,
            "effective_item_count": 2,
        }
    ]
    assert payload.linked_d9_event_ids == []
    assert payload.uncertainty_flags == ["linked_d9_event_ids_unavailable"]
    assert payload.top_topics == [
        {
            "topic": "买入评级",
            "topic_scope": "target_linked",
            "stance": "bullish",
            "mention_count": 1,
        },
        {
            "topic": "首次覆盖",
            "topic_scope": "target_linked",
            "stance": "neutral_or_mixed",
            "mention_count": 1,
        },
    ]
    assert payload.entries[0]["target_price_cny"] == 1920.0
    assert payload.entries[0]["eps_fy1"] == 68.02
    assert payload.entries[0]["eps_fy2"] == 71.6
    assert all("forecast_2026_profit" not in entry.get("derived_metrics", {}) for entry in payload.entries)


@pytest.mark.e2e
def test_d17_external_truth_validation_against_fred_akshare_and_recency(tmp_path: Path) -> None:
    import akshare as ak

    status_payload, (d17_payload,) = _run_and_load_dimensions(tmp_path, "600519", "D17_global_regime_factor_board.json")
    d17_status = status_payload["dimension_matrix"]["D17"]
    assert d17_status["runtime_mode"] == "real_fetch"
    assert d17_status["coverage_status"] == "partial"
    assert d17_payload["data"]["block_coverage"]["equity_indices"] == "available"
    assert {attempt['provider'] for attempt in d17_payload['provider_attempts']} >= {"yfinance", "fred", "akshare", "jin10_etf_flows"}

    rates = d17_payload["data"]["rates"]
    us2y, us2y_date = _fred_last("DGS2")
    us10y, us10y_date = _fred_last("DGS10")
    assert rates["us2y"]["last"] == pytest.approx(us2y, rel=0.001)
    assert rates["us10y"]["last"] == pytest.approx(us10y, rel=0.001)
    assert rates["us2y"]["as_of_date"] == us2y_date
    assert rates["us10y"]["as_of_date"] == us10y_date

    spot = ak.index_global_spot_em()
    sp500_row = spot[spot["代码"].astype(str) == "SPX"].iloc[0]
    dxy_row = spot[spot["名称"].astype(str).str.contains("美元指数", case=False, na=False)].iloc[0]

    sp500_entry = next(entry for entry in d17_payload["data"]["equity_indices"] if entry["display_name"] == "S&P 500")
    dxy_entry = d17_payload["data"]["fx"]["dxy"]
    assert sp500_entry["price_like"]["latest_value"] == pytest.approx(float(sp500_row["最新价"]), rel=0.01)
    assert sp500_entry["price_like"]["change_5d"] is not None
    assert sp500_entry["price_like"]["change_20d"] is not None
    assert sp500_entry["price_like"]["change_60d"] is not None
    assert sp500_entry["price_like"]["vs_ma20_pct"] is not None
    assert sp500_entry["price_like"]["vs_ma60_pct"] is not None
    assert "provider_resolution" in sp500_entry
    assert "field_provenance" in sp500_entry["price_like"]
    assert dxy_entry["last"] == pytest.approx(float(dxy_row["最新价"]), rel=0.01)
    assert dxy_entry["change_pct"] == pytest.approx(float(dxy_row["涨跌幅"]), rel=0.05, abs=0.05)
    assert d17_payload["data"]["fx"]["source_resolution"]["primary_provider"] == "akshare"
    assert d17_payload["data"]["fx"]["source_resolution"]["fallback_provider"] == "fred"
    assert d17_payload["data"]["block_coverage"]["etf_flows"] != "gated_before_enablement"
    _assert_recent_iso(sp500_entry["price_like"]["provider_observed_at"], max_age_minutes=90)
    _assert_recent_iso(dxy_entry["provider_observed_at"], max_age_minutes=90)
