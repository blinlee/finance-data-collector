from datetime import datetime

from finance_data_collector.dimensions.d2_price_window import (
    D2_PUBLIC_ADAPTER,
    build_d2,
    build_d2_from_public,
    fetch_d2_runtime_payload,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch as runtime_live_fetch


FULL_RECENT_BARS = {
    "frequency": "1d",
    "adjustment": "forward",
    "bars": [
        {
            "date": "2026-04-21",
            "open": 1662.0,
            "high": 1669.0,
            "low": 1658.0,
            "close": 1668.0,
            "volume_shares": 3100000,
            "turnover_cny": 5200000000.0,
            "change_pct": 0.61,
        },
        {
            "date": "2026-04-22",
            "open": 1668.0,
            "high": 1674.0,
            "low": 1661.0,
            "close": 1671.0,
            "volume_shares": 3180000,
            "turnover_cny": 5280000000.0,
            "change_pct": 0.18,
        },
        {
            "date": "2026-04-23",
            "open": 1671.0,
            "high": 1678.0,
            "low": 1665.0,
            "close": 1675.5,
            "volume_shares": 3250000,
            "turnover_cny": 5360000000.0,
            "change_pct": 0.27,
        },
        {
            "date": "2026-04-24",
            "open": 1675.5,
            "high": 1683.0,
            "low": 1670.0,
            "close": 1679.0,
            "volume_shares": 3320000,
            "turnover_cny": 5480000000.0,
            "change_pct": 0.21,
        },
        {
            "date": "2026-04-25",
            "open": 1679.0,
            "high": 1688.0,
            "low": 1673.0,
            "close": 1684.0,
            "volume_shares": 3410000,
            "turnover_cny": 5620000000.0,
            "change_pct": 0.3,
        },
        {
            "date": "2026-04-26",
            "open": 1684.0,
            "high": 1692.5,
            "low": 1678.0,
            "close": 1688.0,
            "volume_shares": 3520180,
            "turnover_cny": 5943000000.0,
            "change_pct": 0.2375,
        },
    ],
}
FULL_INTRADAY_WINDOW = {
    "frequency": "1m",
    "session_date": "2026-04-26",
    "bars": [
        {
            "timestamp": "2026-04-26T14:54:00+08:00",
            "open": 1687.1,
            "high": 1687.8,
            "low": 1686.9,
            "close": 1687.6,
            "volume_shares": 14800,
            "turnover_cny": 24900000.0,
        },
        {
            "timestamp": "2026-04-26T14:55:00+08:00",
            "open": 1687.6,
            "high": 1688.2,
            "low": 1687.4,
            "close": 1688.0,
            "volume_shares": 15200,
            "turnover_cny": 25600000.0,
        },
    ],
    "coverage_note": "latest trading session intraday bars",
}
FULL_DERIVED_METRICS = {
    "recent_bar_count": 6,
    "return_5d": 1.1998,
    "return_20d": None,
    "vs_ma5_pct": 0.7888,
    "vs_ma20_pct": None,
}


def test_d2_public_entry_point_rebuilds_v3_surface_and_removes_legacy_shape(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2_from_public(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=FULL_RECENT_BARS,
        intraday_window=FULL_INTRADAY_WINDOW,
        derived_metrics=FULL_DERIVED_METRICS,
        history_bars=[{"close": 2.0}],
        source_providers=["akshare"],
    )

    assert artifact.coverage_status is CoverageStatus.AVAILABLE
    assert artifact.data == {
        "recent_bars": FULL_RECENT_BARS,
        "intraday_window": FULL_INTRADAY_WINDOW,
    }
    assert artifact.derived_metrics == FULL_DERIVED_METRICS
    assert "history_bars" not in artifact.data
    assert "window_meta" not in artifact.data["recent_bars"]
    assert [source.provider_id for source in artifact.sources] == ["akshare"]
    assert D2_PUBLIC_ADAPTER.provider_id == "akshare"



def test_d2_builder_marks_partial_when_recent_bars_truth_exists_but_intraday_is_missing(
    fake_a_share_equity: TargetContext,
    as_of: datetime,
):
    artifact = build_d2(
        fake_a_share_equity,
        run_id="run_demo_001",
        as_of=as_of,
        recent_bars=FULL_RECENT_BARS,
        intraday_window={},
        derived_metrics={"return_5d": 1.1998},
        source_providers=["akshare"],
    )

    assert artifact.coverage_status is CoverageStatus.PARTIAL
    assert artifact.data["recent_bars"] == FULL_RECENT_BARS
    assert artifact.data["intraday_window"] == {}
    assert artifact.state.missing_reasons == ["missing_block:intraday_window"]
    assert "history_bars" not in artifact.data


def test_d2_dimension_owned_runtime_entrypoint_preserves_fetch_contract(
    monkeypatch,
    fake_a_share_equity: TargetContext,
):
    from finance_data_collector.dimensions import d2_price_window_runtime as runtime_surface

    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()
    monkeypatch.setattr(runtime_surface, "_fetch_akshare_cn_a_daily_price_window", lambda _: FULL_RECENT_BARS)
    monkeypatch.setattr(runtime_surface, "_fetch_akshare_cn_a_intraday_price_window", lambda _: FULL_INTRADAY_WINDOW)

    payload = fetch_d2_runtime_payload(fake_a_share_equity)

    assert payload.recent_bars == FULL_RECENT_BARS
    assert payload.intraday_window == FULL_INTRADAY_WINDOW
    assert payload.derived_metrics == runtime_surface._price_window_metrics(FULL_RECENT_BARS["bars"])
    assert payload.source_providers == ["akshare"]
    assert [attempt.provider for attempt in payload.provider_attempts] == ["akshare", "akshare"]
    runtime_live_fetch._ROUTE_FAILURE_MEMORY.clear()
