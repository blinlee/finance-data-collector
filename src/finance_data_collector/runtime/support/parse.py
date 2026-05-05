from __future__ import annotations

import io
import math
import re
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.runtime.support.trading_calendar import (
    Market,
    last_trading_day as _last_trading_day,
)

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def _extract_date_text(value: Any) -> str | None:
    if value is None:
        return None
    match = re.search(r"\d{4}-\d{2}-\d{2}", str(value))
    return match.group(0) if match else _format_date_text(value)

def _apply_assumed_unit(value: float, unit: str | None) -> float:
    if unit is None:
        return value
    unit_map = {
        "万股": 1e4,
        "股": 1.0,
        "万元": 1e4,
        "元": 1.0,
    }
    return value * unit_map.get(unit, 1.0)

def _parse_text_number(value: Any, *, percent: bool = False, assume_unit: str | None = None) -> float | None:
    if value in (None, "", "-", "--", "暂无", "暂无数据", "N/A"):
        return None
    text = str(value).replace(",", "").strip()
    if not text:
        return None
    if percent or text.endswith("%"):
        return _to_float(text, scale=100)

    number = _to_float(text)
    if number is not None:
        return _apply_assumed_unit(number, assume_unit)

    unit_multipliers = {
        "万亿": 1e12,
        "亿元": 1e8,
        "亿": 1e8,
        "万元": 1e4,
        "万股": 1e4,
        "万": 1e4,
        "股": 1.0,
        "次": 1.0,
        "元": 1.0,
    }
    for unit, multiplier in unit_multipliers.items():
        if text.endswith(unit):
            base = _to_float(text[: -len(unit)])
            if base is None:
                return None
            return base * multiplier
    return None

def _to_float(value: Any, *, scale: float = 1.0) -> float | None:
    if value in (None, "", "N/D", "--"):
        return None
    if isinstance(value, str):
        value = value.replace(",", "").replace("%", "").strip()
    try:
        return float(value) / scale
    except (TypeError, ValueError):
        return None

def _to_int(value: Any) -> int | None:
    number = _to_float(value)
    if number is None:
        return None
    return int(number)

def _fmt_pct(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 4)

def _numeric_code(symbol: str) -> str:
    match = re.search(r"(\d{5,6})", symbol)
    if match is None:
        raise LiveFetchError(f"unable to extract numeric code from symbol: {symbol}")
    return match.group(1)

def _akshare_module():
    import akshare as ak

    return ak

def _run_silently(fetcher):
    sink = io.StringIO()
    with redirect_stdout(sink), redirect_stderr(sink):
        return fetcher()

def _is_missing_scalar(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float):
        return math.isnan(value)
    return False

def _clean_text(value: Any) -> str | None:
    if _is_missing_scalar(value):
        return None
    text = " ".join(str(value).strip().split())
    return text or None

def _clean_metric(value: Any) -> Any:
    if _is_missing_scalar(value):
        return None
    if hasattr(value, "item"):
        try:
            value = value.item()
        except Exception:
            pass
    if isinstance(value, float):
        return round(value, 6)
    return value

def _format_date_text(value: Any) -> str | None:
    if _is_missing_scalar(value):
        return None
    if hasattr(value, "to_pydatetime"):
        try:
            value = value.to_pydatetime()
        except Exception:
            pass
    text = str(value).strip()
    if not text or text.lower() == "nat":
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    match = re.match(r"(\d{4}-\d{2}-\d{2})", text)
    return match.group(1) if match else text

def _format_date_compact(value: Any) -> str | None:
    formatted = _format_date_text(value)
    if formatted is None:
        return None
    digits = re.sub(r"\D", "", formatted)
    return digits[:8] if len(digits) >= 8 else None

def _parse_iso_like_date(value: Any) -> datetime | None:
    formatted = _format_date_text(value)
    if formatted is None:
        return None
    for candidate in (formatted, formatted.replace("/", "-")):
        try:
            return datetime.fromisoformat(candidate)
        except ValueError:
            continue
    return None

def _trade_date_within_days(value: Any, *, max_age_days: int) -> bool:
    parsed = _parse_iso_like_date(value)
    if parsed is None:
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    age = datetime.now(timezone.utc) - parsed.astimezone(timezone.utc)
    return timedelta(days=0) <= age <= timedelta(days=max_age_days)

def _is_known_empty_result_error(exc: Exception) -> bool:
    message = str(exc)
    return any(
        token in message
        for token in (
            "Length mismatch",
            "'NoneType' object is not subscriptable",
            "'NoneType' object cannot be interpreted as an integer",
            "\"result\"",
            "'result'",
        )
    )

def _is_known_public_data_route_error(exc: Exception) -> bool:
    if _is_known_empty_result_error(exc):
        return True
    exc_name = type(exc).__name__
    if exc_name in {
        "ChunkedEncodingError",
        "ConnectError",
        "ConnectionError",
        "ConnectTimeout",
        "ProtocolError",
        "ReadTimeout",
        "Timeout",
        "ProxyError",
        "SSLError",
    }:
        return True
    message = str(exc)
    return any(
        token in message
        for token in (
            "NameResolutionError",
            "Failed to resolve",
            "Temporary failure in name resolution",
            "Max retries exceeded",
            "HTTPSConnectionPool(",
            "Read timed out",
            "Response ended prematurely",
            "timed out",
            "[Errno -2]",
            "[Errno -3]",
        )
    )

def _candidate_trade_dates(*, lookback_days: int = 10) -> list[str]:
    """Return the most recent *lookback_days* A-share trading days as YYYYMMDD.

    Uses exchange_calendars (XSHG) instead of blind weekday skip — holidays
    are correctly excluded.
    """
    dates: list[str] = []
    cursor = _last_trading_day(Market.CN_A)
    while len(dates) < lookback_days:
        dates.append(cursor.strftime("%Y%m%d"))
        cursor = _last_trading_day(Market.CN_A, before=cursor - timedelta(days=1))
    return dates

def _recent_date_window(*, lookback_days: int) -> tuple[str, str]:
    """Return (oldest, newest) trade-date strings for the last *lookback_days* A-share sessions."""
    dates = _candidate_trade_dates(lookback_days=lookback_days)
    if not dates:
        today = _last_trading_day(Market.CN_A).strftime("%Y%m%d")
        return today, today
    return dates[-1], dates[0]

def _row_text(row: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = _clean_text(row.get(key))
        if value is not None:
            return value
    return None

def _row_number(row: dict[str, Any], *keys: str, scale: float = 1.0) -> float | None:
    for key in keys:
        value = _to_float(row.get(key), scale=scale)
        if value is not None:
            return value
    return None

def _row_int(row: dict[str, Any], *keys: str) -> int | None:
    for key in keys:
        value = _to_int(row.get(key))
        if value is not None:
            return value
    return None

def _symbol_variants(symbol: str) -> set[str]:
    numeric = _numeric_code(symbol)
    return {
        numeric,
        numeric.lstrip("0"),
        symbol,
        symbol.upper(),
        symbol.lower(),
    }

def _code_from_row(row: dict[str, Any]) -> str | None:
    for key in ("代码", "股票代码", "证券代码", "标的证券代码", "证券代码", "股票代码", "symbol"):
        raw = row.get(key)
        if raw in (None, ""):
            continue
        digits = re.sub(r"\D", "", str(raw))
        if len(digits) >= 5:
            return digits[-6:].zfill(6)
        normalized = str(raw).strip()
        if normalized:
            return normalized
    return None

def _match_symbol_rows(rows: list[dict[str, Any]], symbol: str) -> list[dict[str, Any]]:
    variants = _symbol_variants(symbol)
    matched: list[dict[str, Any]] = []
    for row in rows:
        code = _code_from_row(row)
        if code is None:
            continue
        if code in variants or code.lstrip("0") in variants:
            matched.append(row)
    return matched

def _dataframe_symbol_rows(df: Any, symbol: str) -> list[dict[str, Any]]:
    if df is None or getattr(df, "empty", True):
        return []

    candidate_code_columns = ("代码", "股票代码", "证券代码", "标的证券代码", "symbol")
    columns = list(getattr(df, "columns", ()))
    variants = _symbol_variants(symbol)
    for column in candidate_code_columns:
        if column not in columns:
            continue
        try:
            filtered_df = df[df[column].astype(str).str.replace(r"\D", "", regex=True).str[-6:].str.zfill(6).isin(variants)]
        except Exception:
            filtered_df = None
        if filtered_df is not None and not getattr(filtered_df, "empty", True):
            return filtered_df.to_dict("records")

    return _match_symbol_rows(df.to_dict("records"), symbol)

def _dataframe_records(df: Any, *, retained_columns: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
    if df is None or getattr(df, "empty", True):
        return []

    trimmed_df = df
    if retained_columns:
        columns = list(getattr(trimmed_df, "columns", ()))
        selected_columns = [column for column in retained_columns if column in columns]
        if selected_columns and hasattr(trimmed_df, "loc"):
            trimmed_df = trimmed_df.loc[:, selected_columns]
    return trimmed_df.to_dict("records")

def _first_dataframe_record(df: Any, *, retained_columns: tuple[str, ...] | None = None) -> dict[str, Any] | None:
    records = _dataframe_records(df, retained_columns=retained_columns)
    if not records:
        return None
    return records[0]

def _unique_non_empty_strings(*groups: Any) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for group in groups:
        if not isinstance(group, (list, tuple, set)):
            continue
        for value in group:
            if not isinstance(value, str):
                continue
            stripped = value.strip()
            if not stripped or stripped in seen:
                continue
            seen.add(stripped)
            normalized.append(stripped)
    return normalized

def _provider_attempt_outcome_value(attempt: ProviderAttempt) -> str:
    outcome = getattr(attempt, "outcome", None)
    return outcome.value if hasattr(outcome, "value") else str(outcome)

def _remove_string_flag(values: list[str], flag: str) -> list[str]:
    return [value for value in values if value != flag]

__all__ = [
    '_now_iso',
    '_extract_date_text',
    '_apply_assumed_unit',
    '_parse_text_number',
    '_to_float',
    '_to_int',
    '_fmt_pct',
    '_numeric_code',
    '_akshare_module',
    '_run_silently',
    '_clean_text',
    '_clean_metric',
    '_format_date_text',
    '_format_date_compact',
    '_parse_iso_like_date',
    '_trade_date_within_days',
    '_is_known_empty_result_error',
    '_is_known_public_data_route_error',
    '_candidate_trade_dates',
    '_recent_date_window',
    '_row_text',
    '_row_number',
    '_row_int',
    '_symbol_variants',
    '_code_from_row',
    '_match_symbol_rows',
    '_dataframe_symbol_rows',
    '_dataframe_records',
    '_first_dataframe_record',
    '_unique_non_empty_strings',
    '_provider_attempt_outcome_value',
    '_remove_string_flag',
]
