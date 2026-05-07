from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from pydantic import Field

from finance_data_collector.dimensions.base import (
    ArtifactSource,
    DigestSidecarEntry,
    DigestSidecarMetadata,
    DigestSourceBreakdown,
    DigestTopTopic,
    build_digest_entry,
    digest_artifact_naming,
    list_of_mappings_or_empty,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
    merge_provider_ids,
    render_digest_entry_markdown,
    retain_sources,
    write_digest_markdown,
    write_digest_sidecar,
)
from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
from finance_data_collector.enums import CoverageStatus, RuntimeMode
from finance_data_collector.models.common import ContractModel, ProviderAttempt
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import FallbackContext
from finance_data_collector.providers.jin10 import clean_jin10_text
from finance_data_collector.runtime.support.governance import _attempt
from finance_data_collector.runtime.support.http import _http_post_json, _mx_api_key

CANONICAL_DIGEST_FILENAME = "D9_news_events.md"
CANONICAL_SIDECAR_FILENAME = "D9_news_events_index.json"
_D9_DIGEST_TITLE = "News / Announcements / Events Digest"
_NEWS_SEARCH_URL = "https://mkapi2.dfcfs.com/finskillshub/api/claw/news-search"


class D9NewsDigestSidecar(ContractModel):
    metadata: DigestSidecarMetadata
    coverage_status: CoverageStatus
    runtime_mode: RuntimeMode | None = None
    runtime_state: str | None = None
    message: str | None = None
    source_providers: list[str] = Field(default_factory=list)
    fixture_source_providers: list[str] = Field(default_factory=list)
    attempted_providers: list[str] = Field(default_factory=list)
    provider_attempts: list[ProviderAttempt] = Field(default_factory=list)
    missing_reasons: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    fallback: FallbackContext | None = None
    sources: list[ArtifactSource] = Field(default_factory=list)
    entries: list[DigestSidecarEntry] = Field(default_factory=list)
    source_breakdown: list[DigestSourceBreakdown] = Field(default_factory=list)
    top_topics: list[DigestTopTopic] = Field(default_factory=list)
    linked_d9_event_ids: list[str] = Field(default_factory=list)
    coverage_window: dict[str, str] | None = None
    derived_metrics: dict[str, Any] = Field(default_factory=dict)


def _string_or_none(value: Any) -> str | None:
    return clean_jin10_text(value)


def _sanitize_summary_text(value: Any) -> str | None:
    text = _string_or_none(value)
    if text is None:
        return None
    text = unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return None
    if len(text) > 240:
        text = text[:240].rstrip("，,;；。.!? ") + "..."
    return text


def _parse_date_text(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(f"{value}T00:00:00+08:00")
    except ValueError:
        return None


def _derive_default_coverage_window(*, as_of: datetime | None) -> dict[str, str]:
    effective_as_of = as_of or datetime.now(timezone.utc)
    end = effective_as_of.date()
    start = (effective_as_of - timedelta(days=7)).date()
    return {"start": start.isoformat(), "end": end.isoformat()}


def _derive_entry_coverage_window(entries: Sequence[DigestSidecarEntry]) -> dict[str, str] | None:
    dates = sorted(entry.date for entry in entries if entry.date)
    if not dates:
        return None
    return {"start": dates[0], "end": dates[-1]}


def _normalize_coverage_window(
    value: Mapping[str, Any] | None,
    *,
    normalized_entries: Sequence[DigestSidecarEntry],
    as_of: datetime | None,
) -> dict[str, str] | None:
    payload = mapping_or_empty(value)
    start = _string_or_none(payload.get("start"))
    end = _string_or_none(payload.get("end"))
    if start and end:
        return {"start": start, "end": end}
    return _derive_entry_coverage_window(normalized_entries) or _derive_default_coverage_window(as_of=as_of)


def _filter_entries_to_coverage_window(
    entries: Sequence[DigestSidecarEntry],
    *,
    coverage_window: Mapping[str, Any] | None,
) -> list[DigestSidecarEntry]:
    payload = mapping_or_empty(coverage_window)
    start = _parse_date_text(_string_or_none(payload.get("start")))
    end = _parse_date_text(_string_or_none(payload.get("end")))
    if start is None or end is None:
        return list(entries)
    retained: list[DigestSidecarEntry] = []
    for entry in entries:
        entry_dt = _parse_date_text(entry.event_time or entry.date)
        if entry_dt is None:
            retained.append(entry)
            continue
        if start <= entry_dt <= end + timedelta(days=1):
            retained.append(entry)
    return retained


def _normalize_entry(item: Mapping[str, Any], *, fallback_index: int) -> DigestSidecarEntry | None:
    title = _string_or_none(item.get("title"))
    source = _string_or_none(item.get("source"))
    if title is None or source is None:
        return None
    entry_id = _string_or_none(item.get("entry_id")) or _string_or_none(item.get("event_id")) or f"d9-entry-{fallback_index}"
    event_type = _string_or_none(item.get("event_type")) or _string_or_none(item.get("informationType"))
    topic = _string_or_none(item.get("topic")) or event_type
    topic_scope = _string_or_none(item.get("topic_scope")) or "target_linked"
    return build_digest_entry(
        entry_id=entry_id,
        title=title,
        source=source,
        md_anchor=_string_or_none(item.get("md_anchor")),
        date=_string_or_none(item.get("date")),
        event_time=_string_or_none(item.get("event_time")),
        event_type=event_type,
        summary=_sanitize_summary_text(item.get("summary")),
        evidence_refs=list_of_non_empty_strings_or_empty(item.get("evidence_refs")),
        topic=topic,
        topic_scope=topic_scope,
        derived_metrics=mapping_or_empty(item.get("derived_metrics")),
    )


def _normalize_entries(entries: Sequence[Mapping[str, Any]] | None) -> tuple[list[DigestSidecarEntry], int]:
    raw_entries = list_of_mappings_or_empty(entries)
    normalized: list[DigestSidecarEntry] = []
    for index, item in enumerate(raw_entries, start=1):
        entry = _normalize_entry(item, fallback_index=index)
        if entry is not None:
            normalized.append(entry)
    return normalized, len(raw_entries)


def _derive_source_breakdown(entries: Sequence[DigestSidecarEntry]) -> list[DigestSourceBreakdown]:
    counts = Counter(entry.source for entry in entries)
    return [
        DigestSourceBreakdown(source=source, type="news_event", item_count=count, effective_item_count=count)
        for source, count in counts.items()
    ]


def _derive_top_topics(entries: Sequence[DigestSidecarEntry]) -> list[DigestTopTopic]:
    counts: Counter[tuple[str, str]] = Counter()
    for entry in entries:
        if entry.topic:
            counts[(entry.topic, entry.topic_scope or "target_linked")] += 1
    return [
        DigestTopTopic(topic=topic, topic_scope=scope, mention_count=count)
        for (topic, scope), count in counts.most_common(5)
    ]


def _build_sidecar(
    *,
    target_context: TargetContext,
    run_id: str,
    as_of: datetime | None,
    coverage_status: CoverageStatus,
    source_providers: Sequence[str],
    entries: Sequence[DigestSidecarEntry],
    source_breakdown: Sequence[DigestSourceBreakdown],
    top_topics: Sequence[DigestTopTopic],
    linked_d9_event_ids: Sequence[str],
    coverage_window: Mapping[str, str] | None,
    derived_metrics: Mapping[str, Any],
    missing_reasons: Sequence[str],
    uncertainty_flags: Sequence[str],
) -> D9NewsDigestSidecar:
    naming = digest_artifact_naming("D9", artifact_slug="news_events", digest_filename=CANONICAL_DIGEST_FILENAME, sidecar_filename=CANONICAL_SIDECAR_FILENAME)
    return D9NewsDigestSidecar(
        metadata=DigestSidecarMetadata(
            artifact_id=naming.artifact_id,
            dimension_id="D9",
            title=_D9_DIGEST_TITLE,
            path=naming.sidecar.path,
            ref=naming.sidecar.ref,
            digest_ref=naming.digest.ref,
            run_id=run_id,
            generated_at=datetime.now(timezone.utc),
            as_of=as_of,
            target_context=target_context,
        ),
        coverage_status=coverage_status,
        source_providers=list(source_providers),
        sources=retain_sources(source_providers),
        entries=list(entries),
        source_breakdown=list(source_breakdown),
        top_topics=list(top_topics),
        linked_d9_event_ids=list(linked_d9_event_ids),
        coverage_window=dict(coverage_window) if coverage_window else None,
        derived_metrics=dict(derived_metrics),
        missing_reasons=list(missing_reasons),
        uncertainty_flags=list(uncertainty_flags),
    )


def build_d9(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
    entries: Sequence[Mapping[str, Any]] | None = None,
    coverage_window: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    overview: str | None = None,
) -> tuple[Path, D9NewsDigestSidecar]:
    normalized_entries, raw_count = _normalize_entries(entries)
    normalized_coverage_window = _normalize_coverage_window(
        coverage_window,
        normalized_entries=normalized_entries,
        as_of=as_of,
    )
    normalized_entries = _filter_entries_to_coverage_window(
        normalized_entries,
        coverage_window=normalized_coverage_window,
    )
    derived_payload = mapping_or_empty(derived_metrics)

    source_breakdown = _derive_source_breakdown(normalized_entries)
    top_topics = _derive_top_topics(normalized_entries)
    linked_d9_event_ids = [entry.entry_id for entry in normalized_entries]
    retained_provider_ids = merge_provider_ids([item.get("provider_id") for item in list_of_mappings_or_empty(entries)], derived_payload.get("source_providers"))

    retained_count = len(normalized_entries)
    missing_reasons: list[str] = []
    uncertainty_flags: list[str] = []
    if retained_count == 0:
        coverage_status = CoverageStatus.SOURCE_GAP
        missing_reasons = ["news/event digest route did not return usable retained entries"]
    elif retained_count < raw_count:
        coverage_status = CoverageStatus.PARTIAL
        missing_reasons = [f"filtered_entries:{raw_count - retained_count}"]
        uncertainty_flags = ["digest_filtered_invalid_entries"]
    else:
        coverage_status = CoverageStatus.AVAILABLE

    normalized_metrics = {
        **derived_payload,
        "raw_entry_count": raw_count,
        "retained_entry_count": retained_count,
        "digest_first_surface": True,
        "freshness_basis": derived_payload.get("freshness_basis", "digest-window"),
        "stale_rule": derived_payload.get("stale_rule", "downgrade_when_digest_window_is_outside_query_scope"),
    }

    sidecar = _build_sidecar(
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=retained_provider_ids,
        entries=normalized_entries,
        source_breakdown=source_breakdown,
        top_topics=top_topics,
        linked_d9_event_ids=linked_d9_event_ids,
        coverage_window=normalized_coverage_window,
        derived_metrics=normalized_metrics,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
    )

    overview_text = overview or (missing_reasons[0] if coverage_status is CoverageStatus.SOURCE_GAP else f"Retained {retained_count} news/event item(s) with digest-first markdown output and sidecar indexing.")
    coverage_lines = [f"{normalized_coverage_window['start']} → {normalized_coverage_window['end']}"] if normalized_coverage_window else ["- Coverage window unavailable."]
    source_lines = [f"- {item.source}: {item.item_count} raw / {item.effective_item_count} retained ({item.type})" for item in source_breakdown] or ["- No retained source breakdown."]
    retained_lines: list[str] = []
    for entry in normalized_entries:
        retained_lines.extend(render_digest_entry_markdown(entry))
        retained_lines.append("")
    if not retained_lines:
        retained_lines = ["- No retained items."]

    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        as_of=as_of,
        overview=overview_text,
        sections=[("Coverage window", coverage_lines), ("Source breakdown", source_lines), ("Retained events", retained_lines)],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar, exclude_none=True)
    return digest_path, sidecar


def _event_type(value: str | None) -> str | None:
    if value is None:
        return None
    mapping = {
        "INV_NEWS": "news",
        "INV_NOTICE": "announcement",
    }
    return mapping.get(value, value.lower())


def _news_search_queries(target_context: TargetContext) -> list[str]:
    display_name = target_context.display_name
    symbol = _string_or_none(target_context.symbol) or ""
    numeric_symbol = re.sub(r"\D", "", symbol)
    queries = [
        f"{display_name} {symbol} 最新 公告 新闻",
        f"{display_name} {numeric_symbol} 公告",
        f"{display_name} {numeric_symbol} 重大事项 新闻",
    ]
    deduped: list[str] = []
    for query in queries:
        cleaned = re.sub(r"\s+", " ", query).strip()
        if cleaned and cleaned not in deduped:
            deduped.append(cleaned)
    return deduped


def _dedupe_live_entries(entries: Sequence[Mapping[str, Any]], *, limit: int = 12) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    seen: set[tuple[str | None, str | None, str | None]] = set()
    for item in entries:
        record = dict(item)
        key = (
            _string_or_none(record.get("entry_id")) or _string_or_none(record.get("title")),
            _string_or_none(record.get("title")),
            _string_or_none(record.get("date")),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(record)
        if len(deduped) >= limit:
            break
    return deduped


def _news_search_entries_for_query(target_context: TargetContext, query: str) -> list[dict[str, Any]]:
    api_key = _mx_api_key()
    if api_key is None:
        return []
    payload = _http_post_json(
        _NEWS_SEARCH_URL,
        headers={"Content-Type": "application/json", "apikey": api_key},
        payload={"query": query},
        timeout=30.0,
    )
    rows = ((((payload or {}).get("data") or {}).get("data") or {}).get("llmSearchResponse") or {}).get("data") or []
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(rows[:12], start=1):
        if not isinstance(item, dict):
            continue
        normalized.append(
            {
                "entry_id": item.get("code") or f"d9-live-{index:03d}",
                "title": _string_or_none(item.get("title")),
                "source": _string_or_none(item.get("source")) or "mx-search",
                "date": _string_or_none(item.get("date", ""))[:10],
                "event_time": _string_or_none(item.get("date")),
                "event_type": _event_type(_string_or_none(item.get("informationType"))),
                "summary": _sanitize_summary_text(item.get("content")),
                "evidence_refs": [item.get("jumpUrl")] if item.get("jumpUrl") else [],
                "informationType": item.get("informationType"),
                "provider_id": "mx-data",
            }
        )
    return normalized


def _news_search_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    aggregated: list[dict[str, Any]] = []
    for query in _news_search_queries(target_context):
        aggregated.extend(_news_search_entries_for_query(target_context, query))
    return _dedupe_live_entries(aggregated)


def _public_stock_news_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    from finance_data_collector.runtime.support.parse import _akshare_module, _numeric_code

    ak = _akshare_module()
    frame = ak.stock_news_em(symbol=_numeric_code(target_context.symbol))
    if frame.empty:
        return []
    normalized: list[dict[str, Any]] = []
    for index, row in enumerate(frame.head(12).to_dict(orient="records"), start=1):
        title = _string_or_none(row.get("新闻标题"))
        published_at = _string_or_none(row.get("发布时间"))
        source = _string_or_none(row.get("文章来源")) or "Eastmoney news"
        if title is None or published_at is None:
            continue
        normalized.append(
            {
                "entry_id": f"d9-aknews-{index:03d}",
                "title": title,
                "source": source,
                "date": published_at[:10],
                "event_time": published_at,
                "event_type": "news",
                "summary": _sanitize_summary_text(row.get("新闻内容")),
                "evidence_refs": [row.get("新闻链接")] if row.get("新闻链接") else [],
                "provider_id": "akshare",
            }
        )
    return normalized


def _notice_search_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    from datetime import date

    from finance_data_collector.runtime.support.parse import _akshare_module, _numeric_code

    ak = _akshare_module()
    fetcher = getattr(ak, "stock_individual_notice_report", None)
    if fetcher is None:
        return []
    end_date = date.today()
    begin_date = end_date - timedelta(days=45)
    frame = fetcher(
        security=_numeric_code(target_context.symbol),
        symbol="全部",
        begin_date=begin_date.strftime("%Y%m%d"),
        end_date=end_date.strftime("%Y%m%d"),
    )
    if frame.empty:
        return []
    rows = frame.head(12).to_dict(orient="records")
    normalized: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        title = _string_or_none(row.get("公告标题"))
        notice_date = _string_or_none(row.get("公告日期"))
        if title is None or notice_date is None:
            continue
        notice_type = _string_or_none(row.get("公告类型"))
        normalized.append(
            {
                "entry_id": _string_or_none(row.get("公告编码")) or f"d9-notice-{index:03d}",
                "title": title,
                "source": "CNInfo notice",
                "date": notice_date[:10],
                "event_time": notice_date,
                "event_type": "announcement",
                "summary": _sanitize_summary_text(notice_type or title),
                "evidence_refs": [row.get("网址")] if row.get("网址") else [],
                "provider_id": "akshare",
            }
        )
    return normalized


def _public_backup_entries(target_context: TargetContext) -> list[dict[str, Any]]:
    return _dedupe_live_entries([*_public_stock_news_entries(target_context), *_notice_search_entries(target_context)])


def fetch_a_share_d9_payload(target_context: TargetContext) -> tuple[list[dict[str, Any]], dict[str, str], list[Any], list[str]]:
    search_entries, search_attempt = _attempt(
        "mx-data",
        lambda: _news_search_entries(target_context),
        detail="mx-search multi-query news digest route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d9_news_search_entries",
    )
    public_backup_entries, public_backup_attempt = _attempt(
        "akshare",
        lambda: _public_backup_entries(target_context),
        detail="AKShare public news/notice backup route executed",
        memory_scope=target_context.canonical_id,
        route="_fetch_d9_public_backup_entries",
    )
    entries = _dedupe_live_entries([*list_of_mappings_or_empty(search_entries), *list_of_mappings_or_empty(public_backup_entries)])
    coverage_window = _derive_default_coverage_window(as_of=datetime.now(timezone.utc))
    source_providers = merge_provider_ids(
        ["mx-data"] if list_of_mappings_or_empty(search_entries) else [],
        ["akshare"] if list_of_mappings_or_empty(public_backup_entries) else [],
    )
    return entries or [], coverage_window, [search_attempt, public_backup_attempt], source_providers


def execute_d9_owner(context) -> DimensionOwnerResult:
    entries, coverage_window, attempts, source_providers = fetch_a_share_d9_payload(context.target_context)
    _, sidecar = build_d9(
        context.target_context,
        run_id=context.run_id,
        output_dir=context.output_dir,
        as_of=context.as_of,
        entries=entries,
        coverage_window=coverage_window,
        derived_metrics={"source_providers": source_providers},
    )
    return DimensionOwnerResult(
        artifact=sidecar,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(source_providers),
            provider_attempts=list(attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
