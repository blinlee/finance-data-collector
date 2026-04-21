from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import httpx

from finance_data_collector.enums import Market
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ProviderRouteRole
from finance_data_collector.providers.jin10 import (
    fetch_jin10_calendar,
    fetch_jin10_etf_dates,
    fetch_jin10_etf_report,
    fetch_jin10_events,
    fetch_jin10_flash,
    fetch_jin10_holidays,
    fetch_jin10_xnews_detail,
    fetch_jin10_xnews_listing,
)

_EASTMONEY_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://quote.eastmoney.com/",
}
_TENCENT_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://gu.qq.com/",
}
_GENERIC_HEADERS = {"User-Agent": "Mozilla/5.0"}


@dataclass(frozen=True)
class AhRuntimeBundle:
    quote_snapshot: dict[str, Any]
    basics: dict[str, Any]
    ratios: dict[str, Any]
    context: dict[str, Any]
    recent_bars: list[dict[str, Any]]
    history_bars: list[dict[str, Any]]
    price_metrics: dict[str, Any]
    heat_snapshot: dict[str, Any]
    heat_metrics: dict[str, Any]
    benchmark_snapshot: dict[str, Any]
    relative_strength: dict[str, Any]
    benchmark_metrics: dict[str, Any]
    dimension_attempts: dict[str, list[ProviderAttempt]]
    dimension_sources: dict[str, list[str]]


@dataclass(frozen=True)
class ExternalRuntimeBundle:
    macro_bundle: dict[str, Any]
    global_inputs: dict[str, Any]
    dimension_attempts: dict[str, list[ProviderAttempt]]
    dimension_sources: dict[str, list[str]]


class LiveFetchError(RuntimeError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _attempt(provider: str, fetcher, *, detail: str) -> tuple[Any, ProviderAttempt]:
    last_exc: Exception | None = None
    for _ in range(3):
        try:
            payload = fetcher()
            has_payload = _payload_has_data(payload)
            return payload, ProviderAttempt(
                provider=provider,
                route_role=ProviderRouteRole.MAINLINE_PUBLIC,
                attempted=True,
                outcome=ProviderAttemptOutcome.AVAILABLE if has_payload else ProviderAttemptOutcome.INSUFFICIENT,
                detail=detail if has_payload else f"{detail}: provider returned no usable payload",
            )
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            last_exc = exc

    return None, ProviderAttempt(
        provider=provider,
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=True,
        outcome=ProviderAttemptOutcome.RUNTIME_FAILED,
        detail=f"{detail}: {type(last_exc).__name__}: {last_exc}",
    )


def _payload_has_data(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(_payload_has_data(item) for item in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_payload_has_data(item) for item in value)
    return True


def _http_get_json(url: str, *, headers: dict[str, str], timeout: float = 20.0) -> Any:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.json()


def _http_get_text(url: str, *, headers: dict[str, str], timeout: float = 20.0) -> str:
    response = httpx.get(url, headers=headers, timeout=timeout, follow_redirects=True)
    response.raise_for_status()
    return response.text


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

def _tencent_symbol(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "sh" if exchange in {"SSE", "SH"} else "sz"
        return f"{prefix}{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"hk{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for tencent feed: {target_context.market}")


def _eastmoney_secid(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "1" if exchange in {"SSE", "SH"} else "0"
        return f"{prefix}.{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"116.{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for eastmoney feed: {target_context.market}")




def _price_scale(target_context: TargetContext) -> float:
    return 1000.0 if target_context.market is Market.HK else 100.0

def _benchmark_symbol(target_context: TargetContext) -> tuple[str, str]:
    if target_context.market is Market.CN_A:
        return "sh000300", "沪深300"
    if target_context.market is Market.HK:
        return "hkHSI", "恒生指数"
    raise LiveFetchError(f"unsupported target market for benchmark feed: {target_context.market}")


def _fetch_eastmoney_quote(target_context: TargetContext) -> dict[str, Any]:
    fields = "f43,f44,f45,f46,f47,f48,f57,f58,f60,f116,f117,f127,f162,f167,f168,f169,f170,f171,f173,f189"
    secid = _eastmoney_secid(target_context)
    payload = _http_get_json(
        f"https://push2delay.eastmoney.com/api/qt/stock/get?secid={secid}&fields={fields}",
        headers=_EASTMONEY_HEADERS,
    )
    data = payload.get("data") or {}
    if not data:
        raise LiveFetchError(f"eastmoney returned empty quote payload for {secid}")
    return data


def _parse_tencent_quote(raw: str) -> dict[str, Any]:
    prefix, _, body = raw.partition('="')
    if not body:
        raise LiveFetchError("tencent quote payload is malformed")
    payload = body.rsplit('"', 1)[0]
    fields = payload.split("~")
    if len(fields) < 35:
        raise LiveFetchError("tencent quote payload is too short")
    timestamp = fields[30] if len(fields[30]) == 14 else fields[30]
    pb_candidates = [_to_float(fields[index]) for index in (46, 58) if len(fields) > index]
    pb = next((value for value in pb_candidates if value not in (None, 0)), None)
    return {
        "name": fields[1],
        "symbol": fields[2],
        "last_price": _to_float(fields[3]),
        "prev_close": _to_float(fields[4]),
        "open": _to_float(fields[5]),
        "volume": _to_float(fields[6]),
        "timestamp": timestamp,
        "change_amount": _to_float(fields[31]),
        "pct_change": _to_float(fields[32]),
        "high": _to_float(fields[33]),
        "low": _to_float(fields[34]),
        "pe_ttm": _to_float(fields[39]) if len(fields) > 39 else None,
        "pb": pb,
        "market_cap_hint": _to_float(fields[44]) if len(fields) > 44 else None,
    }


def _fetch_tencent_quote(symbol: str) -> dict[str, Any]:
    raw = _http_get_text(f"https://qt.gtimg.cn/q={symbol}", headers=_TENCENT_HEADERS)
    return _parse_tencent_quote(raw.strip())


def _fetch_tencent_bars(symbol: str, *, limit: int = 65) -> list[dict[str, Any]]:
    raw = _http_get_json(
        f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={symbol},day,,,{limit},qfq",
        headers=_TENCENT_HEADERS,
    )
    data = raw.get("data") or {}
    if not data:
        raise LiveFetchError(f"tencent kline returned empty payload for {symbol}")
    series_root = next(iter(data.values()))
    series = series_root.get("qfqday") or series_root.get("day") or []
    if not series:
        raise LiveFetchError(f"tencent kline returned no day bars for {symbol}")

    normalized: list[dict[str, Any]] = []
    previous_close: float | None = None
    for row in series:
        if len(row) < 6:
            continue
        bar = {
            "date": row[0],
            "open": _to_float(row[1]),
            "close": _to_float(row[2]),
            "high": _to_float(row[3]),
            "low": _to_float(row[4]),
            "volume": _to_float(row[5]),
        }
        if previous_close is not None and bar["close"] is not None:
            change_amount = bar["close"] - previous_close
            bar["prev_close"] = previous_close
            bar["change_amount"] = round(change_amount, 4)
            if previous_close != 0:
                bar["pct_change"] = round(change_amount / previous_close * 100, 4)
        previous_close = bar["close"]
        normalized.append(bar)
    return normalized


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


def _price_window_metrics(bars: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "recent_bar_count": min(len(bars), 5),
        "history_bar_count": max(len(bars) - min(len(bars), 5), 0),
        "return_5d": _trailing_return(bars, 5),
        "return_20d": _trailing_return(bars, 20),
    }


def _relative_strength(target_bars: list[dict[str, Any]], benchmark_bars: list[dict[str, Any]]) -> dict[str, Any]:
    target_5d = _trailing_return(target_bars, 5)
    benchmark_5d = _trailing_return(benchmark_bars, 5)
    target_20d = _trailing_return(target_bars, 20)
    benchmark_20d = _trailing_return(benchmark_bars, 20)
    vs_benchmark_5d = None
    if target_5d is not None and benchmark_5d is not None:
        vs_benchmark_5d = round(target_5d - benchmark_5d, 4)
    vs_benchmark_20d = None
    if target_20d is not None and benchmark_20d is not None:
        vs_benchmark_20d = round(target_20d - benchmark_20d, 4)

    score_candidates = [value for value in (vs_benchmark_5d, vs_benchmark_20d) if value is not None]
    return {
        "vs_benchmark_5d": vs_benchmark_5d,
        "vs_benchmark_20d": vs_benchmark_20d,
        "excess_return_20d": vs_benchmark_20d,
        "relative_strength_score": round(sum(score_candidates) / len(score_candidates), 4)
        if score_candidates
        else None,
    }


def fetch_ah_runtime_bundle(target_context: TargetContext) -> AhRuntimeBundle:
    eastmoney_data, eastmoney_attempt = _attempt(
        "eastmoney_public",
        lambda: _fetch_eastmoney_quote(target_context),
        detail="eastmoney quote/profile route executed",
    )
    tencent_symbol = _tencent_symbol(target_context)
    target_quote, target_quote_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_quote(tencent_symbol),
        detail="tencent quote route executed",
    )
    bars, tencent_bars_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_bars(tencent_symbol),
        detail="tencent kline route executed",
    )
    benchmark_symbol, benchmark_name = _benchmark_symbol(target_context)
    benchmark_quote, benchmark_quote_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_quote(benchmark_symbol),
        detail=f"tencent benchmark quote route executed for {benchmark_symbol}",
    )
    benchmark_bars, benchmark_bars_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_bars(benchmark_symbol),
        detail=f"tencent benchmark kline route executed for {benchmark_symbol}",
    )

    eastmoney_data = eastmoney_data or {}
    target_quote = target_quote or {}
    bars = bars or []
    benchmark_quote = benchmark_quote or {}
    benchmark_bars = benchmark_bars or []

    price_scale = _price_scale(target_context)
    quote_snapshot = {
        "last_price": _to_float(eastmoney_data.get("f43"), scale=price_scale),
        "open": _to_float(eastmoney_data.get("f46"), scale=price_scale),
        "high": _to_float(eastmoney_data.get("f44"), scale=price_scale),
        "low": _to_float(eastmoney_data.get("f45"), scale=price_scale),
        "prev_close": _to_float(eastmoney_data.get("f60"), scale=price_scale),
        "volume": _to_float(eastmoney_data.get("f47")),
        "amount": _to_float(eastmoney_data.get("f48")),
        "turnover_ratio": _to_float(eastmoney_data.get("f168"), scale=100),
        "pct_change": _to_float(eastmoney_data.get("f170"), scale=100),
        "change_amount": _to_float(eastmoney_data.get("f169"), scale=price_scale),
        "amplitude": _to_float(eastmoney_data.get("f171"), scale=100),
    }
    quote_snapshot = {key: value for key, value in quote_snapshot.items() if value is not None}
    if not quote_snapshot and target_quote:
        quote_snapshot = {
            "last_price": target_quote.get("last_price"),
            "open": target_quote.get("open"),
            "high": target_quote.get("high"),
            "low": target_quote.get("low"),
            "prev_close": target_quote.get("prev_close"),
            "volume": target_quote.get("volume"),
            "pct_change": target_quote.get("pct_change"),
            "change_amount": target_quote.get("change_amount"),
        }
        quote_snapshot = {key: value for key, value in quote_snapshot.items() if value is not None}
    if quote_snapshot:
        quote_snapshot["provider_observed_at"] = _now_iso()

    basics = {}
    if eastmoney_data:
        basics = {
            "industry": eastmoney_data.get("f127"),
            "listing_board": target_context.exchange or ("HKEX" if target_context.market is Market.HK else "SSE"),
            "inception_date": str(eastmoney_data.get("f189")) if eastmoney_data.get("f189") else None,
        }
        basics = {key: value for key, value in basics.items() if value not in (None, "")}

    ratios = {
        "pe_ttm": _to_float(eastmoney_data.get("f162"), scale=100),
        "pb": _to_float(eastmoney_data.get("f167"), scale=100),
        "market_cap": _to_float(eastmoney_data.get("f116")),
        "float_market_cap": _to_float(eastmoney_data.get("f117")),
        "turnover_ratio": _to_float(eastmoney_data.get("f168"), scale=100),
        "dividend_yield": _to_float(eastmoney_data.get("f173")),
    }
    used_tencent_ratio_fields = False
    if (ratios.get("pe_ttm") in (None, 0) or ratios.get("pb") in (None, 0)) and target_quote:
        if ratios.get("pe_ttm") in (None, 0) and target_quote.get("pe_ttm") not in (None, 0):
            ratios["pe_ttm"] = target_quote.get("pe_ttm")
            used_tencent_ratio_fields = True
        if ratios.get("pb") in (None, 0) and target_quote.get("pb") not in (None, 0):
            ratios["pb"] = target_quote.get("pb")
            used_tencent_ratio_fields = True
    ratios = {key: value for key, value in ratios.items() if value is not None}

    context = {}
    if eastmoney_data:
        context = {
            "industry": {"level_1": eastmoney_data.get("f127")} if eastmoney_data.get("f127") else {},
            "board": {"name": target_context.exchange or benchmark_name} if eastmoney_data.get("f127") else {},
            "concepts": [],
            "peers": [],
        }

    heat_snapshot = {
        "turnover": quote_snapshot.get("amount"),
        "turnover_ratio": quote_snapshot.get("turnover_ratio"),
        "volume": quote_snapshot.get("volume"),
    }
    if not any(value is not None for value in heat_snapshot.values()) and target_quote:
        heat_snapshot = {"volume": target_quote.get("volume")}
    heat_snapshot = {key: value for key, value in heat_snapshot.items() if value is not None}
    heat_metrics = {
        "target_pct_change": quote_snapshot.get("pct_change"),
        "target_change_amount": quote_snapshot.get("change_amount"),
    }
    heat_metrics = {key: value for key, value in heat_metrics.items() if value is not None}

    recent_bars = bars[-5:] if len(bars) > 5 else list(bars)
    history_bars = bars[-60:] if len(bars) > 5 else list(bars)
    price_metrics = _price_window_metrics(bars)

    benchmark_snapshot = {
        "benchmark_symbol": benchmark_quote.get("symbol") or benchmark_symbol,
        "benchmark_name": benchmark_quote.get("name") or benchmark_name,
        "benchmark_last_price": benchmark_quote.get("last_price"),
        "benchmark_pct_change": benchmark_quote.get("pct_change"),
        "benchmark_high": benchmark_quote.get("high"),
        "benchmark_low": benchmark_quote.get("low"),
        "benchmark_quote_time": benchmark_quote.get("timestamp"),
    }
    benchmark_snapshot = {key: value for key, value in benchmark_snapshot.items() if value is not None}
    relative_strength = _relative_strength(bars, benchmark_bars)
    benchmark_metrics = {
        "target_return_5d": _trailing_return(bars, 5),
        "target_return_20d": _trailing_return(bars, 20),
        "benchmark_return_5d": _trailing_return(benchmark_bars, 5),
        "benchmark_return_20d": _trailing_return(benchmark_bars, 20),
    }
    benchmark_metrics = {key: value for key, value in benchmark_metrics.items() if value is not None}

    dimension_attempts = {
        "D1": [eastmoney_attempt, target_quote_attempt],
        "D2": [tencent_bars_attempt],
        "D3": [eastmoney_attempt],
        "D4": [eastmoney_attempt, target_quote_attempt],
        "D5": [eastmoney_attempt],
        "D8": [eastmoney_attempt, target_quote_attempt],
        "D14": [benchmark_quote_attempt, benchmark_bars_attempt],
    }
    dimension_sources = {
        "D1": (["eastmoney_public"] if eastmoney_data else (["tencent_quote"] if quote_snapshot else [])),
        "D2": ["tencent_quote"] if recent_bars or history_bars else [],
        "D3": ["eastmoney_public"] if basics else [],
        "D4": (["eastmoney_public", "tencent_quote"] if ratios and used_tencent_ratio_fields else (["eastmoney_public"] if ratios else [])),
        "D5": ["eastmoney_public"] if context.get("industry") or context.get("board") else [],
        "D8": (["eastmoney_public"] if eastmoney_data else (["tencent_quote"] if heat_snapshot else [])),
        "D14": ["tencent_quote"] if benchmark_snapshot or any(relative_strength.values()) else [],
    }

    return AhRuntimeBundle(
        quote_snapshot=quote_snapshot,
        basics=basics,
        ratios=ratios,
        context=context,
        recent_bars=recent_bars,
        history_bars=history_bars,
        price_metrics=price_metrics,
        heat_snapshot=heat_snapshot,
        heat_metrics=heat_metrics,
        benchmark_snapshot=benchmark_snapshot,
        relative_strength=relative_strength,
        benchmark_metrics=benchmark_metrics,
        dimension_attempts=dimension_attempts,
        dimension_sources=dimension_sources,
    )

_JIN10_FLASH_KEYWORDS = (
    "fed",
    "ecb",
    "boj",
    "tariff",
    "sanction",
    "opec",
    "oil",
    "cpi",
    "ppi",
    "pmi",
    "payroll",
    "usd",
    "dollar",
    "treasury",
    "yield",
    "geopolit",
    "conflict",
    "war",
    "关税",
    "制裁",
    "原油",
    "油价",
    "地缘",
    "美联储",
    "欧洲央行",
    "日本央行",
    "美元",
    "收益率",
)
_REGION_HINTS = {
    "us": "US",
    "united states": "US",
    "美国": "US",
    "euro": "EU",
    "ecb": "EU",
    "europe": "EU",
    "欧元区": "EU",
    "欧洲": "EU",
    "uk": "UK",
    "britain": "UK",
    "japan": "JP",
    "boj": "JP",
    "日本": "JP",
    "china": "CN",
    "中国": "CN",
    "hong kong": "HK",
    "香港": "HK",
    "middle east": "Middle East",
    "中东": "Middle East",
    "opec": "Global",
}
_JIN10_ETF_SPECS = (
    {
        "attr_id": 1,
        "canonical_id": "etf.us.gld",
        "symbol": "GLD",
        "display_name": "SPDR Gold Shares",
    },
    {
        "attr_id": 2,
        "canonical_id": "etf.us.slv",
        "symbol": "SLV",
        "display_name": "iShares Silver Trust",
    },
)


def _text_blob(*values: Any) -> str:
    return " ".join(str(value) for value in values if isinstance(value, str) and value.strip())


def _region_from_text(*values: Any) -> str:
    blob = _text_blob(*values).lower()
    for needle, region in _REGION_HINTS.items():
        if needle in blob:
            return region
    return "Global"


def _impact_channels(text: str) -> list[str]:
    lowered = text.lower()
    channels: list[str] = []
    for channel, needles in {
        "rates": ("yield", "treasury", "cpi", "ppi", "pmi", "payroll", "利率", "收益率"),
        "fx": ("usd", "dollar", "fx", "汇率", "美元"),
        "commodities": ("oil", "opec", "gold", "silver", "原油", "油价", "黄金", "白银"),
        "equities": ("tariff", "sanction", "export", "关税", "制裁", "股"),
    }.items():
        if any(needle in lowered for needle in needles):
            channels.append(channel)
    return channels or ["equities"]


def _risk_bias(text: str) -> str:
    lowered = text.lower()
    if any(token in lowered for token in ("tariff", "sanction", "conflict", "war", "opec", "关税", "制裁", "冲突", "战争")):
        return "risk_off"
    if any(token in lowered for token in ("cool", "de-escalat", "ceasefire", "回落", "缓和", "停火")):
        return "risk_on"
    return "mixed"


def _urgency(text: str, *, weight: float = 0.5, star: Any = None) -> float:
    score = weight
    if isinstance(star, (int, float, str)) and _to_float(star) is not None:
        score = max(score, min(1.0, (_to_float(star) or 0) / 5))
    if any(token in text.lower() for token in ("tariff", "sanction", "conflict", "war", "关税", "制裁", "冲突")):
        score = max(score, 0.82)
    return round(min(score, 1.0), 2)


def _d16_event(
    *,
    event_id: str,
    title: str,
    source: str,
    event_time: str | None,
    region: str,
    category: str,
    summary: str | None = None,
    evidence_refs: list[str] | None = None,
    uncertainty_flags: list[str] | None = None,
) -> dict[str, Any]:
    text = _text_blob(title, summary)
    return {
        "event_id": event_id,
        "event_time": event_time,
        "region": region,
        "category": category,
        "title": title,
        "source": source,
        "summary": summary,
        "impact_channels": _impact_channels(text),
        "affected_markets": ["cn_a", "hk"],
        "derived_metrics": {
            "global_risk_bias": _risk_bias(text),
            "urgency_score": _urgency(text),
        },
        "evidence_refs": evidence_refs or [],
        "uncertainty_flags": uncertainty_flags or [],
    }


def _fetch_jin10_macro_bundle(target_context: TargetContext) -> dict[str, Any]:
    date_str = datetime.now().date().isoformat()
    events: list[dict[str, Any]] = []
    macro_releases: list[str] = []
    policy_risk_events: list[str] = []
    holiday_context: list[str] = []
    background_explainers: list[str] = []
    uncertainty_flags: list[str] = []

    calendar_rows = fetch_jin10_calendar(date_str)
    for row in calendar_rows[:8]:
        title = _text_blob(row.get("country"), row.get("indicator_name") or row.get("name") or row.get("event_name"), row.get("time_period") or row.get("period"))
        if not title:
            continue
        actual = row.get("actual") or row.get("actual_value")
        forecast = row.get("forecast") or row.get("consensus")
        summary = _text_blob(f"actual={actual}" if actual else None, f"forecast={forecast}" if forecast else None)
        macro_releases.append(title if not summary else f"{title} | {summary}")
        events.append(
            _d16_event(
                event_id=f"jin10-calendar-{row.get('data_id') or row.get('id') or len(events)+1}",
                title=title,
                source="jin10_calendar",
                event_time=row.get("pub_time") or row.get("time") or row.get("public_time"),
                region=_region_from_text(row.get("country"), title),
                category="macro_release",
                summary=summary or None,
                evidence_refs=[f"jin10://calendar/{row.get('data_id') or row.get('id')}"] if row.get("data_id") or row.get("id") else [],
            )
        )

    event_rows = fetch_jin10_events(date_str)
    for row in event_rows[:8]:
        if target_context.market.value in {"cn_a", "hk"} and row.get("country") in {"中国", "香港"}:
            continue
        title = row.get("event_content") or row.get("title") or row.get("content") or row.get("event") or row.get("name")
        title = title if isinstance(title, str) else _text_blob(row.get("country"), row.get("event_content") or row.get("content"))
        title = " ".join(title.strip().split()) if title else ""
        if not title:
            continue
        policy_risk_events.append(title)
        events.append(
            _d16_event(
                event_id=f"jin10-event-{row.get('id') or len(events)+1}",
                title=title,
                source="jin10_event",
                event_time=row.get("event_time") or row.get("pub_time") or row.get("time"),
                region=_region_from_text(row.get("country"), title),
                category="policy" if any(token in title.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "geopolitical",
                summary=row.get("note") if isinstance(row.get("note"), str) else (row.get("remark") if isinstance(row.get("remark"), str) else None),
                evidence_refs=[f"jin10://event/{row.get('id')}"] if row.get("id") else [],
            )
        )

    for row in fetch_jin10_flash(page=1)[:40]:
        content = row.get("content") or row.get("data") or row.get("title") or ""
        if isinstance(content, dict):
            text = " ".join(str(content.get(key) or "") for key in ("title", "content", "source") if content.get(key))
        else:
            text = " ".join(str(content).split())
        if not text or not any(keyword in text.lower() for keyword in _JIN10_FLASH_KEYWORDS):
            continue
        policy_risk_events.append(text)
        events.append(
            _d16_event(
                event_id=f"jin10-flash-{row.get('id') or len(events)+1}",
                title=text[:220],
                source="jin10_flash",
                event_time=row.get("time") or row.get("created_at"),
                region=_region_from_text(text),
                category="policy" if any(token in text.lower() for token in ("tariff", "sanction", "关税", "制裁")) else "risk_event",
                uncertainty_flags=["flash_heuristic_filter"],
            )
        )
        if len(events) >= 12:
            break

    try:
        holiday_payload = fetch_jin10_holidays()
        holiday_rows = holiday_payload.get("data") or holiday_payload.get("holiday") or holiday_payload.get("list") or []
        for row in holiday_rows[:10]:
            if target_context.market.value in {"cn_a", "hk"} and row.get("country") in {"中国", "香港"}:
                continue
            title = _text_blob(row.get("country") or row.get("region"), row.get("name") or row.get("holiday_name"), row.get("description"))
            if not title:
                continue
            holiday_context.append(title)
            events.append(
                _d16_event(
                    event_id=f"jin10-holiday-{row.get('id') or len(events)+1}",
                    title=title,
                    source="jin10_holiday",
                    event_time=row.get("date") or row.get("day"),
                    region=_region_from_text(title),
                    category="holiday",
                    summary=row.get("description") if isinstance(row.get("description"), str) else None,
                    evidence_refs=[f"jin10://holiday/{row.get('id')}"] if row.get("id") else [],
                )
            )
    except Exception:
        uncertainty_flags.append("jin10_holiday_partial")

    try:
        listing = fetch_jin10_xnews_listing(section_id=53, page=1)
        for item in listing[:3]:
            detail = fetch_jin10_xnews_detail(item["article_id"])
            title = detail.get("title") or item.get("title")
            if not title:
                continue
            summary = detail.get("summary") or detail.get("content")
            background_explainers.append(title if not summary else f"{title} | {summary[:120]}")
            events.append(
                _d16_event(
                    event_id=f"jin10-xnews-{item['article_id']}",
                    title=title,
                    source="jin10_xnews",
                    event_time=detail.get("published_at"),
                    region=_region_from_text(title, summary),
                    category="background_explainer",
                    summary=summary[:280] if isinstance(summary, str) else None,
                    evidence_refs=[detail.get("url")] if detail.get("url") else [],
                )
            )
    except Exception:
        uncertainty_flags.append("jin10_xnews_partial")

    return {
        "target_context": target_context,
        "overview": "Jin10 public-only macro context highlights scheduled releases, policy / geopolitical shocks, holiday timing, and long-form explainers.",
        "events": events,
        "macro_releases": macro_releases[:6],
        "policy_risk_events": policy_risk_events[:6],
        "holiday_context": holiday_context[:4],
        "background_explainers": background_explainers[:3],
        "derived_metrics": {
            "global_risk_bias": next((event["derived_metrics"]["global_risk_bias"] for event in events if event.get("derived_metrics")), "mixed"),
            "urgency_score": max((event["derived_metrics"].get("urgency_score") or 0 for event in events if event.get("derived_metrics")), default=0.0),
        },
        "uncertainty_flags": uncertainty_flags,
        "source_providers": ["jin10_public_macro"],
        "attempted_providers": ["jin10_public_macro"],
    }


def _fred_last(series_id: str) -> tuple[float | None, str | None]:
    import pandas as pd

    df = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    date_col = "DATE" if "DATE" in df.columns else ("observation_date" if "observation_date" in df.columns else df.columns[0])
    value_col = [column for column in df.columns if column != date_col][0]
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df.dropna(subset=[value_col])
    if df.empty:
        raise LiveFetchError(f"fred series {series_id} returned no usable rows")
    last = df.iloc[-1]
    return float(last[value_col]), str(last[date_col])


def _fetch_fred_bundle() -> dict[str, Any]:
    us2y, us2y_date = _fred_last("DGS2")
    us10y, us10y_date = _fred_last("DGS10")
    broad_usd_proxy, broad_usd_date = _fred_last("DTWEXBGS")
    return {
        "rates": {
            "us2y": {"canonical_id": "rate.us.2y", "symbol": "UST2Y", "display_name": "US 2Y Treasury Yield", "series": "DGS2", "last": us2y, "unit": "pct", "as_of_date": us2y_date, "provider": "fred"},
            "us10y": {"canonical_id": "rate.us.10y", "symbol": "UST10Y", "display_name": "US 10Y Treasury Yield", "series": "DGS10", "last": us10y, "unit": "pct", "as_of_date": us10y_date, "provider": "fred"},
        },
        "fx": {
            "broad_usd_proxy": {"canonical_id": "fx.us.broad_usd_proxy", "symbol": "DTWEXBGS", "display_name": "Broad USD Index Proxy", "series": "DTWEXBGS", "last": broad_usd_proxy, "as_of_date": broad_usd_date, "is_proxy": True, "provider": "fred"}
        },
    }


def _yf_price_like(symbol: str, name: str, market: str) -> dict[str, Any]:
    import yfinance as yf

    hist = yf.download(symbol, period="3mo", interval="1d", auto_adjust=False, progress=False, threads=False)
    if hist is None or hist.empty:
        raise LiveFetchError(f"yfinance returned no history for {symbol}")
    close = hist["Close"].dropna()
    latest = float(close.iloc[-1])
    def trailing(days: int) -> float | None:
        return round((latest - float(close.iloc[-days - 1])) / float(close.iloc[-days - 1]) * 100, 4) if len(close) > days else None
    def gap(window: int) -> float | None:
        if len(close) < window:
            return None
        ma = float(close.tail(window).mean())
        return round((latest - ma) / ma * 100, 4) if ma else None
    return {
        "canonical_id": f"index.{market}.{symbol.lower().replace('^', '').replace('=', '_').replace('.', '_')}",
        "symbol": symbol,
        "display_name": name,
        "target_market": market,
        "provider": "yfinance",
        "price_like": {"latest_value": latest, "change_5d": trailing(5), "change_20d": trailing(20), "change_60d": trailing(60), "vs_ma20_pct": gap(20), "vs_ma60_pct": gap(60), "provider_observed_at": _now_iso()},
    }


def _fetch_yfinance_bundle() -> dict[str, Any]:
    bundle = {"equity_indices": [], "volatility": {}}
    for symbol, name, market in [
        ("^GSPC", "S&P 500", "us"),
        ("^HSI", "Hang Seng Index", "hk"),
        ("000300.SS", "CSI 300", "cn"),
    ]:
        try:
            bundle["equity_indices"].append(_yf_price_like(symbol, name, market))
        except Exception:
            continue
    try:
        vix = _yf_price_like("^VIX", "CBOE Volatility Index", "us")
        bundle["volatility"] = {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "^VIX",
                "display_name": "CBOE Volatility Index",
                "last": vix["price_like"]["latest_value"],
                "change_pct": vix["price_like"]["change_5d"],
                "provider_observed_at": vix["price_like"].get("provider_observed_at"),
                "provider": "yfinance",
            },
            "vix_backup": {},
        }
    except Exception:
        bundle["volatility"] = {"vix": {}, "vix_backup": {}}
    if not bundle["equity_indices"] and not bundle["volatility"].get("vix"):
        raise LiveFetchError("yfinance primary family unavailable")
    return bundle


def _frame_pick(frame, *, codes: tuple[str, ...] = (), name_tokens: tuple[str, ...] = ()): 
    subset = frame[frame["代码"].astype(str).isin(codes)] if codes else frame.iloc[0:0]
    if subset.empty and name_tokens:
        mask = frame["名称"].astype(str).str.contains("|".join(name_tokens), case=False, na=False)
        subset = frame[mask]
    if subset.empty:
        return None
    subset = subset.copy()
    subset["最新价_num"] = subset["最新价"].apply(_to_float)
    prev_col = "昨结" if "昨结" in subset.columns else ("昨收价" if "昨收价" in subset.columns else None)
    subset["昨结_num"] = subset[prev_col].apply(_to_float) if prev_col else None
    subset["持仓量_num"] = subset.get("持仓量", 0).apply(_to_float) if "持仓量" in subset.columns else 0
    subset = subset.sort_values(by=["最新价_num", "昨结_num", "持仓量_num"], ascending=False, na_position="last")
    return subset.iloc[0]


def _last_with_fallback(row) -> tuple[float | None, str]:
    latest = _to_float(row.get("最新价"))
    if latest is not None:
        return latest, "latest"
    return _to_float(row.get("昨结") if row.get("昨结") is not None else row.get("昨收价")), "latest_close"


def _fetch_akshare_bundle() -> dict[str, Any]:
    import akshare as ak

    index_df = ak.index_global_spot_em()
    futures_df = ak.futures_global_spot_em()

    def spot_entry(name_token: str, *, symbol: str, display_name: str, market: str, region: str | None = None) -> dict[str, Any] | None:
        row = _frame_pick(index_df, name_tokens=(name_token,))
        if row is None:
            return None
        return {
            "canonical_id": f"index.{market}.{symbol.lower().replace('^', '').replace('.', '_')}",
            "symbol": symbol,
            "display_name": display_name,
            "target_market": market,
            "region": region or market.upper(),
            "provider": "akshare",
            "price_like": {"latest_value": _to_float(row.get("最新价")), "provider_observed_at": _now_iso()},
        }

    equity_indices = [
        item for item in [
            spot_entry("标普", symbol="^GSPC", display_name="S&P 500", market="us", region="US"),
            spot_entry("纳斯达克", symbol="^IXIC", display_name="Nasdaq Composite", market="us", region="US"),
            spot_entry("道琼斯", symbol="^DJI", display_name="Dow Jones Industrial Average", market="us", region="US"),
            spot_entry("日经", symbol="^N225", display_name="Nikkei 225", market="global", region="JP"),
            spot_entry("KOSPI|韩国KOSPI", symbol="^KS11", display_name="KOSPI", market="global", region="KR"),
            spot_entry("沪深300", symbol="000300.SS", display_name="CSI 300", market="cn", region="CN"),
            spot_entry("恒生指数", symbol="^HSI", display_name="Hang Seng Index", market="hk", region="HK"),
        ] if item is not None
    ]

    dxy_row = _frame_pick(index_df, name_tokens=("美元指数",))
    dxy_last = _to_float(dxy_row.get("最新价")) if dxy_row is not None else None
    dxy_change_pct = _to_float(dxy_row.get("涨跌幅")) if dxy_row is not None else None

    def futures_entry(*, codes: tuple[str, ...], names: tuple[str, ...], symbol: str, display_name: str, canonical_id: str, category: str | None = None, region: str | None = None, history_status: str | None = None):
        row = _frame_pick(futures_df, codes=codes, name_tokens=names)
        if row is None:
            return None
        last, observation_type = _last_with_fallback(row)
        payload = {"canonical_id": canonical_id, "symbol": symbol, "display_name": display_name, "last": last, "change_pct": _to_float(row.get("涨跌幅")), "provider": "akshare", "provider_observed_at": _now_iso(), "observation_type": observation_type}
        if category is not None:
            payload["category"] = category
        if region is not None:
            payload["region"] = region
        if history_status is not None:
            payload["history_status"] = history_status
        return payload

    return {
        "equity_indices": equity_indices,
        "fx": {"dxy": {"canonical_id": "fx.us.dxy", "symbol": "DXY", "display_name": "US Dollar Index", "last": dxy_last, "change_pct": dxy_change_pct, "provider_observed_at": _now_iso(), "provider": "akshare"} if dxy_last is not None else {}},
        "index_futures": [item for item in [
            futures_entry(codes=("ES00Y",), names=("E-MINI标普500指数期货连续",), symbol="ES=F", display_name="E-mini S&P 500", canonical_id="futures.us.es_continuous", region="US"),
            futures_entry(codes=("NQ00Y",), names=("E-MINI纳斯达克100指数期货连续",), symbol="NQ=F", display_name="E-mini Nasdaq 100", canonical_id="futures.us.nq_continuous", region="US"),
            futures_entry(codes=("YM00Y",), names=("小型道琼斯指数期货连续",), symbol="YM=F", display_name="Mini Dow Jones", canonical_id="futures.us.ym_continuous", region="US"),
        ] if item is not None],
        "commodities": [item for item in [
            futures_entry(codes=("GC00Y",), names=("COMEX黄金连续",), symbol="GC=F", display_name="Gold", canonical_id="commodity.xauusd.futures", category="precious_metal"),
            futures_entry(codes=("SI00Y",), names=("COMEX白银连续",), symbol="SI=F", display_name="Silver", canonical_id="commodity.xagusd.futures", category="precious_metal"),
            futures_entry(codes=("CL00Y",), names=("NYMEX原油连续",), symbol="CL=F", display_name="WTI", canonical_id="commodity.wti.futures", category="energy", history_status="partial"),
            futures_entry(codes=(), names=("布伦特原油",), symbol="BZ=F", display_name="Brent", canonical_id="commodity.brent.futures", category="energy", history_status="partial"),
        ] if item is not None],
    }


def _jin10_etf_entry(spec: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any] | None:
    keys = payload.get("keys") or []
    values = payload.get("values") or []
    if not keys or not values:
        return None

    latest_row = values[0]
    if not isinstance(latest_row, list):
        return None

    headers = [item.get("name") if isinstance(item, dict) else None for item in keys]
    row_map = {
        str(header): latest_row[idx]
        for idx, header in enumerate(headers)
        if isinstance(header, str) and idx < len(latest_row)
    }
    latest_value = _to_float(row_map.get("总库存"))
    if latest_value is None:
        return None

    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "metric": "holdings_ton",
        "latest_value": latest_value,
        "change_1d": _to_float(row_map.get("增持/减持")),
        "as_of_date": str(row_map.get("日期")) if row_map.get("日期") is not None else None,
        "total_value_usd": _to_float(row_map.get("总价值")),
        "provider": "jin10_etf_flows",
    }


def _fetch_jin10_etf_bundle() -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    last_exc: Exception | None = None

    for spec in _JIN10_ETF_SPECS:
        try:
            dates = fetch_jin10_etf_dates(attr_id=spec["attr_id"])
            if not dates:
                continue
            payload = fetch_jin10_etf_report(attr_id=spec["attr_id"], max_date=dates[0])
            entry = _jin10_etf_entry(spec, payload)
            if entry is not None:
                entries.append(entry)
        except Exception as exc:  # pragma: no cover - network/runtime dependent
            last_exc = exc
            continue

    if entries:
        return {"etf_flows": entries}
    if last_exc is not None:
        raise LiveFetchError(f"jin10 etf flow fetch failed: {type(last_exc).__name__}: {last_exc}")
    return {"etf_flows": []}


def _derive_global_metrics(global_inputs: dict[str, Any]) -> dict[str, Any]:
    equities = global_inputs.get("equity_indices") or []
    fx = global_inputs.get("fx") or {}
    rates = global_inputs.get("rates") or {}
    dxy = (fx.get("dxy") or {}).get("last")
    us10y = (rates.get("us10y") or {}).get("last")
    us2y = (rates.get("us2y") or {}).get("last")
    positive = sum(1 for entry in equities if ((entry.get("price_like") or {}).get("change_5d") or 0) > 0)
    negative = sum(1 for entry in equities if ((entry.get("price_like") or {}).get("change_5d") or 0) < 0)
    if negative > positive or (dxy is not None and dxy >= 104.5):
        risk_mode = "risk_off"
    elif positive > negative and (dxy is None or dxy < 103.0):
        risk_mode = "risk_on"
    else:
        risk_mode = "mixed"
    return {
        "global_risk_mode": risk_mode,
        "asia_open_pressure": "watch_usd_and_rates",
        "commodity_shock_signal": "monitor_energy" if len(global_inputs.get("commodities") or []) < 4 else "stable",
        "block_recency": {
            "equity_indices": _now_iso() if equities else None,
            "fx": _now_iso() if fx else None,
            "rates": (rates.get("us10y") or {}).get("as_of_date") or (rates.get("us2y") or {}).get("as_of_date"),
        },
        "curve_10y_2y_bps": round(((us10y - us2y) * 100), 4) if us10y is not None and us2y is not None else None,
    }



def _global_input_providers(global_inputs: dict[str, Any]) -> list[str]:
    providers: list[str] = []
    seen: set[str] = set()

    def add(value: Any) -> None:
        if not isinstance(value, str) or not value or value in seen:
            return
        seen.add(value)
        providers.append(value)

    for entry in global_inputs.get("equity_indices") or []:
        add(entry.get("provider"))
    for entry in global_inputs.get("index_futures") or []:
        add(entry.get("provider"))
    for entry in global_inputs.get("commodities") or []:
        add(entry.get("provider"))
    for entry in global_inputs.get("etf_flows") or []:
        add(entry.get("provider"))
    for key in ["dxy", "broad_usd_proxy"]:
        add(((global_inputs.get("fx") or {}).get(key) or {}).get("provider"))
    for key in ["us2y", "us10y"]:
        add(((global_inputs.get("rates") or {}).get(key) or {}).get("provider"))
    if (global_inputs.get("volatility") or {}).get("vix"):
        add(((global_inputs.get("volatility") or {}).get("vix") or {}).get("provider"))
    add("local_derived")
    return providers

def fetch_external_runtime_bundle(target_context: TargetContext) -> ExternalRuntimeBundle:
    macro_bundle, d16_attempt = _attempt("jin10_public_macro", lambda: _fetch_jin10_macro_bundle(target_context), detail="Jin10 public-only macro context route executed")
    yfinance_bundle, yfinance_attempt = _attempt("yfinance", _fetch_yfinance_bundle, detail="yfinance global regime route executed")
    fred_bundle, fred_attempt = _attempt("fred", _fetch_fred_bundle, detail="FRED rates / broad USD route executed")
    akshare_bundle, akshare_attempt = _attempt("akshare", _fetch_akshare_bundle, detail="AKShare global board route executed")
    jin10_etf_bundle, jin10_etf_attempt = _attempt("jin10_etf_flows", _fetch_jin10_etf_bundle, detail="Jin10 ETF DataCenter route executed")

    macro_bundle = macro_bundle or {"target_context": target_context, "events": [], "macro_releases": [], "policy_risk_events": [], "holiday_context": [], "background_explainers": [], "derived_metrics": {}, "attempted_providers": ["jin10_public_macro"]}
    yfinance_bundle = yfinance_bundle or {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}}
    fred_bundle = fred_bundle or {"rates": {}, "fx": {}}
    akshare_bundle = akshare_bundle or {"equity_indices": [], "fx": {}, "index_futures": [], "commodities": []}
    jin10_etf_bundle = jin10_etf_bundle or {"etf_flows": []}

    global_inputs = {
        "target_context": target_context,
        "equity_indices": list(yfinance_bundle.get("equity_indices") or []) + list(akshare_bundle.get("equity_indices") or []),
        "index_futures": list(akshare_bundle.get("index_futures") or []),
        "volatility": yfinance_bundle.get("volatility") or {"vix": {}, "vix_backup": {}},
        "fx": {**(fred_bundle.get("fx") or {}), **(akshare_bundle.get("fx") or {})},
        "rates": fred_bundle.get("rates") or {},
        "commodities": list(akshare_bundle.get("commodities") or []),
        "etf_flows": list(jin10_etf_bundle.get("etf_flows") or []),
        "provider_stack": ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
        "derived_metrics": {},
        "uncertainty_flags": ["exact_dxy_history_partial"],
    }
    if not (global_inputs["volatility"].get("vix") or {}).get("last"):
        global_inputs["uncertainty_flags"].append("vix_primary_unavailable")
    global_inputs["derived_metrics"] = _derive_global_metrics(global_inputs)

    dimension_attempts = {
        "D16": [d16_attempt],
        "D17": [yfinance_attempt, fred_attempt, akshare_attempt, jin10_etf_attempt],
    }
    dimension_sources = {
        "D16": ["jin10_public_macro"] if macro_bundle.get("events") or macro_bundle.get("macro_releases") or macro_bundle.get("policy_risk_events") else [],
        "D17": _global_input_providers(global_inputs),
    }
    return ExternalRuntimeBundle(macro_bundle=macro_bundle, global_inputs=global_inputs, dimension_attempts=dimension_attempts, dimension_sources=dimension_sources)
