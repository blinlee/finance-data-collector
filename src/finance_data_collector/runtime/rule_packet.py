from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from finance_data_collector.runtime.handoff import dimension_states, missing_data_flags, uncertainty_flags


def _deep_get(payload: Mapping[str, Any] | None, *path: str | int) -> Any:
    current: Any = payload or {}
    for key in path:
        if isinstance(key, int):
            if not isinstance(current, Sequence) or isinstance(current, (str, bytes, bytearray)):
                return None
            if key < 0 or key >= len(current):
                return None
            current = current[key]
            continue
        if not isinstance(current, Mapping):
            return None
        current = current.get(key)
    return current


def _compact_mapping(payload: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in payload.items()
        if value not in (None, [], {}, "")
    }


def build_rule_packet_truth(
    records: Iterable[object],
    payloads: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, object]:
    retained_records = list(records)
    payloads = payloads or {}

    key_metrics = _compact_mapping(
        {
            "last_price": _deep_get(payloads.get("D1"), "data", "quote_snapshot", "last_price"),
            "pct_change": _deep_get(payloads.get("D1"), "data", "quote_snapshot", "pct_change"),
            "pe_ttm": _deep_get(payloads.get("D4"), "data", "ratios", "pe_ttm"),
            "pb": _deep_get(payloads.get("D4"), "data", "ratios", "pb"),
            "industry": _deep_get(payloads.get("D5"), "data", "industry", "level_1")
            or _deep_get(payloads.get("D5"), "data", "industry", "name"),
            "benchmark_pct_change": _deep_get(
                payloads.get("D14"), "data", "benchmark_snapshot", "benchmark_pct_change"
            ),
            "vs_benchmark_20d": _deep_get(payloads.get("D14"), "data", "relative_strength", "vs_benchmark_20d"),
            "global_risk_mode": _deep_get(payloads.get("D17"), "derived_metrics", "global_risk_mode"),
            "us10y": _deep_get(payloads.get("D17"), "data", "rates", "us10y", "last"),
            "us2y": _deep_get(payloads.get("D17"), "data", "rates", "us2y", "last"),
            "dxy": _deep_get(payloads.get("D17"), "data", "fx", "dxy", "last"),
            "gold": _deep_get(payloads.get("D17"), "data", "commodities", 0, "last"),
        }
    )

    market_analysis = _compact_mapping(
        {
            "quote_snapshot": _compact_mapping(
                {
                    "last_price": _deep_get(payloads.get("D1"), "data", "quote_snapshot", "last_price"),
                    "pct_change": _deep_get(payloads.get("D1"), "data", "quote_snapshot", "pct_change"),
                    "turnover_ratio": _deep_get(payloads.get("D1"), "data", "quote_snapshot", "turnover_ratio"),
                }
            ),
            "price_window": _compact_mapping(
                {
                    "return_5d": _deep_get(payloads.get("D2"), "derived_metrics", "return_5d"),
                    "return_20d": _deep_get(payloads.get("D2"), "derived_metrics", "return_20d"),
                }
            ),
            "benchmark": _compact_mapping(
                {
                    "benchmark_pct_change": _deep_get(
                        payloads.get("D14"), "data", "benchmark_snapshot", "benchmark_pct_change"
                    ),
                    "vs_benchmark_20d": _deep_get(
                        payloads.get("D14"), "data", "relative_strength", "vs_benchmark_20d"
                    ),
                }
            ),
        }
    )
    fundamental_analysis = _compact_mapping(
        {
            "profile": _compact_mapping(
                {
                    "industry": _deep_get(payloads.get("D3"), "data", "issuer_basics", "industry")
                    or _deep_get(payloads.get("D3"), "data", "product_basics", "industry"),
                    "listing_board": _deep_get(payloads.get("D3"), "data", "issuer_basics", "listing_board")
                    or _deep_get(payloads.get("D3"), "data", "product_basics", "listing_board"),
                }
            ),
            "valuation": _compact_mapping(
                {
                    "pe_ttm": _deep_get(payloads.get("D4"), "data", "ratios", "pe_ttm"),
                    "pb": _deep_get(payloads.get("D4"), "data", "ratios", "pb"),
                    "market_cap": _deep_get(payloads.get("D4"), "data", "ratios", "market_cap"),
                }
            ),
        }
    )
    macro_analysis = _compact_mapping(
        {
            "external_context_headlines": [
                entry.get("title")
                for entry in _deep_get(payloads.get("D16"), "entries") or []
                if isinstance(entry, Mapping) and entry.get("title")
            ][:3],
            "global_regime": _compact_mapping(
                {
                    "global_risk_mode": _deep_get(payloads.get("D17"), "derived_metrics", "global_risk_mode"),
                    "asia_open_pressure": _deep_get(
                        payloads.get("D17"), "derived_metrics", "asia_open_pressure"
                    ),
                    "us10y": _deep_get(payloads.get("D17"), "data", "rates", "us10y", "last"),
                    "us2y": _deep_get(payloads.get("D17"), "data", "rates", "us2y", "last"),
                    "dxy": _deep_get(payloads.get("D17"), "data", "fx", "dxy", "last"),
                }
            ),
        }
    )

    sub_analyses = _compact_mapping(
        {
            "market": market_analysis,
            "fundamentals": fundamental_analysis,
            "macro": macro_analysis,
        }
    )

    return {
        "dimension_states": dimension_states(retained_records),
        "dimension_coverages": {
            getattr(record, "dimension_id"): (
                getattr(getattr(record, "coverage_status"), "value", getattr(record, "coverage_status", None))
                if getattr(record, "runtime_state") not in {"not_attempted_yet", "gated_before_enablement"}
                else getattr(record, "runtime_state")
            )
            for record in retained_records
        },
        "dimension_messages": {
            getattr(record, "dimension_id"): getattr(record, "message")
            for record in retained_records
            if getattr(record, "message", None)
        },
        "missing_data_flags": missing_data_flags(retained_records),
        "uncertainty_flags": uncertainty_flags(retained_records),
        "key_metrics": key_metrics,
        "sub_analyses": sub_analyses,
    }
