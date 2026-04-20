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


def _fetch_cnbc_quote(symbol: str) -> dict[str, Any]:
    payload = _http_get_json(
        f"https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols={symbol}&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json",
        headers=_GENERIC_HEADERS,
    )
    quotes = payload.get("FormattedQuoteResult", {}).get("FormattedQuote", [])
    if not quotes or quotes[0].get("code") != 0:
        raise LiveFetchError(f"CNBC quote lookup failed for {symbol}")
    quote = quotes[0]
    return {
        "symbol": quote.get("symbol") or symbol,
        "display_name": quote.get("name") or quote.get("shortName") or symbol,
        "last": _to_float(quote.get("last")),
        "change_pct": _to_float(quote.get("change_pct")),
        "change": _to_float(quote.get("change")),
        "time": quote.get("last_time") or quote.get("last_timedate"),
        "provider": "cnbc_quote",
    }


def _fetch_stooq_quote(symbol: str) -> dict[str, Any]:
    raw = _http_get_text(f"https://stooq.com/q/l/?s={symbol}&i=d", headers=_GENERIC_HEADERS)
    line = raw.strip().splitlines()[0]
    parts = [part.strip() for part in line.split(",")]
    if len(parts) < 7 or parts[1] == "N/D":
        raise LiveFetchError(f"stooq quote lookup failed for {symbol}")
    return {
        "symbol": parts[0],
        "date": parts[1],
        "time": parts[2],
        "open": _to_float(parts[3]),
        "high": _to_float(parts[4]),
        "low": _to_float(parts[5]),
        "last": _to_float(parts[6]),
        "provider": "stooq_public",
    }


def _index_price_like(snapshot: dict[str, Any], *, market: str, symbol: str, name: str) -> dict[str, Any]:
    return {
        "canonical_id": f"index.{market}.{symbol.lower().replace('^', '').replace('.', '_')}",
        "symbol": symbol,
        "display_name": name,
        "target_market": market,
        "provider": snapshot.get("provider"),
        "price_like": {
            "latest_value": snapshot.get("last"),
            "change_5d": snapshot.get("change_pct"),
        },
    }


def fetch_external_runtime_bundle(target_context: TargetContext) -> ExternalRuntimeBundle:
    spx, spx_attempt = _attempt(
        "cnbc_quote",
        lambda: _fetch_cnbc_quote("SPX"),
        detail="CNBC S&P500 quote route executed",
    )
    vix, vix_attempt = _attempt(
        "cnbc_quote",
        lambda: _fetch_cnbc_quote("VIX"),
        detail="CNBC VIX quote route executed",
    )
    us10y, us10y_attempt = _attempt(
        "cnbc_quote",
        lambda: _fetch_cnbc_quote("US10Y"),
        detail="CNBC US10Y quote route executed",
    )
    us2y, us2y_attempt = _attempt(
        "cnbc_quote",
        lambda: _fetch_cnbc_quote("US2Y"),
        detail="CNBC US2Y quote route executed",
    )
    dx, dx_attempt = _attempt(
        "stooq_public",
        lambda: _fetch_stooq_quote("dx.f"),
        detail="Stooq DXY route executed",
    )
    gold, gold_attempt = _attempt(
        "stooq_public",
        lambda: _fetch_stooq_quote("gc.f"),
        detail="Stooq gold route executed",
    )
    silver, silver_attempt = _attempt(
        "stooq_public",
        lambda: _fetch_stooq_quote("si.f"),
        detail="Stooq silver route executed",
    )
    wti, wti_attempt = _attempt(
        "stooq_public",
        lambda: _fetch_stooq_quote("cl.f"),
        detail="Stooq WTI route executed",
    )
    es_future, es_attempt = _attempt(
        "stooq_public",
        lambda: _fetch_stooq_quote("es.f"),
        detail="Stooq E-mini S&P future route executed",
    )

    csi300_quote, csi300_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_quote("sh000300"),
        detail="Tencent CSI300 quote route executed",
    )
    hsi_quote, hsi_attempt = _attempt(
        "tencent_quote",
        lambda: _fetch_tencent_quote("hkHSI"),
        detail="Tencent HSI quote route executed",
    )

    spx = spx or {}
    vix = vix or {}
    us10y = us10y or {}
    us2y = us2y or {}
    dx = dx or {}
    gold = gold or {}
    silver = silver or {}
    wti = wti or {}
    es_future = es_future or {}
    csi300_quote = csi300_quote or {}
    hsi_quote = hsi_quote or {}

    equity_indices = []
    if spx:
        equity_indices.append(_index_price_like(spx, market="us", symbol="SPX", name=spx.get("display_name") or "S&P 500"))
    if csi300_quote:
        equity_indices.append(
            {
                "canonical_id": "index.cn.csi300",
                "symbol": csi300_quote.get("symbol") or "000300",
                "display_name": csi300_quote.get("name") or "沪深300",
                "target_market": "cn",
                "provider": "tencent_quote",
                "price_like": {"latest_value": csi300_quote.get("last_price"), "change_5d": csi300_quote.get("pct_change")},
            }
        )
    if hsi_quote:
        equity_indices.append(
            {
                "canonical_id": "index.hk.hsi",
                "symbol": hsi_quote.get("symbol") or "HSI",
                "display_name": hsi_quote.get("name") or "恒生指数",
                "target_market": "hk",
                "provider": "tencent_quote",
                "price_like": {"latest_value": hsi_quote.get("last_price"), "change_5d": hsi_quote.get("pct_change")},
            }
        )

    index_futures = []
    if es_future:
        index_futures.append(
            {
                "canonical_id": "futures.us.es_continuous",
                "symbol": "ES.F",
                "display_name": "E-mini S&P 500 Futures",
                "region": "US",
                "last": es_future.get("last"),
                "change_pct": None,
                "provider": "stooq_public",
            }
        )

    volatility = {
        "vix": {
            "canonical_id": "vol.us.vix",
            "symbol": vix.get("symbol") or "VIX",
            "display_name": vix.get("display_name") or "CBOE Volatility Index",
            "last": vix.get("last"),
            "change_pct": vix.get("change_pct"),
            "provider": "cnbc_quote",
        }
        if vix
        else {},
        "vix_backup": {},
    }
    fx = {
        "dxy": {
            "canonical_id": "fx.us.dxy",
            "symbol": dx.get("symbol") or "DX.F",
            "display_name": "US Dollar Index Future",
            "last": dx.get("last"),
            "change_pct": None,
            "provider": "stooq_public",
        }
        if dx
        else {},
        "broad_usd_proxy": {},
    }
    rates = {
        "us2y": {
            "canonical_id": "rate.us.2y",
            "symbol": us2y.get("symbol") or "US2Y",
            "display_name": us2y.get("display_name") or "U.S. 2 Year Treasury",
            "last": us2y.get("last"),
            "unit": "pct",
            "provider": "cnbc_quote",
        }
        if us2y
        else {},
        "us10y": {
            "canonical_id": "rate.us.10y",
            "symbol": us10y.get("symbol") or "US10Y",
            "display_name": us10y.get("display_name") or "U.S. 10 Year Treasury",
            "last": us10y.get("last"),
            "unit": "pct",
            "provider": "cnbc_quote",
        }
        if us10y
        else {},
    }
    commodities = []
    if gold:
        commodities.append(
            {
                "canonical_id": "commodity.xauusd.futures",
                "symbol": gold.get("symbol") or "GC.F",
                "display_name": "Gold Futures",
                "category": "precious_metal",
                "last": gold.get("last"),
                "change_pct": None,
                "provider": "stooq_public",
            }
        )
    if silver:
        commodities.append(
            {
                "canonical_id": "commodity.xagusd.futures",
                "symbol": silver.get("symbol") or "SI.F",
                "display_name": "Silver Futures",
                "category": "precious_metal",
                "last": silver.get("last"),
                "change_pct": None,
                "provider": "stooq_public",
            }
        )
    if wti:
        commodities.append(
            {
                "canonical_id": "commodity.wti.futures",
                "symbol": wti.get("symbol") or "CL.F",
                "display_name": "WTI Futures",
                "category": "energy",
                "last": wti.get("last"),
                "change_pct": None,
                "provider": "stooq_public",
                "history_status": "partial",
            }
        )

    global_inputs = {
        "target_context": target_context,
        "equity_indices": equity_indices,
        "index_futures": index_futures,
        "volatility": volatility,
        "fx": fx,
        "rates": rates,
        "commodities": commodities,
        "etf_flows": [],
        "derived_metrics": {
            "global_risk_mode": "risk_on" if (vix.get("last") or 99) < 20 else "mixed",
            "asia_open_pressure": "watch_us_rates_and_usd",
        },
        "uncertainty_flags": ["jin10_etf_enablement_gated", "brent_live_feed_missing"],
    }

    slope_bps = None
    if us10y.get("last") is not None and us2y.get("last") is not None:
        slope_bps = round((us10y["last"] - us2y["last"]) * 100, 2)
    macro_events: list[dict[str, Any]] = []
    if us10y or us2y:
        macro_events.append(
            {
                "event_id": f"macro-rates-{target_context.symbol.lower()}",
                "event_time": us10y.get("time") or us2y.get("time") or _now_iso(),
                "region": "US",
                "category": "macro_release",
                "title": "US Treasury curve snapshot",
                "source": "cnbc_quote",
                "provider_id": "cnbc_quote",
                "summary": (
                    f"US10Y={us10y.get('last')}%, US2Y={us2y.get('last')}%, slope={slope_bps}bp."
                    if slope_bps is not None
                    else "US Treasury quotes fetched for external context."
                ),
                "impact_channels": ["rates", "equities"],
                "affected_markets": [target_context.market.value],
                "derived_metrics": {"global_risk_bias": "mixed", "urgency_score": 0.55},
            }
        )
    if dx or gold or wti or vix:
        macro_events.append(
            {
                "event_id": f"macro-cross-asset-{target_context.symbol.lower()}",
                "event_time": dx.get("date") or gold.get("date") or wti.get("date") or vix.get("time") or _now_iso(),
                "region": "Global",
                "category": "risk_context",
                "title": "Cross-asset regime snapshot",
                "source": "stooq_public",
                "provider_id": "stooq_public",
                "summary": (
                    f"DXY={dx.get('last')}, Gold={gold.get('last')}, WTI={wti.get('last')}, VIX={vix.get('last')}."
                ),
                "impact_channels": ["fx", "commodities", "volatility"],
                "affected_markets": [target_context.market.value],
                "derived_metrics": {"global_risk_bias": global_inputs["derived_metrics"]["global_risk_mode"], "urgency_score": 0.51},
            }
        )

    macro_bundle = {
        "target_context": target_context,
        "overview": "Live external context digest compiled from public macro, rates, and risk-context observations.",
        "events": macro_events,
        "macro_releases": [event["summary"] for event in macro_events if event["category"] == "macro_release"],
        "policy_risk_events": [event["summary"] for event in macro_events if event["category"] != "macro_release"],
        "holiday_context": [],
        "background_explainers": ["Risk-context digest sourced from live public macro / cross-asset quote observations."],
        "derived_metrics": {"global_risk_bias": global_inputs["derived_metrics"]["global_risk_mode"], "urgency_score": 0.53},
        "uncertainty_flags": [*list(global_inputs["uncertainty_flags"]), "v2_source_family_partial_alignment"],
    }

    cnbc_attempt = ProviderAttempt(
        provider="cnbc_quote",
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=True,
        outcome=(
            ProviderAttemptOutcome.AVAILABLE
            if any(attempt.outcome is ProviderAttemptOutcome.AVAILABLE for attempt in (spx_attempt, vix_attempt, us10y_attempt, us2y_attempt))
            else ProviderAttemptOutcome.INSUFFICIENT
        ),
        detail="CNBC macro quote family executed for SPX/VIX/UST rates",
    )
    stooq_attempt = ProviderAttempt(
        provider="stooq_public",
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=True,
        outcome=(
            ProviderAttemptOutcome.AVAILABLE
            if any(attempt.outcome is ProviderAttemptOutcome.AVAILABLE for attempt in (dx_attempt, gold_attempt, silver_attempt, wti_attempt, es_attempt))
            else ProviderAttemptOutcome.INSUFFICIENT
        ),
        detail="Stooq cross-asset family executed for DXY/futures/commodities",
    )
    tencent_attempt = ProviderAttempt(
        provider="tencent_quote",
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=True,
        outcome=(
            ProviderAttemptOutcome.AVAILABLE
            if any(attempt.outcome is ProviderAttemptOutcome.AVAILABLE for attempt in (csi300_attempt, hsi_attempt))
            else ProviderAttemptOutcome.INSUFFICIENT
        ),
        detail="Tencent bridge-index quote family executed for CSI300/HSI",
    )
    local_derived_attempt = ProviderAttempt(
        provider="local_derived",
        route_role=ProviderRouteRole.MAINLINE_PUBLIC,
        attempted=True,
        outcome=ProviderAttemptOutcome.AVAILABLE,
        detail="Local derived relative-value layer executed over live cross-asset inputs",
    )

    return ExternalRuntimeBundle(
        macro_bundle=macro_bundle,
        global_inputs=global_inputs,
        dimension_attempts={
            "D16": [cnbc_attempt, stooq_attempt],
            "D17": [cnbc_attempt, stooq_attempt, tencent_attempt, local_derived_attempt],
        },
        dimension_sources={
            "D16": [provider for provider, payload in (("cnbc_quote", spx or vix or us10y or us2y), ("stooq_public", dx or gold or silver or wti)) if payload],
            "D17": [provider for provider, payload in (("cnbc_quote", spx or vix or us10y or us2y), ("stooq_public", dx or gold or silver or wti or es_future), ("tencent_quote", csi300_quote or hsi_quote), ("local_derived", True)) if payload],
        },
    )
