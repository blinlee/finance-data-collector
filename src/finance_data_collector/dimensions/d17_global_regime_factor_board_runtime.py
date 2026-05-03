from __future__ import annotations

from typing import Any

from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch as _shared

globals().update({name: getattr(_shared, name) for name in dir(_shared) if name.startswith("_")})
AssetType = _shared.AssetType
Market = _shared.Market

def _provider_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None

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

    def futures_entry(*, codes: tuple[str, ...], names: tuple[str, ...], symbol: str, display_name: str, canonical_id: str, category: str | None = None, region: str | None = None, history_status: str | None = None):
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

