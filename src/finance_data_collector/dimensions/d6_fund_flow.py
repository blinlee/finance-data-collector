from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

import requests
from requests.adapters import HTTPAdapter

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
from finance_data_collector.enums import AssetType, CoverageStatus, Market, RuntimeMode
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.governance import _attempt
from finance_data_collector.runtime.support.parse import _akshare_module, _clean_text, _numeric_code, _to_float

D6_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D6",
    route_name="fund_flow",
    provider_id="akshare",
    note="Dimension-owned A-share fund-flow route for the frozen V3 D6 rebuild.",
)

_D6_EMPTY_DATA = {
    "security_flow": {"windows": []},
    "sector_flow": {"related_board_flows": []},
    "major_order_flow": {},
}
_WINDOW_SPECS = (("1d", 1), ("3d", 3), ("5d", 5), ("10d", 10))


def _empty_not_applicable(target_context: TargetContext, *, run_id: str, as_of: datetime | None) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id="D6",
        slug="fund_flow",
        title="Fund Flow",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        data=_D6_EMPTY_DATA,
        derived_metrics={"applicability_scope": "cn_a_equity_only"},
        missing_reasons=["fund-flow surface is only rebuilt for CN A-share equity targets in this wave"],
    )


def _sum_rows(rows: Sequence[Mapping[str, Any]], key: str) -> float | None:
    values = [_to_float(row.get(key)) for row in rows]
    numeric_values = [value for value in values if value is not None]
    if not numeric_values:
        return None
    return sum(numeric_values)


def _fund_flow_rows(symbol: str, market: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.stock_individual_fund_flow(stock=symbol, market=market)
    if frame.empty:
        return {}
    rows = [record for record in frame.to_dict(orient="records") if isinstance(record, dict)]
    latest = rows[-1]
    windows = []
    for label, count in _WINDOW_SPECS:
        sample = rows[-count:]
        windows.append(
            {
                "window": label,
                "net_inflow_main": _sum_rows(sample, "主力净流入-净额"),
                "net_inflow_super_large": _sum_rows(sample, "超大单净流入-净额"),
                "net_inflow_large": _sum_rows(sample, "大单净流入-净额"),
                "net_inflow_medium": _sum_rows(sample, "中单净流入-净额"),
                "net_inflow_small": _sum_rows(sample, "小单净流入-净额"),
                "net_inflow_total": _sum_rows(sample, "主力净流入-净额") + _sum_rows(sample, "中单净流入-净额") + _sum_rows(sample, "小单净流入-净额") if _sum_rows(sample, "主力净流入-净额") is not None and _sum_rows(sample, "中单净流入-净额") is not None and _sum_rows(sample, "小单净流入-净额") is not None else None,
            }
        )
    major_order_flow = {
        "net_inflow_large": _to_float(latest.get("大单净流入-净额")),
        "net_inflow_super_large": _to_float(latest.get("超大单净流入-净额")),
        "net_inflow_large_ratio_pct": _to_float(latest.get("大单净流入-净占比")),
        "net_inflow_super_large_ratio_pct": _to_float(latest.get("超大单净流入-净占比")),
    }
    return {
        "security_flow": {
            "as_of_date": _clean_text(latest.get("日期")),
            "windows": windows,
        },
        "major_order_flow": major_order_flow,
    }


def _normalized_board_name(value: Any) -> str:
    text = _clean_text(value) or ""
    return "".join(text.split()).lower()


def _target_related_board_names(target_context: TargetContext) -> list[str]:
    from finance_data_collector.dimensions.d5_industry_board_concept import _board_name_candidates

    names: list[str] = []
    for name in _board_name_candidates(target_context):
        cleaned = _clean_text(name)
        if cleaned and cleaned not in names:
            names.append(cleaned)
    ak = _akshare_module()
    try:
        concept_frame = ak.stock_hot_keyword_em(symbol=target_context.symbol)
    except Exception:
        concept_frame = None
    if concept_frame is not None and not concept_frame.empty:
        for concept in concept_frame.to_dict(orient="records"):
            if not isinstance(concept, dict):
                continue
            cleaned = _clean_text(concept.get("概念名称"))
            if cleaned and cleaned not in names:
                names.append(cleaned)
    return names


def _direct_sector_flow_rank_rows(*, sector_type: str) -> list[dict[str, Any]]:
    sector_type_map = {"行业资金流": "2", "概念资金流": "3"}
    sector_code = sector_type_map.get(sector_type)
    if sector_code is None:
        return []
    params = {
        "po": "1",
        "np": "1",
        "ut": "b2884a393a59ad64002292a3e90d46a5",
        "fltt": "2",
        "invt": "2",
        "fid0": "f62",
        "fs": f"m:90 t:{sector_code}",
        "stat": "1",
        "fields": "f14,f62",
        "rt": "52975239",
    }
    rows: list[dict[str, Any]] = []
    try:
        with requests.Session() as session:
            adapter = HTTPAdapter(pool_connections=1, pool_maxsize=1)
            session.mount("http://", adapter)
            session.mount("https://", adapter)
            page_number = 1
            total_pages = 1
            while page_number <= total_pages and page_number <= 3:
                response = session.get(
                    "https://push2delay.eastmoney.com/api/qt/clist/get",
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=20.0,
                    params={
                        **params,
                        "pn": str(page_number),
                        "pz": "100",
                    },
                )
                response.raise_for_status()
                payload = response.json()
                data = mapping_or_empty(payload.get("data"))
                diff = data.get("diff") or []
                total = int(_to_float(data.get("total")) or 0)
                if diff:
                    total_pages = max(total_pages, (total + 99) // 100)
                for index, row in enumerate(diff, start=1):
                    if not isinstance(row, dict):
                        continue
                    rows.append(
                        {
                            "board_name": _clean_text(row.get("f14")),
                            "net_inflow": _to_float(row.get("f62")),
                            "rank_by_inflow": (page_number - 1) * 100 + index,
                            "sector_type": sector_type,
                            "provider_family": "eastmoney_direct",
                        }
                    )
                page_number += 1
    except Exception:
        return []
    return [row for row in rows if row.get("board_name")]


def _matched_sector_rows(candidate_names: Sequence[str], rows: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    candidate_lookup = {_normalized_board_name(name): _clean_text(name) for name in candidate_names if _clean_text(name)}
    matched_rows: list[dict[str, Any]] = []
    primary_match: dict[str, Any] | None = None
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        normalized_name = _normalized_board_name(row.get("board_name") or row.get("名称"))
        if normalized_name not in candidate_lookup:
            continue
        matched = {
            "board_name": _clean_text(row.get("board_name") or row.get("名称")),
            "net_inflow": _to_float(row.get("net_inflow") if "net_inflow" in row else row.get("今日主力净流入-净额")),
            "rank_by_inflow": int(_to_float(row.get("rank_by_inflow") if "rank_by_inflow" in row else row.get("序号")) or 0),
            "sector_type": _clean_text(row.get("sector_type")),
            "provider_family": _clean_text(row.get("provider_family")) or "akshare",
        }
        matched_rows.append(matched)
        if primary_match is None and _normalized_board_name(matched["board_name"]) == normalized_name:
            primary_match = matched
    return matched_rows, primary_match


def _sector_flow_rows(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    candidate_names = _target_related_board_names(target_context)
    if not candidate_names:
        return {}
    matched_rows: list[dict[str, Any]] = []
    primary_match: dict[str, Any] | None = None
    for sector_type in ("行业资金流", "概念资金流"):
        direct_rows = _direct_sector_flow_rank_rows(sector_type=sector_type)
        current_rows, current_primary = _matched_sector_rows(candidate_names, direct_rows)
        if not current_rows:
            try:
                frame = ak.stock_sector_fund_flow_rank(indicator="今日", sector_type=sector_type)
            except Exception:
                frame = None
            if frame is not None and frame.empty:
                frame = None
            akshare_rows = [record for record in frame.to_dict(orient="records") if isinstance(record, dict)] if frame is not None else []
            current_rows, current_primary = _matched_sector_rows(candidate_names, akshare_rows)
        matched_rows.extend(current_rows)
        if primary_match is None and current_primary is not None:
            primary_match = current_primary
    if primary_match is None:
        return {}
    related_rows = [
        {
            "board_name": row["board_name"],
            "net_inflow": row["net_inflow"],
            "rank_by_inflow": row["rank_by_inflow"],
        }
        for row in sorted(matched_rows, key=lambda item: item["rank_by_inflow"])
    ]
    return {
        "sector_name": primary_match["board_name"],
        "sector_net_inflow": primary_match["net_inflow"],
        "sector_rank_by_inflow": primary_match["rank_by_inflow"],
        "related_board_flows": related_rows,
        "_provider_family": primary_match.get("provider_family"),
    }


def build_d6_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    flow_snapshot: Mapping[str, Any] | None = None,
    period_flows: Mapping[str, Any] | None = None,
    participant_breakdown: Mapping[str, Any] | None = None,
    security_flow: Mapping[str, Any] | None = None,
    sector_flow: Mapping[str, Any] | None = None,
    major_order_flow: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    normalized_flow_snapshot = mapping_or_empty(flow_snapshot)
    return build_d6(
        target_context,
        run_id=run_id,
        as_of=as_of,
        flow_snapshot=flow_snapshot,
        period_flows=period_flows,
        participant_breakdown=participant_breakdown,
        security_flow=security_flow or mapping_or_empty(normalized_flow_snapshot.get("security_flow")),
        sector_flow=sector_flow or mapping_or_empty(normalized_flow_snapshot.get("sector_flow")),
        major_order_flow=major_order_flow or mapping_or_empty(normalized_flow_snapshot.get("major_order_flow")),
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d6(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    flow_snapshot: Mapping[str, Any] | None = None,
    period_flows: Mapping[str, Any] | None = None,
    participant_breakdown: Mapping[str, Any] | None = None,
    security_flow: Mapping[str, Any] | None = None,
    sector_flow: Mapping[str, Any] | None = None,
    major_order_flow: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return _empty_not_applicable(target_context, run_id=run_id, as_of=as_of)

    normalized_flow_snapshot = mapping_or_empty(flow_snapshot)
    normalized_security = mapping_or_empty(security_flow or normalized_flow_snapshot.get("security_flow"))
    normalized_period_flows = mapping_or_empty(period_flows)
    windows = [row for row in list_of_mappings_or_empty(normalized_security.get("windows")) if row]
    if not windows:
        windows = [row for row in list_of_mappings_or_empty(normalized_period_flows.get("windows")) if row]
    normalized_windows = []
    for row in windows:
        normalized_row = dict(row)
        if "net_inflow_total" not in normalized_row:
            parts = [
                _to_float(normalized_row.get("net_inflow_main")),
                _to_float(normalized_row.get("net_inflow_super_large")),
                _to_float(normalized_row.get("net_inflow_large")),
                _to_float(normalized_row.get("net_inflow_medium")),
                _to_float(normalized_row.get("net_inflow_small")),
            ]
            if any(part is not None for part in parts):
                normalized_row["net_inflow_total"] = sum(part or 0.0 for part in parts)
        normalized_windows.append(normalized_row)
    windows = normalized_windows
    if windows:
        normalized_security = {**normalized_security, "windows": windows}
    normalized_sector = {
        key: value
        for key, value in mapping_or_empty(sector_flow or normalized_flow_snapshot.get("sector_flow")).items()
        if not str(key).startswith("_")
    }
    related = [row for row in list_of_mappings_or_empty(normalized_sector.get("related_board_flows")) if row]
    if related:
        normalized_sector = {**normalized_sector, "related_board_flows": related}
    normalized_major = {
        key: value
        for key, value in mapping_or_empty(major_order_flow or normalized_flow_snapshot.get("major_order_flow") or participant_breakdown).items()
        if value not in (None, "", [], {})
    }

    missing_reasons: list[str] = []
    if not normalized_security:
        missing_reasons.append("missing_block:security_flow")
    if not normalized_sector:
        missing_reasons.append("missing_block:sector_flow")
    if not normalized_major:
        missing_reasons.append("missing_block:major_order_flow")

    available_blocks = [bool(normalized_security), bool(normalized_sector), bool(normalized_major)]
    if all(available_blocks):
        coverage_status = CoverageStatus.AVAILABLE
    elif any(available_blocks):
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["fund-flow route did not return usable data"]

    metrics = {
        **mapping_or_empty(derived_metrics),
        "freshness_basis": "trading-day",
        "stale_rule": "downgrade_when individual or sector fund-flow windows cannot be refreshed for the current trading day",
    }

    return build_structured_artifact(
        dimension_id="D6",
        slug="fund_flow",
        title="Fund Flow",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(source_providers, D6_PUBLIC_ADAPTER.source_providers),
        data={
            "security_flow": normalized_security,
            "sector_flow": normalized_sector,
            "major_order_flow": normalized_major,
        },
        derived_metrics=metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(metrics.get("uncertainty_flags")),
    )


def fetch_a_share_d6_payload(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[Any], list[str]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}, {}, {}, [], []
    security_payload, security_attempt = _attempt(
        "akshare",
        lambda: _fetch_d6_security_flow(target_context),
        detail="AKShare individual fund-flow route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d6_security_flow",
    )
    sector_payload, sector_attempt = _attempt(
        "akshare",
        lambda: _fetch_d6_sector_flow(target_context),
        detail="AKShare sector fund-flow route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d6_sector_flow",
    )
    major_payload, major_attempt = _attempt(
        "akshare",
        lambda: _fetch_d6_major_order_flow(target_context),
        detail="AKShare major-order fund-flow route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d6_major_order_flow",
    )
    security_flow = mapping_or_empty(security_payload)
    sector_flow = mapping_or_empty(sector_payload)
    major_order_flow = mapping_or_empty(major_payload)
    source_providers: list[str] = []
    if security_flow or major_order_flow:
        source_providers.append("akshare")
    sector_provider_family = _clean_text(mapping_or_empty(sector_payload).get("_provider_family"))
    if sector_flow and sector_provider_family == "eastmoney_direct":
        source_providers.append("eastmoney_direct")
    elif sector_flow:
        source_providers.append("akshare")
    source_providers = list(dict.fromkeys(source_providers))
    return security_flow, sector_flow, major_order_flow, [security_attempt, sector_attempt, major_attempt], source_providers


def _fetch_d6_security_flow(target_context: TargetContext) -> dict[str, Any]:
    numeric = _numeric_code(target_context.symbol)
    market = "sh" if target_context.symbol.startswith("SH") else "sz"
    payload = _fund_flow_rows(numeric, market)
    return mapping_or_empty(payload.get("security_flow"))


def _fetch_d6_sector_flow(_target_context: TargetContext) -> dict[str, Any]:
    return _sector_flow_rows(_target_context)


def _fetch_d6_major_order_flow(target_context: TargetContext) -> dict[str, Any]:
    numeric = _numeric_code(target_context.symbol)
    market = "sh" if target_context.symbol.startswith("SH") else "sz"
    payload = _fund_flow_rows(numeric, market)
    return mapping_or_empty(payload.get("major_order_flow"))


def execute_d6_owner(context) -> DimensionOwnerResult:
    security_flow, sector_flow, major_order_flow, attempts, source_providers = fetch_a_share_d6_payload(context.target_context)
    artifact = build_d6(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        security_flow=security_flow,
        sector_flow=sector_flow,
        major_order_flow=major_order_flow,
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
