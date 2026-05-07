from __future__ import annotations

from datetime import datetime, timedelta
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
from finance_data_collector.runtime.support.http import (
    LiveFetchError,
    _EASTMONEY_HEADERS,
    _http_get_json,
    _http_post_json,
    _mx_rows_for_query,
)
from finance_data_collector.runtime.support.parse import _akshare_module, _candidate_trade_dates, _clean_text, _numeric_code, _to_float

D8_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D8",
    route_name="market_heat",
    provider_id="market_heat_public",
    note="Dimension-owned A-share market-heat route for frozen V3 D8 rebuild.",
)

_D8_EMPTY_DATA = {
    "heat_rank": {},
    "market_breadth": {},
    "breadth_governance_meta": {},
}
_D8_HEAT_FIELDS = {
    "target_popularity_rank",
    "target_popularity_score",
    "board_heat_rank",
    "search_heat_rank",
}
_D8_BREADTH_FIELDS = {
    "up_count",
    "down_count",
    "flat_count",
    "limit_up_count",
    "limit_down_count",
    "advancing_ratio_pct",
    "max_consecutive_limit_up",
    "new_high_count_1m",
    "new_low_count_1m",
    "universe_scope",
    "limit_rule_basis",
    "applicable_to_current_market",
}
_D8_GOVERNANCE_FIELDS = {
    "sample_universe",
    "breadth_route_family",
    "freshness_basis",
    "stale_rule",
    "slow_path_note",
}
_EASTMONEY_BREADTH_SECIDS = (
    "1.000001",
    "0.399001",
    "0.399006",
    "1.000688",
)


def _is_d8_applicable(target_context: TargetContext) -> bool:
    return target_context.market is Market.CN_A and target_context.asset_type is AssetType.EQUITY


def _pick_fields(payload: Mapping[str, Any] | None, allowed_fields: set[str]) -> dict[str, Any]:
    return {key: value for key, value in mapping_or_empty(payload).items() if key in allowed_fields and value not in (None, "", [], {})}


def _normalized_board_name(value: Any) -> str:
    text = _clean_text(value) or ""
    return "".join(text.split()).lower()


def _normalize_breadth_snapshot(breadth_snapshot: Mapping[str, Any] | None) -> dict[str, Any]:
    payload = mapping_or_empty(breadth_snapshot)
    if not payload:
        return {}
    normalized = {key: value for key, value in payload.items() if key in _D8_BREADTH_FIELDS and value not in (None, "", [], {})}
    up_count = normalized.get("up_count")
    down_count = normalized.get("down_count")
    flat_count = normalized.get("flat_count")
    if "advancing_ratio_pct" not in normalized and isinstance(up_count, (int, float)) and isinstance(down_count, (int, float)) and isinstance(flat_count, (int, float)):
        denominator = up_count + down_count + flat_count
        if denominator > 0:
            normalized["advancing_ratio_pct"] = round((up_count / denominator) * 100, 4)
    normalized.setdefault("applicable_to_current_market", True)
    return normalized


def _normalize_breadth_governance_meta(breadth_snapshot: Mapping[str, Any] | None, *, derived_metrics: Mapping[str, Any] | None) -> dict[str, Any]:
    normalized = _pick_fields(breadth_snapshot, _D8_GOVERNANCE_FIELDS)
    derived_payload = mapping_or_empty(derived_metrics)
    normalized.setdefault("sample_universe", derived_payload.get("sample_universe", "cn_a_equity_cross_section"))
    normalized.setdefault("breadth_route_family", derived_payload.get("breadth_route_family", "eastmoney_stockhotmap+akshare_limit_pools"))
    normalized.setdefault("freshness_basis", derived_payload.get("freshness_basis", "same_session_market_heat_snapshot"))
    normalized.setdefault("stale_rule", derived_payload.get("stale_rule", "downgrade_to_partial_when_only_one_heat_block_is_fresh"))
    if "slow_path_note" in derived_payload:
        normalized.setdefault("slow_path_note", derived_payload["slow_path_note"])
    return normalized


def _hot_rank_snapshot(symbol: str) -> dict[str, Any]:
    normalized_symbol = symbol[-6:]
    rank_payload = _hot_rank_payload_rows()
    rows = [row for row in rank_payload if isinstance(row, dict)]
    matched = next((row for row in rows if str(row.get("sc", "")).endswith(normalized_symbol)), None)
    if matched is None:
        return {}
    rank = _to_float(matched.get("rk"))
    if rank is None:
        return {}
    payload = {"target_popularity_rank": int(rank)}
    score = _extract_target_popularity_score(matched)
    if score is not None:
        payload["target_popularity_score"] = score
    return payload


def _hot_rank_latest_snapshot(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    try:
        frame = ak.stock_hot_rank_latest_em(symbol=symbol)
    except Exception:
        return {}
    if frame is None or frame.empty:
        return {}
    values = {
        _clean_text(row.get("item")): row.get("value")
        for row in frame.to_dict(orient="records")
        if isinstance(row, dict)
    }
    rank = _to_float(values.get("rank"))
    if rank is None:
        return {}
    return {"target_popularity_rank": int(rank)}


def _hot_rank_payload_rows() -> list[dict[str, Any]]:
    try:
        ak = _akshare_module()
        frame = ak.stock_hot_rank_em()
    except Exception:
        frame = None
    if frame is not None and not frame.empty:
        rows = [record for record in frame.to_dict(orient="records") if isinstance(record, dict)]
        if rows:
            normalized_rows: list[dict[str, Any]] = []
            for row in rows:
                normalized = {
                    "sc": _clean_text(row.get("代码")),
                    "rk": _to_float(row.get("当前排名")),
                }
                score = _extract_target_popularity_score(row)
                if score is not None:
                    normalized["score"] = score
                normalized_rows.append(normalized)
            return normalized_rows
    try:
        payload = _http_post_json(
            "https://emappdata.eastmoney.com/stockrank/getAllCurrentList",
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
            payload={
                "appId": "appId01",
                "globalId": "786e4c21-70dc-435a-93bb-38",
                "marketType": "",
                "pageNo": 1,
                "pageSize": 100,
            },
            timeout=20.0,
        )
    except Exception:
        return []
    rows = payload.get("data") or []
    return [row for row in rows if isinstance(row, dict)]


def _extract_target_popularity_score(row: Mapping[str, Any]) -> float | None:
    for key in ("人气值", "人气分", "热度", "score", "Score"):
        score = _to_float(row.get(key))
        if score is not None:
            return score
    return None


def _search_heat_snapshot(symbol: str, display_name: str) -> dict[str, Any]:
    ak = _akshare_module()
    trade_dates: list[str] = []
    try:
        trade_dates.extend(_candidate_trade_dates(lookback_days=1))
    except Exception:
        pass
    today = datetime.now().strftime("%Y%m%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
    for candidate in (today, yesterday):
        if candidate not in trade_dates:
            trade_dates.append(candidate)
    frame = None
    for trade_date in trade_dates:
        try:
            frame = ak.stock_hot_search_baidu(symbol="A股", date=trade_date, time="今日")
        except Exception:
            continue
        if frame is not None and not frame.empty:
            break
    if frame is None:
        return {}
    if frame.empty:
        return {}
    symbol_code = _numeric_code(symbol)
    for index, row in enumerate(frame.to_dict(orient="records"), start=1):
        fields = [
            _clean_text(row.get("名称/代码")) or "",
            _clean_text(row.get("名称")) or "",
            _clean_text(row.get("代码")) or "",
            _clean_text(row.get("股票代码")) or "",
        ]
        joined = " ".join(field for field in fields if field)
        if display_name[:2] in joined or display_name in joined or symbol_code in joined:
            return {"search_heat_rank": index}
    return {}


def _eastmoney_comment_heat_snapshot(symbol: str) -> dict[str, Any]:
    numeric_symbol = _numeric_code(symbol)
    if not numeric_symbol:
        return {}
    try:
        payload = _http_get_json(
            "https://datacenter-web.eastmoney.com/api/data/v1/get",
            headers=_EASTMONEY_HEADERS,
            params={
                "sortColumns": "SECURITY_CODE",
                "sortTypes": "1",
                "pageSize": "1",
                "pageNumber": "1",
                "reportName": "RPT_DMSK_TS_STOCKNEW",
                "quoteColumns": "f2~01~SECURITY_CODE~CLOSE_PRICE,f8~01~SECURITY_CODE~TURNOVERRATE,f3~01~SECURITY_CODE~CHANGE_RATE,f9~01~SECURITY_CODE~PE_DYNAMIC",
                "columns": "ALL",
                "filter": f'(SECURITY_CODE="{numeric_symbol}")',
                "token": "894050c76af8597a853f5b408b759f5d",
            },
            timeout=10.0,
        )
    except Exception:
        return {}
    rows = ((payload or {}).get("result") or {}).get("data") or []
    row = rows[0] if rows and isinstance(rows[0], dict) else None
    if row is None:
        return {}
    rank = _to_float(row.get("RANK"))
    focus = _to_float(row.get("FOCUS"))
    result: dict[str, Any] = {}
    if rank is not None:
        result["search_heat_rank"] = int(rank)
    if focus is not None:
        result["target_popularity_score"] = focus
    return result


def _board_heat_snapshot(target_context: TargetContext) -> dict[str, Any]:
    from finance_data_collector.dimensions.d5_industry_board_concept import _board_name_candidates

    board_candidates = _board_name_candidates(target_context)
    for board_name in board_candidates:
        for query in (f"{board_name} 板块热度排名", f"{board_name} 板块热度"):
            try:
                rows = _mx_rows_for_query(query)
            except Exception:
                continue
            if not rows:
                continue
            rank = _extract_board_heat_rank(rows[0], board_name=board_name)
            if rank is not None:
                return {"board_heat_rank": rank}
    return {}


def _board_heat_keyword_snapshot(target_context: TargetContext) -> dict[str, Any]:
    ak = _akshare_module()
    try:
        frame = ak.stock_hot_keyword_em(symbol=target_context.symbol)
    except Exception:
        return {}
    if frame is None or frame.empty:
        return {}
    for index, row in enumerate(frame.to_dict(orient="records"), start=1):
        concept_name = _normalized_board_name(row.get("概念名称"))
        if not concept_name:
            continue
        return {"board_heat_rank": index}
    return {}


def _extract_board_heat_rank(row: Mapping[str, Any], *, board_name: str) -> int | None:
    normalized_board_name = _normalized_board_name(board_name)
    for key, value in row.items():
        if key == "date":
            continue
        normalized_key = _normalized_board_name(key)
        if "排名" not in normalized_key:
            continue
        if normalized_board_name and normalized_board_name in normalized_key:
            rank = int(_to_float(value) or 0)
            return rank or None
    for key, value in row.items():
        if key == "date" or "排名" not in _normalized_board_name(key):
            continue
        rank = int(_to_float(value) or 0)
        if rank:
            return rank
    return None


def _eastmoney_breadth_core_snapshot() -> dict[str, Any]:
    payload = _http_get_json(
        "https://push2.eastmoney.com/api/qt/ulist/get",
        headers=_EASTMONEY_HEADERS,
        params={
            "ut": "f057cbcbce2a86e2866ab8877db1d059",
            "fltt": "1",
            "invt": "2",
            "fid": "f104",
            "po": "1",
            "pn": "1",
            "np": "1",
            "dect": "1",
            "pz": "20",
            "fields": "f14,f12,f104,f105,f106",
            "secids": ",".join(_EASTMONEY_BREADTH_SECIDS),
        },
        timeout=20.0,
    )
    rows = ((payload or {}).get("data") or {}).get("diff") or []
    for row in rows:
        if not isinstance(row, dict):
            continue
        up_count = _to_float(row.get("f104"))
        down_count = _to_float(row.get("f105"))
        flat_count = _to_float(row.get("f106"))
        if up_count is None or down_count is None or flat_count is None:
            continue
        return {
            "up_count": int(up_count),
            "down_count": int(down_count),
            "flat_count": int(flat_count),
            "universe_scope": "cn_a_equity_cross_section",
            "limit_rule_basis": "cn_a_board_limit_rules",
            "applicable_to_current_market": True,
        }
    raise LiveFetchError("eastmoney breadth direct route returned no row with f104/f105/f106 counts")


def _merge_market_breadth(*snapshots: Mapping[str, Any] | None) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for snapshot in snapshots:
        for key, value in mapping_or_empty(snapshot).items():
            if value not in (None, "", [], {}):
                merged[key] = value
    return merged


def _required_market_breadth_core_present(snapshot: Mapping[str, Any] | None) -> bool:
    payload = mapping_or_empty(snapshot)
    return all(_to_float(payload.get(field)) is not None for field in ("up_count", "down_count", "flat_count"))


def _required_heat_rank_fields_present(snapshot: Mapping[str, Any] | None) -> bool:
    payload = mapping_or_empty(snapshot)
    return all(_to_float(payload.get(field)) is not None for field in ("target_popularity_rank", "board_heat_rank", "search_heat_rank"))


def _breadth_snapshot_metadata() -> dict[str, Any]:
    return {
        "sample_universe": "cn_a_equity_cross_section",
        "breadth_route_family": "eastmoney_stockhotmap+akshare_limit_pools",
        "freshness_basis": "same_session_market_heat_snapshot",
        "stale_rule": "downgrade_to_partial_when_only_one_heat_block_is_fresh",
    }


def _limit_pool_snapshot() -> dict[str, Any]:
    ak = _akshare_module()
    trade_date = _candidate_trade_dates(lookback_days=1)[0]
    limit_up = ak.stock_zt_pool_em(date=trade_date)
    limit_down = ak.stock_zt_pool_dtgc_em(date=trade_date)
    new_high = ak.stock_rank_cxg_ths(symbol="创月新高")
    new_low = ak.stock_rank_cxd_ths(symbol="创月新低")
    max_boards = None
    if not limit_up.empty:
        for key in ("连板数", "几天几板"):
            if key in limit_up.columns:
                values = [_to_float(value) for value in limit_up[key]]
                numeric = [value for value in values if value is not None]
                if numeric:
                    max_boards = max(numeric)
                    break
    return {
        "flat_count": None,
        "limit_up_count": int(len(limit_up.index)),
        "limit_down_count": int(len(limit_down.index)),
        "max_consecutive_limit_up": max_boards,
        "new_high_count_1m": int(len(new_high.index)),
        "new_low_count_1m": int(len(new_low.index)),
    }


def build_d8_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    heat_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    sentiment_proxies: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_d8(
        target_context,
        run_id=run_id,
        as_of=as_of,
        heat_snapshot=heat_snapshot,
        breadth_snapshot=breadth_snapshot,
        sentiment_proxies=sentiment_proxies,
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d8(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    heat_snapshot: Mapping[str, Any] | None = None,
    breadth_snapshot: Mapping[str, Any] | None = None,
    sentiment_proxies: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    if not _is_d8_applicable(target_context):
        return build_structured_artifact(
            dimension_id="D8",
            slug="market_heat",
            title="Market Heat",
            target_context=target_context,
            run_id=run_id,
            as_of=as_of,
            coverage_status=CoverageStatus.NOT_APPLICABLE,
            data=_D8_EMPTY_DATA,
            derived_metrics={"applicability_scope": "cn_a_equity_only"},
            missing_reasons=["market-heat baseline is only rebuilt for CN A-share equity targets in this V3 lane"],
        )

    normalized_metrics = dict(mapping_or_empty(derived_metrics))
    normalized_metrics.setdefault("breadth_route_family", "eastmoney_stockhotmap+akshare_limit_pools")

    heat_rank = _pick_fields(heat_snapshot, _D8_HEAT_FIELDS)
    if not heat_rank:
        heat_rank = _pick_fields(sentiment_proxies, _D8_HEAT_FIELDS)
    market_breadth = _normalize_breadth_snapshot(breadth_snapshot)
    breadth_governance_meta = _normalize_breadth_governance_meta(breadth_snapshot, derived_metrics=normalized_metrics)

    missing_reasons: list[str] = []
    if not heat_rank or not _required_heat_rank_fields_present(heat_rank):
        missing_reasons.append("missing_block:heat_rank")
    if not market_breadth or not _required_market_breadth_core_present(market_breadth):
        missing_reasons.append("missing_block:market_breadth")

    if _required_heat_rank_fields_present(heat_rank) and market_breadth and _required_market_breadth_core_present(market_breadth) and normalized_metrics:
        coverage_status = CoverageStatus.AVAILABLE
    elif heat_rank or market_breadth:
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["public market-heat route did not return usable data"]

    normalized_metrics.setdefault("freshness_basis", breadth_governance_meta.get("freshness_basis"))
    normalized_metrics.setdefault("stale_rule", breadth_governance_meta.get("stale_rule"))
    normalized_metrics.setdefault("linked_provider_routes", ["stock_hot_rank_em", "stock_hot_search_baidu", "mx_breadth", "stock_zt_pool_em"])

    return build_structured_artifact(
        dimension_id="D8",
        slug="market_heat",
        title="Market Heat",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(source_providers, D8_PUBLIC_ADAPTER.source_providers, ["mx-data"]),
        data={
            "heat_rank": heat_rank,
            "market_breadth": market_breadth,
            "breadth_governance_meta": breadth_governance_meta,
        },
        derived_metrics=normalized_metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(normalized_metrics.get("uncertainty_flags")),
    )


def fetch_a_share_d8_payload(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[Any], list[str]]:
    if not _is_d8_applicable(target_context):
        return {}, {}, {}, [], []
    hot_payload, hot_attempt = _attempt(
        "akshare",
        lambda: _hot_rank_snapshot(target_context.symbol),
        detail="AKShare hot-rank route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_target_heat_rank",
    )
    hot_latest_payload, hot_latest_attempt = _attempt(
        "eastmoney_direct",
        lambda: _hot_rank_latest_snapshot(target_context.symbol),
        detail="Eastmoney latest target-heat route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_target_heat_rank_latest",
    )
    search_payload, search_attempt = _attempt(
        "akshare",
        lambda: _search_heat_snapshot(target_context.symbol, target_context.display_name),
        detail="AKShare Baidu search-heat route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_search_heat_rank",
    )
    search_fallback_payload, search_fallback_attempt = _attempt(
        "eastmoney_direct",
        lambda: _eastmoney_comment_heat_snapshot(target_context.symbol),
        detail="Eastmoney stock-comment heat route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_search_heat_rank_fallback",
    )
    board_heat_payload, board_heat_attempt = _attempt(
        "mx-data",
        lambda: _board_heat_snapshot(target_context),
        detail="mx-data board-heat route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_board_heat_rank",
    )
    board_heat_fallback_payload, board_heat_fallback_attempt = _attempt(
        "akshare",
        lambda: _board_heat_keyword_snapshot(target_context),
        detail="AKShare concept-keyword heat route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_board_heat_rank_fallback",
    )
    breadth_core_payload, breadth_core_attempt = _attempt(
        "eastmoney_direct",
        _eastmoney_breadth_core_snapshot,
        detail="Eastmoney market-breadth direct route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_market_breadth_core",
    )
    breadth_supplement_payload, breadth_supplement_attempt = _attempt(
        "akshare",
        _limit_pool_snapshot,
        detail="AKShare limit-pool breadth supplement route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d8_market_breadth_supplement",
    )
    heat_snapshot = {
        **mapping_or_empty(hot_payload),
        **mapping_or_empty(hot_latest_payload),
        **mapping_or_empty(board_heat_payload),
        **mapping_or_empty(board_heat_fallback_payload),
        **mapping_or_empty(search_payload),
        **mapping_or_empty(search_fallback_payload),
    }
    breadth_snapshot = _merge_market_breadth(breadth_core_payload, breadth_supplement_payload)
    derived_metrics = _breadth_snapshot_metadata()
    source_providers = [
        provider
        for provider, payload in (
            ("akshare", hot_payload or search_payload or board_heat_fallback_payload or breadth_supplement_payload),
            ("mx-data", board_heat_payload),
            ("eastmoney_direct", hot_latest_payload or search_fallback_payload or breadth_core_payload),
        )
        if payload
    ]
    return heat_snapshot, breadth_snapshot, derived_metrics, [
        hot_attempt,
        hot_latest_attempt,
        search_attempt,
        search_fallback_attempt,
        board_heat_attempt,
        board_heat_fallback_attempt,
        breadth_core_attempt,
        breadth_supplement_attempt,
    ], source_providers


def execute_d8_owner(context) -> DimensionOwnerResult:
    heat_snapshot, breadth_snapshot, derived_metrics, attempts, source_providers = fetch_a_share_d8_payload(context.target_context)
    artifact = build_d8(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        heat_snapshot=heat_snapshot,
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
