from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from finance_data_collector.enums import Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.http import LiveFetchError

def _market_label_for_margin_ratio(target_context: TargetContext) -> str:
    exchange = (target_context.exchange or "").upper()
    return "沪市" if exchange in {"SSE", "SH"} else "深市"

_D1_HALT_COLUMNS = (
    "代码",
    "停牌原因",
)

def _tencent_symbol(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "sh" if exchange in {"SSE", "SH"} else "sz"
        return f"{prefix}{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"hk{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for tencent feed: {target_context.market}")

def _benchmark_symbol(target_context: TargetContext) -> tuple[str, str]:
    if target_context.market is Market.CN_A:
        return "sh000300", "沪深300"
    if target_context.market is Market.HK:
        return "hkHSI", "恒生指数"
    raise LiveFetchError(f"unsupported target market for benchmark feed: {target_context.market}")

def _trailing_return(bars: list[dict[str, Any]], periods: int) -> float | None:
    if len(bars) <= periods:
        return None
    latest = bars[-1].get("close")
    base = bars[-(periods + 1)].get("close")
    if latest in (None, 0) or base in (None, 0):
        return None
    return round((latest - base) / base * 100, 4)

def _moving_average_gap(bars: list[dict[str, Any]], window: int) -> float | None:
    if len(bars) < window:
        return None
    closes = [bar.get("close") for bar in bars[-window:] if bar.get("close") is not None]
    if len(closes) < window:
        return None
    ma = sum(closes) / len(closes)
    latest = bars[-1].get("close")
    if latest in (None, 0):
        return None
    return round((latest - ma) / ma * 100, 4)

def _observed_at_local(observed_at: str) -> datetime:
    return datetime.fromisoformat(observed_at).astimezone(timezone(timedelta(hours=8)))


def _trade_date_from_observed_at(observed_at: str) -> str:
    return _observed_at_local(observed_at).date().isoformat()


__all__ = [
    '_D1_HALT_COLUMNS',
    '_market_label_for_margin_ratio',
    '_tencent_symbol',
    '_benchmark_symbol',
    '_observed_at_local',
    '_trade_date_from_observed_at',
    '_trailing_return',
    '_moving_average_gap',
]
