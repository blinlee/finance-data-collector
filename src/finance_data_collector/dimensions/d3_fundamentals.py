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
from finance_data_collector.runtime.support.http import _EASTMONEY_HEADERS, _http_get_json, _mx_rows_for_query
from finance_data_collector.runtime.support.parse import _akshare_module, _clean_text, _numeric_code, _to_float

D3_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D3",
    route_name="fundamentals",
    provider_id="akshare",
    note="Dimension-owned A-share fundamentals route for the frozen V3 D3 rebuild.",
)

_D3_EMPTY_DATA = {
    "issuer_profile": {},
    "core_financials": {},
    "reporting_meta": {},
}

_ISSUER_FIELDS = {
    "company_name_cn",
    "security_name",
    "listing_date",
    "listing_board",
    "website",
    "business_scope",
    "controlling_shareholder",
    "actual_controller",
    "employee_count",
    "address",
    "primary_exchange",
    "listing_market",
    "instrument_type",
    "share_class",
    "trading_lot_size",
}
_CORE_FIELDS = {
    "report_period",
    "report_type",
    "reporting_currency",
    "revenue",
    "net_profit",
    "net_profit_ex_nonrecurring",
    "operating_cashflow",
    "total_assets",
    "total_liabilities",
    "shareholders_equity",
    "eps_basic",
    "bps",
}
_REPORTING_FIELDS = {
    "latest_report_disclosure_date",
    "fiscal_year",
    "audited",
    "audit_opinion",
    "source_statement_date",
}
_INTERIM_REPORT_TYPES = {"q1", "half_year", "q3"}
_EMPTY_VALUES = (None, "", [], {})


def _empty_not_applicable(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None,
) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id="D3",
        slug="fundamentals",
        title="Fundamentals",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        data=_D3_EMPTY_DATA,
        derived_metrics={"applicability_scope": "cn_a_equity_only"},
        missing_reasons=["fundamentals surface is only rebuilt for CN A-share equity targets in this wave"],
    )


def _normalize_mapping(payload: Mapping[str, Any] | None, allowed: set[str]) -> dict[str, Any]:
    return {key: value for key, value in mapping_or_empty(payload).items() if key in allowed and value not in _EMPTY_VALUES}


def _period_digits(value: Any) -> str | None:
    digits = "".join(char for char in (_clean_text(value) or "") if char.isdigit())
    if len(digits) < 8:
        return None
    return digits[:8]


def _report_type(period: str | None) -> str | None:
    period_digits = _period_digits(period)
    if period_digits is None:
        return None
    suffix = period_digits[-4:]
    return {
        "0331": "q1",
        "0630": "half_year",
        "0930": "q3",
        "1231": "annual",
    }.get(suffix)


def _listing_market(profile_market: str | None, symbol: str) -> str:
    normalized = (profile_market or "").strip()
    if normalized == "上交所" or symbol.startswith("SH"):
        return "cn_a"
    if normalized == "深交所" or symbol.startswith("SZ"):
        return "cn_a"
    return "cn_a"


def _primary_exchange(profile_market: str | None, symbol: str) -> str:
    normalized = (profile_market or "").strip()
    if normalized == "上交所" or symbol.startswith("SH"):
        return "SSE"
    if normalized == "深交所" or symbol.startswith("SZ"):
        return "SZSE"
    return "SSE" if symbol.startswith("SH") else "SZSE"


def _listing_board(profile_market: str | None, symbol: str) -> str:
    normalized = (profile_market or "").strip()
    if normalized in {"科创板", "创业板", "北交所"}:
        return normalized
    if symbol.startswith("SH68"):
        return "科创板"
    if symbol.startswith("SZ30"):
        return "创业板"
    return "主板"


def _share_class(target_context: TargetContext) -> str:
    if target_context.market is Market.CN_A:
        return "A"
    return "common"


def _trading_lot_size(target_context: TargetContext) -> int:
    return 100 if target_context.market is Market.CN_A else 1


def _latest_column(frame) -> str | None:
    for column in frame.columns:
        text = str(column)
        if text.isdigit() and len(text) == 8:
            return text
    return None


def _clean_period(value: Any) -> str | None:
    text = _clean_text(value)
    if text is None:
        return None
    digits = _period_digits(text)
    if digits is not None:
        return digits
    return text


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


def _latest_non_empty_frame_value(frame, *fields: str) -> str | None:
    if frame.empty:
        return None
    for _, row in frame.iterrows():
        for field in fields:
            value = _clean_text(row.get(field))
            if value:
                return value
    return None


def _statement_notice_date(row: Mapping[str, Any]) -> str | None:
    for field in ("NOTICE_DATE", "公告日期", "实际披露", "UPDATE_DATE"):
        value = _clean_text(row.get(field))
        if value:
            return value
    return None


def _abstract_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_financial_abstract(symbol=symbol)
    if frame.empty:
        return {}
    period_column = _latest_column(frame)
    if period_column is None:
        return {}
    rows = {}
    for _, row in frame.iterrows():
        metric = _clean_text(row.get("指标"))
        if metric is None:
            continue
        rows[metric] = row.get(period_column)
    report_period = period_column
    shareholders_equity = _to_float(rows.get("股东权益合计(净资产)"))
    total_assets = _to_float(rows.get("总资产"))
    total_liabilities = _to_float(rows.get("总负债"))
    if total_liabilities is None and total_assets is not None and shareholders_equity is not None:
        total_liabilities = total_assets - shareholders_equity
    return {
        "report_period": report_period,
        "report_type": _report_type(report_period),
        "reporting_currency": "CNY",
        "revenue": _to_float(rows.get("营业总收入") or rows.get("营业收入")),
        "net_profit": _to_float(rows.get("归母净利润")),
        "net_profit_ex_nonrecurring": _to_float(rows.get("扣非净利润")),
        "operating_cashflow": _to_float(rows.get("经营现金流量净额")),
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "shareholders_equity": shareholders_equity,
        "eps_basic": _to_float(rows.get("基本每股收益")),
        "bps": _to_float(rows.get("每股净资产")),
        "roe_ttm_pct": _to_float(rows.get("净资产收益率(ROE)")),
    }


def _balance_sheet_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_balance_sheet_by_report_em(symbol=symbol)
    row = _latest_statement_row(frame)
    if not row:
        return {}
    report_period = _clean_period(row.get("REPORT_DATE") or row.get("REPORT_DATE_NAME") or row.get("报告期"))
    return {
        "report_period": report_period,
        "report_type": _report_type(report_period),
        "total_assets": _to_float(row.get("TOTAL_ASSETS") or row.get("资产总计")),
        "total_liabilities": _to_float(row.get("TOTAL_LIABILITIES") or row.get("负债合计")),
        "shareholders_equity": _to_float(row.get("TOTAL_EQUITY") or row.get("股东权益合计")),
        "source_statement_date": _statement_notice_date(row),
        "audit_opinion": _latest_non_empty_frame_value(frame, "OPINION_TYPE", "审计意见类型"),
    }


def _cashflow_statement_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_cash_flow_sheet_by_report_em(symbol=symbol)
    row = _latest_statement_row(frame)
    if not row:
        return {}
    report_period = _clean_period(row.get("REPORT_DATE") or row.get("REPORT_DATE_NAME") or row.get("报告期"))
    return {
        "report_period": report_period,
        "report_type": _report_type(report_period),
        "operating_cashflow": _to_float(row.get("NETCASH_OPERATE") or row.get("经营活动产生的现金流量净额")),
        "source_statement_date": _statement_notice_date(row),
    }


def _profile_snapshot(symbol: str, target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    profile = ak.stock_profile_cninfo(symbol=symbol)
    row = profile.iloc[0].to_dict() if not profile.empty else {}
    market_name = _clean_text(row.get("所属市场"))
    return {
        "company_name_cn": _clean_text(row.get("公司名称")),
        "security_name": _clean_text(row.get("A股简称")) or target_context.display_name,
        "listing_date": _clean_text(row.get("上市日期")),
        "listing_board": _listing_board(market_name, target_context.symbol),
        "website": _clean_text(row.get("官方网站")),
        "business_scope": _clean_text(row.get("经营范围")) or _clean_text(row.get("主营业务")),
        "address": _clean_text(row.get("办公地址")) or _clean_text(row.get("注册地址")),
        "primary_exchange": _primary_exchange(market_name, target_context.symbol),
        "listing_market": _listing_market(market_name, target_context.symbol),
        "instrument_type": "common_stock",
        "share_class": _share_class(target_context),
        "trading_lot_size": _trading_lot_size(target_context),
        "industry_name": _clean_text(row.get("所属行业")),
    }


def _control_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_hold_control_cninfo(symbol="全部")
    if frame.empty:
        return {}
    numeric = _numeric_code(symbol)
    filtered = frame[frame["证券代码"].astype(str) == numeric]
    if filtered.empty:
        return {}
    filtered = filtered.sort_values("变动日期", ascending=False)
    row = filtered.iloc[0].to_dict()
    return {
        "controlling_shareholder": _clean_text(row.get("直接控制人名称")),
        "actual_controller": _clean_text(row.get("实际控制人名称")),
    }


def _mx_fundamentals_snapshot(symbol: str) -> dict[str, Any]:
    rows = _mx_rows_for_query(f"{symbol} 员工总数 审计意见类别")
    if not rows:
        return {}
    row = rows[0]
    opinion = _clean_text(row.get("审计意见类别"))
    return {
        "employee_count": _to_float(row.get("员工总数")),
        "audit_opinion": opinion,
        "audited": None if opinion is None else opinion not in {"无法表示意见", "否定意见"},
    }


def _eastmoney_company_survey_snapshot(symbol: str) -> dict[str, Any]:
    payload = _http_get_json(
        f"https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/CompanySurveyAjax?code={symbol}",
        headers=_EASTMONEY_HEADERS,
    )
    profile = mapping_or_empty(mapping_or_empty(payload).get("jbzl"))
    return {
        "employee_count": _to_float(profile.get("gyrs")),
    }


def _reporting_snapshot(symbol: str, report_period: str | None) -> dict[str, Any]:
    report_period_digits = _period_digits(report_period)
    if report_period_digits is None:
        return {}
    fallback = {
        "source_statement_date": f"{report_period_digits[:4]}-{report_period_digits[4:6]}-{report_period_digits[6:8]}",
        "fiscal_year": report_period_digits[:4],
    }
    ak = _akshare_module()
    period = f"{report_period_digits[:4]}年报" if report_period_digits.endswith("1231") else f"{report_period_digits[:4]}年一季报"
    if report_period_digits.endswith("0630"):
        period = f"{report_period_digits[:4]}年中报"
    elif report_period_digits.endswith("0930"):
        period = f"{report_period_digits[:4]}年三季报"
    try:
        frame = ak.stock_report_disclosure(market="沪深京", period=period)
    except Exception:
        return fallback
    if frame.empty:
        return fallback
    numeric = _numeric_code(symbol)
    filtered = frame[frame["股票代码"].astype(str).str.zfill(6) == numeric]
    if filtered.empty:
        return fallback
    row = filtered.iloc[0].to_dict()
    disclosure_date = _clean_text(row.get("实际披露"))
    return {
        "latest_report_disclosure_date": disclosure_date,
        "source_statement_date": disclosure_date or fallback["source_statement_date"],
        "fiscal_year": report_period_digits[:4],
    }


def _infer_audited(report_type: str | None, audit_opinion: str | None) -> bool | None:
    if report_type in _INTERIM_REPORT_TYPES:
        return False
    if audit_opinion is None:
        return None
    return audit_opinion not in {"无法表示意见", "否定意见"}


def build_d3_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    basics: Mapping[str, Any] | None = None,
    issuer_profile: Mapping[str, Any] | None = None,
    core_financials: Mapping[str, Any] | None = None,
    reporting_meta: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    normalized_basics = mapping_or_empty(basics)
    return build_d3(
        target_context,
        run_id=run_id,
        as_of=as_of,
        issuer_profile=issuer_profile or mapping_or_empty(normalized_basics.get("issuer_profile")),
        core_financials=core_financials or mapping_or_empty(normalized_basics.get("core_financials")),
        reporting_meta=reporting_meta or mapping_or_empty(normalized_basics.get("reporting_meta")),
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d3(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    basics: Mapping[str, Any] | None = None,
    issuer_profile: Mapping[str, Any] | None = None,
    core_financials: Mapping[str, Any] | None = None,
    reporting_meta: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return _empty_not_applicable(target_context, run_id=run_id, as_of=as_of)

    normalized_basics = mapping_or_empty(basics)
    normalized_issuer = _normalize_mapping(issuer_profile or normalized_basics.get("issuer_profile"), _ISSUER_FIELDS)
    normalized_core = _normalize_mapping(core_financials or normalized_basics.get("core_financials"), _CORE_FIELDS)
    normalized_reporting = _normalize_mapping(reporting_meta or normalized_basics.get("reporting_meta"), _REPORTING_FIELDS)
    if normalized_issuer.get("listing_board") == "主板":
        normalized_issuer["listing_board"] = "main_board"
    normalized_issuer.setdefault("primary_exchange", "SSE" if target_context.symbol.startswith("SH") else "SZSE")
    normalized_issuer.setdefault("listing_market", "cn_a")
    normalized_issuer.setdefault("instrument_type", "common_stock")
    normalized_issuer.setdefault("share_class", "A")
    normalized_issuer.setdefault("trading_lot_size", 100)
    normalized_core.setdefault("reporting_currency", target_context.currency or "CNY")
    if "fiscal_year" not in normalized_reporting:
        source_date = normalized_reporting.get("source_statement_date") or normalized_core.get("report_period")
        if isinstance(source_date, str) and len(source_date) >= 4:
            normalized_reporting["fiscal_year"] = int(source_date[:4])

    missing_reasons: list[str] = []
    if not normalized_issuer:
        missing_reasons.append("missing_block:issuer_profile")
    elif normalized_issuer.get("employee_count") in _EMPTY_VALUES:
        missing_reasons.append("missing_field:issuer_profile.employee_count")
    if not normalized_core:
        missing_reasons.append("missing_block:core_financials")
    reporting_missing_fields = [
        field
        for field in ("latest_report_disclosure_date", "audited", "audit_opinion")
        if normalized_reporting.get(field) in _EMPTY_VALUES
    ]
    if not normalized_reporting:
        missing_reasons.append("missing_block:reporting_meta")
    else:
        missing_reasons.extend(f"missing_field:reporting_meta.{field}" for field in reporting_missing_fields)

    if normalized_issuer and normalized_core and normalized_reporting and not missing_reasons:
        coverage_status = CoverageStatus.AVAILABLE
    elif normalized_issuer or normalized_core or normalized_reporting:
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["fundamentals route did not return usable data"]

    metrics = {
        **mapping_or_empty(derived_metrics),
        "freshness_basis": "filing-period",
        "stale_rule": "downgrade_when_latest_filing_fields_are_missing_or disclosure metadata cannot be verified",
    }
    if normalized_core.get("report_period"):
        metrics.setdefault("latest_report_period", normalized_core["report_period"])

    return build_structured_artifact(
        dimension_id="D3",
        slug="fundamentals",
        title="Fundamentals",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(source_providers, D3_PUBLIC_ADAPTER.source_providers, ["mx-data"]),
        data={
            "issuer_profile": normalized_issuer,
            "core_financials": normalized_core,
            "reporting_meta": normalized_reporting,
        },
        derived_metrics=metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(metrics.get("uncertainty_flags")),
    )


def fetch_a_share_d3_payload(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[Any], list[str]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}, {}, {}, [], []
    profile_payload, profile_attempt = _attempt(
        "akshare",
        lambda: _fetch_d3_issuer_profile(target_context),
        detail="AKShare company profile route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d3_issuer_profile",
    )
    core_bundle_payload, abstract_attempt = _attempt(
        "akshare",
        lambda: _fetch_d3_core_financials_bundle(target_context),
        detail="AKShare financial abstract route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d3_core_financials",
    )
    normalized_core_bundle = mapping_or_empty(core_bundle_payload)
    reporting_payload, reporting_attempt = _attempt(
        "akshare",
        lambda normalized_core_bundle=normalized_core_bundle: _fetch_d3_reporting_meta(
            target_context,
            core_snapshot=mapping_or_empty(normalized_core_bundle.get("core_financials")),
            abstract_snapshot=mapping_or_empty(normalized_core_bundle.get("abstract_snapshot")),
            balance_snapshot=mapping_or_empty(normalized_core_bundle.get("balance_snapshot")),
            cashflow_snapshot=mapping_or_empty(normalized_core_bundle.get("cashflow_snapshot")),
        ),
        detail="AKShare report disclosure route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d3_reporting_meta",
    )
    issuer_profile = mapping_or_empty(profile_payload)
    core_financials = mapping_or_empty(normalized_core_bundle.get("core_financials"))
    reporting_meta = mapping_or_empty(reporting_payload)

    attempts = [profile_attempt, abstract_attempt, reporting_attempt]
    source_providers: list[str] = []
    if issuer_profile or core_financials or reporting_meta:
        source_providers.append("akshare")
    if issuer_profile.get("employee_count") is not None or reporting_meta.get("audited") is not None:
        source_providers.append("mx-data")
    return issuer_profile, core_financials, reporting_meta, attempts, source_providers


def _fetch_d3_issuer_profile(target_context: TargetContext) -> dict[str, Any]:
    numeric_symbol = _numeric_code(target_context.symbol)
    profile = _profile_snapshot(numeric_symbol, target_context)
    control = _control_snapshot(numeric_symbol)
    mx_snapshot = _mx_fundamentals_snapshot(numeric_symbol)
    eastmoney_snapshot = {} if mx_snapshot.get("employee_count") is not None else _eastmoney_company_survey_snapshot(target_context.symbol)
    employee_count = mx_snapshot.get("employee_count")
    if employee_count is None:
        employee_count = eastmoney_snapshot.get("employee_count")
    return {
        **profile,
        **control,
        **({"employee_count": employee_count} if employee_count is not None else {}),
    }


def _fetch_d3_core_financials(target_context: TargetContext) -> dict[str, Any]:
    bundle = _fetch_d3_core_financials_bundle(target_context)
    return mapping_or_empty(bundle.get("core_financials"))


def _fetch_d3_core_financials_bundle(target_context: TargetContext) -> dict[str, Any]:
    numeric_symbol = _numeric_code(target_context.symbol)
    abstract = _abstract_snapshot(numeric_symbol)
    balance = _balance_sheet_snapshot(target_context.symbol)
    cashflow = _cashflow_statement_snapshot(target_context.symbol)
    core_financials = {
        **abstract,
        **{key: value for key, value in balance.items() if key in _CORE_FIELDS and value not in (None, "", [], {})},
        **{key: value for key, value in cashflow.items() if key in _CORE_FIELDS and value not in (None, "", [], {})},
    }
    return {
        "core_financials": core_financials,
        "abstract_snapshot": abstract,
        "balance_snapshot": balance,
        "cashflow_snapshot": cashflow,
    }


def _fetch_d3_reporting_meta(
    target_context: TargetContext,
    *,
    core_snapshot: Mapping[str, Any] | None = None,
    abstract_snapshot: Mapping[str, Any] | None = None,
    balance_snapshot: Mapping[str, Any] | None = None,
    cashflow_snapshot: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    numeric_symbol = _numeric_code(target_context.symbol)
    normalized_core_snapshot = mapping_or_empty(core_snapshot)
    if not normalized_core_snapshot:
        normalized_core_snapshot = _fetch_d3_core_financials(target_context)
    normalized_abstract_snapshot = mapping_or_empty(abstract_snapshot)
    if not normalized_abstract_snapshot and not normalized_core_snapshot.get("report_period"):
        normalized_abstract_snapshot = _abstract_snapshot(numeric_symbol)
    report_period = _clean_text(normalized_core_snapshot.get("report_period")) or _clean_text(
        normalized_abstract_snapshot.get("report_period")
    )
    reporting = _reporting_snapshot(target_context.symbol, report_period)
    balance = mapping_or_empty(balance_snapshot)
    if not balance:
        balance = _balance_sheet_snapshot(target_context.symbol)
    cashflow = mapping_or_empty(cashflow_snapshot)
    if not cashflow:
        cashflow = _cashflow_statement_snapshot(target_context.symbol)
    mx_snapshot = _mx_fundamentals_snapshot(numeric_symbol)
    source_statement_date = (
        reporting.get("source_statement_date")
        or balance.get("source_statement_date")
        or cashflow.get("source_statement_date")
    )
    audit_opinion = mx_snapshot.get("audit_opinion") or balance.get("audit_opinion")
    report_type = _clean_text(normalized_core_snapshot.get("report_type")) or _report_type(report_period)
    audited = mx_snapshot.get("audited")
    if audited is None:
        audited = _infer_audited(report_type, audit_opinion)
    latest_report_disclosure_date = (
        reporting.get("latest_report_disclosure_date")
        or balance.get("source_statement_date")
        or cashflow.get("source_statement_date")
    )
    return {
        **reporting,
        **({"latest_report_disclosure_date": latest_report_disclosure_date} if latest_report_disclosure_date else {}),
        **({"source_statement_date": source_statement_date} if source_statement_date else {}),
        **({"audit_opinion": audit_opinion} if audit_opinion else {}),
        **({"audited": audited} if audited is not None else {}),
    }


def execute_d3_owner(context) -> DimensionOwnerResult:
    issuer_profile, core_financials, reporting_meta, attempts, source_providers = fetch_a_share_d3_payload(context.target_context)
    artifact = build_d3(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        issuer_profile=issuer_profile,
        core_financials=core_financials,
        reporting_meta=reporting_meta,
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
