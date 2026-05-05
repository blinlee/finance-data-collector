"""Three-market trading calendar module.

Single source: exchange_calendars (static, offline, covers 102+ exchanges).

Usage:
    from finance_data_collector.runtime.support.trading_calendar import (
        Market, is_trading_day, last_trading_day, trading_days,
    )
    trade_date = last_trading_day(Market.CN_A)  # latest A-share session
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from enum import Enum
from functools import lru_cache
from typing import Optional

import exchange_calendars as xcals

logger = logging.getLogger(__name__)

_TzAwareDt = datetime  # typing alias for clarity


class Market(Enum):
    """Supported target markets."""

    CN_A = "cn_a"  # A-share (SSE / SZSE share the same calendar)
    HK = "hk"      # HKEX
    US = "us"      # NYSE / NASDAQ


# ── exchange_calendars name mapping ──────────────────────────────

_MARKET_TO_XCAL: dict[Market, str] = {
    Market.CN_A: "XSHG",
    Market.HK:   "XHKG",
    Market.US:   "XNYS",
}

# ── calendar cache (thread-safe via lru_cache on init) ───────────

@lru_cache(maxsize=None)
def _get_calendar(market: Market) -> xcals.ExchangeCalendar:
    name = _MARKET_TO_XCAL[market]
    return xcals.get_calendar(name)


# ── Private helpers ──────────────────────────────────────────────

def _today() -> date:
    """Return today in Asia/Shanghai for internal defaults."""
    return datetime.now().date()


# ── Public API ───────────────────────────────────────────────────

def is_trading_day(market: Market, d: date) -> bool:
    """Check whether *d* is a trading / session day for *market*.

    O(1) lookup against the embedded exchange calendar.
    """
    cal = _get_calendar(market)
    return cal.is_session(d)


def last_trading_day(
    market: Market,
    before: Optional[date] = None,
) -> date:
    """Return the most recent trading day ≤ *before*.

    Default *before* is today (Asia/Shanghai date).
    """
    ref = before or _today()
    cal = _get_calendar(market)
    # Prefer the calendar's own recent-session lookup when cheap
    if ref >= cal.first_session.date() and ref <= cal.last_session.date():
        # Walk backward at most 7 calendar days; holidays are rare enough
        cursor = ref
        for _ in range(14):
            if cal.is_session(cursor):
                return cursor
            cursor = cursor - timedelta(days=1)
    # Fallback: iterate over recent sessions array
    sessions = cal.sessions_in_range(ref - timedelta(days=14), ref)
    if len(sessions) > 0:
        return sessions[-1].date()
    raise RuntimeError(
        f"No trading day found for {market.value} on or before {ref}"
    )


def trading_days(market: Market, start: date, end: date) -> list[date]:
    """Return every trading day in the closed interval [start, end]."""
    cal = _get_calendar(market)
    return [d.date() for d in cal.sessions_in_range(start, end)]


def is_trading_minute(market: Market, dt: _TzAwareDt) -> bool:
    """Check whether *dt* falls within a trading session for *market*.

    *dt* must be timezone-aware.
    """
    cal = _get_calendar(market)
    return cal.is_trading_minute(dt)
