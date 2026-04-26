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




def _positive_or_fallback(*values: Any) -> Any:
    for value in values:
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)) and value > 0:
            return value
    for value in values:
        if value not in (None, ""):
            return value
    return None


def _is_decontaminated_payload(payload: Mapping[str, Any] | None) -> bool:
    if not isinstance(payload, Mapping):
        return False
    reasons: list[str] = []
    top_level_reasons = payload.get("missing_reasons")
    if isinstance(top_level_reasons, Sequence) and not isinstance(top_level_reasons, (str, bytes, bytearray)):
        reasons.extend(str(reason) for reason in top_level_reasons if reason)
    state_reasons = _deep_get(payload, "state", "missing_reasons")
    if isinstance(state_reasons, Sequence) and not isinstance(state_reasons, (str, bytes, bytearray)):
        reasons.extend(str(reason) for reason in state_reasons if reason)
    return any("decontaminat" in reason.lower() for reason in reasons)


def _d1_quote_value(payloads: Mapping[str, Any] | None, field: str) -> Any:
    legacy_value = _deep_get(payloads, "data", "quote_snapshot", field)
    if legacy_value is not None:
        return legacy_value
    current_field = "change_pct" if field == "pct_change" else field
    return _deep_get(payloads, "data", "quote", current_field)



def _score_and_signal(payloads: Mapping[str, Mapping[str, Any]] | None) -> tuple[float, float, str]:
    payloads = payloads or {}
    pct_change = _d1_quote_value(payloads.get("D1"), "pct_change")
    global_risk_mode = _deep_get(payloads.get("D17"), "derived_metrics", "global_risk_mode")
    score = 50.0
    if isinstance(pct_change, (int, float)):
        score += max(min(float(pct_change) * 2, 20.0), -20.0)
    if global_risk_mode == "risk_on":
        score += 5.0
    elif global_risk_mode == "risk_off":
        score -= 5.0
    score = max(min(round(score, 2), 100.0), 0.0)
    if score >= 60:
        signal = "positive_bias"
    elif score <= 40:
        signal = "negative_bias"
    else:
        signal = "inconclusive"
    return score, 100.0, signal

def build_rule_packet_truth(
    records: Iterable[object],
    payloads: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, object]:
    retained_records = list(records)
    payloads = payloads or {}

    d1_payload = None if _is_decontaminated_payload(payloads.get("D1")) else payloads.get("D1")
    d2_payload = None if _is_decontaminated_payload(payloads.get("D2")) else payloads.get("D2")
    d3_payload = None if _is_decontaminated_payload(payloads.get("D3")) else payloads.get("D3")
    d4_payload = None if _is_decontaminated_payload(payloads.get("D4")) else payloads.get("D4")
    d14_payload = None if _is_decontaminated_payload(payloads.get("D14")) else payloads.get("D14")

    key_metrics = _compact_mapping(
        {
            "last_price": _positive_or_fallback(_d1_quote_value(d1_payload, "last_price"), _d1_quote_value(d1_payload, "prev_close")),
            "pct_change": _d1_quote_value(d1_payload, "pct_change"),
            "pe_ttm": _deep_get(d4_payload, "data", "ratios", "pe_ttm"),
            "pb": _deep_get(d4_payload, "data", "ratios", "pb"),
            "industry": _deep_get(payloads.get("D5"), "data", "industry", "level_1")
            or _deep_get(payloads.get("D5"), "data", "industry", "name"),
            "benchmark_pct_change": _deep_get(
                d14_payload, "data", "benchmark_snapshot", "benchmark_pct_change"
            ),
            "vs_benchmark_20d": _deep_get(d14_payload, "data", "relative_strength", "vs_benchmark_20d"),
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
                    "last_price": _positive_or_fallback(_d1_quote_value(d1_payload, "last_price"), _d1_quote_value(d1_payload, "prev_close")),
                    "pct_change": _d1_quote_value(d1_payload, "pct_change"),
                    "turnover_ratio": _d1_quote_value(d1_payload, "turnover_ratio"),
                }
            ),
            "price_window": _compact_mapping(
                {
                    "return_5d": _deep_get(d2_payload, "derived_metrics", "return_5d"),
                    "return_20d": _deep_get(d2_payload, "derived_metrics", "return_20d"),
                }
            ),
            "benchmark": _compact_mapping(
                {
                    "benchmark_pct_change": _deep_get(
                        d14_payload, "data", "benchmark_snapshot", "benchmark_pct_change"
                    ),
                    "vs_benchmark_20d": _deep_get(
                        d14_payload, "data", "relative_strength", "vs_benchmark_20d"
                    ),
                }
            ),
        }
    )
    fundamental_analysis = _compact_mapping(
        {
            "profile": _compact_mapping(
                {
                    "industry": _deep_get(d3_payload, "data", "issuer_basics", "industry")
                    or _deep_get(d3_payload, "data", "product_basics", "industry"),
                    "listing_board": _deep_get(d3_payload, "data", "issuer_basics", "listing_board")
                    or _deep_get(d3_payload, "data", "product_basics", "listing_board"),
                }
            ),
            "valuation": _compact_mapping(
                {
                    "pe_ttm": _deep_get(d4_payload, "data", "ratios", "pe_ttm"),
                    "pb": _deep_get(d4_payload, "data", "ratios", "pb"),
                    "market_cap": _deep_get(d4_payload, "data", "ratios", "market_cap"),
                }
            ),
        }
    )
    d17_block_coverage = _deep_get(payloads.get("D17"), "data", "block_coverage") or {}
    d17_unresolved_items = _deep_get(payloads.get("D17"), "data", "unresolved_items") or {}
    d17_volatility_source_resolution = _deep_get(payloads.get("D17"), "data", "volatility", "source_resolution") or {}
    d17_fx_source_resolution = _deep_get(payloads.get("D17"), "data", "fx", "source_resolution") or {}
    d17_etf_flows_status = d17_block_coverage.get("etf_flows")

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
                    "volatility_source_resolution": d17_volatility_source_resolution,
                    "fx_source_resolution": d17_fx_source_resolution,
                    "block_coverage": d17_block_coverage,
                    "etf_flows_status": d17_etf_flows_status,
                    "unresolved_items": {
                        key: _compact_mapping(value)
                        for key, value in d17_unresolved_items.items()
                        if isinstance(value, Mapping)
                    },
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

    score, max_score, preliminary_signal = _score_and_signal(
        {
            **payloads,
            "D1": d1_payload,
            "D3": d3_payload,
            "D4": d4_payload,
            "D14": d14_payload,
        }
    )

    return {
        "score": score,
        "max_score": max_score,
        "preliminary_signal": preliminary_signal,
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
