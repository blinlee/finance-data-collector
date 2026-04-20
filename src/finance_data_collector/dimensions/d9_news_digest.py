from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from finance_data_collector.dimensions.base import (
    DigestDimensionSidecar,
    build_digest_entry,
    build_digest_sidecar,
    list_of_mappings_or_empty,
    mapping_or_empty,
    merge_provider_ids,
    render_digest_entry_markdown,
    write_digest_markdown,
    write_digest_sidecar,
)
from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.jin10 import clean_jin10_text


def _string_or_none(value: Any) -> str | None:
    return clean_jin10_text(value)


def _entry_source_providers(entries: Sequence[Any] | None) -> list[str]:
    providers: list[str] = []
    seen: set[str] = set()
    for item in entries or ():
        provider_id = None
        if isinstance(item, Mapping):
            provider_id = _string_or_none(item.get("provider_id")) or _string_or_none(item.get("source"))
        else:
            provider_id = _string_or_none(getattr(item, "source", None))
        if provider_id is None or provider_id in seen:
            continue
        seen.add(provider_id)
        providers.append(provider_id)
    return providers


def build_d9(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
    entries: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    overview: str | None = None,
) -> tuple[Path, DigestDimensionSidecar]:
    normalized_entries = []
    for idx, item in enumerate(list_of_mappings_or_empty(entries), start=1):
        title = _string_or_none(item.get("title"))
        source = _string_or_none(item.get("source"))
        if title is None or source is None:
            continue
        entry_id = _string_or_none(item.get("event_id")) or f"event-{idx:03d}"
        normalized_entries.append(
            build_digest_entry(
                entry_id=entry_id,
                title=title,
                source=source,
                date=_string_or_none(item.get("date")),
                event_type=_string_or_none(item.get("event_type")),
                summary=_string_or_none(item.get("summary")),
                evidence_refs=item.get("evidence_refs"),
                derived_metrics=item.get("derived_metrics"),
                reserve_metric_keys=["importance"],
            )
        )

    coverage_status = CoverageStatus.AVAILABLE if normalized_entries else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["news/event digest route did not return usable items"]

    top_level_metrics = mapping_or_empty(derived_metrics)
    top_level_metrics.setdefault("headline_count", len(normalized_entries))

    sidecar = build_digest_sidecar(
        dimension_id="D9",
        artifact_slug="news_events",
        title="News / Announcements / Events Digest",
        digest_filename="D9_news_events.md",
        sidecar_filename="D9_news_events_index.json",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(_entry_source_providers(normalized_entries)),
        entries=normalized_entries,
        derived_metrics=top_level_metrics,
        missing_reasons=missing_reasons,
    )

    retained_item_lines: list[str] = []
    for entry in sidecar.entries:
        retained_item_lines.extend(render_digest_entry_markdown(entry))
        retained_item_lines.append("")
    if retained_item_lines:
        retained_item_lines.pop()

    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        as_of=as_of,
        overview=overview or (
            f"Retained {len(normalized_entries)} news/event item(s) with evidence refs for drill-down."
            if normalized_entries
            else "No usable news/event items were retained for this run."
        ),
        sections=[("Retained items", retained_item_lines)],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)

    return digest_path, sidecar
