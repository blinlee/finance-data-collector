from __future__ import annotations

from datetime import datetime
import re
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
from finance_data_collector.runtime.support.http import _EASTMONEY_HEADERS, _http_post_json, _mx_api_key, _mx_rows_for_query
from finance_data_collector.runtime.support.parse import _akshare_module, _clean_text, _numeric_code, _to_float

D5_PUBLIC_ADAPTER = PublicDimensionAdapterStub(
    dimension_id="D5",
    route_name="industry_board_concept",
    provider_id="akshare",
    note="Dimension-owned A-share industry/board/concept route for the frozen V3 D5 rebuild.",
)

_D5_EMPTY_DATA = {
    "industry": {},
    "boards": {"primary_board": None, "memberships": []},
    "concepts": {"memberships": []},
}

_D5_REQUIRED_INDUSTRY_FIELDS = (
    "classification_system",
    "level1_name",
    "level2_name",
    "level3_name",
    "industry_code",
)


def _empty_not_applicable(target_context: TargetContext, *, run_id: str, as_of: datetime | None) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id="D5",
        slug="industry_board_concept",
        title="Industry / Board / Concept",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        data=_D5_EMPTY_DATA,
        derived_metrics={"applicability_scope": "cn_a_equity_only"},
        missing_reasons=["industry/board/concept surface is only rebuilt for CN A-share equity targets in this wave"],
    )


def _normalize_board_memberships(value: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in list_of_mappings_or_empty(value):
        row = {
            "board_type": item.get("board_type"),
            "board_name": item.get("board_name"),
            "board_code": item.get("board_code"),
            "board_rank_by_turnover": item.get("board_rank_by_turnover"),
            "board_return_20d_pct": item.get("board_return_20d_pct"),
            "classification_family": item.get("classification_family"),
        }
        row = {key: field for key, field in row.items() if field not in (None, "", [], {})}
        if row:
            rows.append(row)
    return rows


def _normalize_concept_memberships(value: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in list_of_mappings_or_empty(value):
        row = {
            "concept_name": item.get("concept_name"),
            "concept_code": item.get("concept_code"),
            "heat_rank": item.get("heat_rank"),
            "reason_tag": item.get("reason_tag"),
        }
        row = {key: field for key, field in row.items() if field not in (None, "", [], {})}
        if row:
            rows.append(row)
    return rows


def build_d5_from_public(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    context: Mapping[str, Any] | None = None,
    industry: Mapping[str, Any] | None = None,
    boards: Mapping[str, Any] | None = None,
    concepts: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    normalized_context = mapping_or_empty(context)
    return build_d5(
        target_context,
        run_id=run_id,
        as_of=as_of,
        context=context,
        industry=industry or mapping_or_empty(normalized_context.get("industry")),
        boards=boards or mapping_or_empty(normalized_context.get("boards")),
        concepts=concepts or mapping_or_empty(normalized_context.get("concepts")),
        derived_metrics=derived_metrics,
        source_providers=source_providers,
    )


def build_d5(
    target_context: TargetContext,
    *,
    run_id: str,
    as_of: datetime | None = None,
    context: Mapping[str, Any] | None = None,
    industry: Mapping[str, Any] | None = None,
    boards: Mapping[str, Any] | None = None,
    concepts: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    source_providers: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return _empty_not_applicable(target_context, run_id=run_id, as_of=as_of)

    normalized_context = mapping_or_empty(context)
    normalized_industry = {key: value for key, value in mapping_or_empty(industry or normalized_context.get("industry")).items() if value not in (None, "", [], {})}
    normalized_boards = mapping_or_empty(boards or normalized_context.get("boards"))
    board_memberships = _normalize_board_memberships(normalized_boards.get("memberships"))
    normalized_boards = {
        "primary_board": normalized_boards.get("primary_board"),
        "memberships": board_memberships,
    }
    if normalized_boards.get("primary_board") is None and board_memberships:
        normalized_boards["primary_board"] = board_memberships[0].get("board_name")
    if not normalized_boards.get("primary_board") and not board_memberships:
        normalized_boards = {"memberships": []}
    concept_memberships = _normalize_concept_memberships(mapping_or_empty(concepts or normalized_context.get("concepts")).get("memberships"))
    normalized_concepts = {"memberships": concept_memberships} if concept_memberships else {"memberships": []}

    missing_reasons: list[str] = []
    if not _industry_identity_complete(normalized_industry):
        missing_reasons.append("missing_block:industry")
    if not board_memberships:
        missing_reasons.append("missing_block:boards")
    if not concept_memberships:
        missing_reasons.append("missing_block:concepts")

    available_blocks = [_industry_identity_complete(normalized_industry), bool(board_memberships), bool(concept_memberships)]
    partial_blocks = [bool(normalized_industry), bool(board_memberships), bool(concept_memberships)]
    if all(available_blocks):
        coverage_status = CoverageStatus.AVAILABLE
    elif any(partial_blocks):
        coverage_status = CoverageStatus.PARTIAL
    else:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["industry/board/concept route did not return usable data"]

    metrics = {
        **mapping_or_empty(derived_metrics),
        "freshness_basis": "trading-day",
        "stale_rule": "downgrade_when industry/concept memberships cannot be refreshed from the current cross-section",
        "anti_scan_boundary": "Candidate-bound concept resolution is allowed for A-share freeze conformance, but the owner must not synthesize placeholder memberships or fake board links.",
    }

    return build_structured_artifact(
        dimension_id="D5",
        slug="industry_board_concept",
        title="Industry / Board / Concept",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(source_providers, D5_PUBLIC_ADAPTER.source_providers),
        data={
            "industry": normalized_industry,
            "boards": normalized_boards,
            "concepts": normalized_concepts,
        },
        derived_metrics=metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(metrics.get("uncertainty_flags")),
    )


def _candidate_label_hints(symbol: str) -> list[str]:
    rows = _mx_rows_for_query(f"{symbol} 所属行业 板块 概念")
    if not rows:
        return []
    row = rows[0]
    hints: list[str] = []
    for key, value in row.items():
        if key == "date":
            continue
        for text in _split_hint_tokens(value):
            if text not in hints:
                hints.append(text)
    return hints


def _split_hint_tokens(value: Any) -> list[str]:
    text = _clean_text(value)
    if not text:
        return []
    parts = [
        item.strip()
        for item in re.split(r"[，,、；;|/｜]+", text)
        if item and item.strip()
    ]
    return [item for item in parts if len(item) >= 2]


def _semantically_valid_level3_name(value: str | None) -> str | None:
    text = _clean_text(value)
    if not text:
        return None
    if any(token in text for token in ("流通市值", "总市值", "成交额", "换手率", "涨跌幅", "市盈率", "市净率", "元)", "%", "亿元")):
        return None
    if re.search(r"\d{4}[./-]\d{2}[./-]\d{2}", text):
        return None
    if any(char.isdigit() for char in text):
        return None
    return text


def _mx_xuangu_level3_name(query: str) -> str | None:
    api_key = _mx_api_key()
    if api_key is None:
        return None
    try:
        result = _http_post_json(
            "https://mkapi2.dfcfs.com/finskillshub/api/claw/stock-screen",
            headers={"Content-Type": "application/json", "apikey": api_key},
            payload={"keyword": query},
            timeout=30.0,
        )
    except Exception:
        return None
    if (result or {}).get("status") != 0:
        return None
    all_results = (((result or {}).get("data") or {}).get("data") or {}).get("allResults", {})
    block = (all_results.get("result") or {}) if isinstance(all_results, dict) else {}
    rows = (block.get("dataList") or []) if isinstance(block, dict) else []
    for row in rows:
        if not isinstance(row, dict):
            continue
        for key, value in row.items():
            normalized_key = str(key)
            if "三级" not in normalized_key or not any(token in normalized_key for token in ("行业", "分类", "申万")):
                continue
            text = _semantically_valid_level3_name(value)
            if text:
                return text
    partial = (((result or {}).get("data") or {}).get("data") or {}).get("partialResults") or ""
    for line in str(partial).splitlines():
        if "三级" not in line or not any(token in line for token in ("行业", "分类", "申万")):
            continue
        bits = [bit.strip() for bit in line.strip("|").split("|") if bit.strip()]
        if bits:
            text = _semantically_valid_level3_name(bits[-1])
            if text:
                return text
    return None


def _first_text(row: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = _clean_text(row.get(key))
        if value:
            return value
    return None


def _normalized_board_name(value: Any) -> str:
    text = _clean_text(value) or ""
    return "".join(text.split()).lower()


def _industry_identity_complete(payload: Mapping[str, Any]) -> bool:
    normalized = mapping_or_empty(payload)
    return all(_clean_text(normalized.get(field)) for field in _D5_REQUIRED_INDUSTRY_FIELDS)


def _spot_metrics_lookup() -> dict[str, dict[str, Any]]:
    ak = _akshare_module()
    try:
        frame = ak.stock_zh_a_spot_em()
    except Exception:
        return {}
    lookup: dict[str, dict[str, Any]] = {}
    for row in frame.to_dict(orient="records"):
        if not isinstance(row, dict):
            continue
        code = _first_text(row, "代码", "证券代码")
        if code:
            lookup[str(code).zfill(6)] = row
    return lookup


def _board_name_candidates(target_context: TargetContext) -> list[str]:
    numeric_symbol = _numeric_code(target_context.symbol)
    industry_payload = mapping_or_empty(_fetch_d5_industry(target_context))
    candidates: list[str] = []
    for value in (
        industry_payload.get("level2_name"),
        industry_payload.get("level1_name"),
    ):
        cleaned = _clean_text(value)
        if cleaned and cleaned not in candidates:
            candidates.append(cleaned)
    for value in _candidate_label_hints(numeric_symbol):
        cleaned = _clean_text(value)
        if cleaned and cleaned not in candidates:
            candidates.append(cleaned)
    return candidates


def _rank_within_members(frame, target_code: str, *, value_aliases: Sequence[str]) -> int | None:
    rows = [row for row in frame.to_dict(orient="records") if isinstance(row, dict)]
    ranked: list[tuple[str, float]] = []
    for row in rows:
        code = _first_text(row, "代码", "证券代码", "股票代码")
        value = None
        for alias in value_aliases:
            value = _to_float(row.get(alias))
            if value is not None:
                break
        if code and value is not None:
            ranked.append((code.zfill(6), value))
    ranked.sort(key=lambda item: item[1], reverse=True)
    for index, (code, _value) in enumerate(ranked, start=1):
        if code == target_code:
            return index
    return None


def _industry_context_from_board(industry_name: str, target_code: str) -> dict[str, Any]:
    ak = _akshare_module()
    try:
        members = ak.stock_board_industry_cons_em(symbol=industry_name)
    except Exception:
        return {}
    if members.empty:
        return {}
    spot_lookup = _spot_metrics_lookup()
    rows = [row for row in members.to_dict(orient="records") if isinstance(row, dict)]
    peer_count = 0
    ranked_market_cap: list[tuple[str, float]] = []
    ranked_turnover: list[tuple[str, float]] = []
    ranked_change: list[tuple[str, float]] = []
    for row in rows:
        code = _first_text(row, "代码", "证券代码", "股票代码")
        if not code:
            continue
        code = code.zfill(6)
        peer_count += 1
        merged_row = {**mapping_or_empty(spot_lookup.get(code)), **row}
        market_cap = _to_float(merged_row.get("总市值") or merged_row.get("总市值-元"))
        turnover = _to_float(merged_row.get("成交额") or merged_row.get("成交金额"))
        change_pct = _to_float(merged_row.get("涨跌幅") or merged_row.get("涨跌幅%"))
        if market_cap is not None:
            ranked_market_cap.append((code, market_cap))
        if turnover is not None:
            ranked_turnover.append((code, turnover))
        if change_pct is not None:
            ranked_change.append((code, change_pct))
    ranked_market_cap.sort(key=lambda item: item[1], reverse=True)
    ranked_turnover.sort(key=lambda item: item[1], reverse=True)
    ranked_change.sort(key=lambda item: item[1], reverse=True)

    def _find_rank(ranked: Sequence[tuple[str, float]]) -> int | None:
        for index, (code, _value) in enumerate(ranked, start=1):
            if code == target_code:
                return index
        return None

    return {
        "rank_by_market_cap": _find_rank(ranked_market_cap),
        "rank_by_turnover": _find_rank(ranked_turnover),
        "rank_by_change_pct": _find_rank(ranked_change),
        "peer_count": peer_count or None,
        "peer_universe_scope": "shenwan_level2_constituents" if peer_count else None,
    }


def _board_return_20d_pct(board_name: str, *, family: str) -> float | None:
    ak = _akshare_module()
    try:
        if family == "industry":
            frame = ak.stock_board_industry_hist_em(symbol=board_name, start_date="20240101", end_date="20300101")
        else:
            frame = ak.stock_board_concept_hist_em(symbol=board_name, start_date="20240101", end_date="20300101")
    except Exception:
        return None
    if frame is None or frame.empty or len(frame.index) < 2:
        return None
    rows = frame.to_dict(orient="records")
    latest = rows[-1]
    prior = rows[-21] if len(rows) >= 21 else rows[0]
    latest_close = _to_float(latest.get("收盘") or latest.get("最新价") or latest.get("close"))
    prior_close = _to_float(prior.get("收盘") or prior.get("最新价") or prior.get("close"))
    if latest_close is None or prior_close in (None, 0):
        return None
    return round(((latest_close - prior_close) / abs(prior_close)) * 100, 4)


def _latest_shenwan_industry_row(symbol: str) -> dict[str, Any]:
    ak = _akshare_module()
    try:
        frame = ak.stock_industry_change_cninfo(
            symbol=symbol,
            start_date="20000101",
            end_date=datetime.now().strftime("%Y%m%d"),
        )
    except Exception:
        return {}
    if frame is None or frame.empty:
        return {}
    selected: dict[str, Any] | None = None
    selected_score: tuple[int, int] | None = None
    for row in frame.to_dict(orient="records"):
        if not isinstance(row, dict):
            continue
        standard = _first_text(row, "分类标准")
        if not standard or "申银万国行业分类标准" not in standard:
            continue
        exact_current = int(standard == "申银万国行业分类标准")
        change_date = row.get("变更日期")
        ordinal = int(change_date.toordinal()) if hasattr(change_date, "toordinal") else 0
        score = (exact_current, ordinal)
        if selected is None or score > (selected_score or (0, 0)):
            selected = row
            selected_score = score
    return selected or {}


def _eastmoney_board_rows(*, family: str) -> list[dict[str, Any]]:
    if family == "industry":
        url = "https://17.push2.eastmoney.com/api/qt/clist/get"
        fs = "m:90 t:2 f:!50"
    else:
        url = "https://79.push2.eastmoney.com/api/qt/clist/get"
        fs = "m:90 t:3 f:!50"
    try:
        with requests.Session() as session:
            adapter = HTTPAdapter(pool_connections=1, pool_maxsize=1)
            session.mount("http://", adapter)
            session.mount("https://", adapter)
            response = session.get(
                url,
                headers=_EASTMONEY_HEADERS,
                timeout=20.0,
                params={
                "pn": "1",
                "pz": "1000",
                "po": "1",
                "np": "1",
                "ut": "bd1d9ddb04089700cf9c27f6f7426281",
                "fltt": "2",
                "invt": "2",
                "fid": "f12",
                "fs": fs,
                "fields": "f12,f14",
            },
            )
            response.raise_for_status()
            payload = response.json()
    except Exception:
        return []
    diff = ((mapping_or_empty(payload).get("data") or {}).get("diff") or [])
    rows: list[dict[str, Any]] = []
    for rank, row in enumerate(diff, start=1):
        if not isinstance(row, dict):
            continue
        board_name = _first_text(row, "f14")
        if not board_name:
            continue
        rows.append(
            {
                "board_name": board_name,
                "board_code": _first_text(row, "f12"),
                "heat_rank": rank,
            }
        )
    return rows


def _industry_board_row(industry_name: str) -> dict[str, Any]:
    normalized_name = _normalized_board_name(industry_name)
    if not normalized_name:
        return {}
    for row in _eastmoney_board_rows(family="industry"):
        if _normalized_board_name(row.get("board_name")) == normalized_name:
            return row
    return {}


def _concept_heat_rank_lookup() -> tuple[dict[str, int], dict[str, int]]:
    by_code: dict[str, int] = {}
    by_name: dict[str, int] = {}
    for row in _eastmoney_board_rows(family="concept"):
        rank = row.get("heat_rank")
        if not isinstance(rank, int):
            continue
        board_code = _clean_text(row.get("board_code"))
        board_name = _clean_text(row.get("board_name"))
        if board_code:
            by_code[board_code] = rank
        if board_name:
            by_name[_normalized_board_name(board_name)] = rank
    return by_code, by_name


def _fetch_d5_industry(target_context: TargetContext) -> dict[str, Any]:
    numeric_symbol = _numeric_code(target_context.symbol)
    sw_row = _latest_shenwan_industry_row(numeric_symbol)
    level1_name = _first_text(sw_row, "行业门类")
    level2_name = _first_text(sw_row, "行业次类", "行业大类")
    if not level1_name or not level2_name:
        return {}
    payload = {
        "classification_system": "shenwan_industry",
        "level1_name": level1_name,
        "level2_name": level2_name,
        "industry_code": _first_text(sw_row, "行业编码"),
        "as_of_date": datetime.now().date().isoformat(),
    }
    level3_name = _mx_xuangu_level3_name(f"{numeric_symbol} 所属行业三级分类") or _first_text(sw_row, "行业中类", "行业大类")
    if level3_name:
        payload["level3_name"] = level3_name
    return payload


def _resolve_concept_memberships(target_context: TargetContext) -> list[dict[str, Any]]:
    ak = _akshare_module()
    numeric_symbol = _numeric_code(target_context.symbol)
    industry_payload = mapping_or_empty(_fetch_d5_industry(target_context))
    industry_labels = {industry_payload.get("level1_name"), industry_payload.get("level2_name"), industry_payload.get("level3_name")}
    hint_names = [item for item in _candidate_label_hints(numeric_symbol) if item not in industry_labels]
    if not hint_names:
        return []
    try:
        concept_frame = ak.stock_board_concept_name_em()
    except Exception:
        return []
    if concept_frame.empty:
        return []
    catalog: list[dict[str, Any]] = []
    for rank, board_row in enumerate(concept_frame.to_dict(orient="records"), start=1):
        if not isinstance(board_row, dict):
            continue
        concept_name = _first_text(board_row, "板块名称", "名称")
        if not concept_name:
            continue
        catalog.append(
            {
                "concept_name": concept_name,
                "concept_code": _first_text(board_row, "板块代码", "代码"),
                "normalized_name": _normalized_board_name(concept_name),
                "heat_rank": rank,
            }
        )
    selected_catalog: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for hint_name in hint_names:
        normalized_hint = _normalized_board_name(hint_name)
        if not normalized_hint:
            continue
        for catalog_row in catalog:
            normalized_name = catalog_row["normalized_name"]
            if normalized_name in seen_names:
                continue
            if normalized_hint == normalized_name or normalized_hint in normalized_name or normalized_name in normalized_hint:
                selected_catalog.append(catalog_row)
                seen_names.add(normalized_name)
    memberships: list[dict[str, Any]] = []
    for catalog_row in selected_catalog:
        concept_name = catalog_row["concept_name"]
        try:
            members = ak.stock_board_concept_cons_em(symbol=concept_name)
        except Exception:
            continue
        if members.empty:
            continue
        codes = {
            (_first_text(member, "代码", "证券代码", "股票代码") or "").zfill(6)
            for member in members.to_dict(orient="records")
            if isinstance(member, dict)
        }
        if numeric_symbol not in codes:
            continue
        memberships.append(
            {
                "concept_name": concept_name,
                "concept_code": catalog_row["concept_code"],
                "heat_rank": catalog_row["heat_rank"],
            }
        )
    return memberships


def _hot_keyword_concept_memberships(target_context: TargetContext) -> list[dict[str, Any]]:
    ak = _akshare_module()
    try:
        frame = ak.stock_hot_keyword_em(symbol=target_context.symbol)
    except Exception:
        return []
    if frame is None or frame.empty:
        return []
    rank_by_code, rank_by_name = _concept_heat_rank_lookup()
    memberships: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for row in frame.to_dict(orient="records"):
        if not isinstance(row, dict):
            continue
        concept_name = _first_text(row, "概念名称")
        concept_code = _first_text(row, "概念代码")
        normalized_name = _normalized_board_name(concept_name)
        dedupe_key = concept_code or normalized_name
        if not concept_name or not dedupe_key or dedupe_key in seen_keys:
            continue
        membership: dict[str, Any] = {"concept_name": concept_name}
        if concept_code:
            membership["concept_code"] = concept_code
        heat_rank = rank_by_code.get(concept_code or "") or rank_by_name.get(normalized_name)
        if heat_rank is not None:
            membership["heat_rank"] = heat_rank
        memberships.append(membership)
        seen_keys.add(dedupe_key)
    return memberships


def _fetch_d5_concepts(target_context: TargetContext) -> dict[str, Any]:
    memberships = _resolve_concept_memberships(target_context) or _hot_keyword_concept_memberships(target_context)
    return {"memberships": memberships} if memberships else {}


def _fetch_d5_boards(target_context: TargetContext) -> dict[str, Any]:
    industry = _fetch_d5_industry(target_context)
    concepts = _fetch_d5_concepts(target_context)
    memberships: list[dict[str, Any]] = []
    industry_name = _clean_text(industry.get("level2_name"))
    industry_board = _industry_board_row(industry_name) if industry_name else {}
    if industry_name:
        memberships.append(
            {
                "board_type": "industry",
                "board_name": industry_name,
                "board_code": industry_board.get("board_code"),
                "classification_family": "industry",
            }
        )
    for concept in list_of_mappings_or_empty(mapping_or_empty(concepts).get("memberships")):
        concept_name = _clean_text(concept.get("concept_name"))
        if not concept_name:
            continue
        memberships.append(
            {
                "board_type": "concept",
                "board_name": concept_name,
                "board_code": concept.get("concept_code"),
                "classification_family": "concept",
            }
        )
    if not memberships:
        return {}
    return {
        "primary_board": industry_name or memberships[0].get("board_name"),
        "memberships": memberships,
    }


def _concept_rank_by_turnover(target_context: TargetContext, concept_name: str) -> int | None:
    ak = _akshare_module()
    try:
        members = ak.stock_board_concept_cons_em(symbol=concept_name)
    except Exception:
        return None
    if members.empty:
        return None
    return _rank_within_members(members, _numeric_code(target_context.symbol), value_aliases=("成交额", "成交金额"))


def _fetch_d5_memberships(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    industry = _fetch_d5_industry(target_context)
    concepts = _fetch_d5_concepts(target_context)
    boards = _fetch_d5_boards(target_context)
    return industry, boards, concepts


def fetch_a_share_d5_payload(target_context: TargetContext) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[Any], list[str]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return {}, {}, {}, [], []
    industry_payload, industry_attempt = _attempt(
        "akshare",
        lambda: _fetch_d5_industry(target_context),
        detail="industry membership route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d5_industry",
    )
    boards_payload, boards_attempt = _attempt(
        "akshare",
        lambda: _fetch_d5_boards(target_context),
        detail="board membership route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d5_boards",
    )
    concepts_payload, concepts_attempt = _attempt(
        "akshare",
        lambda: _fetch_d5_concepts(target_context),
        detail="concept membership route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d5_concepts",
    )
    industry = mapping_or_empty(industry_payload)
    boards = mapping_or_empty(boards_payload)
    concepts = mapping_or_empty(concepts_payload)
    source_providers = ["akshare"] if industry or boards or concepts else []
    return industry, boards, concepts, [industry_attempt, boards_attempt, concepts_attempt], source_providers


def execute_d5_owner(context) -> DimensionOwnerResult:
    industry, boards, concepts, attempts, source_providers = fetch_a_share_d5_payload(context.target_context)
    artifact = build_d5(
        context.target_context,
        run_id=context.run_id,
        as_of=context.as_of,
        industry=industry,
        boards=boards,
        concepts=concepts,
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
