from __future__ import annotations

import re
from datetime import datetime
from hashlib import sha1
from typing import Any, Sequence

from finance_data_collector.enums import AssetType, Market
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime.support.http import _EASTMONEY_HEADERS, _http_get_json
from finance_data_collector.runtime.support.parse import _clean_metric, _clean_text, _format_date_text, _numeric_code, _to_float

_D10_RATING_ACTION_BY_CODE = {0: "upgrade", 1: "downgrade", 2: "initiate", 3: "maintain"}
_D10_RATING_LEVELS = {
    "强烈推荐": 5,
    "强推": 5,
    "买入": 4,
    "推荐": 4,
    "outperform": 4,
    "buy": 4,
    "优于大市": 4,
    "跑赢行业": 4,
    "overweight": 4,
    "增持": 3,
    "审慎增持": 3,
    "hold": 2,
    "持有": 2,
    "中性": 2,
    "neutral": 2,
    "卖出": 1,
    "减持": 1,
    "underperform": 1,
    "sell": 1,
}

_D10_SYNC_ENTRY_LIMIT = 12
_D10_REPORT_PAGE_SIZE = 100
_D10_MAX_CONTEXT_PAGES = 3


def _infer_rating_action(*parts: Any) -> str | None:
    text = " ".join(_clean_text(part) or "" for part in parts)
    if not text:
        return None
    for needles, action in (
        (("首次覆盖", "首予", "首次评级"), "initiate"),
        (("上调", "调高", "上修"), "upgrade"),
        (("下调", "调低", "下修"), "downgrade"),
        (("维持", "保持", "持续"), "maintain"),
    ):
        if any(needle in text for needle in needles):
            return action
    return None



def _research_pdf_link_from_row(row: dict[str, Any]) -> str | None:
    pdf_link = _clean_text(row.get("报告PDF链接") or row.get("pdfUrl"))
    if pdf_link:
        return pdf_link
    info_code = _clean_text(row.get("infoCode"))
    if info_code:
        return f"https://pdf.dfcfw.com/pdf/H3_{info_code}_1.pdf"
    return None



def _d10_rating_level(value: Any) -> int | None:
    normalized = (_clean_text(value) or "").lower()
    if not normalized:
        return None
    return _D10_RATING_LEVELS.get(normalized)



def _d10_rating_action_from_levels(current_rating: Any, previous_rating: Any) -> str | None:
    current_level = _d10_rating_level(current_rating)
    previous_level = _d10_rating_level(previous_rating)
    if current_level is None and previous_level is None:
        return None
    if current_level is not None and previous_level is None:
        return "initiate"
    if current_level is None or previous_level is None:
        return None
    if current_level > previous_level:
        return "upgrade"
    if current_level < previous_level:
        return "downgrade"
    return "maintain"



def _d10_rating_action_from_row(row: dict[str, Any]) -> str | None:
    title = _clean_text(row.get("报告名称") or row.get("title"))
    current_rating = _clean_text(row.get("东财评级") or row.get("emRatingName"))
    previous_rating = _clean_text(row.get("前次东财评级") or row.get("lastEmRatingName"))
    title_inferred_action = _infer_rating_action(title, current_rating)
    if title_inferred_action == "initiate":
        return title_inferred_action

    raw_change = row.get("ratingChangeRaw", row.get("ratingChange"))
    try:
        rating_change_code = int(raw_change) if raw_change not in (None, "") else None
    except (TypeError, ValueError):
        rating_change_code = None

    level_inferred_action = _d10_rating_action_from_levels(current_rating, previous_rating)
    if rating_change_code in _D10_RATING_ACTION_BY_CODE:
        mapped_action = _D10_RATING_ACTION_BY_CODE[rating_change_code]
        if mapped_action in {"upgrade", "downgrade"}:
            return level_inferred_action or mapped_action
        if mapped_action == "maintain" and level_inferred_action in {"upgrade", "downgrade"}:
            return level_inferred_action
        return mapped_action

    return level_inferred_action or title_inferred_action



def _report_id_from_row(row: dict[str, Any], *, fallback_index: int) -> str:
    pdf_link = _research_pdf_link_from_row(row)
    if pdf_link:
        filename = pdf_link.rsplit("/", 1)[-1].split("?", 1)[0]
        if filename.lower().endswith(".pdf"):
            filename = filename[:-4]
        if filename:
            return filename
    info_code = _clean_text(row.get("infoCode"))
    if info_code:
        return info_code
    raw = "|".join(
        filter(
            None,
            [
                _format_date_text(row.get("日期")),
                _clean_text(row.get("机构")),
                _clean_text(row.get("报告名称")),
                str(fallback_index),
            ],
        )
    )
    digest = sha1(raw.encode("utf-8")).hexdigest()[:16]
    return f"em-report-{digest}"



def _d10_forecast_years_from_keys(keys: Any) -> list[str]:
    years: set[str] = set()
    for key in keys:
        match = re.match(r"^(\d{4})-盈利预测-(收益|市盈率)$", str(key))
        if match is not None:
            years.add(match.group(1))
    return sorted(years)



def _research_summary_from_row(row: dict[str, Any]) -> str | None:
    summary_parts: list[str] = []
    industry = _clean_text(row.get("行业"))
    if industry:
        summary_parts.append(f"行业={industry}")

    report_count = _clean_metric(row.get("近一月个股研报数"))
    if report_count is not None:
        summary_parts.append(f"近一月个股研报数={report_count}")

    forecast_parts: list[str] = []
    for year in _d10_forecast_years_from_keys(row.keys()):
        eps = _to_float(row.get(f"{year}-盈利预测-收益"))
        pe = _to_float(row.get(f"{year}-盈利预测-市盈率"))
        metrics: list[str] = []
        if eps is not None:
            metrics.append(f"{year}收益={eps}")
        if pe is not None:
            metrics.append(f"{year}PE={pe}")
        if metrics:
            forecast_parts.append(" ".join(metrics))
    if forecast_parts:
        summary_parts.append("; ".join(forecast_parts))

    return " | ".join(summary_parts) or None



def _research_metrics_from_row(row: dict[str, Any]) -> dict[str, Any]:
    metrics = {
        "importance": _clean_metric(row.get("近一月个股研报数")),
    }
    return {key: value for key, value in metrics.items() if value is not None}



def _forecast_profit_pairs_from_row(row: dict[str, Any]) -> list[tuple[str, float]]:
    pairs: list[tuple[str, float]] = []
    for year in _d10_forecast_years_from_keys(row.keys()):
        profit = _to_float(row.get(f"{year}-盈利预测-收益"))
        if profit is not None:
            pairs.append((year, float(profit)))
    return pairs



def _target_price_from_row(row: dict[str, Any]) -> float | None:
    for key in ("目标价", "目标价(元)", "目标价格"):
        direct_target = _to_float(row.get(key))
        if direct_target is not None:
            return float(direct_target)

    upper_target = _to_float(row.get("目标价上限") or row.get("indvAimPriceT"))
    lower_target = _to_float(row.get("目标价下限") or row.get("indvAimPriceL"))
    if upper_target is not None:
        return float(upper_target)
    if lower_target is not None:
        return float(lower_target)
    return None



def _forecast_revision_direction(current_entry: dict[str, Any], previous_entry: dict[str, Any] | None) -> str | None:
    if previous_entry is None:
        return None

    previous_values_by_year = {
        year: float(value)
        for slot in ("fy1", "fy2")
        if (year := _clean_text(previous_entry.get(f"eps_{slot}_year"))) is not None
        and isinstance((value := previous_entry.get(f"eps_{slot}")), (int, float))
    }
    if not previous_values_by_year:
        return None

    saw_comparable_year = False
    for slot in ("fy1", "fy2"):
        year = _clean_text(current_entry.get(f"eps_{slot}_year"))
        current_value = current_entry.get(f"eps_{slot}")
        if year is None or not isinstance(current_value, (int, float)):
            continue
        previous_value = previous_values_by_year.get(year)
        if previous_value is None:
            continue
        saw_comparable_year = True
        if current_value > previous_value:
            return "up"
        if current_value < previous_value:
            return "down"

    if saw_comparable_year:
        return "flat"
    return None



def _apply_research_forecast_revisions(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    previous_by_institution: dict[str, dict[str, Any]] = {}
    for entry in reversed(entries):
        institution = _clean_text(entry.get("institution"))
        if institution is None:
            continue
        entry["forecast_revision_direction"] = _forecast_revision_direction(entry, previous_by_institution.get(institution))
        previous_by_institution[institution] = entry
    return entries



def _normalize_eastmoney_research_row(row: dict[str, Any], *, current_year: int) -> dict[str, Any]:
    return {
        "报告名称": row.get("title"),
        "东财评级": row.get("emRatingName"),
        "前次东财评级": row.get("lastEmRatingName"),
        "机构": row.get("orgSName"),
        "行业": row.get("indvInduName"),
        "日期": row.get("publishDate"),
        "近一月个股研报数": row.get("count"),
        "报告PDF链接": _research_pdf_link_from_row(row),
        "目标价上限": row.get("indvAimPriceT"),
        "目标价下限": row.get("indvAimPriceL"),
        f"{current_year}-盈利预测-收益": row.get("predictThisYearEps"),
        f"{current_year + 1}-盈利预测-市盈率": row.get("predictNextYearPe"),
        f"{current_year + 1}-盈利预测-收益": row.get("predictNextYearEps"),
        f"{current_year}-盈利预测-市盈率": row.get("predictThisYearPe"),
        f"{current_year + 2}-盈利预测-收益": row.get("predictNextTwoYearEps"),
        f"{current_year + 2}-盈利预测-市盈率": row.get("predictNextTwoYearPe"),
        "infoCode": row.get("infoCode"),
        "ratingChangeRaw": row.get("ratingChange"),
        "indvIsNew": row.get("indvIsNew"),
    }



def _fetch_eastmoney_research_report_page(
    symbol: str,
    *,
    page_number: int,
    page_size: int = _D10_REPORT_PAGE_SIZE,
) -> tuple[list[dict[str, Any]], int, int]:
    payload = _http_get_json(
        "https://reportapi.eastmoney.com/report/list",
        headers=_EASTMONEY_HEADERS,
        timeout=30.0,
        params={
            "industryCode": "*",
            "pageSize": str(page_size),
            "industry": "*",
            "rating": "*",
            "ratingChange": "*",
            "beginTime": "2000-01-01",
            "endTime": f"{datetime.now().year + 1}-01-01",
            "pageNo": str(page_number),
            "fields": "",
            "qType": "0",
            "orgCode": "",
            "code": symbol,
            "rcode": "",
            "p": str(page_number),
            "pageNum": str(page_number),
            "pageNumber": str(page_number),
        },
    )
    current_year = int(payload.get("currentYear") or datetime.now().year)
    total_pages = max(int(payload.get("TotalPage") or 0), 1)
    rows = payload.get("data") or []
    return [
        _normalize_eastmoney_research_row(row, current_year=current_year)
        for row in rows
        if isinstance(row, dict)
    ], current_year, total_pages



def _build_d10_entries_from_rows(rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for idx, row in enumerate(rows, start=1):
        title = _clean_text(row.get("报告名称"))
        institution = _clean_text(row.get("机构"))
        rating = _clean_text(row.get("东财评级"))
        report_date = _format_date_text(row.get("日期"))
        if title is None or institution is None or rating is None or report_date is None:
            continue

        pdf_link = _research_pdf_link_from_row(row)
        profit_pairs = _forecast_profit_pairs_from_row(row)
        entries.append(
            {
                "report_id": _report_id_from_row(row, fallback_index=idx),
                "date": report_date,
                "institution": institution,
                "rating": rating,
                "rating_action": _d10_rating_action_from_row(row),
                "title": title,
                "source": "Eastmoney Data Center / 个股研报",
                "summary": _research_summary_from_row(row),
                "target_price": _target_price_from_row(row),
                "eps_fy1": profit_pairs[0][1] if len(profit_pairs) >= 1 else None,
                "eps_fy1_year": profit_pairs[0][0] if len(profit_pairs) >= 1 else None,
                "eps_fy2": profit_pairs[1][1] if len(profit_pairs) >= 2 else None,
                "eps_fy2_year": profit_pairs[1][0] if len(profit_pairs) >= 2 else None,
                "forecast_revision_direction": None,
                "derived_metrics": _research_metrics_from_row(row),
                "evidence_refs": [pdf_link] if pdf_link else [],
                "provider_id": "akshare",
            }
        )
    return _apply_research_forecast_revisions(entries)



def _fetch_a_share_research_digest_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
        return []

    symbol = _numeric_code(target_context.symbol)
    rows, _current_year, total_pages = _fetch_eastmoney_research_report_page(symbol, page_number=1)
    if not rows:
        return []

    max_pages = min(total_pages, _D10_MAX_CONTEXT_PAGES)
    selected_entries = _build_d10_entries_from_rows(rows)
    for page_number in range(2, max_pages + 1):
        if not any(entry.get("forecast_revision_direction") is None for entry in selected_entries[:_D10_SYNC_ENTRY_LIMIT]):
            break
        additional_rows, _current_year, _ = _fetch_eastmoney_research_report_page(symbol, page_number=page_number)
        if not additional_rows:
            break
        rows.extend(additional_rows)
        selected_entries = _build_d10_entries_from_rows(rows)

    return selected_entries[:_D10_SYNC_ENTRY_LIMIT]


def _d10_topic_from_entry(entry: dict[str, Any]) -> tuple[str, str] | None:
    title = _clean_text(entry.get("title")) or ""
    rating_action = _clean_text(entry.get("rating_action"))
    rating = _clean_text(entry.get("rating")) or ""
    if "首次覆盖" in title or rating_action == "initiate":
        return ("首次覆盖", "neutral_or_mixed")
    if "买入评级" in title or "买入" in rating:
        return ("买入评级", "bullish")
    if rating_action == "upgrade":
        return ("评级上调", "bullish")
    if rating_action == "downgrade":
        return ("评级下调", "bearish")
    return None


def _d10_sync_summary(entries: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, str] | None]:
    if not entries:
        return [], [], None

    source_counts: dict[str, int] = {}
    topic_counts: dict[tuple[str, str], int] = {}
    dates: list[str] = []
    for entry in entries:
        if date_text := _format_date_text(entry.get("date")):
            dates.append(date_text)
        source = _clean_text(entry.get("source")) or "unknown_source"
        source_counts[source] = source_counts.get(source, 0) + 1
        if topic := _d10_topic_from_entry(entry):
            topic_counts[topic] = topic_counts.get(topic, 0) + 1

    source_breakdown = [
        {
            "source": source,
            "type": "research_report",
            "item_count": count,
            "effective_item_count": count,
        }
        for source, count in source_counts.items()
    ]
    top_topics = [
        {
            "topic": topic,
            "topic_scope": "target_linked",
            "stance": stance,
            "mention_count": count,
        }
        for (topic, stance), count in sorted(topic_counts.items(), key=lambda item: (-item[1], item[0][0]))
    ]
    coverage_window = None
    if dates:
        dates.sort()
        coverage_window = {"start": dates[0], "end": dates[-1]}
    return source_breakdown, top_topics, coverage_window
