from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from functools import lru_cache
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
)
from finance_data_collector.enums import AssetType, CoverageStatus, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import (
    AKSHARE_D1_QUOTE_SOURCE_FAMILY,
    AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY,
    EASTMONEY_D1_QUOTE_SOURCE_FAMILY,
    EASTMONEY_D1_TRADING_STATUS_SOURCE_FAMILY,
    TENCENT_D1_QUOTE_SOURCE_FAMILY,
    TENCENT_D1_TRADING_STATUS_SOURCE_FAMILY,
    clean_public_mapping,
    clean_public_mapping_list,
    clean_public_scalar,
)
from finance_data_collector.runtime.support.governance import _attempt
from finance_data_collector.runtime.support.http import _EASTMONEY_HEADERS, _TENCENT_HEADERS, LiveFetchError, _http_get_json, _http_get_text
from finance_data_collector.runtime.support.market import _D1_HALT_COLUMNS
from finance_data_collector.runtime.support.parse import (
    _akshare_module,
    _clean_text,
    _dataframe_records,
    _format_date_text,
    _now_iso,
    _numeric_code,
    _run_silently,
    _to_float,
)

if TYPE_CHECKING:
    from finance_data_collector.runtime.support.payloads import D1RuntimePayload


D1_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D1",
    route_name="quote_snapshot",
    provider_id="akshare",
    note="Task-12 public-first adapter stub for the frozen AKShare D1 quote snapshot path.",
)

assert AKSHARE_D1_QUOTE_SOURCE_FAMILY
assert AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY


_QUOTE_FIELDS = (
    "last_price",
    "prev_close",
    "open",
    "high",
    "low",
    "change_amount",
    "change_pct",
    "volume_shares",
    "turnover_amount",
    "quote_timestamp",
    "trade_date",
    "currency",
)
_META_FIELDS = (
    "provider_observed_at",
    "quote_source_family",
    "orderbook_lite_source_family",
    "trading_status_source_family",
)
_STATUS_FIELDS = (
    "market_status",
    "session_phase",
    "is_halted",
    "halt_reason",
    "tradable",
    "limit_state",
)


def _normalize_quote(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}
    for field in _QUOTE_FIELDS:
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None:
            normalized[field] = scalar
    return normalized



def _normalize_orderbook_lite(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}

    for side in ("bids", "asks"):
        rows = []
        for item in clean_public_mapping_list(cleaned.get(side)):
            row: dict[str, Any] = {}
            for field in ("level", "price", "volume_shares"):
                scalar = clean_public_scalar(item.get(field))
                if scalar is not None:
                    row[field] = scalar
            if row:
                rows.append(row)
        if rows:
            normalized[side] = rows

    for field in ("best_bid", "best_ask"):
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None:
            normalized[field] = scalar

    return normalized



def _normalize_trading_status(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}
    for field in _STATUS_FIELDS:
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None or field == "halt_reason":
            normalized[field] = scalar
    return normalized



def _normalize_meta(value: Mapping[str, Any] | None) -> dict[str, Any]:
    cleaned = clean_public_mapping(value)
    normalized: dict[str, Any] = {}
    for field in _META_FIELDS:
        scalar = clean_public_scalar(cleaned.get(field))
        if scalar is not None:
            normalized[field] = scalar
    return normalized



def build_d1_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    quote: Mapping[str, Any] | None = None,
    orderbook_lite: Mapping[str, Any] | None = None,
    trading_status: Mapping[str, Any] | None = None,
    meta: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d1(
        target_context,
        run_id=run_id,
        as_of=as_of,
        quote=quote,
        orderbook_lite=orderbook_lite,
        trading_status=trading_status,
        meta=meta,
        source_providers=source_providers,
    )



def build_d1(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    quote: Mapping[str, Any] | None = None,
    orderbook_lite: Mapping[str, Any] | None = None,
    trading_status: Mapping[str, Any] | None = None,
    meta: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    projected_quote = _normalize_quote(quote)
    projected_orderbook_lite = _normalize_orderbook_lite(orderbook_lite)
    projected_trading_status = _normalize_trading_status(trading_status)
    projected_meta = _normalize_meta(meta)

    missing_reasons: list[str] = []
    if not projected_quote:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons.append("missing_block:quote")
    else:
        if not projected_orderbook_lite:
            missing_reasons.append("missing_block:orderbook_lite")
        if not projected_trading_status:
            missing_reasons.append("missing_block:trading_status")
        if not projected_meta:
            missing_reasons.append("missing_block:meta")
        coverage_status = CoverageStatus.AVAILABLE if not missing_reasons else CoverageStatus.PARTIAL

    return build_structured_artifact(
        dimension_id="D1",
        slug="quote_snapshot",
        title="Quote Snapshot",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=D1_PUBLIC_ADAPTER.source_providers if source_providers is None else source_providers,
        data={
            "quote": projected_quote,
            "orderbook_lite": projected_orderbook_lite,
            "trading_status": projected_trading_status,
            "meta": projected_meta,
        },
        missing_reasons=missing_reasons,
    )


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


def _fetch_eastmoney_quote(target_context: TargetContext) -> dict[str, Any]:
    fields = (
        "f11,f12,f13,f14,f15,f16,f17,f18,f19,f20,"
        "f31,f32,f33,f34,f35,f36,f37,f38,f39,f40,"
        "f43,f44,f45,f46,f47,f48,f51,f52,f57,f58,f60,"
        "f116,f117,f127,f162,f167,f168,f169,f170,f171,f173,f189"
    )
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
    _prefix, _, body = raw.partition('="')
    if not body:
        raise LiveFetchError("tencent quote payload is malformed")
    payload = body.rsplit('"', 1)[0]
    fields = payload.split("~")
    if len(fields) < 35:
        raise LiveFetchError("tencent quote payload is too short")
    timestamp = fields[30] if len(fields[30]) == 14 else fields[30]
    pb_candidates = [_to_float(fields[index]) for index in (46, 58) if len(fields) > index]
    pb = next((value for value in pb_candidates if value not in (None, 0)), None)

    def _book_rows(start_index: int) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for level in range(5):
            price = _to_float(fields[start_index + level * 2]) if len(fields) > start_index + level * 2 else None
            volume_hands = _to_float(fields[start_index + level * 2 + 1]) if len(fields) > start_index + level * 2 + 1 else None
            if price is None or volume_hands is None:
                continue
            rows.append({"level": level + 1, "price": price, "volume_shares": int(volume_hands * 100)})
        return rows

    bids = _book_rows(9)
    asks = _book_rows(19)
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
        "limit_up": _to_float(fields[47]) if len(fields) > 47 else None,
        "limit_down": _to_float(fields[48]) if len(fields) > 48 else None,
        "currency": _clean_text(fields[82]) if len(fields) > 82 else None,
        "bids": bids,
        "asks": asks,
        "best_bid": bids[0]["price"] if bids else None,
        "best_ask": asks[0]["price"] if asks else None,
    }


def _fetch_tencent_quote(symbol: str) -> dict[str, Any]:
    raw = _http_get_text(f"https://qt.gtimg.cn/q={symbol}", headers=_TENCENT_HEADERS)
    return _parse_tencent_quote(raw.strip())


def _fetch_cn_a_halt_rows(trade_date: str) -> list[dict[str, Any]]:
    ak = _akshare_module()
    df = _run_silently(lambda: ak.stock_tfp_em(date=trade_date.replace("-", "")))
    if df is None or df.empty:
        return []
    return _dataframe_records(df, retained_columns=_D1_HALT_COLUMNS)


def _observed_at_local(observed_at: str) -> datetime:
    return datetime.fromisoformat(observed_at).astimezone(timezone(timedelta(hours=8)))


def _trade_date_from_observed_at(observed_at: str) -> str:
    return _observed_at_local(observed_at).date().isoformat()


@lru_cache(maxsize=1)
def _cn_a_trade_calendar() -> tuple[str, ...]:
    ak = _akshare_module()
    df = _run_silently(lambda: ak.tool_trade_date_hist_sina())
    if df is None or getattr(df, "empty", True):
        raise LiveFetchError("akshare tool_trade_date_hist_sina returned empty payload")
    dates: list[str] = []
    for raw in df["trade_date"].tolist():
        formatted = _format_date_text(raw)
        if formatted:
            dates.append(formatted)
    if not dates:
        raise LiveFetchError("akshare tool_trade_date_hist_sina returned no usable trade dates")
    return tuple(dates)


def _resolve_cn_a_snapshot_trade_date(observed_at: str) -> str | None:
    observed_local = _observed_at_local(observed_at)
    calendar = _cn_a_trade_calendar()
    current_date = observed_local.date().isoformat()
    prior_or_same = [trade_date for trade_date in calendar if trade_date <= current_date]
    if not prior_or_same:
        return None
    if current_date not in calendar:
        return prior_or_same[-1]
    if observed_local.timetz().replace(tzinfo=None) < time(9, 15):
        return prior_or_same[-2] if len(prior_or_same) >= 2 else None
    return current_date


def _eastmoney_volume_shares(value: Any) -> int | None:
    volume = _to_float(value)
    if volume is None:
        return None
    return int(volume * 100)


def _eastmoney_quote_payload(target_context: TargetContext, eastmoney_data: dict[str, Any], *, observed_at: str) -> dict[str, Any]:
    price_scale = _price_scale(target_context)
    quote = {
        "last_price": _to_float(eastmoney_data.get("f43"), scale=price_scale),
        "prev_close": _to_float(eastmoney_data.get("f60"), scale=price_scale),
        "open": _to_float(eastmoney_data.get("f46"), scale=price_scale),
        "high": _to_float(eastmoney_data.get("f44"), scale=price_scale),
        "low": _to_float(eastmoney_data.get("f45"), scale=price_scale),
        "change_amount": _to_float(eastmoney_data.get("f169"), scale=price_scale),
        "change_pct": _to_float(eastmoney_data.get("f170"), scale=100),
        "volume_shares": _eastmoney_volume_shares(eastmoney_data.get("f47")),
        "turnover_amount": _to_float(eastmoney_data.get("f48")),
        "quote_timestamp": observed_at,
        "trade_date": _trade_date_from_observed_at(observed_at),
        "currency": target_context.currency,
        "turnover_ratio": _to_float(eastmoney_data.get("f168"), scale=100),
    }
    return {key: value for key, value in quote.items() if value is not None}


def _tencent_quote_payload(target_context: TargetContext, target_quote: dict[str, Any], *, observed_at: str) -> dict[str, Any]:
    quote = {
        "last_price": target_quote.get("last_price"),
        "prev_close": target_quote.get("prev_close"),
        "open": target_quote.get("open"),
        "high": target_quote.get("high"),
        "low": target_quote.get("low"),
        "change_amount": target_quote.get("change_amount"),
        "change_pct": target_quote.get("pct_change"),
        "volume_shares": target_quote.get("volume"),
        "quote_timestamp": observed_at,
        "trade_date": _trade_date_from_observed_at(observed_at),
        "currency": _clean_text(target_quote.get("currency")) or target_context.currency,
    }
    return {key: value for key, value in quote.items() if value is not None}


def _tencent_orderbook_lite(target_quote: dict[str, Any]) -> dict[str, Any]:
    bids = [row for row in target_quote.get("bids") or [] if isinstance(row, dict) and row]
    asks = [row for row in target_quote.get("asks") or [] if isinstance(row, dict) and row]
    payload = {
        "bids": bids,
        "asks": asks,
        "best_bid": target_quote.get("best_bid"),
        "best_ask": target_quote.get("best_ask"),
    }
    return {key: value for key, value in payload.items() if value not in (None, [], {})}


def _quote_has_truth(payload: dict[str, Any]) -> bool:
    return any(
        isinstance(payload.get(field), (int, float)) and float(payload.get(field)) > 0
        for field in ("last_price", "prev_close", "open", "high", "low")
    )


def _eastmoney_order_book(target_context: TargetContext, eastmoney_data: dict[str, Any]) -> dict[str, Any]:
    price_scale = _price_scale(target_context)

    def level_row(*, level: int, price_key: str, volume_key: str) -> dict[str, Any] | None:
        price = _to_float(eastmoney_data.get(price_key), scale=price_scale)
        volume_shares = _eastmoney_volume_shares(eastmoney_data.get(volume_key))
        if price is None or volume_shares is None:
            return None
        return {"level": level, "price": price, "volume_shares": volume_shares}

    bids = [
        row
        for row in (
            level_row(level=1, price_key="f19", volume_key="f20"),
            level_row(level=2, price_key="f17", volume_key="f18"),
            level_row(level=3, price_key="f15", volume_key="f16"),
            level_row(level=4, price_key="f13", volume_key="f14"),
            level_row(level=5, price_key="f11", volume_key="f12"),
        )
        if row is not None
    ]
    asks = [
        row
        for row in (
            level_row(level=1, price_key="f39", volume_key="f40"),
            level_row(level=2, price_key="f37", volume_key="f38"),
            level_row(level=3, price_key="f35", volume_key="f36"),
            level_row(level=4, price_key="f33", volume_key="f34"),
            level_row(level=5, price_key="f31", volume_key="f32"),
        )
        if row is not None
    ]
    order_book = {
        "bids": bids,
        "asks": asks,
        "best_bid": bids[0]["price"] if bids else None,
        "best_ask": asks[0]["price"] if asks else None,
    }
    return {key: value for key, value in order_book.items() if value not in (None, [], {})}


def _session_phase(target_context: TargetContext, observed_at: str) -> str:
    observed_local = _observed_at_local(observed_at)
    current = observed_local.timetz().replace(tzinfo=None)
    market = target_context.market
    if market is Market.HK:
        if current < time(9, 0):
            return "pre_open"
        if current < time(9, 30):
            return "auction"
        if current < time(12, 0):
            return "continuous_auction"
        if current < time(13, 0):
            return "midday_break"
        if current < time(16, 0):
            return "continuous_auction"
        return "closed"

    if current < time(9, 15):
        return "pre_open"
    if current < time(9, 30):
        return "auction"
    if current < time(11, 30):
        return "continuous_auction"
    if current < time(13, 0):
        return "midday_break"
    if current < time(14, 57):
        return "continuous_auction"
    if current < time(15, 0):
        return "auction"
    return "closed"


def _market_status_from_phase(session_phase: str, *, is_halted: bool) -> str:
    if is_halted:
        return "halted"
    if session_phase == "continuous_auction":
        return "trading"
    return session_phase


def _limit_state(last_price: Any, limit_up: Any, limit_down: Any) -> str:
    last = _to_float(last_price)
    upper = _to_float(limit_up)
    lower = _to_float(limit_down)
    if last is not None and upper is not None and abs(last - upper) <= max(0.0001, upper * 0.0001):
        return "limit_up"
    if last is not None and lower is not None and abs(last - lower) <= max(0.0001, lower * 0.0001):
        return "limit_down"
    return "normal"


def _akshare_kv_snapshot(frame: Any) -> dict[str, Any]:
    if frame is None:
        return {}
    try:
        columns = list(frame.columns)
    except Exception:
        return {}
    if len(columns) < 2:
        return {}
    pairs = frame.iloc[:, :2].itertuples(index=False, name=None)
    return {
        str(key).strip(): value
        for key, value in pairs
        if str(key).strip() and value not in (None, "", "--")
    }


def _fetch_akshare_bid_ask_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = _run_silently(lambda: ak.stock_bid_ask_em(symbol=symbol))
    snapshot = _akshare_kv_snapshot(frame)
    if not snapshot:
        raise LiveFetchError(f"akshare stock_bid_ask_em returned empty payload for {symbol}")
    return snapshot


def _xq_symbol(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        exchange = (target_context.exchange or "SSE").upper()
        prefix = "SH" if exchange in {"SSE", "SH"} else "SZ"
        return f"{prefix}{target_context.symbol[-6:]}"
    if target_context.market is Market.HK:
        return f"HK{_numeric_code(target_context.symbol)}"
    raise LiveFetchError(f"unsupported target market for xq feed: {target_context.market}")


def _fetch_xq_individual_snapshot(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    frame = _run_silently(lambda: ak.stock_individual_spot_xq(symbol=_xq_symbol(target_context)))
    snapshot = _akshare_kv_snapshot(frame)
    if not snapshot:
        raise LiveFetchError(f"akshare stock_individual_spot_xq returned empty payload for {target_context.symbol}")
    return snapshot


def _akshare_volume_shares(snapshot: dict[str, Any]) -> int | None:
    total_hands = _to_float(snapshot.get("总手"))
    if total_hands is not None:
        return int(total_hands * 100)
    volume = _to_float(snapshot.get("成交量"))
    if volume is not None:
        return int(volume)
    return None


def _akshare_turnover_amount(snapshot: dict[str, Any]) -> float | None:
    return _to_float(snapshot.get("金额")) or _to_float(snapshot.get("成交额"))


def _akshare_quote_payload(
    target_context: TargetContext,
    snapshot: dict[str, Any],
    *,
    observed_at: str,
    trade_date: str | None,
    currency: str | None,
) -> dict[str, Any]:
    payload = {
        "last_price": _to_float(snapshot.get("最新")) or _to_float(snapshot.get("最新价")),
        "prev_close": _to_float(snapshot.get("昨收")),
        "open": _to_float(snapshot.get("今开")),
        "high": _to_float(snapshot.get("最高")),
        "low": _to_float(snapshot.get("最低")),
        "change_amount": _to_float(snapshot.get("涨跌")) or _to_float(snapshot.get("涨跌额")),
        "change_pct": _to_float(snapshot.get("涨跌幅")),
        "volume_shares": _akshare_volume_shares(snapshot),
        "turnover_amount": _akshare_turnover_amount(snapshot),
        "quote_timestamp": observed_at,
        "trade_date": trade_date,
        "currency": currency,
    }
    return {key: value for key, value in payload.items() if value is not None}


def _akshare_orderbook_lite(snapshot: dict[str, Any]) -> dict[str, Any]:
    numerals = ((1, "一"), (2, "二"), (3, "三"), (4, "四"), (5, "五"))

    def rows(side_prefix: str) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        for level, numeral in numerals:
            price = _to_float(snapshot.get(f"{side_prefix}{numeral}"))
            volume_hands = _to_float(snapshot.get(f"{side_prefix}{numeral}量"))
            if price is None or volume_hands is None:
                continue
            output.append({"level": level, "price": price, "volume_shares": int(volume_hands * 100)})
        return output

    bids = rows("买")
    asks = rows("卖")
    payload = {
        "bids": bids,
        "asks": asks,
        "best_bid": bids[0]["price"] if bids else None,
        "best_ask": asks[0]["price"] if asks else None,
    }
    return {key: value for key, value in payload.items() if value not in (None, [], {})}


def _trading_status_payload(
    target_context: TargetContext,
    *,
    observed_at: str,
    last_price: Any,
    limit_up: Any,
    limit_down: Any,
    halt_rows: list[dict[str, Any]] | None,
) -> dict[str, Any]:
    session_phase = _session_phase(target_context, observed_at)
    halt_rows = halt_rows or []
    code = _numeric_code(target_context.symbol)
    halt_row = next((row for row in halt_rows if str(row.get("代码") or "") == code), None)
    is_halted = halt_row is not None
    payload = {
        "market_status": _market_status_from_phase(session_phase, is_halted=is_halted),
        "session_phase": session_phase,
        "is_halted": is_halted,
        "halt_reason": halt_row.get("停牌原因") if halt_row is not None else None,
        "tradable": not is_halted and session_phase == "continuous_auction",
        "limit_state": _limit_state(last_price, limit_up, limit_down),
    }
    return {key: value for key, value in payload.items() if value is not None or key == "halt_reason"}


def fetch_d1_runtime_payload(target_context: TargetContext) -> "D1RuntimePayload":
    from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome
    from finance_data_collector.providers.base import ProviderRouteRole
    from finance_data_collector.runtime.support.payloads import D1RuntimePayload

    if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
        return D1RuntimePayload(
            quote={},
            orderbook_lite={},
            trading_status={},
            meta={},
            provider_attempts=[],
            source_providers=[],
        )

    observed_at = _now_iso()
    try:
        trade_date = _resolve_cn_a_snapshot_trade_date(observed_at)
    except Exception:
        trade_date = None
    try:
        xq_snapshot = _fetch_xq_individual_snapshot(target_context)
    except Exception:
        xq_snapshot = {}
    currency = _clean_text(xq_snapshot.get("货币")) or _clean_text(target_context.currency)

    bid_ask_snapshot, bid_ask_attempt = _attempt(
        "akshare",
        lambda: _fetch_akshare_bid_ask_snapshot(target_context.symbol),
        detail="AKShare stock_bid_ask_em D1 quote snapshot route executed",
        route="_fetch_akshare_bid_ask_snapshot",
    )

    if trade_date:
        halt_rows, halt_attempt = _attempt(
            "akshare",
            lambda: _fetch_cn_a_halt_rows(trade_date),
            detail="AKShare stock_tfp_em D1 halt registry route executed",
            route="_fetch_cn_a_halt_rows",
        )
        if halt_attempt.outcome is ProviderAttemptOutcome.INSUFFICIENT and halt_rows == []:
            halt_attempt = ProviderAttempt(
                provider="akshare",
                route_role=ProviderRouteRole.MAINLINE_PUBLIC,
                attempted=True,
                outcome=ProviderAttemptOutcome.AVAILABLE,
                detail=(
                    "AKShare stock_tfp_em D1 halt registry route executed: "
                    "provider returned an empty halt registry, proving non-halt by table miss"
                ),
            )
    else:
        halt_rows = []
        halt_attempt = ProviderAttempt(
            provider="akshare",
            route_role=ProviderRouteRole.MAINLINE_PUBLIC,
            attempted=False,
            outcome=ProviderAttemptOutcome.NOT_ATTEMPTED,
            detail="AKShare stock_tfp_em D1 halt registry route skipped: trade date unavailable",
        )

    provider_attempts = [bid_ask_attempt]
    source_providers: list[str] = []
    quote_source_family: str | None = None
    orderbook_source_family: str | None = None
    trading_status_source_family: str | None = None
    trading_status_inputs: tuple[Any, Any, Any] | None = None

    quote_snapshot = bid_ask_snapshot or {}
    quote = _akshare_quote_payload(
        target_context,
        quote_snapshot,
        observed_at=observed_at,
        trade_date=trade_date,
        currency=currency,
    ) if quote_snapshot else {}
    orderbook_lite = _akshare_orderbook_lite(quote_snapshot) if quote_snapshot else {}
    if _quote_has_truth(quote):
        quote_source_family = AKSHARE_D1_QUOTE_SOURCE_FAMILY
        orderbook_source_family = AKSHARE_D1_QUOTE_SOURCE_FAMILY if orderbook_lite else None
        trading_status_source_family = AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY
        trading_status_inputs = (quote_snapshot.get("最新") or quote_snapshot.get("最新价"), quote_snapshot.get("涨停"), quote_snapshot.get("跌停"))
        source_providers.append("akshare")
    else:
        quote = {}
        if orderbook_lite:
            orderbook_source_family = AKSHARE_D1_QUOTE_SOURCE_FAMILY
            trading_status_source_family = AKSHARE_D1_TRADING_STATUS_SOURCE_FAMILY
            trading_status_inputs = (None, None, None)

    if not quote:
        eastmoney_snapshot, eastmoney_attempt = _attempt(
            "eastmoney_public",
            lambda: _fetch_eastmoney_quote(target_context),
            detail="Eastmoney push2delay D1 single-target quote route executed",
            route="_fetch_eastmoney_quote",
        )
        provider_attempts.append(eastmoney_attempt)
        eastmoney_quote = _eastmoney_quote_payload(target_context, eastmoney_snapshot or {}, observed_at=observed_at) if eastmoney_snapshot else {}
        if _quote_has_truth(eastmoney_quote):
            quote = dict(eastmoney_quote)
            if trade_date:
                quote["trade_date"] = trade_date
            orderbook_lite = _eastmoney_order_book(target_context, eastmoney_snapshot or {}) or orderbook_lite
            quote_source_family = EASTMONEY_D1_QUOTE_SOURCE_FAMILY
            orderbook_source_family = EASTMONEY_D1_QUOTE_SOURCE_FAMILY if orderbook_lite else orderbook_source_family
            trading_status_source_family = EASTMONEY_D1_TRADING_STATUS_SOURCE_FAMILY
            trading_status_inputs = (
                _to_float((eastmoney_snapshot or {}).get("f43"), scale=_price_scale(target_context)),
                _to_float((eastmoney_snapshot or {}).get("f51"), scale=_price_scale(target_context)),
                _to_float((eastmoney_snapshot or {}).get("f52"), scale=_price_scale(target_context)),
            )
            source_providers = ["eastmoney_public"]

    if not quote or not orderbook_lite:
        tencent_symbol = _xq_symbol(target_context).lower()
        tencent_snapshot, tencent_attempt = _attempt(
            "tencent_quote",
            lambda: _fetch_tencent_quote(tencent_symbol),
            detail="Tencent qt.gtimg D1 single-target quote route executed",
            route="_fetch_tencent_quote",
        )
        provider_attempts.append(tencent_attempt)
        tencent_quote = _tencent_quote_payload(target_context, tencent_snapshot or {}, observed_at=observed_at) if tencent_snapshot else {}
        tencent_orderbook = _tencent_orderbook_lite(tencent_snapshot or {}) if tencent_snapshot else {}
        if not quote and _quote_has_truth(tencent_quote):
            quote = dict(tencent_quote)
            if trade_date:
                quote["trade_date"] = trade_date
            quote_source_family = TENCENT_D1_QUOTE_SOURCE_FAMILY
            trading_status_source_family = TENCENT_D1_TRADING_STATUS_SOURCE_FAMILY
            trading_status_inputs = ((tencent_snapshot or {}).get("last_price"), (tencent_snapshot or {}).get("limit_up"), (tencent_snapshot or {}).get("limit_down"))
            source_providers = ["tencent_quote"]
            if orderbook_lite:
                orderbook_source_family = orderbook_source_family or AKSHARE_D1_QUOTE_SOURCE_FAMILY
                if "akshare" not in source_providers:
                    source_providers.append("akshare")
        if not orderbook_lite and tencent_orderbook:
            orderbook_lite = tencent_orderbook
            orderbook_source_family = TENCENT_D1_QUOTE_SOURCE_FAMILY
            if quote and quote_source_family == EASTMONEY_D1_QUOTE_SOURCE_FAMILY:
                if "eastmoney_public" not in source_providers:
                    source_providers.insert(0, "eastmoney_public")
                if "tencent_quote" not in source_providers:
                    source_providers.append("tencent_quote")
            elif "tencent_quote" not in source_providers:
                source_providers.append("tencent_quote")
            if trading_status_inputs is None:
                trading_status_source_family = TENCENT_D1_TRADING_STATUS_SOURCE_FAMILY
                trading_status_inputs = ((tencent_snapshot or {}).get("last_price"), (tencent_snapshot or {}).get("limit_up"), (tencent_snapshot or {}).get("limit_down"))

    provider_attempts.append(halt_attempt)
    halt_truth_proven = halt_attempt.outcome is ProviderAttemptOutcome.AVAILABLE
    trading_status = _trading_status_payload(
        target_context,
        observed_at=observed_at,
        last_price=trading_status_inputs[0],
        limit_up=trading_status_inputs[1],
        limit_down=trading_status_inputs[2],
        halt_rows=halt_rows or [],
    ) if (quote or orderbook_lite) and halt_truth_proven and trading_status_inputs is not None else {}

    meta = {}
    if quote or orderbook_lite or trading_status:
        meta = {
            "provider_observed_at": observed_at,
            "quote_source_family": quote_source_family,
            "orderbook_lite_source_family": orderbook_source_family,
            "trading_status_source_family": trading_status_source_family if trading_status else None,
        }
        meta = {key: value for key, value in meta.items() if value is not None}

    deduped_sources = list(dict.fromkeys(source_providers))

    return D1RuntimePayload(
        quote=quote,
        orderbook_lite=orderbook_lite,
        trading_status=trading_status,
        meta=meta,
        provider_attempts=provider_attempts,
        source_providers=deduped_sources,
    )

def execute_d1_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
    from finance_data_collector.enums import RuntimeMode

    payload = fetch_d1_runtime_payload(context.target_context)
    artifact = build_d1(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        quote=payload.quote,
        orderbook_lite=payload.orderbook_lite,
        trading_status=payload.trading_status,
        meta=payload.meta,
        source_providers=payload.source_providers,
    )
    return DimensionOwnerResult(
        artifact=artifact,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(payload.source_providers),
            provider_attempts=list(payload.provider_attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
