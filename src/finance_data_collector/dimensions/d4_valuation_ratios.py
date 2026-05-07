from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    PublicDimensionAdapterStub,
    StructuredDimensionArtifact,
    build_structured_artifact,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
    merge_provider_ids,
)
from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
from finance_data_collector.enums import AssetType, CoverageStatus, Market, RuntimeMode
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.governance import _attempt
from finance_data_collector.runtime.support.http import _mx_rows_for_query
from finance_data_collector.runtime.support.parse import _akshare_module, _clean_text, _numeric_code, _to_float

D4_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D4",
    route_name="valuation_ratios",
    provider_id="akshare",
    note="Dimension-owned A-share valuation/ratio route for the frozen V3 D4 rebuild.",
)

_D4_EMPTY_DATA = {
    "valuation": {},
    "profitability": {},
    "growth": {},
    "cashflow_quality": {},
}

_VALUATION_FIELDS = {
    "total_market_cap",
    "free_float_market_cap",
    "pe_ttm",
    "pe_lyr",
    "pb",
    "ps_ttm",
    "pcf_operating_ttm",
    "dividend_yield_ttm_pct",
}
_PROFITABILITY_FIELDS = {
    "roe_ttm_pct",
    "roa_ttm_pct",
    "gross_margin_pct",
    "net_margin_pct",
    "operating_margin_pct",
}
_GROWTH_FIELDS = {
    "revenue_yoy_pct",
    "net_profit_yoy_pct",
    "eps_yoy_pct",
}
_CASHFLOW_FIELDS = {
    "free_cashflow",
    "ocf_to_revenue_pct",
    "capex",
}
_EMPTY_VALUES = (None, "", [], {})


def _empty_not_applicable(target_context: TargetContext, *, run_id: str, as_of: datetime | None) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id="D4",
        slug="valuation_ratios",
        title="Valuation Ratios",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        data=_D4_EMPTY_DATA,
        derived_metrics={"applicability_scope": "cn_a_equity_only"},
        missing_reasons=["valuation/ratio surface is only rebuilt for CN A-share equity targets in this wave"],
    )


def _normalize_mapping(payload: Mapping[str, Any] | None, allowed: set[str]) -> dict[str, Any]:
    return {key: value for key, value in mapping_or_empty(payload).items() if key in allowed and value not in _EMPTY_VALUES}


def _latest_value_row(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_value_em(symbol=symbol)
    if frame.empty:
        return {}
    row = frame.iloc[-1].to_dict()
    return {
        "total_market_cap": _to_float(row.get("总市值")),
        "free_float_market_cap": _to_float(row.get("流通市值")),
        "pe_ttm": _to_float(row.get("PE(TTM)")),
        "pe_lyr": _to_float(row.get("PE(静)")),
        "pb": _to_float(row.get("市净率")),
        "ps_ttm": _to_float(row.get("市销率")),
        "pcf_operating_ttm": _to_float(row.get("市现率")),
        "value_date": _clean_text(row.get("数据日期")),
    }


def _latest_statement_row(frame) -> dict[str, Any]:
    if frame.empty:
        return {}
    working = frame.copy()
    for column in ("REPORT_DATE", "REPORT_DATE_NAME", "报告日期", "报告期", "NOTICE_DATE", "公告日期"):
        if column in working.columns:
            try:
                working = working.sort_values(column)
            except Exception:
                pass
    return working.iloc[-1].to_dict()


def _abstract_rows(symbol: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    ak = _akshare_module()
    frame = ak.stock_financial_abstract(symbol=symbol)
    if frame.empty:
        return {}, {}, {}
    cols = [str(column) for column in frame.columns if str(column).isdigit() and len(str(column)) == 8]
    if not cols:
        return {}, {}, {}
    current_col = cols[0]
    prior_yoy_col = f"{int(current_col[:4]) - 1}{current_col[4:]}"
    rows = {}
    for _, row in frame.iterrows():
        metric = _clean_text(row.get("指标"))
        if metric is None:
            continue
        rows[metric] = row.to_dict()

    def current(metric: str) -> float | None:
        return _to_float(mapping_or_empty(rows.get(metric)).get(current_col))

    def yoy(metric: str) -> float | None:
        current_value = _to_float(mapping_or_empty(rows.get(metric)).get(current_col))
        prior_value = _to_float(mapping_or_empty(rows.get(metric)).get(prior_yoy_col))
        if current_value is None or prior_value in (None, 0):
            return None
        return ((current_value - prior_value) / abs(prior_value)) * 100

    profitability = {
        "roe_ttm_pct": current("净资产收益率(ROE)"),
        "roa_ttm_pct": current("总资产报酬率(ROA)") or current("总资产净利率_平均"),
        "gross_margin_pct": current("毛利率"),
        "net_margin_pct": current("销售净利率"),
        "operating_margin_pct": current("营业利润率"),
    }
    growth = {
        "revenue_yoy_pct": yoy("营业总收入") or yoy("营业收入"),
        "net_profit_yoy_pct": yoy("归母净利润"),
        "eps_yoy_pct": yoy("基本每股收益"),
    }
    cashflow = {
        "ocf_to_revenue_pct": None,
        "free_cashflow": None,
        "capex": None,
    }
    revenue = current("营业总收入") or current("营业收入")
    operating_cashflow = current("经营现金流量净额")
    if revenue not in (None, 0) and operating_cashflow is not None:
        cashflow["ocf_to_revenue_pct"] = (operating_cashflow / revenue) * 100
    return profitability, growth, cashflow


def _cashflow_statement_metrics(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_cash_flow_sheet_by_report_em(symbol=symbol)
    row = _latest_statement_row(frame)
    if not row:
        return {}
    operating_cashflow = _to_float(row.get("NETCASH_OPERATE") or row.get("经营活动产生的现金流量净额"))
    capex = _to_float(
        row.get("CONSTRUCT_LONG_ASSET")
        or row.get("购建固定资产、无形资产和其他长期资产支付的现金")
    )
    payload: dict[str, Any] = {}
    if capex is not None:
        payload["capex"] = capex
    if operating_cashflow is not None and capex is not None:
        payload["free_cashflow"] = operating_cashflow - capex
    return payload


def _mx_dividend_snapshot(symbol: str) -> dict[str, Any]:
    rows = _mx_rows_for_query(f"{symbol} 股息率(TTM)")
    if not rows:
        return {}
    row = rows[0]
    return {
        "dividend_yield_ttm_pct": _to_float(str(row.get("股息率(TTM)", "")).replace("%", "")),
        "mx_observed_date": _clean_text(row.get("date")),
    }


def _akshare_dividend_yield_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_fhps_detail_em(symbol=symbol)
    if frame.empty:
        return {}
    working = frame.copy()
    for column in ("最新公告日期", "预案公告日", "报告期"):
        if column in working.columns:
            try:
                working = working.sort_values(column)
            except Exception:
                pass
    for _, row in working.iloc[::-1].iterrows():
        dividend_yield = _to_float(row.get("现金分红-股息率"))
        if dividend_yield is None:
            continue
        observed_date = _clean_text(row.get("最新公告日期") or row.get("预案公告日") or row.get("报告期"))
        return {
            "dividend_yield_ttm_pct": dividend_yield * 100,
            "dividend_observed_date": observed_date,
        }
    return {}


def build_d4_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    ratios: Mapping[str, Any] | None = None,
    valuation: Mapping[str, Any] | None = None,
    profitability: Mapping[str, Any] | None = None,
    growth: Mapping[str, Any] | None = None,
    cashflow_quality: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    normalized_ratios = mapping_or_empty(ratios)
    return build_d4(
        target_context,
        run_id=run_id,
        as_of=as_of,
        valuation=valuation or mapping_or_empty(normalized_ratios.get("valuation")),
        profitability=profitability or mapping_or_empty(normalized_ratios.get("profitability")),
        growth=growth or mapping_or_empty(normalized_ratios.get("growth")),
        cashflow_quality=cashflow_quality or mapping_or_empty(normalized_ratios.get("cashflow_quality")),
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d4(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    ratios: Mapping[str, Any] | None = None,
    valuation: Mapping[str, Any] | None = None,
    profitability: Mapping[str, Any] | None = None,
    growth: Mapping[str, Any] | None = None,
    cashflow_quality: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return _empty_not_applicable(target_context, run_id=run_id, as_of=as_of)

    normalized_ratios = mapping_or_empty(ratios)
    normalized_valuation = _normalize_mapping(valuation or normalized_ratios.get("valuation"), _VALUATION_FIELDS)
    normalized_profitability = _normalize_mapping(profitability or normalized_ratios.get("profitability"), _PROFITABILITY_FIELDS)
    normalized_growth = _normalize_mapping(growth or normalized_ratios.get("growth"), _GROWTH_FIELDS)
    normalized_cashflow = _normalize_mapping(cashflow_quality or normalized_ratios.get("cashflow_quality"), _CASHFLOW_FIELDS)

    missing_reasons: list[str] = []
    if normalized_valuation and normalized_valuation.get("dividend_yield_ttm_pct") in _EMPTY_VALUES:
        missing_reasons.append("missing_field:valuation.dividend_yield_ttm_pct")
    for block_name, block in (
        ("valuation", normalized_valuation),
        ("profitability", normalized_profitability),
        ("growth", normalized_growth),
        ("cashflow_quality", normalized_cashflow),
    ):
        if not block:
            missing_reasons.append(f"missing_block:{block_name}")

    available_blocks = [bool(block) for block in (normalized_valuation, normalized_profitability, normalized_growth, normalized_cashflow)]
    if all(available_blocks) and not missing_reasons:
        coverage_status = CoverageStatus.AVAILABLE
    elif any(available_blocks):
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["valuation/ratio route did not return usable data"]

    metrics = {
        **mapping_or_empty(derived_metrics),
        "freshness_basis": "filing-period",
        "stale_rule": "downgrade_when valuation snapshot or filing-period ratio blocks are missing",
        "local_derived_fields": [
            field
            for field in ("cashflow_quality.free_cashflow", "cashflow_quality.capex")
            if normalized_cashflow.get(field.split(".", 1)[1]) is not None
        ],
    }

    return build_structured_artifact(
        dimension_id="D4",
        slug="valuation_ratios",
        title="Valuation Ratios",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(source_providers, D4_PUBLIC_ADAPTER.source_providers, ["mx-data"]),
        data={
            "valuation": normalized_valuation,
            "profitability": normalized_profitability,
            "growth": normalized_growth,
            "cashflow_quality": normalized_cashflow,
        },
        derived_metrics=metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(metrics.get("uncertainty_flags")),
    )


def fetch_a_share_d4_payload(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], list[Any], list[str]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}, {}, {}, {}, [], []
    valuation_payload, valuation_attempt = _attempt(
        "akshare",
        lambda: _fetch_d4_valuation(target_context),
        detail="AKShare valuation snapshot route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d4_valuation",
    )
    dividend_payload, dividend_attempt = _attempt(
        "mx-data",
        lambda: _fetch_d4_dividend_yield(target_context),
        detail="mx-data dividend-yield route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d4_dividend_yield",
    )
    abstract_payload, abstract_attempt = _attempt(
        "akshare",
        lambda: _fetch_d4_ratio_blocks(target_context),
        detail="AKShare financial abstract ratios route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d4_ratio_blocks",
    )
    cashflow_payload, cashflow_attempt = _attempt(
        "akshare",
        lambda: _fetch_d4_cashflow_quality(target_context),
        detail="AKShare cashflow-quality route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d4_cashflow_quality",
    )
    ratio_mapping = mapping_or_empty(abstract_payload)
    profitability = mapping_or_empty(ratio_mapping.get("profitability"))
    growth = mapping_or_empty(ratio_mapping.get("growth"))
    cashflow = {**mapping_or_empty(ratio_mapping.get("cashflow_quality")), **mapping_or_empty(cashflow_payload)}
    valuation = {
        **mapping_or_empty(valuation_payload),
        **mapping_or_empty(dividend_payload),
    }
    source_providers: list[str] = []
    if valuation or profitability or growth or cashflow:
        source_providers.append("akshare")
    if mapping_or_empty(dividend_payload):
        source_providers.append("mx-data")
    return valuation, profitability, growth, cashflow, [valuation_attempt, dividend_attempt, abstract_attempt, cashflow_attempt], source_providers


def _fetch_d4_valuation(target_context: TargetContext) -> dict[str, Any]:
    return _latest_value_row(_numeric_code(target_context.symbol))


def _fetch_d4_ratio_blocks(target_context: TargetContext) -> dict[str, Any]:
    profitability, growth, cashflow_quality = _abstract_rows(_numeric_code(target_context.symbol))
    return {
        "profitability": profitability,
        "growth": growth,
        "cashflow_quality": cashflow_quality,
    }


def _fetch_d4_dividend_yield(target_context: TargetContext) -> dict[str, Any]:
    numeric_symbol = _numeric_code(target_context.symbol)
    mx_snapshot = _mx_dividend_snapshot(numeric_symbol)
    if mapping_or_empty(mx_snapshot):
        return mx_snapshot
    return _akshare_dividend_yield_snapshot(numeric_symbol)


def _fetch_d4_cashflow_quality(target_context: TargetContext) -> dict[str, Any]:
    numeric_symbol = _numeric_code(target_context.symbol)
    _, _, cashflow_quality = _abstract_rows(numeric_symbol)
    return {
        **cashflow_quality,
        **_cashflow_statement_metrics(target_context.symbol),
    }


def execute_d4_owner(context) -> DimensionOwnerResult:
    valuation, profitability, growth, cashflow_quality, attempts, source_providers = fetch_a_share_d4_payload(context.target_context)
    artifact = build_d4(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        valuation=valuation,
        profitability=profitability,
        growth=growth,
        cashflow_quality=cashflow_quality,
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
