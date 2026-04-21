from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    DigestDimensionSidecar,
    DigestSourceBreakdown,
    DigestTopTopic,
    build_digest_entry,
    build_digest_sidecar,
    list_of_mappings_or_empty,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
    render_digest_entry_markdown,
    write_digest_markdown,
    write_digest_sidecar,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.jin10 import clean_jin10_text


CANONICAL_DIGEST_FILENAME = "D11_sentiment_digest.md"
CANONICAL_SIDECAR_FILENAME = "D11_sentiment_scores.json"
DEFAULT_RESEARCH_SENTIMENT_SOURCE = "Eastmoney Data Center / 个股研报"

_TOPIC_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("盈利与业绩预期", ("业绩", "盈利", "利润", "收入", "营收", "eps", "forecast", "earnings", "年报", "季报")),
    ("估值与目标价", ("估值", "目标价", "pe", "pb", "valuation", "multiple", "重估")),
    ("渠道与需求韧性", ("渠道", "需求", "动销", "销量", "消费", "宴席", "零售", "sell-through", "demand")),
    ("价格与产品结构", ("提价", "价格", "价盘", "产品结构", "高端化", "premium", "mix")),
    ("利润率与成本", ("毛利率", "利润率", "成本", "费用", "margin", "cost")),
    ("分红与股东回报", ("分红", "股东回报", "回购", "dividend", "shareholder", "payout")),
    ("产能与资本开支", ("产能", "扩产", "资本开支", "capex", "工厂", "投产")),
    ("行业景气与竞争格局", ("行业", "景气", "竞争", "份额", "sector", "industry", "share")),
)
_POSITIVE_STANCE_HINTS = (
    "买入",
    "增持",
    "推荐",
    "强烈推荐",
    "跑赢",
    "看好",
    "bullish",
    "buy",
    "outperform",
    "overweight",
    "positive",
)
_NEGATIVE_STANCE_HINTS = (
    "卖出",
    "减持",
    "回避",
    "弱于",
    "看空",
    "bearish",
    "underperform",
    "underweight",
    "negative",
)
_NEUTRAL_STANCE_HINTS = (
    "中性",
    "观望",
    "持有",
    "neutral",
    "hold",
    "mixed",
)
_TARGET_CODE_RE = re.compile(r"[（(\[]?[A-Z]{0,2}\d{5,6}(?:\.[A-Z]{2,4})?[）)\]]?", re.IGNORECASE)
_GENERIC_RESEARCH_PREFIX_RE = re.compile(
    r"^(?:公司点评|点评报告|深度报告|更新报告|跟踪报告|年报点评|季报点评|快评|点评)\s*[:：-]?\s*"
)
_INDUSTRY_RE = re.compile(r"(?:行业|板块)\s*=\s*([^|]+)")


def _string_or_none(value: Any) -> str | None:
    return clean_jin10_text(value)


def _int_or_default(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _non_negative_int_or_default(value: Any, default: int = 0) -> int:
    return max(_int_or_default(value, default), 0)


def _normalize_source_breakdown(value: Sequence[Mapping[str, Any]] | None) -> list[DigestSourceBreakdown]:
    normalized: list[DigestSourceBreakdown] = []
    for item in list_of_mappings_or_empty(value):
        source = _string_or_none(item.get("source"))
        source_type = _string_or_none(item.get("type"))
        if source is None or source_type is None:
            continue
        normalized.append(
            DigestSourceBreakdown(
                source=source,
                type=source_type,
                item_count=_non_negative_int_or_default(item.get("item_count"), 0),
                effective_item_count=_non_negative_int_or_default(item.get("effective_item_count"), 0),
            )
        )
    return normalized


def _normalize_topics(value: Sequence[Mapping[str, Any]] | None) -> list[DigestTopTopic]:
    normalized: list[DigestTopTopic] = []
    for item in list_of_mappings_or_empty(value):
        topic = _string_or_none(item.get("topic"))
        topic_scope = _string_or_none(item.get("topic_scope"))
        if topic is None or topic_scope is None:
            continue
        if topic_scope not in {"target_linked", "market_wide"}:
            continue
        normalized.append(
            DigestTopTopic(
                topic=topic,
                topic_scope=topic_scope,
                stance=_string_or_none(item.get("stance")) or "neutral_or_mixed",
                mention_count=_int_or_default(item.get("mention_count"), 0),
                llm_digest=_string_or_none(item.get("llm_digest")),
            )
        )
    return normalized


def _normalize_digest_items(value: Sequence[Mapping[str, Any]] | None) -> list:
    normalized = []
    for idx, item in enumerate(list_of_mappings_or_empty(value), start=1):
        title = _string_or_none(item.get("title"))
        source = _string_or_none(item.get("source"))
        if title is None or source is None:
            continue
        entry_id = _string_or_none(item.get("entry_id")) or f"sentiment-{idx:03d}"
        topic_scope = _string_or_none(item.get("topic_scope"))
        if topic_scope not in {None, "target_linked", "market_wide"}:
            topic_scope = None
        normalized.append(
            build_digest_entry(
                entry_id=entry_id,
                title=title,
                source=source,
                topic=_string_or_none(item.get("topic")),
                topic_scope=topic_scope,
                stance=_string_or_none(item.get("stance")),
                mention_count=_int_or_default(item.get("mention_count"), 0)
                if item.get("mention_count") is not None
                else None,
                summary=_string_or_none(item.get("summary")),
                evidence_refs=item.get("evidence_refs"),
            )
        )
    return normalized


def _topic_lines(topics: list[DigestTopTopic]) -> list[str]:
    lines: list[str] = []
    for topic in topics:
        digest_suffix = f": {topic.llm_digest}" if topic.llm_digest else ""
        lines.append(
            f"- {topic.topic} ({topic.stance}, {topic.mention_count} mentions){digest_suffix}"
        )
    return lines


def _joined_text(*parts: Any) -> str:
    cleaned = [_string_or_none(part) for part in parts]
    return " ".join(part for part in cleaned if part)


def _parse_entry_date(value: Any) -> datetime | None:
    text = _string_or_none(value)
    if text is None:
        return None
    normalized = text.replace("/", "-").split("T")[0]
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _contains_any(text: str, candidates: Sequence[str]) -> bool:
    lowered = text.lower()
    return any(candidate.lower() in lowered for candidate in candidates)


def _research_entry_stance(entry: Mapping[str, Any]) -> str:
    text = _joined_text(
        entry.get("rating"),
        entry.get("rating_action"),
        entry.get("title"),
        entry.get("summary"),
    )
    if _contains_any(text, _NEGATIVE_STANCE_HINTS):
        return "bearish"
    if _contains_any(text, _POSITIVE_STANCE_HINTS):
        return "bullish"
    if _contains_any(text, _NEUTRAL_STANCE_HINTS):
        return "neutral_or_mixed"
    return "neutral_or_mixed"


def _fallback_topic_from_title(target_context: TargetContext, title: str) -> str | None:
    candidate = title
    for token in (
        target_context.display_name,
        target_context.symbol,
        target_context.symbol[-6:],
        target_context.canonical_id,
    ):
        if token:
            candidate = candidate.replace(token, " ")
    candidate = _TARGET_CODE_RE.sub(" ", candidate)
    candidate = _GENERIC_RESEARCH_PREFIX_RE.sub("", candidate)
    segments = [segment.strip() for segment in re.split(r"[：:|｜]", candidate) if segment.strip()]
    if segments:
        candidate = segments[-1]
    candidate = re.sub(r"\b(?:首次覆盖|更新|点评|快评|深度|跟踪|报告|研报)\b", " ", candidate, flags=re.IGNORECASE)
    candidate = re.sub(r"\s+", " ", candidate).strip("-—:： ")
    if not candidate:
        return None
    return candidate[:24].rstrip()


def _research_entry_topic(target_context: TargetContext, entry: Mapping[str, Any]) -> str:
    text = _joined_text(entry.get("title"), entry.get("summary"), entry.get("rating_action"))
    for topic, keywords in _TOPIC_RULES:
        if _contains_any(text, keywords):
            return topic
    fallback = _fallback_topic_from_title(target_context, _string_or_none(entry.get("title")) or "")
    return fallback or "研报观点更新"


def _importance_weight(entry: Mapping[str, Any]) -> float:
    metrics = mapping_or_empty(entry.get("derived_metrics"))
    importance = metrics.get("importance") or metrics.get("monthly_report_count")
    try:
        numeric = float(importance)
    except (TypeError, ValueError):
        return 1.0
    return max(numeric, 1.0)


def _stance_score(stance: str) -> int:
    if stance == "bullish":
        return 1
    if stance == "bearish":
        return -1
    return 0


def _aggregate_topic_stance(items: Sequence[Mapping[str, Any]]) -> str:
    score = sum(_stance_score(str(item.get("stance") or "neutral_or_mixed")) for item in items)
    if score > 0:
        return "bullish"
    if score < 0:
        return "bearish"
    return "neutral_or_mixed"


def _topic_digest(topic: str, items: Sequence[Mapping[str, Any]]) -> str:
    latest = next((item for item in items if _string_or_none(item.get("title"))), None)
    latest_title = _string_or_none((latest or {}).get("title"))
    if latest_title:
        return f"{len(items)} retained research item(s) cluster around {topic}; latest note: {latest_title}."
    return f"{len(items)} retained research item(s) cluster around {topic}."


def _industry_topic(items: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    industry_counter = Counter(
        match.group(1).strip()
        for item in items
        if (summary := _string_or_none(item.get("summary")))
        and (match := _INDUSTRY_RE.search(summary))
        and match.group(1).strip()
    )
    if not industry_counter:
        return None
    industry, mention_count = industry_counter.most_common(1)[0]
    scoped_items = [
        item
        for item in items
        if (summary := _string_or_none(item.get("summary")))
        and (match := _INDUSTRY_RE.search(summary))
        and match.group(1).strip() == industry
    ]
    if not scoped_items:
        return None
    return {
        "topic": f"{industry}板块观点",
        "topic_scope": "market_wide",
        "stance": _aggregate_topic_stance(scoped_items),
        "mention_count": mention_count,
        "llm_digest": f"Retained analyst notes repeatedly reference {industry}, giving a market-wide spillover read for the sector.",
    }


def _coverage_window_from_entries(items: Sequence[Mapping[str, Any]]) -> str | None:
    dates = [parsed for item in items if (parsed := _parse_entry_date(item.get("date"))) is not None]
    if not dates:
        return None
    start = min(dates).date().isoformat()
    end = max(dates).date().isoformat()
    return f"{start} → {end}" if start != end else start


def derive_d11_runtime_payload_from_research_entries(
    target_context: TargetContext,
    *,
    research_entries: Sequence[Mapping[str, Any]] | None,
    linked_d9_event_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    raw_entries = list_of_mappings_or_empty(research_entries)
    normalized_items: list[dict[str, Any]] = []
    source_name = DEFAULT_RESEARCH_SENTIMENT_SOURCE

    for idx, entry in enumerate(raw_entries, start=1):
        title = _string_or_none(entry.get("title"))
        source = _string_or_none(entry.get("source")) or DEFAULT_RESEARCH_SENTIMENT_SOURCE
        if title is None:
            continue
        source_name = source or source_name
        parsed_date = _parse_entry_date(entry.get("date"))
        topic = _research_entry_topic(target_context, entry)
        stance = _research_entry_stance(entry)
        entry_id = _string_or_none(entry.get("report_id")) or f"report-{idx:03d}"
        normalized_items.append(
            {
                "entry_id": f"sent-{entry_id}",
                "title": title,
                "source": source,
                "date": _string_or_none(entry.get("date")),
                "summary": _string_or_none(entry.get("summary")),
                "topic": topic,
                "topic_scope": "target_linked",
                "stance": stance,
                "mention_count": 1,
                "evidence_refs": entry.get("evidence_refs"),
                "derived_metrics": mapping_or_empty(entry.get("derived_metrics")),
                "sort_ts": parsed_date.timestamp() if parsed_date else 0.0,
                "importance_weight": _importance_weight(entry),
            }
        )

    linked_ids = list_of_non_empty_strings_or_empty(linked_d9_event_ids)
    effective_item_count = len(normalized_items)
    source_breakdown = [
        {
            "source": source_name,
            "type": "news",
            "item_count": len(raw_entries),
            "effective_item_count": effective_item_count,
        }
    ]

    base_metrics = {
        "overall_sentiment": None,
        "social_sentiment": None,
        "news_sentiment": None,
        "buzz_level": 0.0,
        "controversy_level": 0.0,
        "confidence": 0.0,
        "effective_item_count": effective_item_count,
        "linked_event_count": len(linked_ids),
    }
    if not normalized_items:
        return {
            "source_breakdown": source_breakdown,
            "top_topics": [],
            "representative_items": [],
            "linked_d9_event_ids": linked_ids,
            "coverage_window": None,
            "derived_metrics": base_metrics,
            "uncertainty_flags": [
                "analyst_research_proxy_only",
                "social_sentiment_unavailable",
                "d9_event_linkage_unavailable",
            ],
            "overview": "No usable retained research items were available to derive a topic-first sentiment digest.",
        }

    topic_buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    bullish_mentions = 0
    bearish_mentions = 0
    neutral_mentions = 0
    weighted_scores = 0.0
    weighted_total = 0.0

    for item in normalized_items:
        topic_buckets[item["topic"]].append(item)
        weighted_scores += _stance_score(item["stance"]) * item["importance_weight"]
        weighted_total += item["importance_weight"]
        if item["stance"] == "bullish":
            bullish_mentions += 1
        elif item["stance"] == "bearish":
            bearish_mentions += 1
        else:
            neutral_mentions += 1

    top_topics = [
        {
            "topic": topic,
            "topic_scope": "target_linked",
            "stance": _aggregate_topic_stance(items),
            "mention_count": len(items),
            "llm_digest": _topic_digest(topic, items),
        }
        for topic, items in topic_buckets.items()
    ]
    market_wide_topic = _industry_topic(normalized_items)
    if market_wide_topic is not None:
        top_topics.append(market_wide_topic)
    top_topics = sorted(
        top_topics,
        key=lambda item: (
            0 if item.get("topic_scope") == "target_linked" else 1,
            -int(item.get("mention_count") or 0),
            str(item.get("topic") or ""),
        ),
    )[:6]

    topic_counts = {item["topic"]: item["mention_count"] for item in top_topics if item.get("topic_scope") == "target_linked"}
    representative_items = []
    for item in sorted(
        normalized_items,
        key=lambda entry: (-entry["sort_ts"], -float(entry["importance_weight"]), entry["title"]),
    )[:5]:
        representative_items.append(
            {
                "entry_id": item["entry_id"],
                "title": item["title"],
                "source": item["source"],
                "topic": item["topic"],
                "topic_scope": item["topic_scope"],
                "stance": item["stance"],
                "mention_count": topic_counts.get(item["topic"], 1),
                "summary": item["summary"],
                "evidence_refs": item.get("evidence_refs"),
            }
        )

    total_mentions = bullish_mentions + bearish_mentions + neutral_mentions
    weighted_sentiment = round(weighted_scores / weighted_total, 4) if weighted_total else None
    controversy_level = (
        round(min(1.0, 1 - abs(bullish_mentions - bearish_mentions) / max(bullish_mentions + bearish_mentions, 1)), 4)
        if bullish_mentions or bearish_mentions
        else 0.0
    )
    confidence = round(min(1.0, effective_item_count / 6) * 0.7 + min(1.0, len(top_topics) / 4) * 0.3, 4)
    coverage_window = _coverage_window_from_entries(normalized_items)

    derived_metrics = {
        **base_metrics,
        "overall_sentiment": weighted_sentiment,
        "news_sentiment": weighted_sentiment,
        "buzz_level": round(min(1.0, total_mentions / 8), 4),
        "controversy_level": controversy_level,
        "confidence": confidence,
        "bullish_topic_share": round(bullish_mentions / total_mentions, 4) if total_mentions else 0.0,
        "bearish_topic_share": round(bearish_mentions / total_mentions, 4) if total_mentions else 0.0,
        "neutral_topic_share": round(neutral_mentions / total_mentions, 4) if total_mentions else 0.0,
        "target_linked_topic_count": sum(1 for item in top_topics if item["topic_scope"] == "target_linked"),
        "market_wide_topic_count": sum(1 for item in top_topics if item["topic_scope"] == "market_wide"),
        "linked_event_count": len(linked_ids),
    }
    uncertainty_flags = ["analyst_research_proxy_only", "social_sentiment_unavailable"]
    if not linked_ids:
        uncertainty_flags.append("d9_event_linkage_unavailable")

    return {
        "source_breakdown": source_breakdown,
        "top_topics": top_topics,
        "representative_items": representative_items,
        "linked_d9_event_ids": linked_ids,
        "coverage_window": coverage_window,
        "derived_metrics": derived_metrics,
        "uncertainty_flags": uncertainty_flags,
        "overview": (
            f"Derived topic-first sentiment coverage from {effective_item_count}/{len(raw_entries)} retained research item(s)"
            + (f" across {coverage_window}." if coverage_window else ".")
        ),
    }


def build_d11(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
    source_breakdown: Sequence[Mapping[str, Any]] | None = None,
    top_topics: Sequence[Mapping[str, Any]] | None = None,
    representative_items: Sequence[Mapping[str, Any]] | None = None,
    linked_d9_event_ids: Sequence[str] | None = None,
    coverage_window: str | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    uncertainty_flags: Sequence[str] | None = None,
    overview: str | None = None,
) -> tuple[Path, DigestDimensionSidecar]:
    normalized_breakdown = _normalize_source_breakdown(source_breakdown)
    normalized_topics = _normalize_topics(top_topics)
    normalized_items = _normalize_digest_items(representative_items)
    linked_event_ids = list_of_non_empty_strings_or_empty(linked_d9_event_ids)
    has_effective_source_coverage = any(item.effective_item_count > 0 for item in normalized_breakdown)

    if normalized_breakdown and not has_effective_source_coverage:
        normalized_topics = []
        normalized_items = []

    if normalized_breakdown:
        has_usable_sentiment_coverage = has_effective_source_coverage
    else:
        has_usable_sentiment_coverage = bool(normalized_topics or normalized_items)

    coverage_status = (
        CoverageStatus.AVAILABLE
        if has_usable_sentiment_coverage
        else CoverageStatus.SOURCE_GAP
    )
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["sentiment digest route did not return usable coverage"]

    top_level_metrics = mapping_or_empty(derived_metrics)
    top_level_metrics.setdefault("topic_count", len(normalized_topics))

    source_providers = [item.source for item in normalized_breakdown]
    sidecar = build_digest_sidecar(
        dimension_id="D11",
        artifact_slug="sentiment_digest",
        title="Sentiment Digest",
        digest_filename=CANONICAL_DIGEST_FILENAME,
        sidecar_filename=CANONICAL_SIDECAR_FILENAME,
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=source_providers,
        entries=normalized_items,
        source_breakdown=normalized_breakdown,
        top_topics=normalized_topics,
        linked_d9_event_ids=linked_event_ids,
        coverage_window=coverage_window,
        derived_metrics=top_level_metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
    )

    target_linked_topics = [topic for topic in normalized_topics if topic.topic_scope == "target_linked"]
    market_wide_topics = [topic for topic in normalized_topics if topic.topic_scope == "market_wide"]
    bullish_topics = [topic for topic in normalized_topics if topic.stance == "bullish"]
    bearish_topics = [topic for topic in normalized_topics if topic.stance == "bearish"]

    source_lines = [
        f"- {item.source} ({item.type}): {item.effective_item_count}/{item.item_count} effective items"
        for item in normalized_breakdown
    ]
    representative_lines: list[str] = []
    for entry in sidecar.entries:
        representative_lines.extend(render_digest_entry_markdown(entry))
        representative_lines.append("")
    if representative_lines:
        representative_lines.pop()

    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        as_of=as_of,
        overview=overview
        or (
            f"Coverage window: {coverage_window}. Topic-first digest retains source coverage and LLM-ready topic summaries."
            if coverage_window
            else "Topic-first digest retains source coverage and LLM-ready topic summaries."
        ),
        sections=[
            ("Target-linked topics", _topic_lines(target_linked_topics)),
            ("Market-wide topics", _topic_lines(market_wide_topics)),
            ("Source coverage / source breakdown", source_lines),
            ("Bullish narrative", _topic_lines(bullish_topics)),
            ("Bearish narrative", _topic_lines(bearish_topics)),
            ("Representative items", representative_lines),
            (
                "Linked D9 events",
                [f"- {event_id}" for event_id in linked_event_ids],
            ),
        ],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)

    return digest_path, sidecar
