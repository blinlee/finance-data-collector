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
    markdown_anchor,
    render_digest_entry_markdown,
    write_digest_markdown,
    write_digest_sidecar,
)
from finance_data_collector.enums import AssetType, CoverageStatus
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.jin10 import clean_jin10_text


CANONICAL_DIGEST_FILENAME = "D10_research_digest.md"
CANONICAL_SIDECAR_FILENAME = "D10_research_index.json"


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


def _build_not_applicable_digest(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None,
) -> tuple[Path, DigestDimensionSidecar]:
    sidecar = build_digest_sidecar(
        dimension_id="D10",
        artifact_slug="research_digest",
        title="Research / Rating / Forecast Digest",
        digest_filename=CANONICAL_DIGEST_FILENAME,
        sidecar_filename=CANONICAL_SIDECAR_FILENAME,
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        entries=[],
        derived_metrics={"report_count": 0},
        missing_reasons=["research/rating digest is not a P1 artifact for this target class"],
    )
    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        as_of=as_of,
        overview="Research / rating digest is intentionally not applicable for this target class in P1.",
        sections=[("Coverage status", ["- Not applicable for this target class."])],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)
    return digest_path, sidecar


def build_d10(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None = None,
    entries: Sequence[Mapping[str, Any]] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    overview: str | None = None,
    attempted_providers: Sequence[str] | None = None,
) -> tuple[Path, DigestDimensionSidecar]:
    if target_context.asset_type is AssetType.INDEX:
        return _build_not_applicable_digest(
            target_context,
            run_id=run_id,
            output_dir=output_dir,
            as_of=as_of,
        )

    normalized_entries = []
    for idx, item in enumerate(list_of_mappings_or_empty(entries), start=1):
        title = _string_or_none(item.get("title"))
        source = _string_or_none(item.get("source"))
        institution = _string_or_none(item.get("institution"))
        rating = _string_or_none(item.get("rating"))
        if title is None or source is None or institution is None or rating is None:
            continue
        report_id = _string_or_none(item.get("report_id")) or f"report-{idx:03d}"
        normalized_entries.append(
            build_digest_entry(
                entry_id=report_id,
                title=title,
                source=source,
                md_anchor=markdown_anchor(report_id, fallback=report_id),
                date=_string_or_none(item.get("date")),
                institution=institution,
                rating=rating,
                rating_action=_string_or_none(item.get("rating_action")),
                summary=_string_or_none(item.get("summary")),
                evidence_refs=item.get("evidence_refs"),
                derived_metrics=item.get("derived_metrics"),
                reserve_metric_keys=["importance"],
            )
        )

    coverage_status = CoverageStatus.AVAILABLE if normalized_entries else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["research/rating digest route did not return usable items"]

    top_level_metrics = mapping_or_empty(derived_metrics)
    top_level_metrics.setdefault("report_count", len(normalized_entries))

    sidecar = build_digest_sidecar(
        dimension_id="D10",
        artifact_slug="research_digest",
        title="Research / Rating / Forecast Digest",
        digest_filename=CANONICAL_DIGEST_FILENAME,
        sidecar_filename=CANONICAL_SIDECAR_FILENAME,
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=coverage_status,
        source_providers=merge_provider_ids(_entry_source_providers(normalized_entries), attempted_providers),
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
            f"Retained {len(normalized_entries)} research/rating item(s) with evidence refs for drill-down."
            if normalized_entries
            else "No usable research/rating items were retained for this run."
        ),
        sections=[("Retained reports", retained_item_lines)],
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)

    return digest_path, sidecar
