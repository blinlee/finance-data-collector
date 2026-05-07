from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.common import ContractModel
from finance_data_collector.providers.ah_public import has_placeholder_literal
from finance_data_collector.providers.base import ActivationPolicy
from finance_data_collector.providers.governance import provider_governance_details


PRICE_LIKE_WINDOW_KEYS = (
    "latest_value",
    "change_5d",
    "change_20d",
    "change_60d",
    "vs_ma20_pct",
    "vs_ma60_pct",
)
REQUIRED_BLOCKS = (
    "equity_indices",
    "index_futures",
    "volatility",
    "fx",
    "rates",
    "commodities",
    "etf_flows",
    "relative_value_factors",
)
BOARD_DERIVED_METRIC_KEYS = (
    "global_risk_mode",
    "asia_open_pressure",
    "commodity_shock_signal",
)
UNRESOLVED_ITEM_FLAG_MAP = {
    "exact_dxy_history": "exact_dxy_history_partial",
    "vix_backup_depth": "vix_backup_partial",
    "wti_history_stability": "wti_history_partial",
}


class GlobalRegimeBoard(ContractModel):
    coverage_status: CoverageStatus
    data: dict[str, Any]
    derived_metrics: dict[str, Any]
    source_providers: list[str]
    missing_reasons: list[str]
    uncertainty_flags: list[str]


def _mapping_or_empty(value: Any) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        return {}
    return dict(value)


def _list_of_mappings(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return []

    normalized: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, Mapping):
            continue
        payload = dict(item)
        if payload:
            normalized.append(payload)
    return normalized


def _string_or_none(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = " ".join(value.strip().split())
    if not normalized or has_placeholder_literal(normalized):
        return None
    return normalized


def _number_or_none(value: Any) -> float | int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    return None


def _value_has_payload(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        return _string_or_none(value) is not None
    return False


def _identity_slice(entry: Mapping[str, Any]) -> dict[str, Any]:
    normalized = {
        key: _string_or_none(entry.get(key))
        for key in ("canonical_id", "symbol", "display_name")
    }
    return {key: value for key, value in normalized.items() if value is not None}


def _ensure_metric_reserve(value: Mapping[str, Any] | None, *, reserve_keys: Sequence[str]) -> dict[str, Any]:
    reserved = {key: None for key in reserve_keys}
    reserved.update(_mapping_or_empty(value))
    return reserved


def _price_like_payload(value: Any) -> dict[str, Any]:
    price_like = _ensure_metric_reserve(_mapping_or_empty(value), reserve_keys=PRICE_LIKE_WINDOW_KEYS)
    if not any(_number_or_none(price_like.get(key)) is not None for key in PRICE_LIKE_WINDOW_KEYS):
        return {}
    return price_like


def _string_list(value: Any) -> list[str]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return []
    normalized: list[str] = []
    seen: set[str] = set()
    for item in value:
        provider_id = _string_or_none(item)
        if provider_id is None or provider_id in seen:
            continue
        seen.add(provider_id)
        normalized.append(provider_id)
    return normalized


def _normalized_price_like_field_provenance(
    price_like: Mapping[str, Any],
    *,
    provider: str | None,
) -> dict[str, str]:
    provenance = _mapping_or_empty(price_like.get("field_provenance"))
    normalized: dict[str, str] = {}
    for field, value in price_like.items():
        if field == "field_provenance" or value is None:
            continue
        provider_id = _string_or_none(provenance.get(field)) or provider
        if provider_id is not None:
            normalized[field] = provider_id
    return normalized


def _normalize_equity_provider_resolution(
    entry: Mapping[str, Any],
    *,
    provider: str | None,
    field_provenance: Mapping[str, str],
) -> dict[str, Any]:
    resolution = _mapping_or_empty(entry.get("provider_resolution"))
    primary_provider = _string_or_none(resolution.get("primary_provider")) or provider
    selected_provider = (
        _string_or_none(resolution.get("selected_provider"))
        or _string_or_none(field_provenance.get("latest_value"))
        or primary_provider
    )
    fallback_providers = _string_list(resolution.get("fallback_providers"))
    seen_fallbacks = set(fallback_providers)
    for provider_id in field_provenance.values():
        normalized_provider = _string_or_none(provider_id)
        if normalized_provider is None or normalized_provider == primary_provider or normalized_provider in seen_fallbacks:
            continue
        seen_fallbacks.add(normalized_provider)
        fallback_providers.append(normalized_provider)

    if primary_provider is None and selected_provider is None and not fallback_providers:
        return {}

    explicit_fallback_used = resolution.get("fallback_used")
    fallback_used = bool(explicit_fallback_used) if isinstance(explicit_fallback_used, bool) else bool(fallback_providers)
    return {
        "primary_provider": primary_provider,
        "selected_provider": selected_provider,
        "fallback_providers": fallback_providers,
        "fallback_used": fallback_used,
    }


def _normalize_volatility_source_resolution(block: Mapping[str, Any], normalized: Mapping[str, Any]) -> dict[str, Any]:
    resolution = _mapping_or_empty(block.get("source_resolution"))
    vix = _mapping_or_empty(normalized.get("vix"))
    vix_backup = _mapping_or_empty(normalized.get("vix_backup"))
    if not (vix or vix_backup or resolution):
        return {}

    primary_provider = _string_or_none(resolution.get("primary_provider")) or "yfinance"
    fallback_provider = _string_or_none(resolution.get("fallback_provider")) or _string_or_none(vix_backup.get("provider"))
    selected_provider = (
        _string_or_none(resolution.get("selected_provider"))
        or _string_or_none(vix.get("provider"))
        or _string_or_none(vix_backup.get("provider"))
    )
    explicit_fallback_used = resolution.get("fallback_used")
    fallback_used = (
        bool(explicit_fallback_used)
        if isinstance(explicit_fallback_used, bool)
        else bool(selected_provider and primary_provider and selected_provider != primary_provider)
    )
    return {
        "primary_provider": primary_provider,
        "fallback_provider": fallback_provider,
        "selected_provider": selected_provider,
        "fallback_used": fallback_used,
    }


def _normalize_fx_source_resolution(block: Mapping[str, Any], normalized: Mapping[str, Any]) -> dict[str, Any]:
    resolution = _mapping_or_empty(block.get("source_resolution"))
    dxy = _mapping_or_empty(normalized.get("dxy"))
    broad_usd_proxy = _mapping_or_empty(normalized.get("broad_usd_proxy"))
    if not (dxy or broad_usd_proxy or resolution):
        return {}

    primary_provider = _string_or_none(resolution.get("primary_provider")) or "akshare"
    fallback_provider = _string_or_none(resolution.get("fallback_provider")) or _string_or_none(broad_usd_proxy.get("provider"))
    selected_provider = (
        _string_or_none(resolution.get("selected_provider"))
        or _string_or_none(dxy.get("provider"))
        or _string_or_none(broad_usd_proxy.get("provider"))
    )
    explicit_uses_proxy_history = resolution.get("uses_proxy_history")
    uses_proxy_history = (
        bool(explicit_uses_proxy_history)
        if isinstance(explicit_uses_proxy_history, bool)
        else bool(broad_usd_proxy)
    )
    explicit_fallback_used = resolution.get("fallback_used")
    fallback_used = (
        bool(explicit_fallback_used)
        if isinstance(explicit_fallback_used, bool)
        else bool((selected_provider and primary_provider and selected_provider != primary_provider) or uses_proxy_history)
    )
    return {
        "primary_provider": primary_provider,
        "fallback_provider": fallback_provider,
        "selected_provider": selected_provider,
        "fallback_used": fallback_used,
        "uses_proxy_history": uses_proxy_history,
    }


def _normalize_equity_indices(entries: Any) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for item in _list_of_mappings(entries):
        price_like = _price_like_payload(item.get("price_like"))
        if not price_like:
            continue
        payload = _identity_slice(item)
        payload["target_market"] = _string_or_none(item.get("target_market")) or "global"
        region = _string_or_none(item.get("region"))
        if region is not None:
            payload["region"] = region
        provider = _string_or_none(item.get("provider"))
        if provider is not None:
            payload["provider"] = provider
        field_provenance = _normalized_price_like_field_provenance(price_like, provider=provider)
        if field_provenance:
            price_like["field_provenance"] = field_provenance
        else:
            price_like.pop("field_provenance", None)
        payload["price_like"] = price_like
        provider_resolution = _normalize_equity_provider_resolution(
            item,
            provider=provider,
            field_provenance=field_provenance,
        )
        if provider_resolution:
            payload["provider_resolution"] = provider_resolution
        normalized.append(payload)
    return normalized


def _normalize_entries(
    entries: Any,
    *,
    metric_fields: Sequence[str],
    required_metric_fields: Sequence[str],
) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for item in _list_of_mappings(entries):
        payload = _identity_slice(item)
        has_required_metric = False
        for field in metric_fields:
            value = item.get(field)
            cleaned_value: Any | None
            if isinstance(value, str):
                cleaned_value = _string_or_none(value)
            elif isinstance(value, bool):
                cleaned_value = None
            elif isinstance(value, (int, float)):
                cleaned_value = value
            else:
                cleaned_value = None
            if cleaned_value is None:
                continue
            payload[field] = cleaned_value
            if field in required_metric_fields and _value_has_payload(cleaned_value):
                has_required_metric = True
        if not has_required_metric:
            continue
        provider = _string_or_none(item.get("provider"))
        if provider is not None:
            payload["provider"] = provider
        normalized.append(payload)
    return normalized


def _normalize_single_entry(
    entry: Any,
    *,
    metric_fields: Sequence[str],
    required_metric_fields: Sequence[str],
) -> dict[str, Any]:
    normalized_entries = _normalize_entries(
        [entry],
        metric_fields=metric_fields,
        required_metric_fields=required_metric_fields,
    )
    if not normalized_entries:
        return {}
    return normalized_entries[0]


def _normalize_volatility_block(block: Any) -> dict[str, Any]:
    payload = _mapping_or_empty(block)
    normalized: dict[str, Any] = {
        "vix": {},
        "vix_backup": {},
    }
    if payload.get("vix"):
        normalized["vix"] = _normalize_single_entry(
            payload["vix"],
            metric_fields=("last", "change_pct", "provider_observed_at", "as_of_date"),
            required_metric_fields=("last",),
        )
    if payload.get("vix_backup"):
        normalized["vix_backup"] = _normalize_single_entry(
            payload["vix_backup"],
            metric_fields=("last", "change_pct", "provider_observed_at", "as_of_date"),
            required_metric_fields=("last",),
        )
    source_resolution = _normalize_volatility_source_resolution(payload, normalized)
    if source_resolution:
        normalized["source_resolution"] = source_resolution
    return normalized


def _normalize_fx_block(block: Any) -> dict[str, Any]:
    payload = _mapping_or_empty(block)
    normalized: dict[str, Any] = {
        "dxy": {},
        "broad_usd_proxy": {},
    }
    dxy_payload = _mapping_or_empty(payload.get("dxy"))
    if dxy_payload:
        dxy = _normalize_single_entry(
            dxy_payload,
            metric_fields=("last", "change_pct", "provider_observed_at", "history_status", "history_as_of_date"),
            required_metric_fields=("last",),
        )
        if dxy:
            dxy["is_proxy"] = bool(dxy_payload.get("is_proxy", False))
            normalized["dxy"] = dxy
    proxy_payload = _mapping_or_empty(payload.get("broad_usd_proxy"))
    if proxy_payload:
        proxy = _normalize_single_entry(
            proxy_payload,
            metric_fields=("last", "change_pct", "series", "as_of_date"),
            required_metric_fields=("last",),
        )
        if proxy:
            proxy["is_proxy"] = bool(proxy_payload.get("is_proxy", True))
            normalized["broad_usd_proxy"] = proxy
    source_resolution = _normalize_fx_source_resolution(payload, normalized)
    if source_resolution:
        normalized["source_resolution"] = source_resolution
    return normalized


def _normalize_rates_block(block: Any) -> dict[str, Any]:
    payload = _mapping_or_empty(block)
    normalized: dict[str, Any] = {
        "us2y": {},
        "us10y": {},
    }
    for key in ("us2y", "us10y"):
        if payload.get(key):
            normalized[key] = _normalize_single_entry(
                payload[key],
                metric_fields=("series", "last", "unit", "as_of_date"),
                required_metric_fields=("last",),
            )
    return normalized


def _find_entry(entries: Sequence[Mapping[str, Any]], *, names: Sequence[str]) -> dict[str, Any]:
    normalized_names = {name.lower() for name in names}
    for entry in entries:
        display_name = _string_or_none(entry.get("display_name"))
        symbol = _string_or_none(entry.get("symbol"))
        if display_name and display_name.lower() in normalized_names:
            return dict(entry)
        if symbol and symbol.lower() in normalized_names:
            return dict(entry)
    return {}


def _derive_relative_value_factors(
    *,
    rates: Mapping[str, Any],
    commodities: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    gold = _find_entry(commodities, names=("gold", "gc=f"))
    silver = _find_entry(commodities, names=("silver", "si=f"))
    brent = _find_entry(commodities, names=("brent", "bz=f"))
    wti = _find_entry(commodities, names=("wti", "cl=f"))
    us2y = _mapping_or_empty(rates.get("us2y"))
    us10y = _mapping_or_empty(rates.get("us10y"))

    gold_last = _number_or_none(gold.get("last"))
    silver_last = _number_or_none(silver.get("last"))
    brent_last = _number_or_none(brent.get("last"))
    wti_last = _number_or_none(wti.get("last"))
    us2y_last = _number_or_none(us2y.get("last"))
    us10y_last = _number_or_none(us10y.get("last"))

    gold_silver_ratio = None
    if gold_last is not None and silver_last not in {None, 0}:
        gold_silver_ratio = gold_last / silver_last

    us10y_minus_us2y_bps = None
    if us10y_last is not None and us2y_last is not None:
        us10y_minus_us2y_bps = (us10y_last - us2y_last) * 100

    brent_wti_spread = None
    if brent_last is not None and wti_last is not None:
        brent_wti_spread = brent_last - wti_last

    return {
        "gold_silver_ratio": gold_silver_ratio,
        "10Y-2Y": us10y_minus_us2y_bps,
        "us10y_minus_us2y_bps": us10y_minus_us2y_bps,
        "Brent-WTI": brent_wti_spread,
        "brent_wti_spread": brent_wti_spread,
        "derived_by": "local_derived",
    }


def _append_provider_id(value: Any, sink: list[str], seen: set[str]) -> None:
    provider = _string_or_none(value)
    if provider is None or provider in seen:
        return
    seen.add(provider)
    sink.append(provider)



def _append_provider_ids_from_metadata(value: Any, sink: list[str], seen: set[str]) -> None:
    if isinstance(value, Mapping):
        for key in ("primary_provider", "selected_provider", "fallback_provider"):
            _append_provider_id(value.get(key), sink, seen)
        fallback_providers = value.get("fallback_providers")
        if isinstance(fallback_providers, Sequence) and not isinstance(fallback_providers, (str, bytes, bytearray)):
            for provider in fallback_providers:
                _append_provider_id(provider, sink, seen)
        for provider in value.values():
            _append_provider_id(provider, sink, seen)
        return

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for provider in value:
            _append_provider_id(provider, sink, seen)



def _collect_provider_ids(value: Any, sink: list[str], seen: set[str]) -> None:
    if isinstance(value, Mapping):
        _append_provider_id(value.get("provider"), sink, seen)
        _append_provider_ids_from_metadata(value.get("field_provenance"), sink, seen)
        _append_provider_ids_from_metadata(value.get("provider_resolution"), sink, seen)
        _append_provider_ids_from_metadata(value.get("source_resolution"), sink, seen)
        for child in value.values():
            _collect_provider_ids(child, sink, seen)
        return

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for item in value:
            _collect_provider_ids(item, sink, seen)


def _block_has_payload(value: Any, *, ignored_keys: Sequence[str] = ()) -> bool:
    if isinstance(value, Mapping):
        ignored = set(ignored_keys)
        return any(
            _block_has_payload(item)
            for key, item in value.items()
            if key not in ignored
        )
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return any(_block_has_payload(item) for item in value)
    if value is None:
        return False
    if value == "":
        return False
    return True


def _equity_index_window_profile(entries: Sequence[Mapping[str, Any]]) -> tuple[int, int, int]:
    latest_count = 0
    window_any_count = 0
    window_complete_count = 0

    for entry in entries:
        price_like = _mapping_or_empty(entry.get("price_like"))
        latest_value = _number_or_none(price_like.get("latest_value"))
        if latest_value is None:
            continue
        latest_count += 1
        populated_window_count = sum(
            1
            for key in PRICE_LIKE_WINDOW_KEYS
            if key != "latest_value" and _number_or_none(price_like.get(key)) is not None
        )
        if populated_window_count > 0:
            window_any_count += 1
        if populated_window_count == len(PRICE_LIKE_WINDOW_KEYS) - 1:
            window_complete_count += 1

    return latest_count, window_any_count, window_complete_count


def _build_unresolved_items(
    *,
    volatility: Mapping[str, Any],
    fx: Mapping[str, Any],
    commodities: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    unresolved: dict[str, Any] = {}

    dxy = _mapping_or_empty(fx.get("dxy"))
    if _string_or_none(dxy.get("history_status")) != "available":
        unresolved["exact_dxy_history"] = {
            "status": "partial",
            "activation_policy": ActivationPolicy.DEFAULT_PARTIAL.value,
            "primary_provider": _string_or_none(dxy.get("provider")) or "akshare",
            "fallback_provider": "fred",
            "note": "Exact DXY history remains unresolved; broad USD proxy must stay labeled as proxy.",
        }

    vix = _mapping_or_empty(volatility.get("vix"))
    vix_backup = _mapping_or_empty(volatility.get("vix_backup"))
    selected_provider = _string_or_none(_mapping_or_empty(volatility.get("source_resolution")).get("selected_provider"))
    if vix and selected_provider == "yfinance" and not vix_backup:
        unresolved["vix_backup_depth"] = {
            "status": "partial",
            "activation_policy": ActivationPolicy.DEFAULT_PARTIAL.value,
            "primary_provider": "yfinance",
            "fallback_provider": "fred",
            "note": "VIX fallback depth remains thinner than the preferred Yahoo-family path when only the primary quote is present.",
        }

    wti = _find_entry(commodities, names=("wti", "cl=f"))
    if _string_or_none(wti.get("history_status")) == "partial":
        unresolved["wti_history_stability"] = {
            "status": "partial",
            "activation_policy": ActivationPolicy.DEFAULT_PARTIAL.value,
            "provider": _string_or_none(wti.get("provider")) or "akshare",
            "note": "WTI history stability is uneven and must not be flattened into full support.",
        }
    return unresolved


def _block_coverage_status(block_name: str, payload: Any, *, unresolved_items: Mapping[str, Any]) -> str:
    if block_name == "equity_indices":
        entries = payload if isinstance(payload, Sequence) else []
        latest_count, window_any_count, window_complete_count = _equity_index_window_profile(entries)
        if latest_count == 0:
            return CoverageStatus.SOURCE_GAP.value
        if latest_count < 4:
            return CoverageStatus.PARTIAL.value
        if window_complete_count >= 4:
            return CoverageStatus.AVAILABLE.value
        if window_any_count > 0:
            return CoverageStatus.PARTIAL.value
        return CoverageStatus.PARTIAL.value

    if block_name == "index_futures":
        entries = payload if isinstance(payload, Sequence) else []
        if not entries:
            return CoverageStatus.SOURCE_GAP.value
        return CoverageStatus.AVAILABLE.value if len(entries) >= 3 else CoverageStatus.PARTIAL.value

    if block_name == "volatility":
        vix = _mapping_or_empty(payload.get("vix") if isinstance(payload, Mapping) else None)
        if not vix:
            return CoverageStatus.SOURCE_GAP.value
        if vix.get("last") is not None and vix.get("change_pct") is not None:
            return CoverageStatus.AVAILABLE.value
        return CoverageStatus.PARTIAL.value

    if block_name == "fx":
        block = _mapping_or_empty(payload)
        dxy = _mapping_or_empty(block.get("dxy"))
        proxy = _mapping_or_empty(block.get("broad_usd_proxy"))
        if dxy.get("last") is None and proxy.get("last") is None:
            return CoverageStatus.SOURCE_GAP.value
        if dxy.get("last") is not None and dxy.get("change_pct") is not None and not dxy.get("is_proxy"):
            return CoverageStatus.AVAILABLE.value
        return CoverageStatus.PARTIAL.value

    if block_name == "rates":
        block = _mapping_or_empty(payload)
        us2y = _mapping_or_empty(block.get("us2y"))
        us10y = _mapping_or_empty(block.get("us10y"))
        if us2y.get("last") is not None and us10y.get("last") is not None:
            return CoverageStatus.AVAILABLE.value
        if us2y.get("last") is not None or us10y.get("last") is not None:
            return CoverageStatus.PARTIAL.value
        return CoverageStatus.SOURCE_GAP.value

    if block_name == "commodities":
        entries = payload if isinstance(payload, Sequence) else []
        if not entries:
            return CoverageStatus.SOURCE_GAP.value
        found = set()
        for name, aliases in {
            "gold": ("gold", "gc=f"),
            "silver": ("silver", "si=f"),
            "brent": ("brent", "bz=f"),
            "wti": ("wti", "cl=f"),
        }.items():
            entry = _find_entry(entries, names=aliases)
            if not entry:
                continue
            if _number_or_none(entry.get("last")) is None or _number_or_none(entry.get("change_pct")) is None:
                continue
            found.add(name)
        return CoverageStatus.AVAILABLE.value if len(found) == 4 else CoverageStatus.PARTIAL.value

    if block_name == "etf_flows":
        entries = payload if isinstance(payload, Sequence) else []
        if entries:
            complete_entries = [
                entry
                for entry in entries
                if _string_or_none(entry.get("symbol")) is not None
                and _string_or_none(entry.get("display_name")) is not None
                and _string_or_none(entry.get("metric")) is not None
                and _number_or_none(entry.get("latest_value")) is not None
                and _number_or_none(entry.get("change_1d")) is not None
                and _string_or_none(entry.get("as_of_date")) is not None
            ]
            return CoverageStatus.AVAILABLE.value if len(complete_entries) >= 2 else CoverageStatus.PARTIAL.value
        return CoverageStatus.SOURCE_GAP.value

    if block_name == "relative_value_factors":
        block = _mapping_or_empty(payload)
        populated = [
            key for key in ("gold_silver_ratio", "us10y_minus_us2y_bps", "brent_wti_spread")
            if _number_or_none(block.get(key)) is not None
        ]
        if len(populated) >= 3:
            return CoverageStatus.AVAILABLE.value
        if populated:
            return CoverageStatus.PARTIAL.value
        return CoverageStatus.SOURCE_GAP.value

    return CoverageStatus.AVAILABLE.value if _block_has_payload(payload) else CoverageStatus.SOURCE_GAP.value


def _overall_coverage_status(block_coverage: Mapping[str, str]) -> CoverageStatus:
    statuses = {status for status in block_coverage.values() if status}
    if not statuses or statuses == {CoverageStatus.SOURCE_GAP.value}:
        return CoverageStatus.SOURCE_GAP
    if statuses == {CoverageStatus.AVAILABLE.value}:
        return CoverageStatus.AVAILABLE
    has_available = CoverageStatus.AVAILABLE.value in statuses
    if not has_available:
        return CoverageStatus.SOURCE_GAP
    return CoverageStatus.PARTIAL


def build_global_regime_board(global_inputs: Mapping[str, Any]) -> GlobalRegimeBoard:
    equity_indices = _normalize_equity_indices(global_inputs.get("equity_indices"))
    index_futures = _normalize_entries(
        global_inputs.get("index_futures"),
        metric_fields=("region", "last", "change_pct", "provider_observed_at", "observation_type"),
        required_metric_fields=("last",),
    )
    volatility = _normalize_volatility_block(global_inputs.get("volatility"))
    fx = _normalize_fx_block(global_inputs.get("fx"))
    rates = _normalize_rates_block(global_inputs.get("rates"))
    commodities = _normalize_entries(
        global_inputs.get("commodities"),
        metric_fields=("category", "last", "change_pct", "history_status", "provider_observed_at", "observation_type"),
        required_metric_fields=("last",),
    )
    etf_flows = _normalize_entries(
        global_inputs.get("etf_flows"),
        metric_fields=("metric", "latest_value", "change_1d", "as_of_date"),
        required_metric_fields=("latest_value",),
    )
    relative_value_factors = _derive_relative_value_factors(rates=rates, commodities=commodities)

    data = {
        "equity_indices": equity_indices,
        "index_futures": index_futures,
        "volatility": volatility,
        "fx": fx,
        "rates": rates,
        "commodities": commodities,
        "etf_flows": etf_flows,
        "relative_value_factors": relative_value_factors,
    }

    source_providers: list[str] = []
    seen_provider_ids: set[str] = set()
    for block_name in REQUIRED_BLOCKS:
        _collect_provider_ids(data[block_name], source_providers, seen_provider_ids)
    if "local_derived" not in seen_provider_ids:
        source_providers.append("local_derived")
        seen_provider_ids.add("local_derived")

    provider_stack = list(dict.fromkeys([
        *source_providers,
        *[provider for provider in global_inputs.get("provider_stack", []) if isinstance(provider, str) and provider],
    ]))
    provider_governance = {
        provider_id: provider_governance_details(provider_id, allow_unknown=True)
        for provider_id in provider_stack
    }
    unresolved_items = _build_unresolved_items(
        volatility=volatility,
        fx=fx,
        commodities=commodities,
    )
    block_coverage = {
        block_name: _block_coverage_status(block_name, data[block_name], unresolved_items=unresolved_items)
        for block_name in REQUIRED_BLOCKS
    }
    data["provider_governance"] = provider_governance
    data["unresolved_items"] = unresolved_items
    data["block_coverage"] = block_coverage

    derived_metrics = _ensure_metric_reserve(
        _mapping_or_empty(global_inputs.get("derived_metrics")),
        reserve_keys=BOARD_DERIVED_METRIC_KEYS,
    )
    sync_deferred_blocks = {
        block_name
        for block_name in derived_metrics.get("sync_deferred_blocks", [])
        if isinstance(block_name, str) and block_name
    }

    coverage_status = _overall_coverage_status(block_coverage)
    missing_reasons: list[str] = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["global regime board did not return usable payload"]
        missing_reasons.extend(
            f"sync_deferred_block:{block_name}"
            for block_name in sorted(sync_deferred_blocks)
        )
    elif coverage_status is CoverageStatus.PARTIAL:
        missing_reasons = [
            (
                f"sync_deferred_block:{block_name}"
                if block_name in sync_deferred_blocks
                else f"{block_name} remains {status} against the frozen D17 floor"
            )
            for block_name, status in block_coverage.items()
            if status != CoverageStatus.AVAILABLE.value
        ]

    uncertainty_flags: list[str] = []
    seen_flags: set[str] = set()
    dynamic_flags = [
        UNRESOLVED_ITEM_FLAG_MAP[key]
        for key in UNRESOLVED_ITEM_FLAG_MAP
        if key in unresolved_items
    ]
    for flag in [*dynamic_flags, *global_inputs.get("uncertainty_flags", [])]:
        normalized_flag = _string_or_none(flag)
        if normalized_flag is None or normalized_flag in seen_flags:
            continue
        seen_flags.add(normalized_flag)
        uncertainty_flags.append(normalized_flag)

    return GlobalRegimeBoard(
        coverage_status=coverage_status,
        data=data,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
    )
