from __future__ import annotations

import io
import re
from contextlib import redirect_stderr, redirect_stdout
from typing import Any

from finance_data_collector.providers.jin10 import fetch_jin10_etf_dates, fetch_jin10_etf_report
from finance_data_collector.runtime.support.http import _EASTMONEY_HEADERS, _GENERIC_HEADERS, LiveFetchError, _http_get_json, _http_get_text
from finance_data_collector.runtime.support.parse import _now_iso, _to_float

_D17_YFINANCE_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US"},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US"},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US"},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP"},
    {"canonical_id": "index.hk.hsi", "symbol": "^HSI", "display_name": "Hang Seng Index", "target_market": "hk", "region": "HK"},
    {"canonical_id": "index.cn.000300_ss", "symbol": "000300.SS", "display_name": "CSI 300", "target_market": "cn", "region": "CN"},
    {"canonical_id": "index.global.ks11", "symbol": "^KS11", "display_name": "KOSPI", "target_market": "global", "region": "KR"},
)

_D17_FRED_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US", "series": "SP500"},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US", "series": "NASDAQCOM"},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US", "series": "DJIA"},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP", "series": "NIKKEI225"},
)

_D17_AKSHARE_EQUITY_SPECS = (
    {"canonical_id": "index.us.gspc", "symbol": "^GSPC", "display_name": "S&P 500", "target_market": "us", "region": "US", "codes": ("SPX",), "exact_names": ("标普500",)},
    {"canonical_id": "index.us.ixic", "symbol": "^IXIC", "display_name": "Nasdaq Composite", "target_market": "us", "region": "US", "codes": ("NDX",), "exact_names": ("纳斯达克",)},
    {"canonical_id": "index.us.dji", "symbol": "^DJI", "display_name": "Dow Jones Industrial Average", "target_market": "us", "region": "US", "codes": ("DJIA",), "exact_names": ("道琼斯",)},
    {"canonical_id": "index.global.n225", "symbol": "^N225", "display_name": "Nikkei 225", "target_market": "global", "region": "JP", "codes": ("N225",), "exact_names": ("日经225",)},
    {"canonical_id": "index.cn.000300_ss", "symbol": "000300.SS", "display_name": "CSI 300", "target_market": "cn", "region": "CN", "codes": ("000300",), "exact_names": ("沪深300",)},
    {"canonical_id": "index.hk.hsi", "symbol": "^HSI", "display_name": "Hang Seng Index", "target_market": "hk", "region": "HK", "codes": ("HSI",), "exact_names": ("恒生指数",)},
)

_JIN10_ETF_SPECS = (
    {"attr_id": 1, "canonical_id": "etf.gold.spdr", "symbol": "GLD", "display_name": "SPDR Gold Shares"},
    {"attr_id": 2, "canonical_id": "etf.silver.ishares", "symbol": "SLV", "display_name": "iShares Silver Trust"},
)


def _series_last_change_pct(close) -> float | None:
    if len(close) < 2:
        return None
    latest = float(close.iloc[-1])
    prev = float(close.iloc[-2])
    if prev == 0:
        return None
    return round((latest - prev) / prev * 100, 4)



def _price_like_from_series(close) -> dict[str, Any]:
    if close is None or close.empty:
        return {}

    latest = float(close.iloc[-1])

    def trailing(days: int) -> float | None:
        if len(close) <= days:
            return None
        base = float(close.iloc[-days - 1])
        if base == 0:
            return None
        return round((latest - base) / base * 100, 4)

    def gap(window: int) -> float | None:
        if len(close) < window:
            return None
        ma = float(close.tail(window).mean())
        if ma == 0:
            return None
        return round((latest - ma) / ma * 100, 4)

    return {
        "latest_value": latest,
        "change_5d": trailing(5),
        "change_20d": trailing(20),
        "change_60d": trailing(60),
        "vs_ma20_pct": gap(20),
        "vs_ma60_pct": gap(60),
        "provider_observed_at": _now_iso(),
    }



def _provider_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None



def _fred_history(series_id: str):
    import pandas as pd

    df = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}")
    date_col = "DATE" if "DATE" in df.columns else ("observation_date" if "observation_date" in df.columns else df.columns[0])
    value_col = [column for column in df.columns if column != date_col][0]
    df = df.rename(columns={date_col: "date", value_col: "value"})
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value"])
    if df.empty:
        raise LiveFetchError(f"fred series {series_id} returned no usable rows")
    return df[["date", "value"]]



def _history_status_from_frame(frame, *, min_rows: int = 60) -> str | None:
    if frame is None or getattr(frame, "empty", True):
        return None
    row_count = len(frame)
    if row_count <= 1:
        return "partial"
    return "available" if row_count >= min_rows else "partial"



def _history_as_of_date(frame, column: str = "日期") -> str | None:
    if frame is None or getattr(frame, "empty", True):
        return None
    if column not in getattr(frame, "columns", ()):  # pragma: no cover - defensive
        return None
    value = frame.iloc[-1].get(column)
    if value is None:
        return None
    return str(value)



def _safe_akshare_index_history(symbol: str):
    import akshare as ak

    try:
        return ak.index_global_hist_em(symbol=symbol)
    except Exception:  # pragma: no cover - network/runtime dependent
        return None



def _safe_akshare_futures_history(symbol: str):
    import akshare as ak

    try:
        return ak.futures_global_hist_em(symbol=symbol)
    except Exception:  # pragma: no cover - network/runtime dependent
        return None



def _fred_equity_entry(spec: dict[str, str]) -> dict[str, Any]:
    df = _fred_history(spec["series"])
    price_like = _price_like_from_series(df["value"])
    if not price_like:
        return {}
    price_like["as_of_date"] = str(df.iloc[-1]["date"])
    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "target_market": spec["target_market"],
        "region": spec["region"],
        "provider": "fred",
        "price_like": price_like,
    }



def _fetch_fred_bundle() -> dict[str, Any]:
    us2y_df = _fred_history("DGS2")
    us10y_df = _fred_history("DGS10")
    broad_usd_df = _fred_history("DTWEXBGS")
    vix_df = _fred_history("VIXCLS")

    us2y_last = us2y_df.iloc[-1]
    us10y_last = us10y_df.iloc[-1]
    broad_usd_last = broad_usd_df.iloc[-1]
    vix_last = vix_df.iloc[-1]

    equity_indices = [entry for entry in (_fred_equity_entry(spec) for spec in _D17_FRED_EQUITY_SPECS) if entry]

    return {
        "equity_indices": equity_indices,
        "rates": {
            "us2y": {"canonical_id": "rate.us.2y", "symbol": "UST2Y", "display_name": "US 2Y Treasury Yield", "series": "DGS2", "last": float(us2y_last["value"]), "unit": "pct", "as_of_date": str(us2y_last["date"]), "provider": "fred"},
            "us10y": {"canonical_id": "rate.us.10y", "symbol": "UST10Y", "display_name": "US 10Y Treasury Yield", "series": "DGS10", "last": float(us10y_last["value"]), "unit": "pct", "as_of_date": str(us10y_last["date"]), "provider": "fred"},
        },
        "fx": {
            "broad_usd_proxy": {"canonical_id": "fx.us.broad_usd_proxy", "symbol": "DTWEXBGS", "display_name": "Broad USD Index Proxy", "series": "DTWEXBGS", "last": float(broad_usd_last["value"]), "as_of_date": str(broad_usd_last["date"]), "is_proxy": True, "provider": "fred"}
        },
        "volatility": {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "VIXCLS",
                "display_name": "CBOE Volatility Index",
                "last": float(vix_last["value"]),
                "change_pct": _series_last_change_pct(vix_df["value"]),
                "as_of_date": str(vix_last["date"]),
                "provider_observed_at": _now_iso(),
                "provider": "fred",
            },
            "vix_backup": {},
        },
    }


def _fetch_exact_dxy_public_bundle() -> dict[str, Any]:
    spot_payload = _http_get_json(
        "https://push2.eastmoney.com/api/qt/clist/get",
        headers=_EASTMONEY_HEADERS,
        timeout=10.0,
        params={
            "np": "2",
            "fltt": "1",
            "invt": "2",
            "fs": "i:100.UDI",
            "fields": "f12,f14,f2,f3,f124",
            "fid": "f3",
            "pn": "1",
            "pz": "10",
            "po": "1",
            "dect": "1",
            "wbp2u": "|0|0|0|web",
        },
    )
    diff = ((spot_payload or {}).get("data") or {}).get("diff") or []
    row = next(
        (
            item
            for item in diff
            if isinstance(item, dict) and (str(item.get("f12")) == "UDI" or str(item.get("f14")) == "美元指数")
        ),
        None,
    )
    if row is None:
        raise LiveFetchError("eastmoney exact DXY spot route returned no usable payload")

    history_payload = _http_get_json(
        "https://push2his.eastmoney.com/api/qt/stock/kline/get",
        headers=_EASTMONEY_HEADERS,
        timeout=10.0,
        params={
            "secid": "100.UDI",
            "klt": "101",
            "fqt": "1",
            "lmt": "50000",
            "end": "20500000",
            "iscca": "1",
            "fields1": "f1,f2,f3,f4,f5,f6,f7,f8",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64",
            "ut": "f057cbcbce2a86e2866ab8877db1d059",
            "forcect": "1",
        },
    )
    klines = (((history_payload or {}).get("data") or {}).get("klines")) or []
    history_status = "available" if len(klines) >= 60 else ("partial" if klines else None)
    history_as_of_date = str(klines[-1]).split(",", 1)[0] if klines else None
    last = _to_float(row.get("f2"))
    change_pct = _to_float(row.get("f3"))

    return {
        "fx": {
            "dxy": {
                "canonical_id": "fx.us.dxy",
                "symbol": "DXY",
                "display_name": "US Dollar Index",
                "last": None if last is None else last / 100,
                "change_pct": None if change_pct is None else change_pct / 100,
                "provider_observed_at": _now_iso(),
                "provider": "eastmoney_public",
                "history_status": history_status,
                "history_as_of_date": history_as_of_date,
            }
        }
    }


def _fetch_exact_dxy_stooq_bundle() -> dict[str, Any]:
    html = _http_get_text(
        "https://stooq.com/q/?s=dx.f",
        headers=_GENERIC_HEADERS,
        timeout=10.0,
    )
    last_match = re.search(r">Last<br><b><span[^>]*>([^<]+)</span>", html, flags=re.IGNORECASE)
    change_match = re.search(r"<title>DX\.F \(([+-]?[0-9.,]+)%\)", html, flags=re.IGNORECASE)
    date_match = re.search(r"id=aq_dx\.f_d2>([^<]+)</span>", html, flags=re.IGNORECASE)
    last = _to_float(last_match.group(1)) if last_match else None
    change_pct = _to_float(change_match.group(1)) if change_match else None
    history_as_of_date = date_match.group(1).strip() if date_match else None
    if last is None or change_pct is None:
        raise LiveFetchError("stooq exact DXY page returned no usable payload")
    return {
        "fx": {
            "dxy": {
                "canonical_id": "fx.us.dxy",
                "symbol": "DXY",
                "display_name": "US Dollar Index",
                "last": last,
                "change_pct": change_pct,
                "provider_observed_at": _now_iso(),
                "provider": "stooq_public",
                "history_status": "partial",
                "history_as_of_date": history_as_of_date,
            }
        }
    }



def _yf_download_batch(symbols: list[str]):
    import yfinance as yf

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        hist = yf.download(
            " ".join(symbols),
            period="3mo",
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
            group_by="ticker",
        )
    logs = f"{stdout.getvalue()}\n{stderr.getvalue()}"
    if hist is None or hist.empty:
        if "Too Many Requests" in logs or "YFRateLimitError" in logs:
            raise LiveFetchError("yfinance rate limited")
        raise LiveFetchError("yfinance returned no usable history")
    return hist



def _yf_close_from_history(hist, symbol: str):
    import pandas as pd

    if hist is None or hist.empty:
        return pd.Series(dtype=float)
    frame = None
    if isinstance(hist.columns, pd.MultiIndex):
        if symbol not in hist.columns.get_level_values(0):
            return pd.Series(dtype=float)
        frame = hist[symbol]
    else:
        frame = hist
    if frame is None or "Close" not in frame:
        return pd.Series(dtype=float)
    close = pd.to_numeric(frame["Close"], errors="coerce").dropna()
    return close if not close.empty else pd.Series(dtype=float)



def _yf_equity_entry(spec: dict[str, str], close) -> dict[str, Any]:
    price_like = _price_like_from_series(close)
    if not price_like:
        return {}
    return {
        "canonical_id": spec["canonical_id"],
        "symbol": spec["symbol"],
        "display_name": spec["display_name"],
        "target_market": spec["target_market"],
        "region": spec["region"],
        "provider": "yfinance",
        "price_like": price_like,
    }



def _fetch_yfinance_bundle() -> dict[str, Any]:
    symbols = [spec["symbol"] for spec in _D17_YFINANCE_EQUITY_SPECS] + ["^VIX"]
    hist = _yf_download_batch(symbols)

    equity_indices = []
    for spec in _D17_YFINANCE_EQUITY_SPECS:
        close = _yf_close_from_history(hist, spec["symbol"])
        entry = _yf_equity_entry(spec, close)
        if entry:
            equity_indices.append(entry)

    vix_close = _yf_close_from_history(hist, "^VIX")
    volatility = {"vix": {}, "vix_backup": {}}
    if not vix_close.empty:
        volatility = {
            "vix": {
                "canonical_id": "vol.us.vix",
                "symbol": "^VIX",
                "display_name": "CBOE Volatility Index",
                "last": float(vix_close.iloc[-1]),
                "change_pct": _series_last_change_pct(vix_close),
                "provider_observed_at": _now_iso(),
                "provider": "yfinance",
            },
            "vix_backup": {},
        }

    if not equity_indices and not volatility.get("vix"):
        raise LiveFetchError("yfinance primary family unavailable")
    return {"equity_indices": equity_indices, "volatility": volatility}



def _entry_identity_key(entry: dict[str, Any]) -> str:
    for key in ("canonical_id", "display_name", "symbol"):
        value = entry.get(key)
        if isinstance(value, str) and value:
            return value
    raise LiveFetchError("global equity entry missing identity fields")



def _field_provenance_for_price_like(price_like: dict[str, Any], *, provider: str | None) -> dict[str, str]:
    if provider is None:
        return {}
    return {
        field: provider
        for field, value in price_like.items()
        if field != "field_provenance" and value is not None
    }



def _append_provider_id(value: Any, sink: list[str], seen: set[str]) -> None:
    provider = _provider_id(value)
    if provider is None or provider in seen:
        return
    seen.add(provider)
    sink.append(provider)



def _append_provider_ids_from_metadata(value: Any, sink: list[str], seen: set[str]) -> None:
    if isinstance(value, dict):
        for key in ("primary_provider", "selected_provider", "fallback_provider"):
            _append_provider_id(value.get(key), sink, seen)
        fallback_providers = value.get("fallback_providers")
        if isinstance(fallback_providers, list):
            for provider in fallback_providers:
                _append_provider_id(provider, sink, seen)
        for provider in value.values():
            _append_provider_id(provider, sink, seen)
        return
    if isinstance(value, list):
        for provider in value:
            _append_provider_id(provider, sink, seen)



def _collect_provider_ids(value: Any, sink: list[str], seen: set[str]) -> None:
    if isinstance(value, dict):
        _append_provider_id(value.get("provider"), sink, seen)
        _append_provider_ids_from_metadata(value.get("field_provenance"), sink, seen)
        _append_provider_ids_from_metadata(value.get("provider_resolution"), sink, seen)
        _append_provider_ids_from_metadata(value.get("source_resolution"), sink, seen)
        for child in value.values():
            _collect_provider_ids(child, sink, seen)
        return
    if isinstance(value, list):
        for item in value:
            _collect_provider_ids(item, sink, seen)



def _merge_equity_indices(*collections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for collection in collections:
        for entry in collection or []:
            if not isinstance(entry, dict) or not entry:
                continue
            key = _entry_identity_key(entry)
            incoming = dict(entry)
            incoming_provider = _provider_id(incoming.get("provider"))
            incoming_price_like = {
                field: value for field, value in dict(incoming.get("price_like") or {}).items() if field != "field_provenance"
            }
            current = merged.get(key)
            if current is None:
                payload = dict(incoming)
                payload["price_like"] = dict(incoming_price_like)
                payload["price_like"]["field_provenance"] = _field_provenance_for_price_like(
                    payload["price_like"],
                    provider=incoming_provider,
                )
                payload["provider_resolution"] = {
                    "primary_provider": incoming_provider,
                    "selected_provider": incoming_provider,
                    "fallback_providers": [],
                    "fallback_used": False,
                }
                merged[key] = payload
                continue
            current_price_like = {
                field: value for field, value in dict(current.get("price_like") or {}).items() if field != "field_provenance"
            }
            field_provenance = dict((current.get("price_like") or {}).get("field_provenance") or {})
            current_resolution = dict(current.get("provider_resolution") or {})
            fallback_providers = list(current_resolution.get("fallback_providers") or [])
            fallback_seen = set(fallback_providers)
            primary_provider = _provider_id(current_resolution.get("primary_provider")) or _provider_id(current.get("provider"))
            selected_provider = _provider_id(current_resolution.get("selected_provider")) or primary_provider

            for field, value in incoming_price_like.items():
                if current_price_like.get(field) is None and value is not None:
                    current_price_like[field] = value
                    if incoming_provider is not None:
                        field_provenance[field] = incoming_provider
                        if incoming_provider != primary_provider and incoming_provider not in fallback_seen:
                            fallback_providers.append(incoming_provider)
                            fallback_seen.add(incoming_provider)

            for field, value in current_price_like.items():
                if value is not None and field not in field_provenance and selected_provider is not None:
                    field_provenance[field] = selected_provider

            latest_value_provider = _provider_id(field_provenance.get("latest_value"))
            if latest_value_provider is not None:
                selected_provider = latest_value_provider

            current_price_like["field_provenance"] = field_provenance
            current["price_like"] = current_price_like
            for field in ("target_market", "region", "provider"):
                if current.get(field) in {None, ""} and incoming.get(field) not in {None, ""}:
                    current[field] = incoming[field]
            current["provider_resolution"] = {
                "primary_provider": primary_provider,
                "selected_provider": selected_provider,
                "fallback_providers": fallback_providers,
                "fallback_used": bool(fallback_providers),
            }
    return list(merged.values())



def _merge_volatility_blocks(primary: dict[str, Any] | None, backup: dict[str, Any] | None) -> dict[str, Any]:
    primary = primary or {}
    backup = backup or {}
    primary_vix = dict(primary.get("vix") or {})
    primary_backup = dict(primary.get("vix_backup") or {})
    backup_vix = dict(backup.get("vix") or {})
    backup_backup = dict(backup.get("vix_backup") or {})
    selected_vix = primary_vix or backup_vix
    fallback_vix = primary_backup or (backup_vix if primary_vix else backup_backup)
    return {
        "vix": selected_vix,
        "vix_backup": fallback_vix,
        "source_resolution": {
            "primary_provider": "yfinance",
            "fallback_provider": _provider_id(backup_vix.get("provider")) or _provider_id(backup_backup.get("provider")),
            "selected_provider": _provider_id(selected_vix.get("provider")),
            "fallback_used": bool(selected_vix) and _provider_id(selected_vix.get("provider")) != "yfinance",
        },
    }



def _prepare_frame_pick_frame(frame):
    if frame is None or getattr(frame, "empty", True):
        return frame

    prepared = frame.copy()
    columns = list(getattr(prepared, "columns", ()))
    if "代码" in columns and "_code_text" not in columns:
        prepared["_code_text"] = prepared["代码"].astype(str)
    if "名称" in columns and "_name_text" not in columns:
        prepared["_name_text"] = prepared["名称"].astype(str)
    if "最新价" in columns and "_latest_num" not in columns:
        prepared["_latest_num"] = prepared["最新价"].apply(_to_float)

    prev_col = "昨结" if "昨结" in columns else ("昨收价" if "昨收价" in columns else None)
    if prev_col is not None and "_prev_num" not in columns:
        prepared["_prev_num"] = prepared[prev_col].apply(_to_float)
    elif "_prev_num" not in columns:
        prepared["_prev_num"] = None

    if "持仓量" in columns and "_open_interest_num" not in columns:
        prepared["_open_interest_num"] = prepared["持仓量"].apply(_to_float)
    elif "_open_interest_num" not in columns:
        prepared["_open_interest_num"] = 0

    return prepared



def _frame_pick(
    frame,
    *,
    codes: tuple[str, ...] = (),
    exact_names: tuple[str, ...] = (),
    name_tokens: tuple[str, ...] = (),
    prefer_liquidity: bool = False,
):
    code_series = frame["_code_text"] if "_code_text" in getattr(frame, "columns", ()) else frame["代码"].astype(str)
    name_series = frame["_name_text"] if "_name_text" in getattr(frame, "columns", ()) else frame["名称"].astype(str)

    subset = frame[code_series.isin(codes)] if codes else frame.iloc[0:0]
    if subset.empty and exact_names:
        subset = frame[name_series.isin(exact_names)]
    if subset.empty and name_tokens:
        mask = name_series.str.contains("|".join(name_tokens), case=False, na=False)
        subset = frame[mask]
    if subset.empty:
        return None
    subset = subset.copy()
    if "_latest_num" not in subset.columns:
        subset["_latest_num"] = subset["最新价"].apply(_to_float)
    if "_prev_num" not in subset.columns:
        prev_col = "昨结" if "昨结" in subset.columns else ("昨收价" if "昨收价" in subset.columns else None)
        subset["_prev_num"] = subset[prev_col].apply(_to_float) if prev_col else None
    if "_open_interest_num" not in subset.columns:
        subset["_open_interest_num"] = subset.get("持仓量", 0).apply(_to_float) if "持仓量" in subset.columns else 0
    sort_columns = ["_latest_num", "_prev_num", "_open_interest_num"]
    if prefer_liquidity:
        sort_columns = ["_open_interest_num", "_latest_num", "_prev_num"]
    subset = subset.sort_values(by=sort_columns, ascending=False, na_position="last")
    return subset.iloc[0]



def _last_with_fallback(row) -> tuple[float | None, str]:
    latest = _to_float(row.get("最新价"))
    if latest is not None:
        return latest, "latest"
    return _to_float(row.get("昨结") if row.get("昨结") is not None else row.get("昨收价")), "latest_close"



def _fetch_akshare_global_index_frame():
    import akshare as ak

    return _prepare_frame_pick_frame(ak.index_global_spot_em())



def _fetch_akshare_global_futures_frame():
    import pandas as pd
    import requests

    url = "https://futsseapi.eastmoney.com/list/COMEX,NYMEX,COBOT,SGX,NYBOT,LME,MDEX,TOCOM,IPE"
    params = {
        "orderBy": "dm",
        "sort": "desc",
        "pageSize": "1000",
        "pageIndex": "0",
        "token": "58b2fa8f54638b60b87d69b31969089c",
        "field": "dm,sc,name,p,zsjd,zde,zdf,f152,o,h,l,zjsj,vol,wp,np,ccl",
        "blockName": "callback",
    }
    response = requests.get(url, params=params, headers=_EASTMONEY_HEADERS, timeout=20)
    response.raise_for_status()
    data_json = response.json()
    rows = data_json.get("list") or []
    if not rows:
        raise LiveFetchError("akshare futures global route returned no usable rows")

    frame = pd.DataFrame(rows)
    frame.reset_index(inplace=True)
    frame["index"] = frame["index"] + 1
    frame.rename(
        columns={
            "index": "序号",
            "np": "卖盘",
            "h": "最高",
            "dm": "代码",
            "zsjd": "-",
            "l": "最低",
            "ccl": "持仓量",
            "o": "今开",
            "p": "最新价",
            "sc": "-",
            "vol": "成交量",
            "name": "名称",
            "wp": "买盘",
            "zde": "涨跌额",
            "zdf": "涨跌幅",
            "zjsj": "昨结",
        },
        inplace=True,
    )
    frame = frame[
        [
            "序号",
            "代码",
            "名称",
            "最新价",
            "涨跌额",
            "涨跌幅",
            "今开",
            "最高",
            "最低",
            "昨结",
            "成交量",
            "买盘",
            "卖盘",
            "持仓量",
        ]
    ]
    for column in ["最新价", "涨跌额", "涨跌幅", "今开", "最高", "最低", "昨结", "成交量", "买盘", "卖盘", "持仓量"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return _prepare_frame_pick_frame(frame)



def _fetch_akshare_bundle() -> dict[str, Any]:
    index_df = None
    futures_df = None
    index_exc: Exception | None = None
    futures_exc: Exception | None = None

    try:
        index_df = _fetch_akshare_global_index_frame()
    except Exception as exc:  # pragma: no cover - network/runtime dependent
        index_exc = exc

    try:
        futures_df = _fetch_akshare_global_futures_frame()
    except Exception as exc:  # pragma: no cover - network/runtime dependent
        futures_exc = exc

    if index_df is None and futures_df is None:
        raise index_exc or futures_exc or LiveFetchError("akshare global board route returned no usable payload")

    def spot_entry(spec: dict[str, Any]) -> dict[str, Any] | None:
        if index_df is None:
            return None
        row = _frame_pick(index_df, codes=tuple(spec.get("codes") or ()), exact_names=tuple(spec.get("exact_names") or ()))
        if row is None:
            return None
        return {
            "canonical_id": spec["canonical_id"],
            "symbol": spec["symbol"],
            "display_name": spec["display_name"],
            "target_market": spec["target_market"],
            "region": spec["region"],
            "provider": "akshare",
            "price_like": {"latest_value": _to_float(row.get("最新价")), "provider_observed_at": _now_iso()},
        }

    equity_indices = [entry for entry in (spot_entry(spec) for spec in _D17_AKSHARE_EQUITY_SPECS) if entry is not None]

    dxy_row = _frame_pick(index_df, codes=("UDI",), exact_names=("美元指数",)) if index_df is not None else None
    dxy_last = _to_float(dxy_row.get("最新价")) if dxy_row is not None else None
    dxy_change_pct = _to_float(dxy_row.get("涨跌幅")) if dxy_row is not None else None
    dxy_history = _safe_akshare_index_history("美元指数") if dxy_last is not None else None
    dxy_history_status = _history_status_from_frame(dxy_history)
    dxy_history_as_of_date = _history_as_of_date(dxy_history)

    commodity_history_specs = {
        "GC=F": "GC00Y",
        "SI=F": "SI00Y",
        "CL=F": "CL00Y",
        "BZ=F": "B00Y",
    }
    commodity_history_frames = {
        symbol: _safe_akshare_futures_history(history_symbol)
        for symbol, history_symbol in commodity_history_specs.items()
    }

    def futures_entry(*, codes: tuple[str, ...], names: tuple[str, ...], symbol: str, display_name: str, canonical_id: str, category: str | None = None, region: str | None = None):
        if futures_df is None:
            return None
        row = _frame_pick(
            futures_df,
            codes=codes,
            name_tokens=names,
            prefer_liquidity=not bool(codes),
        )
        if row is None:
            return None
        last, observation_type = _last_with_fallback(row)
        payload = {"canonical_id": canonical_id, "symbol": symbol, "display_name": display_name, "last": last, "change_pct": _to_float(row.get("涨跌幅")), "provider": "akshare", "provider_observed_at": _now_iso(), "observation_type": observation_type}
        if category is not None:
            payload["category"] = category
        if region is not None:
            payload["region"] = region
        history_frame = commodity_history_frames.get(symbol)
        history_status = _history_status_from_frame(history_frame)
        if history_status is not None:
            payload["history_status"] = history_status
        history_as_of_date = _history_as_of_date(history_frame)
        if history_as_of_date is not None:
            payload["history_as_of_date"] = history_as_of_date
        return payload

    return {
        "equity_indices": equity_indices,
        "fx": {"dxy": {
            "canonical_id": "fx.us.dxy",
            "symbol": "DXY",
            "display_name": "US Dollar Index",
            "last": dxy_last,
            "change_pct": dxy_change_pct,
            "provider_observed_at": _now_iso(),
            "provider": "akshare",
            "history_status": dxy_history_status,
            "history_as_of_date": dxy_history_as_of_date,
        } if dxy_last is not None else {}},
        "index_futures": [item for item in [
            futures_entry(codes=("ES00Y",), names=("E-MINI标普500指数期货连续",), symbol="ES=F", display_name="E-mini S&P 500", canonical_id="futures.us.es_continuous", region="US"),
            futures_entry(codes=("NQ00Y",), names=("E-MINI纳斯达克100指数期货连续",), symbol="NQ=F", display_name="E-mini Nasdaq 100", canonical_id="futures.us.nq_continuous", region="US"),
            futures_entry(codes=("YM00Y",), names=("小型道琼斯指数期货连续",), symbol="YM=F", display_name="Mini Dow Jones", canonical_id="futures.us.ym_continuous", region="US"),
        ] if item is not None],
        "commodities": [item for item in [
            futures_entry(codes=("GC00Y",), names=("COMEX黄金连续",), symbol="GC=F", display_name="Gold", canonical_id="commodity.xauusd.futures", category="precious_metal"),
            futures_entry(codes=("SI00Y",), names=("COMEX白银连续",), symbol="SI=F", display_name="Silver", canonical_id="commodity.xagusd.futures", category="precious_metal"),
            futures_entry(codes=("CL00Y",), names=("NYMEX原油连续",), symbol="CL=F", display_name="WTI", canonical_id="commodity.wti.futures", category="energy"),
            futures_entry(codes=(), names=("布伦特原油",), symbol="BZ=F", display_name="Brent", canonical_id="commodity.brent.futures", category="energy"),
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

    for block_name in ("equity_indices", "index_futures", "commodities", "etf_flows", "fx", "rates", "volatility"):
        _collect_provider_ids(global_inputs.get(block_name), providers, seen)

    _append_provider_id("local_derived", providers, seen)
    return providers
