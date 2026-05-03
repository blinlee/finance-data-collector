from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from pydantic import Field, field_validator, model_validator

from finance_data_collector.dimensions.base import (
    ArtifactSource,
    DigestSidecarMetadata,
    DigestSourceBreakdown,
    DigestTopTopic,
    ensure_derived_metrics_reserve,
    list_of_mappings_or_empty,
    list_of_non_empty_strings_or_empty,
    mapping_or_empty,
    markdown_anchor,
    merge_provider_ids,
    retain_sources,
    write_digest_markdown,
    write_digest_sidecar,
    digest_artifact_naming,
)
from finance_data_collector.enums import AssetType, CoverageStatus, RuntimeMode
from finance_data_collector.models.common import ContractModel, ProviderAttempt
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import FallbackContext
from finance_data_collector.providers.governance import provider_governance_details
from finance_data_collector.providers.jin10 import clean_jin10_text

if TYPE_CHECKING:
    from finance_data_collector.runtime.live_fetch import D10RuntimePayload


CANONICAL_DIGEST_FILENAME = "D10_research_digest.md"
CANONICAL_SIDECAR_FILENAME = "D10_research_index.json"
_D10_DERIVED_KEYS = ["importance"]


class D10SidecarEntry(ContractModel):
    entry_id: str
    title: str
    source: str
    md_anchor: str
    date: str | None = None
    institution: str | None = None
    rating: str | None = None
    rating_action: str | None = None
    summary: str | None = None
    evidence_refs: list[str] = Field(default_factory=list)
    target_price: float | None = None
    eps_fy1: float | None = None
    eps_fy2: float | None = None
    forecast_revision_direction: str | None = None
    derived_metrics: dict[str, Any] = Field(default_factory=dict)

    @field_validator("entry_id", "title", "source")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("D10 sidecar entry fields must not be blank")
        return value

    @field_validator("md_anchor")
    @classmethod
    def validate_anchor(cls, value: str) -> str:
        if not value or not value.startswith("#"):
            raise ValueError("D10 md_anchor must be a markdown/hash anchor")
        return value


class D10ResearchDigestSidecar(ContractModel):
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
    entries: list[D10SidecarEntry] = Field(default_factory=list)
    source_breakdown: list[DigestSourceBreakdown] = Field(default_factory=list)
    top_topics: list[DigestTopTopic] = Field(default_factory=list)
    linked_d9_event_ids: list[str] = Field(default_factory=list)
    coverage_window: dict[str, str] | None = None
    derived_metrics: dict[str, Any] = Field(default_factory=dict)
    fallback_used: bool = False
    provider_governance: dict[str, dict[str, Any]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_alignment(self) -> "D10ResearchDigestSidecar":
        if self.metadata.dimension_id != "D10":
            raise ValueError("D10 sidecar metadata must align to dimension D10")
        return self


def _string_or_none(value: Any) -> str | None:
    return clean_jin10_text(value)


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _entry_source_providers(entries: Sequence[Any] | None) -> list[str]:
    providers: list[str] = []
    seen: set[str] = set()
    for item in entries or ():
        if not isinstance(item, Mapping):
            continue
        provider_id = _string_or_none(item.get("provider_id"))
        if provider_id is None or provider_id in seen:
            continue
        seen.add(provider_id)
        providers.append(provider_id)
    return providers


def _normalize_source_breakdown(value: Any) -> list[DigestSourceBreakdown]:
    normalized: list[DigestSourceBreakdown] = []
    for item in list_of_mappings_or_empty(value):
        source = _string_or_none(item.get("source"))
        entry_type = _string_or_none(item.get("type"))
        if source is None or entry_type is None:
            continue
        normalized.append(
            DigestSourceBreakdown(
                source=source,
                type=entry_type,
                item_count=max(int(item.get("item_count") or 0), 0),
                effective_item_count=max(int(item.get("effective_item_count") or 0), 0),
            )
        )
    return normalized


def _normalize_top_topics(value: Any) -> list[DigestTopTopic]:
    normalized: list[DigestTopTopic] = []
    for item in list_of_mappings_or_empty(value):
        topic = _string_or_none(item.get("topic"))
        topic_scope = _string_or_none(item.get("topic_scope"))
        if topic is None or topic_scope is None:
            continue
        normalized.append(
            DigestTopTopic(
                topic=topic,
                topic_scope=topic_scope,
                stance=_string_or_none(item.get("stance")) or "neutral_or_mixed",
                mention_count=max(int(item.get("mention_count") or 0), 0),
                llm_digest=_string_or_none(item.get("llm_digest")),
            )
        )
    return normalized


def _derive_source_breakdown(entries: Sequence[D10SidecarEntry]) -> list[DigestSourceBreakdown]:
    counts: dict[str, int] = {}
    for entry in entries:
        counts[entry.source] = counts.get(entry.source, 0) + 1
    return [
        DigestSourceBreakdown(
            source=source,
            type="research_report",
            item_count=count,
            effective_item_count=count,
        )
        for source, count in counts.items()
    ]


def _derive_coverage_window(entries: Sequence[D10SidecarEntry]) -> dict[str, str] | None:
    dates = sorted(entry.date for entry in entries if entry.date)
    if not dates:
        return None
    return {"start": dates[0], "end": dates[-1]}


def _dedupe_md_anchors(entries: Sequence[D10SidecarEntry]) -> list[D10SidecarEntry]:
    normalized_entries: list[D10SidecarEntry] = []
    seen: dict[str, int] = {}

    for entry in entries:
        base_anchor = markdown_anchor(entry.md_anchor.lstrip("#"), fallback=entry.entry_id)
        occurrence = seen.get(base_anchor, 0) + 1
        seen[base_anchor] = occurrence
        unique_anchor = base_anchor if occurrence == 1 else f"{base_anchor}-{occurrence}"
        normalized_entries.append(entry.model_copy(update={"md_anchor": unique_anchor}))

    return normalized_entries


def _normalize_coverage_window(
    value: Any,
    *,
    normalized_entries: Sequence[D10SidecarEntry],
) -> dict[str, str] | None:
    payload = mapping_or_empty(value)
    start = _string_or_none(payload.get("start"))
    end = _string_or_none(payload.get("end"))
    if start and end:
        return {"start": start, "end": end}
    return _derive_coverage_window(normalized_entries)


def _render_research_entry_markdown(entry: D10SidecarEntry) -> list[str]:
    anchor_id = entry.md_anchor.lstrip("#")
    lines = [f'<a id="{anchor_id}"></a>', f"### {entry.title}"]

    if entry.summary:
        lines.extend(["", entry.summary])

    details: list[str] = []
    if entry.date:
        details.append(f"Date: {entry.date}")
    if entry.institution:
        details.append(f"Institution: {entry.institution}")
    if entry.rating:
        details.append(f"Rating: {entry.rating}")
    if entry.rating_action:
        details.append(f"Rating action: {entry.rating_action}")
    if entry.target_price is not None:
        details.append(f"Target price: {entry.target_price}")
    if entry.eps_fy1 is not None:
        details.append(f"EPS FY1: {entry.eps_fy1}")
    if entry.eps_fy2 is not None:
        details.append(f"EPS FY2: {entry.eps_fy2}")
    if entry.forecast_revision_direction:
        details.append(f"Forecast revision: {entry.forecast_revision_direction}")
    if entry.evidence_refs:
        details.append(f"Evidence refs: {', '.join(entry.evidence_refs)}")

    if details:
        lines.append("")
        lines.extend(f"- {detail}" for detail in details)

    return lines


def _build_not_applicable_digest(
    target_context: TargetContext,
    *,
    run_id: str,
    output_dir: Path | str,
    as_of: datetime | None,
) -> tuple[Path, D10ResearchDigestSidecar]:
    naming = digest_artifact_naming(
        "D10",
        artifact_slug="research_digest",
        digest_filename=CANONICAL_DIGEST_FILENAME,
        sidecar_filename=CANONICAL_SIDECAR_FILENAME,
    )
    sidecar = D10ResearchDigestSidecar(
        metadata=DigestSidecarMetadata(
            artifact_id=naming.artifact_id,
            dimension_id="D10",
            title="Research / Rating / Forecast Digest",
            path=naming.sidecar.path,
            ref=naming.sidecar.ref,
            digest_ref=naming.digest.ref,
            run_id=run_id,
            generated_at=datetime.now(timezone.utc),
            as_of=as_of,
            target_context=target_context,
        ),
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        entries=[],
        sources=[],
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
    source_breakdown: Sequence[Mapping[str, Any]] | None = None,
    top_topics: Sequence[Mapping[str, Any]] | None = None,
    linked_d9_event_ids: Sequence[str] | None = None,
    coverage_window: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    overview: str | None = None,
    attempted_providers: Sequence[str] | None = None,
    uncertainty_flags: Sequence[str] | None = None,
) -> tuple[Path, D10ResearchDigestSidecar]:
    if target_context.asset_type is AssetType.INDEX:
        return _build_not_applicable_digest(
            target_context,
            run_id=run_id,
            output_dir=output_dir,
            as_of=as_of,
        )

    normalized_entries: list[D10SidecarEntry] = []
    for idx, item in enumerate(list_of_mappings_or_empty(entries), start=1):
        title = _string_or_none(item.get("title"))
        source = _string_or_none(item.get("source"))
        institution = _string_or_none(item.get("institution"))
        rating = _string_or_none(item.get("rating"))
        if title is None or source is None or institution is None or rating is None:
            continue
        entry_id = _string_or_none(item.get("report_id")) or f"report-{idx:03d}"
        normalized_entries.append(
            D10SidecarEntry(
                entry_id=entry_id,
                title=title,
                source=source,
                md_anchor=markdown_anchor(entry_id, fallback=entry_id),
                date=_string_or_none(item.get("date")),
                institution=institution,
                rating=rating,
                rating_action=_string_or_none(item.get("rating_action")),
                summary=_string_or_none(item.get("summary")),
                evidence_refs=list_of_non_empty_strings_or_empty(item.get("evidence_refs")),
                target_price=_float_or_none(item.get("target_price") if item.get("target_price") not in (None, "") else item.get("target_price_cny")),
                eps_fy1=_float_or_none(item.get("eps_fy1")),
                eps_fy2=_float_or_none(item.get("eps_fy2")),
                forecast_revision_direction=_string_or_none(item.get("forecast_revision_direction")),
                derived_metrics=ensure_derived_metrics_reserve(item.get("derived_metrics"), reserve_keys=_D10_DERIVED_KEYS),
            )
        )

    normalized_entries = _dedupe_md_anchors(normalized_entries)

    coverage_status = CoverageStatus.AVAILABLE if normalized_entries else CoverageStatus.SOURCE_GAP
    missing_reasons = []
    if coverage_status is CoverageStatus.SOURCE_GAP:
        missing_reasons = ["research/rating digest route did not return usable items"]

    normalized_source_breakdown = (
        _normalize_source_breakdown(source_breakdown) if source_breakdown is not None else _derive_source_breakdown(normalized_entries)
    )
    normalized_top_topics = _normalize_top_topics(top_topics)
    normalized_coverage_window = _normalize_coverage_window(coverage_window, normalized_entries=normalized_entries)
    top_level_metrics = ensure_derived_metrics_reserve(derived_metrics, reserve_keys=[])
    top_level_metrics.setdefault("report_count", len(normalized_entries))

    naming = digest_artifact_naming(
        "D10",
        artifact_slug="research_digest",
        digest_filename=CANONICAL_DIGEST_FILENAME,
        sidecar_filename=CANONICAL_SIDECAR_FILENAME,
    )
    retained_providers = merge_provider_ids(_entry_source_providers(entries), attempted_providers)
    provider_governance = {
        provider_id: provider_governance_details(provider_id, allow_unknown=True)
        for provider_id in retained_providers
    }
    sidecar = D10ResearchDigestSidecar(
        metadata=DigestSidecarMetadata(
            artifact_id=naming.artifact_id,
            dimension_id="D10",
            title="Research / Rating / Forecast Digest",
            path=naming.sidecar.path,
            ref=naming.sidecar.ref,
            digest_ref=naming.digest.ref,
            run_id=run_id,
            generated_at=datetime.now(timezone.utc),
            as_of=as_of,
            target_context=target_context,
        ),
        coverage_status=coverage_status,
        source_providers=retained_providers,
        attempted_providers=list_of_non_empty_strings_or_empty(attempted_providers),
        missing_reasons=missing_reasons,
        uncertainty_flags=list_of_non_empty_strings_or_empty(uncertainty_flags),
        sources=retain_sources(retained_providers),
        entries=normalized_entries,
        source_breakdown=normalized_source_breakdown,
        top_topics=normalized_top_topics,
        linked_d9_event_ids=list_of_non_empty_strings_or_empty(linked_d9_event_ids),
        coverage_window=normalized_coverage_window,
        derived_metrics=top_level_metrics,
        fallback_used=False,
        provider_governance=provider_governance,
    )

    sections: list[tuple[str, Sequence[str] | str]] = []
    if sidecar.coverage_window:
        sections.append(("Coverage window", [f"- {sidecar.coverage_window['start']} → {sidecar.coverage_window['end']}"]))
    if sidecar.source_breakdown:
        sections.append(
            (
                "Source breakdown",
                [
                    f"- {item.source} ({item.type}): {item.item_count} raw / {item.effective_item_count} effective"
                    for item in sidecar.source_breakdown
                ],
            )
        )
    if sidecar.top_topics:
        sections.append(
            (
                "Top topics",
                [
                    f"- {item.topic} [{item.topic_scope}] {item.stance} × {item.mention_count}"
                    for item in sidecar.top_topics
                ],
            )
        )

    retained_item_lines: list[str] = []
    for entry in sidecar.entries:
        retained_item_lines.extend(_render_research_entry_markdown(entry))
        retained_item_lines.append("")
    if retained_item_lines:
        retained_item_lines.pop()
    sections.append(("Retained reports", retained_item_lines))

    digest_path = write_digest_markdown(
        output_dir,
        artifact_id=sidecar.metadata.artifact_id,
        digest_ref=sidecar.metadata.digest_ref,
        title=sidecar.metadata.title,
        as_of=as_of,
        overview=overview
        or (
            f"Retained {len(normalized_entries)} research/rating item(s) with evidence refs for drill-down."
            if normalized_entries
            else "No usable research/rating items were retained for this run."
        ),
        sections=sections,
    )
    write_digest_sidecar(output_dir, sidecar=sidecar)

    return digest_path, sidecar


def fetch_a_share_d10_runtime_payload(target_context: TargetContext) -> "D10RuntimePayload":
    from finance_data_collector.runtime import live_fetch as runtime_live_fetch
    from finance_data_collector.dimensions import d10_research_digest_runtime as runtime_surface

    if target_context.market is not runtime_live_fetch.Market.CN_A or target_context.asset_type is not runtime_live_fetch.AssetType.EQUITY:
        return runtime_live_fetch.D10RuntimePayload(
            entries=[],
            source_breakdown=[],
            top_topics=[],
            linked_d9_event_ids=[],
            coverage_window=None,
            uncertainty_flags=[],
            provider_attempts=[],
            source_providers=[],
        )

    research_entries, d10_attempt = runtime_live_fetch._attempt(
        "akshare",
        lambda: runtime_surface._fetch_a_share_research_digest_entries(target_context),
        detail="AKShare Eastmoney research digest route executed",
        route="_fetch_a_share_research_digest_entries",
        memory_scope=target_context.canonical_id,
    )
    research_entries = research_entries or []
    source_breakdown, top_topics, coverage_window = runtime_surface._d10_sync_summary(research_entries)
    uncertainty_flags = ["linked_d9_event_ids_unavailable"] if research_entries else []
    return runtime_live_fetch.D10RuntimePayload(
        entries=research_entries,
        source_breakdown=source_breakdown,
        top_topics=top_topics,
        linked_d9_event_ids=[],
        coverage_window=coverage_window,
        uncertainty_flags=uncertainty_flags,
        provider_attempts=[d10_attempt],
        source_providers=["akshare"] if research_entries else [],
    )

def execute_d10_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
    from finance_data_collector.enums import RuntimeMode

    payload = fetch_a_share_d10_runtime_payload(context.target_context)
    _, sidecar = build_d10(
        context.target_context,
        run_id=context.run_id,
        output_dir=context.output_dir,
        as_of=context.as_of,
        entries=payload.entries,
        source_breakdown=payload.source_breakdown,
        top_topics=payload.top_topics,
        linked_d9_event_ids=payload.linked_d9_event_ids,
        coverage_window=payload.coverage_window,
        attempted_providers=[attempt.provider for attempt in payload.provider_attempts if getattr(attempt, 'provider', None)],
        uncertainty_flags=payload.uncertainty_flags,
    )
    return DimensionOwnerResult(
        artifact=sidecar,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(payload.source_providers),
            provider_attempts=list(payload.provider_attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )

