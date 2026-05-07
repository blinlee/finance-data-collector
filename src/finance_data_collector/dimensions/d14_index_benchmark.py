from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
    list_of_mappings_or_empty,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
    merge_provider_ids,
)
from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
from finance_data_collector.enums import CoverageStatus, Market, RuntimeMode
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.governance import _attempt
from finance_data_collector.runtime.support.parse import _akshare_module, _clean_text, _to_float

D14_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D14",
    route_name="index_benchmark",
    provider_id="index_benchmark_public",
    note="Dimension-owned A-share internal benchmark/regime route for frozen V3 D14 rebuild.",
)


_D14_EMPTY_DATA = {
    "broad_market_benchmarks": [],
    "style_benchmarks": [],
    "internal_regime_observation": {},
}
_D14_BENCHMARK_FIELDS = {
    "canonical_id",
    "symbol",
    "display_name",
    "market",
    "benchmark_role",
    "style_family",
    "last_price",
    "change_pct",
    "turnover_amount",
    "volume_shares",
}
_CN_A_BROAD_BENCHMARKS: tuple[dict[str, Any], ...] = (
    {
        "canonical_id": "index.cn_a.000001",
        "symbol": "SH000001",
        "display_name": "上证指数",
        "market": "cn_a",
        "benchmark_role": "broad",
    },
    {
        "canonical_id": "index.cn_a.000300",
        "symbol": "SH000300",
        "display_name": "沪深300",
        "market": "cn_a",
        "benchmark_role": "broad",
    },
    {
        "canonical_id": "index.cn_a.000905",
        "symbol": "SH000905",
        "display_name": "中证500",
        "market": "cn_a",
        "benchmark_role": "smallcap",
    },
    {
        "canonical_id": "index.cn_a.399006",
        "symbol": "SZ399006",
        "display_name": "创业板指",
        "market": "cn_a",
        "benchmark_role": "tech",
    },
)
_CN_A_STYLE_BENCHMARKS: tuple[dict[str, Any], ...] = (
    {
        "canonical_id": "index.cn_a.growth",
        "symbol": "SZ399370",
        "display_name": "国证成长",
        "market": "cn_a",
        "benchmark_role": "style",
        "style_family": "growth",
    },
    {
        "canonical_id": "index.cn_a.value",
        "symbol": "SZ399371",
        "display_name": "国证价值",
        "market": "cn_a",
        "benchmark_role": "style",
        "style_family": "value",
    },
    {
        "canonical_id": "index.cn_a.dividend",
        "symbol": "SH000015",
        "display_name": "红利指数",
        "market": "cn_a",
        "benchmark_role": "style",
        "style_family": "dividend",
    },
)


def _is_d14_applicable(target_context: TargetContext) -> bool:
    return target_context.market is Market.CN_A


def _normalize_benchmark_list(value: Any) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for item in list_of_mappings_or_empty(value):
        retained = {key: field for key, field in item.items() if key in _D14_BENCHMARK_FIELDS and field not in (None, "", [], {})}
        if retained:
            normalized.append(retained)
    return normalized


def _normalize_broad_market_benchmarks(benchmark_snapshot: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    payload = mapping_or_empty(benchmark_snapshot)
    return _normalize_benchmark_list(payload.get("broad_market_benchmarks") or payload.get("benchmarks") or payload.get("broad"))


def _normalize_style_benchmarks(
    benchmark_snapshot: Mapping[str, Any] | None,
    *,
    relative_strength: Mapping[str, Any] | None,
) -> list[dict[str, Any]]:
    payload = mapping_or_empty(benchmark_snapshot)
    normalized = _normalize_benchmark_list(payload.get("style_benchmarks") or payload.get("styles"))
    if normalized:
        return normalized
    return _normalize_benchmark_list(mapping_or_empty(relative_strength).get("style_benchmarks"))


def _find_change_pct(entries: Sequence[Mapping[str, Any]], *, role_key: str, role_value: str) -> float | None:
    for entry in entries:
        if entry.get(role_key) == role_value and isinstance(entry.get("change_pct"), (int, float)):
            return float(entry["change_pct"])
    return None


def _normalize_regime_observation(
    *,
    broad_market_benchmarks: Sequence[Mapping[str, Any]],
    style_benchmarks: Sequence[Mapping[str, Any]],
    breadth_snapshot: Mapping[str, Any] | None,
    relative_strength: Mapping[str, Any] | None,
) -> dict[str, Any]:
    regime = dict(mapping_or_empty(mapping_or_empty(relative_strength).get("internal_regime_observation")))

    growth_change = _find_change_pct(style_benchmarks, role_key="style_family", role_value="growth")
    value_change = _find_change_pct(style_benchmarks, role_key="style_family", role_value="value")
    dividend_change = _find_change_pct(style_benchmarks, role_key="style_family", role_value="dividend")
    if growth_change is not None and value_change is not None:
        regime.setdefault("growth_vs_value_change_spread_pct", round(growth_change - value_change, 4))
    if dividend_change is not None and growth_change is not None:
        regime.setdefault("dividend_vs_growth_change_spread_pct", round(dividend_change - growth_change, 4))

    breadth_payload = mapping_or_empty(breadth_snapshot)
    if breadth_payload:
        if "market_regime_hint" not in regime and breadth_payload.get("market_regime_hint"):
            regime["market_regime_hint"] = breadth_payload["market_regime_hint"]
        if "breadth_support_state" not in regime:
            applicable = breadth_payload.get("applicable_to_current_market")
            regime["breadth_support_state"] = "supported" if applicable is not False else "not_supported"

    if "dominant_style_hint" not in regime:
        if growth_change is not None and value_change is not None:
            regime["dominant_style_hint"] = "growth" if growth_change >= value_change else "value"
        elif dividend_change is not None and growth_change is not None:
            regime["dominant_style_hint"] = "dividend" if dividend_change > growth_change else "growth"

    if "market_regime_hint" not in regime and broad_market_benchmarks:
        primary_change = _to_float(broad_market_benchmarks[0].get("change_pct"))
        if primary_change is not None:
            regime["market_regime_hint"] = "risk_on" if primary_change >= 0 else "risk_off"
        else:
            regime["market_regime_hint"] = "internal_market_observation_available"

    return regime


def build_d14_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    benchmark_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    relative_strength: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d14(
        target_context,
        run_id=run_id,
        as_of=as_of,
        benchmark_snapshot=benchmark_snapshot,
        breadth_snapshot=breadth_snapshot,
        relative_strength=relative_strength,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d14(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    benchmark_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    relative_strength: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    if not _is_d14_applicable(target_context):
        return build_structured_artifact(
            dimension_id="D14",
            slug="index_benchmark",
            title="Index Benchmark",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data=_D14_EMPTY_DATA,
            derived_metrics={"applicability_scope": "cn_a_market_only"},
            missing_reasons=["internal benchmark/regime observation is only rebuilt for CN A-share market targets in this V3 lane"],
        )

    broad_market_benchmarks = _normalize_broad_market_benchmarks(benchmark_snapshot)
    style_benchmarks = _normalize_style_benchmarks(
        benchmark_snapshot,
        relative_strength=relative_strength,
    )
    internal_regime_observation = _normalize_regime_observation(
        broad_market_benchmarks=broad_market_benchmarks,
        style_benchmarks=style_benchmarks,
        breadth_snapshot=breadth_snapshot,
        relative_strength=relative_strength,
    )

    data = {
        "broad_market_benchmarks": broad_market_benchmarks,
        "style_benchmarks": style_benchmarks,
        "internal_regime_observation": internal_regime_observation,
    }

    missing_reasons: list[str] = []
    if not broad_market_benchmarks:
        missing_reasons.append("missing_block:broad_market_benchmarks")
    if not style_benchmarks:
        missing_reasons.append("missing_block:style_benchmarks")
    if not internal_regime_observation:
        missing_reasons.append("missing_block:internal_regime_observation")

    if broad_market_benchmarks and style_benchmarks and internal_regime_observation:
        coverage_status = CoverageStatus.AVAILABLE
    elif broad_market_benchmarks or style_benchmarks or internal_regime_observation:
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["public internal benchmark/regime route did not return usable data"]

    normalized_metrics = mapping_or_empty(derived_metrics)
    normalized_metrics.setdefault("scope_boundary", "internal_market_benchmarks_and_regime_only")
    normalized_metrics.setdefault("freshness_basis", "same_session_internal_market_snapshot")
    normalized_metrics.setdefault("stale_rule", "downgrade_to_partial_when broad/style benchmark sets are incomplete")

    return build_structured_artifact(
        dimension_id="D14",
        slug="index_benchmark",
        title="Index Benchmark",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(source_providers, D14_PUBLIC_ADAPTER.source_providers),
        data=data,
        derived_metrics=normalized_metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(normalized_metrics.get("uncertainty_flags")),
    )


def _quote_lookup_keys(symbol: str) -> set[str]:
    normalized = symbol.strip().lower()
    numeric = normalized[-6:]
    return {normalized, numeric}


def _quote_row_payload(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "last_price": _to_float(row.get("最新价") or row.get("最新") or row.get("最新点位") or row.get("最新指数")),
        "change_pct": _to_float(row.get("涨跌幅") or row.get("涨跌幅(%)") or row.get("涨跌幅%")),
        "turnover_amount": _to_float(row.get("成交额") or row.get("amount")),
        "volume_shares": _to_float(row.get("成交量") or row.get("volume")),
    }


def _index_quote_lookup() -> dict[str, dict[str, Any]]:
    ak = _akshare_module()
    frames = []
    for loader in (ak.stock_zh_index_spot_sina, ak.stock_zh_index_spot_em):
        try:
            frame = loader()
        except Exception:
            continue
        if frame is not None and not frame.empty:
            frames.append(frame)
            if loader is ak.stock_zh_index_spot_sina:
                break
    if not frames:
        return {}

    lookup: dict[str, dict[str, Any]] = {}
    for frame in frames:
        for row in frame.to_dict(orient="records"):
            if not isinstance(row, dict):
                continue
            code = _clean_text(row.get("代码") or row.get("symbol") or row.get("指数代码"))
            if not code:
                continue
            for key in _quote_lookup_keys(code):
                lookup[key] = row
    return lookup


def _registry_snapshot(registry: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    lookup = _index_quote_lookup()
    matched: list[dict[str, Any]] = []
    for entry in registry:
        row = None
        for key in _quote_lookup_keys(str(entry.get("symbol", ""))):
            row = lookup.get(key)
            if row is not None:
                break
        if row is None:
            continue
        matched.append(
            {
                **{key: value for key, value in entry.items() if key in _D14_BENCHMARK_FIELDS},
                **{key: value for key, value in _quote_row_payload(row).items() if value is not None},
            }
        )
    return matched


def _fetch_d14_broad_benchmarks(_target_context: TargetContext) -> dict[str, Any]:
    return {"broad_market_benchmarks": _registry_snapshot(_CN_A_BROAD_BENCHMARKS)}



def _fetch_d14_style_benchmarks(_target_context: TargetContext) -> dict[str, Any]:
    return {"style_benchmarks": _registry_snapshot(_CN_A_STYLE_BENCHMARKS)}


def fetch_a_share_d14_payload(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[Any], list[str]]:
    if not _is_d14_applicable(target_context):
        return {}, {}, {}, [], []
    broad_snapshot, broad_attempt = _attempt(
        "akshare",
        lambda: _fetch_d14_broad_benchmarks(target_context),
        detail="AKShare broad benchmark registry route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d14_broad_benchmarks",
    )
    style_snapshot, style_attempt = _attempt(
        "akshare",
        lambda: _fetch_d14_style_benchmarks(target_context),
        detail="AKShare style benchmark registry route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d14_style_benchmarks",
    )
    benchmark_snapshot = {
        **mapping_or_empty(broad_snapshot),
        **mapping_or_empty(style_snapshot),
    }
    derived_metrics = {
        "scope_boundary": "internal_market_benchmarks_and_regime_only",
        "freshness_basis": "same_session_internal_market_snapshot",
        "stale_rule": "downgrade_to_partial_when broad/style benchmark sets are incomplete",
    }
    source_providers = ["akshare"] if benchmark_snapshot else []
    return benchmark_snapshot, {}, derived_metrics, [broad_attempt, style_attempt], source_providers


def execute_d14_owner(context) -> DimensionOwnerResult:
    benchmark_snapshot, breadth_snapshot, derived_metrics, attempts, source_providers = fetch_a_share_d14_payload(context.target_context)
    artifact = build_d14(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        benchmark_snapshot=benchmark_snapshot,
        breadth_snapshot=breadth_snapshot,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )
    return DimensionOwnerResult(
        artifact=artifact,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(source_providers),
            provider_attempts=list(attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
