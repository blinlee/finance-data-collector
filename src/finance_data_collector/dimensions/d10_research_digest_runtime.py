from __future__ import annotations

from typing import Any

from finance_data_collector.models.identity import TargetContext
from finance_data_collector.runtime import live_fetch as _shared

globals().update({name: getattr(_shared, name) for name in dir(_shared) if name.startswith("_")})
AssetType = _shared.AssetType
Market = _shared.Market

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

