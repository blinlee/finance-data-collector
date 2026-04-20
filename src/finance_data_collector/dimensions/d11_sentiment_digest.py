from __future__ import annotations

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
