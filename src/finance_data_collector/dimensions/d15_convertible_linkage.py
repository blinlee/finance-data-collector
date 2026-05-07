from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

from finance_data_collector.dimensions.base import StructuredDimensionArtifact, build_structured_artifact, mapping_or_empty
from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
from finance_data_collector.enums import AssetType, CoverageStatus, Market, RuntimeMode
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.ah_public import clean_public_mapping
from finance_data_collector.runtime.support.governance import _attempt
from finance_data_collector.runtime.support.http import _mx_rows_for_query
from finance_data_collector.runtime.support.parse import _akshare_module, _clean_text, _numeric_code, _to_float

D15_LINKAGE_AUTHORITY_SURFACE = "finance_data_collector.dimensions.d15_convertible_linkage.build_d15"


_D15_EMPTY_DATA = {
    "mapping": {},
    "convertible_snapshot": {},
    "premium_metrics": {},
    "linkage_summary": {},
}
_D15_MAPPING_FIELDS = {
    "applicable",
    "mapping_source",
    "mapping_confidence",
    "mapping_state",
    "stock_canonical_id",
    "stock_symbol",
    "bond_canonical_id",
    "bond_symbol",
    "bond_display_name",
    "candidate_count",
}
_D15_CONVERTIBLE_SNAPSHOT_FIELDS = {
    "last_price",
    "conversion_price",
    "conversion_value",
    "pure_bond_value",
    "remaining_years",
    "maturity_date",
    "credit_rating",
    "outstanding_amount",
}
_D15_PREMIUM_FIELDS = {
    "conversion_premium_pct",
    "pure_bond_premium_pct",
    "double_low_score",
    "yield_to_maturity_pct",
}
_D15_LINKAGE_FIELDS = {
    "stock_change_1d_pct",
    "bond_change_1d_pct",
    "strong_redemption_flag",
    "resale_flag",
    "linkage_note",
}
_D15_INCOMPLETE_BRANCHES = {
    "ambiguous_mapping": "ambiguous_mapping",
    "conflicting_mapping": "conflicting_mapping",
    "provider_failed": "provider_failure_after_mapping_discovery",
    "route_blocked": "route_block_after_mapping_discovery",
}


def _string_or_none(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_mapping(target_context: TargetContext, convertible_mapping: Mapping[str, Any] | None) -> dict[str, Any]:
    payload = clean_public_mapping(convertible_mapping)
    if not payload:
        return {}

    normalized: dict[str, Any] = {
        "applicable": True,
        "stock_canonical_id": payload.get("stock_canonical_id") or target_context.canonical_id,
        "stock_symbol": payload.get("stock_symbol") or payload.get("stock_code") or target_context.symbol,
    }
    for field in ("mapping_source", "mapping_confidence", "bond_canonical_id"):
        if field in payload:
            normalized[field] = payload[field]

    bond_symbol = payload.get("bond_symbol") or payload.get("bond_code")
    bond_display_name = payload.get("bond_display_name") or payload.get("bond_name")
    if bond_symbol:
        normalized["bond_symbol"] = bond_symbol
    if bond_display_name:
        normalized["bond_display_name"] = bond_display_name

    mapping_state = _string_or_none(payload.get("mapping_state") or payload.get("status"))
    if mapping_state:
        normalized["mapping_state"] = mapping_state
    candidates = payload.get("candidates")
    if isinstance(candidates, list):
        normalized["candidate_count"] = len(candidates)
        if len(candidates) > 1 and "mapping_state" not in normalized:
            normalized["mapping_state"] = "ambiguous_mapping"

    return {key: value for key, value in normalized.items() if key in _D15_MAPPING_FIELDS and value not in (None, "", [])}


def _normalize_nested_block(
    payload: Mapping[str, Any] | None,
    *,
    nested_key: str,
    allowed_fields: set[str],
) -> dict[str, Any]:
    cleaned = clean_public_mapping(payload)
    if not cleaned:
        return {}
    nested = clean_public_mapping(cleaned.get(nested_key))
    candidate = nested if nested else cleaned
    return {key: value for key, value in candidate.items() if key in allowed_fields}


def _resolve_incomplete_branch(
    mapping_payload: Mapping[str, Any],
    linkage_snapshot: Mapping[str, Any] | None,
    arbitrage_context: Mapping[str, Any] | None,
) -> str | None:
    mapping_state = _string_or_none(mapping_payload.get("mapping_state"))
    if mapping_state in _D15_INCOMPLETE_BRANCHES:
        return _D15_INCOMPLETE_BRANCHES[mapping_state]

    linkage_payload = clean_public_mapping(linkage_snapshot)
    arbitrage_payload = clean_public_mapping(arbitrage_context)
    raw_status = _string_or_none(
        linkage_payload.get("fetch_status")
        or arbitrage_payload.get("fetch_status")
        or linkage_payload.get("route_status")
        or arbitrage_payload.get("route_status")
    )
    if raw_status in _D15_INCOMPLETE_BRANCHES:
        return _D15_INCOMPLETE_BRANCHES[raw_status]
    return None


def build_d15_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    convertible_mapping: Mapping[str, Any] | None = None,
    linkage_snapshot: Mapping[str, Any] | None = None,
    arbitrage_context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    return build_d15(
        target_context,
        run_id=run_id,
        as_of=as_of,
        convertible_mapping=convertible_mapping,
        linkage_snapshot=linkage_snapshot,
        arbitrage_context=arbitrage_context,
        derived_metrics=derived_metrics,
    )


def build_d15(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    convertible_mapping: Mapping[str, Any] | None = None,
    linkage_snapshot: Mapping[str, Any] | None = None,
    arbitrage_context: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
        return build_structured_artifact(
            dimension_id="D15",
            slug="convertible_bond_linkage",
            title="Convertible Bond Linkage",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data=_D15_EMPTY_DATA,
            derived_metrics={
                "state_matrix_branch": "outside_applicability_scope",
                "linkage_authority_surface": D15_LINKAGE_AUTHORITY_SURFACE,
            },
            missing_reasons=["convertible linkage is only applicable to CN A-share equity targets in this V3 lane"],
        )

    mapping_payload = _normalize_mapping(target_context, convertible_mapping)
    if not mapping_payload:
        return build_structured_artifact(
            dimension_id="D15",
            slug="convertible_bond_linkage",
            title="Convertible Bond Linkage",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data={
                **_D15_EMPTY_DATA,
                "mapping": {
                    "applicable": False,
                    "mapping_state": "mapping_absent",
                    "stock_canonical_id": target_context.canonical_id,
                    "stock_symbol": target_context.symbol,
                },
            },
            derived_metrics={
                "state_matrix_branch": "mapping_absent",
                "linkage_authority_surface": D15_LINKAGE_AUTHORITY_SURFACE,
            },
            missing_reasons=["no_authoritative_convertible_mapping"],
        )

    convertible_snapshot_payload = _normalize_nested_block(
        linkage_snapshot,
        nested_key="convertible_snapshot",
        allowed_fields=_D15_CONVERTIBLE_SNAPSHOT_FIELDS,
    )
    premium_metrics_payload = _normalize_nested_block(
        arbitrage_context,
        nested_key="premium_metrics",
        allowed_fields=_D15_PREMIUM_FIELDS,
    )
    linkage_summary_payload = _normalize_nested_block(
        arbitrage_context,
        nested_key="linkage_summary",
        allowed_fields=_D15_LINKAGE_FIELDS,
    )

    branch = _resolve_incomplete_branch(mapping_payload, linkage_snapshot, arbitrage_context)
    if branch is not None:
        return build_structured_artifact(
            dimension_id="D15",
            slug="convertible_bond_linkage",
            title="Convertible Bond Linkage",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.PARTIAL,
            data={
                "mapping": mapping_payload,
                "convertible_snapshot": convertible_snapshot_payload,
                "premium_metrics": premium_metrics_payload,
                "linkage_summary": linkage_summary_payload,
            },
            derived_metrics={
                **mapping_or_empty(derived_metrics),
                "state_matrix_branch": branch,
                "linkage_authority_surface": D15_LINKAGE_AUTHORITY_SURFACE,
                "freshness_basis": "same_session_mapping_and_convertible_snapshot",
            },
            missing_reasons=[branch],
            uncertainty_flags=[branch],
        )

    missing_reasons: list[str] = []
    if not convertible_snapshot_payload:
        missing_reasons.append("missing_block:convertible_snapshot")
    if not premium_metrics_payload:
        missing_reasons.append("missing_block:premium_metrics")
    if not linkage_summary_payload:
        missing_reasons.append("missing_block:linkage_summary")

    if not missing_reasons:
        coverage_status = CoverageStatus.AVAILABLE
    else:
        coverage_status = CoverageStatus.PARTIAL

    return build_structured_artifact(
        dimension_id="D15",
        slug="convertible_bond_linkage",
        title="Convertible Bond Linkage",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        data={
            "mapping": mapping_payload,
            "convertible_snapshot": convertible_snapshot_payload,
            "premium_metrics": premium_metrics_payload,
            "linkage_summary": linkage_summary_payload,
        },
        derived_metrics={
            **mapping_or_empty(derived_metrics),
            "state_matrix_branch": "mapping_present",
            "linkage_authority_surface": D15_LINKAGE_AUTHORITY_SURFACE,
            "freshness_basis": "same_session_mapping_and_convertible_snapshot",
        },
        missing_reasons=missing_reasons,
    )


def _latest_value_row(frame) -> dict[str, Any]:
    if frame.empty:
        return {}
    row = frame.sort_values("日期").iloc[-1]
    return row.to_dict()


def _lookup_live_mapping(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    symbol_code = _numeric_code(target_context.symbol)

    active = ak.bond_zh_cov_info_ths()
    active_candidates = []
    if not active.empty and "正股代码" in active.columns:
        filtered = active[active["正股代码"].astype(str).str.zfill(6) == symbol_code]
        active_candidates = filtered.to_dict(orient="records")
    if len(active_candidates) > 1:
        return {
            "mapping_source": "bond_zh_cov_info_ths",
            "mapping_confidence": "low",
            "mapping_state": "ambiguous_mapping",
            "stock_symbol": target_context.symbol,
            "candidates": [
                {"bond_code": _clean_text(row.get("债券代码")), "bond_name": _clean_text(row.get("债券简称"))}
                for row in active_candidates
            ],
        }
    if len(active_candidates) == 1:
        row = active_candidates[0]
        bond_code = _clean_text(row.get("债券代码"))
        return {
            "mapping_source": "bond_zh_cov_info_ths",
            "mapping_confidence": "high",
            "stock_symbol": target_context.symbol,
            "bond_symbol": bond_code,
            "bond_display_name": _clean_text(row.get("债券简称")),
            "bond_canonical_id": f"convertible.cn_a.{bond_code}" if bond_code else None,
        }

    issue = ak.bond_cov_stock_issue_cninfo()
    issue_candidates = []
    if not issue.empty and "标的股票" in issue.columns:
        filtered = issue[issue["标的股票"].astype(str).str.zfill(6) == symbol_code]
        issue_candidates = filtered.to_dict(orient="records")
    if len(issue_candidates) > 1:
        return {
            "mapping_source": "bond_cov_stock_issue_cninfo",
            "mapping_confidence": "low",
            "mapping_state": "ambiguous_mapping",
            "stock_symbol": target_context.symbol,
            "candidates": [
                {"bond_code": _clean_text(row.get("债券代码")), "bond_name": _clean_text(row.get("债券简称"))}
                for row in issue_candidates
            ],
        }
    if len(issue_candidates) == 1:
        row = issue_candidates[0]
        bond_code = _clean_text(row.get("债券代码"))
        return {
            "mapping_source": "bond_cov_stock_issue_cninfo",
            "mapping_confidence": "medium",
            "stock_symbol": target_context.symbol,
            "bond_symbol": bond_code,
            "bond_display_name": _clean_text(row.get("债券简称")),
            "bond_canonical_id": f"convertible.cn_a.{bond_code}" if bond_code else None,
        }

    return {}


def _fetch_d15_mapping(target_context: TargetContext) -> dict[str, Any]:
    return _lookup_live_mapping(target_context)


def _fetch_d15_linkage_snapshot(_target_context: TargetContext, mapping_payload: Mapping[str, Any]) -> dict[str, Any]:
    bond_symbol = _clean_text(mapping_payload.get("bond_symbol"))
    if not bond_symbol:
        return {}
    ak = _akshare_module()
    info = ak.bond_zh_cov_info(symbol=bond_symbol)
    if info.empty:
        return {"fetch_status": "provider_failed"}
    row = info.iloc[0].to_dict()
    value_frame = ak.bond_zh_cov_value_analysis(symbol=bond_symbol)
    latest_value = _latest_value_row(value_frame)
    return {
        "convertible_snapshot": {
            "last_price": _to_float(row.get("CURRENT_BOND_PRICENEW") or row.get("CURRENT_BOND_PRICE")),
            "conversion_price": _to_float(row.get("TRANSFER_PRICE") or row.get("INITIAL_TRANSFER_PRICE")),
            "conversion_value": _to_float(row.get("TRANSFER_VALUE")),
            "pure_bond_value": _to_float(latest_value.get("纯债价值")),
            "remaining_years": _to_float(row.get("BOND_EXPIRE")),
            "maturity_date": _clean_text(row.get("EXPIRE_DATE")) or _clean_text(row.get("CEASE_DATE")),
            "credit_rating": _clean_text(row.get("RATING")),
            "outstanding_amount": _to_float(row.get("ACTUAL_ISSUE_SCALE")),
        },
        "_info_row": row,
        "_latest_value": latest_value,
    }


def _mx_change_pct(query: str) -> float | None:
    rows = _mx_rows_for_query(query)
    if not rows:
        return None
    raw = _clean_text(rows[0].get("涨跌幅"))
    if raw and raw.endswith("%"):
        return _to_float(raw[:-1])
    return _to_float(raw)


def _fetch_d15_arbitrage_context(target_context: TargetContext, mapping_payload: Mapping[str, Any], linkage_snapshot: Mapping[str, Any]) -> dict[str, Any]:
    bond_symbol = _clean_text(mapping_payload.get("bond_symbol"))
    if not bond_symbol:
        return {}
    info_row = mapping_or_empty(linkage_snapshot).get("_info_row") or {}
    latest_value = mapping_or_empty(linkage_snapshot).get("_latest_value") or {}
    bond_change = _to_float(mapping_or_empty(_bond_spot_row(bond_symbol)).get("changepercent"))
    stock_change = _mx_change_pct(f"{_numeric_code(target_context.symbol)} 今日 涨跌幅")
    return {
        "premium_metrics": {
            "conversion_premium_pct": _to_float(latest_value.get("转股溢价率") or info_row.get("TRANSFER_PREMIUM_RATIO")),
            "pure_bond_premium_pct": _to_float(latest_value.get("纯债溢价率")),
            "double_low_score": _compute_double_low_score(linkage_snapshot, latest_value, info_row),
            "yield_to_maturity_pct": _to_float(info_row.get("FIRST_PROFIT")),
        },
        "linkage_summary": {
            "stock_change_1d_pct": stock_change,
            "bond_change_1d_pct": bond_change,
            "strong_redemption_flag": _clean_text(info_row.get("IS_REDEEM")) == "是",
            "resale_flag": _clean_text(info_row.get("IS_SELLBACK")) == "是",
            "linkage_note": f"authoritative mapping via {mapping_payload.get('mapping_source')} to {mapping_payload.get('bond_display_name') or bond_symbol}",
        },
    }


def _bond_spot_row(bond_symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    frame = ak.bond_zh_hs_cov_spot()
    if frame.empty:
        return {}
    matched = frame[frame["code"].astype(str) == bond_symbol]
    if matched.empty:
        return {}
    return matched.iloc[0].to_dict()


def _compute_double_low_score(linkage_snapshot: Mapping[str, Any], latest_value: Mapping[str, Any], info_row: Mapping[str, Any]) -> float | None:
    snapshot = mapping_or_empty(linkage_snapshot).get("convertible_snapshot") or {}
    last_price = _to_float(snapshot.get("last_price") or info_row.get("CURRENT_BOND_PRICENEW") or latest_value.get("收盘价"))
    premium = _to_float(latest_value.get("转股溢价率") or info_row.get("TRANSFER_PREMIUM_RATIO"))
    if last_price is None or premium is None:
        return None
    return round(last_price + premium, 4)


def fetch_a_share_d15_payload(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[Any], list[str]]:
    if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
        return {}, {}, {}, [], []
    mapping_payload, mapping_attempt = _attempt(
        "akshare",
        lambda: _fetch_d15_mapping(target_context),
        detail="AKShare authoritative convertible mapping route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d15_mapping",
    )
    mapping_payload = mapping_or_empty(mapping_payload)
    if not mapping_payload:
        return {}, {}, {}, [mapping_attempt], ["akshare"]

    linkage_snapshot, linkage_attempt = _attempt(
        "akshare",
        lambda: _fetch_d15_linkage_snapshot(target_context, mapping_payload),
        detail="AKShare convertible info/value route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d15_linkage_snapshot",
    )
    linkage_snapshot = mapping_or_empty(linkage_snapshot)

    if linkage_snapshot.get("fetch_status") == "provider_failed":
        return mapping_payload, linkage_snapshot, {}, [mapping_attempt, linkage_attempt], ["akshare"]

    arbitrage_context, arbitrage_attempt = _attempt(
        "akshare",
        lambda: _fetch_d15_arbitrage_context(target_context, mapping_payload, linkage_snapshot),
        detail="AKShare/mx linkage supplement route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d15_arbitrage_context",
    )
    source_providers = ["akshare"]
    if mapping_or_empty(arbitrage_context).get("linkage_summary"):
        source_providers.append("mx-data")
    return mapping_payload, linkage_snapshot, mapping_or_empty(arbitrage_context), [mapping_attempt, linkage_attempt, arbitrage_attempt], source_providers


def execute_d15_owner(context):
    mapping_payload, linkage_snapshot, arbitrage_context, attempts, source_providers = fetch_a_share_d15_payload(context.target_context)
    artifact = build_d15(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        convertible_mapping=mapping_payload,
        linkage_snapshot=linkage_snapshot,
        arbitrage_context=arbitrage_context,
    )
    return DimensionOwnerResult(
        artifact=artifact,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(source_providers),
            provider_attempts=list(attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
