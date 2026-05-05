from __future__ import annotations

from datetime import timedelta
from typing import Any

from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.market import (
    _benchmark_symbol,
    _moving_average_gap,
    _observed_at_local,
    _tencent_symbol,
    _trade_date_from_observed_at,
    _trailing_return,
)
from finance_data_collector.runtime.support.parse import (
    _akshare_module,
    _clean_text,
    _format_date_text,
    _is_known_public_data_route_error,
    _now_iso,
    _numeric_code,
    _run_silently,
    _to_float,
    _to_int,
)


def _price_window_metrics(bars: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "recent_bar_count": len(bars),
        "return_5d": _trailing_return(bars, 5),
        "return_20d": _trailing_return(bars, 20),
        "vs_ma5_pct": _moving_average_gap(bars, 5),
        "vs_ma20_pct": _moving_average_gap(bars, 20),
    }


def _fetch_akshare_cn_a_daily_price_window(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    observed_at = _now_iso()
    end_date = _trade_date_from_observed_at(observed_at).replace("-", "")
    start_date = (_observed_at_local(observed_at) - timedelta(days=120)).date().strftime("%Y%m%d")

    try:
        df = _run_silently(
            lambda: ak.stock_zh_a_hist(
                symbol=_numeric_code(target_context.symbol),
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq",
            )
        )
    except Exception as exc:
        if not _is_known_public_data_route_error(exc):
            raise
        df = _run_silently(
            lambda: ak.stock_zh_a_hist_tx(
                symbol=_tencent_symbol(target_context),
                start_date=start_date,
                end_date=end_date,
                adjust="qfq",
            )
        )
        if df is None or df.empty:
            return {}

        bars: list[dict[str, Any]] = []
        previous_close: float | None = None
        for _, row in df.tail(60).iterrows():
            close = _to_float(row.get("close"))
            bar = {
                "date": _format_date_text(row.get("date")),
                "open": _to_float(row.get("open")),
                "high": _to_float(row.get("high")),
                "low": _to_float(row.get("low")),
                "close": close,
                "volume_shares": int(_to_float(row.get("amount")) * 100) if _to_float(row.get("amount")) is not None else None,
            }
            if previous_close not in (None, 0) and close is not None:
                bar["change_pct"] = round((close - previous_close) / previous_close * 100, 4)
            previous_close = close
            bar = {key: value for key, value in bar.items() if value is not None}
            if bar.get("date") and bar.get("close") is not None:
                bars.append(bar)

        return {"frequency": "1d", "adjustment": "forward", "bars": bars} if bars else {}

    if df is None or df.empty:
        return {}

    bars: list[dict[str, Any]] = []
    for _, row in df.tail(60).iterrows():
        bar = {
            "date": _format_date_text(row.get("日期")),
            "open": _to_float(row.get("开盘")),
            "high": _to_float(row.get("最高")),
            "low": _to_float(row.get("最低")),
            "close": _to_float(row.get("收盘")),
            "volume_shares": _to_int(row.get("成交量")),
            "turnover_cny": _to_float(row.get("成交额")),
            "change_pct": _to_float(row.get("涨跌幅")),
        }
        bar = {key: value for key, value in bar.items() if value is not None}
        if bar.get("date") and bar.get("close") is not None:
            bars.append(bar)

    if not bars:
        return {}
    return {"frequency": "1d", "adjustment": "forward", "bars": bars}


def _fetch_akshare_cn_a_intraday_price_window(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    observed_local = _observed_at_local(_now_iso())
    start_date = (observed_local - timedelta(days=7)).strftime("%Y-%m-%d 09:30:00")
    end_date = observed_local.strftime("%Y-%m-%d 15:00:00")
    try:
        df = _run_silently(
            lambda: ak.stock_zh_a_hist_min_em(
                symbol=_numeric_code(target_context.symbol),
                start_date=start_date,
                end_date=end_date,
                period="1",
                adjust="",
            )
        )
    except Exception as exc:
        if _is_known_public_data_route_error(exc):
            return {}
        raise

    if df is None or df.empty:
        return {}

    normalized_rows: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        timestamp = _clean_text(row.get("时间") or row.get("日期"))
        if timestamp is None:
            continue
        normalized = {
            "timestamp": timestamp.replace(" ", "T") + "+08:00" if "T" not in timestamp and "+" not in timestamp else timestamp,
            "open": _to_float(row.get("开盘")),
            "high": _to_float(row.get("最高")),
            "low": _to_float(row.get("最低")),
            "close": _to_float(row.get("收盘")),
            "volume_shares": _to_int(row.get("成交量")),
            "turnover_cny": _to_float(row.get("成交额")),
        }
        normalized = {key: value for key, value in normalized.items() if value is not None}
        if normalized.get("timestamp") and normalized.get("close") is not None:
            normalized_rows.append(normalized)

    if not normalized_rows:
        return {}

    session_date = normalized_rows[-1]["timestamp"][:10]
    session_rows = [row for row in normalized_rows if str(row.get("timestamp", "")).startswith(session_date)]
    if not session_rows:
        return {}

    return {
        "frequency": "1m",
        "session_date": session_date,
        "bars": session_rows,
        "coverage_note": "latest trading session intraday bars",
    }
