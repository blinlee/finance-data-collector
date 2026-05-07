from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Any, Iterable, Mapping, Sequence

from pydantic import Field, field_validator, model_validator

from finance_data_collector.enums import CoverageStatus, RuntimeMode, SurfacedCoverageStatus
from finance_data_collector.models.common import ContractModel, ProviderAttempt, validate_relative_artifact_path
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, FallbackContext, ProviderRole, ProvenanceClass
from finance_data_collector.providers.registry import provider_meta
from finance_data_collector.runtime.paths import ArtifactLocation
from finance_data_collector.runtime.storage import persist_json, persist_markdown


class ArtifactNaming(ContractModel):
    artifact_id: str
    path: str
    ref: str

    @field_validator("artifact_id", "path", "ref")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "artifact naming fields must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("path", "ref")
    @classmethod
    def validate_relative_path(cls, value: str) -> str:
        return validate_relative_artifact_path(value)


class DigestArtifactNaming(ContractModel):
    artifact_id: str
    digest: ArtifactNaming
    sidecar: ArtifactNaming

    @field_validator("artifact_id")
    @classmethod
    def validate_artifact_id(cls, value: str) -> str:
        if not value:
            msg = "artifact_id must not be blank"
            raise ValueError(msg)
        return value


class ArtifactSource(ContractModel):
    provider_id: str
    family_name: str | None = None
    role: ProviderRole | None = None
    activation_policy: ActivationPolicy | None = None
    provenance: ProvenanceClass | None = None
    note: str | None = None

    @field_validator("provider_id")
    @classmethod
    def validate_provider_id(cls, value: str) -> str:
        if not value:
            msg = "provider_id must not be blank"
            raise ValueError(msg)
        return value


class PublicDimensionAdapterStub(ContractModel):
    dimension_id: str
    route_name: str
    provider_id: str
    note: str | None = None

    @field_validator("dimension_id", "route_name", "provider_id")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "public adapter stub fields must not be blank"
            raise ValueError(msg)
        return value

    @property
    def source_providers(self) -> tuple[str, ...]:
        return (self.provider_id,)


class StructuredArtifactMetadata(ContractModel):
    artifact_id: str
    dimension_id: str
    title: str
    family: str = "structured_first"
    path: str
    ref: str
    run_id: str
    generated_at: datetime
    as_of: datetime | None = None
    target_context: TargetContext

    @field_validator("artifact_id", "dimension_id", "title", "family", "run_id")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "structured metadata fields must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("path", "ref")
    @classmethod
    def validate_relative_path(cls, value: str) -> str:
        return validate_relative_artifact_path(value)


class StructuredArtifactState(ContractModel):
    coverage_status: SurfacedCoverageStatus
    missing_reasons: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    fallback: FallbackContext | None = None


class StructuredDimensionArtifact(ContractModel):
    metadata: StructuredArtifactMetadata
    coverage_status: SurfacedCoverageStatus
    runtime_mode: RuntimeMode | None = None
    runtime_state: str | None = None
    message: str | None = None
    source_providers: list[str] = Field(default_factory=list)
    fixture_source_providers: list[str] = Field(default_factory=list)
    attempted_providers: list[str] = Field(default_factory=list)
    provider_attempts: list[ProviderAttempt] = Field(default_factory=list)
    state: StructuredArtifactState
    sources: list[ArtifactSource] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
    derived_metrics: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_coverage_alignment(self) -> "StructuredDimensionArtifact":
        if _coverage_status_value(self.coverage_status) != _coverage_status_value(self.state.coverage_status):
            msg = "coverage_status must stay aligned with state.coverage_status"
            raise ValueError(msg)
        return self

    @property
    def fallback(self) -> FallbackContext | None:
        return self.state.fallback


class DigestSidecarMetadata(ContractModel):
    artifact_id: str
    dimension_id: str
    title: str
    family: str = "digest_first"
    path: str
    ref: str
    digest_ref: str
    run_id: str
    generated_at: datetime
    as_of: datetime | None = None
    target_context: TargetContext

    @field_validator("artifact_id", "dimension_id", "title", "family", "run_id")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "digest metadata fields must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("path", "ref", "digest_ref")
    @classmethod
    def validate_relative_path(cls, value: str) -> str:
        return validate_relative_artifact_path(value)


class DigestSidecarEntry(ContractModel):
    entry_id: str
    title: str
    source: str
    md_anchor: str
    date: str | None = None
    event_time: str | None = None
    event_type: str | None = None
    institution: str | None = None
    rating: str | None = None
    rating_action: str | None = None
    topic: str | None = None
    topic_scope: str | None = None
    stance: str | None = None
    mention_count: int | None = None
    region: str | None = None
    category: str | None = None
    impact_channels: list[str] = Field(default_factory=list)
    affected_markets: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    summary: str | None = None
    derived_metrics: dict[str, Any] = Field(default_factory=dict)

    @field_validator("entry_id", "title", "source")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "digest sidecar entries require non-blank identifiers, titles, and sources"
            raise ValueError(msg)
        return value

    @field_validator("md_anchor")
    @classmethod
    def validate_md_anchor(cls, value: str) -> str:
        if not value or not value.startswith("#"):
            msg = "md_anchor must be a non-blank markdown anchor beginning with '#'"
            raise ValueError(msg)
        return value

    @field_validator("topic_scope")
    @classmethod
    def validate_topic_scope(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if value not in {"target_linked", "market_wide"}:
            msg = "topic_scope must be 'target_linked' or 'market_wide'"
            raise ValueError(msg)
        return value

    @field_validator("mention_count")
    @classmethod
    def validate_mention_count(cls, value: int | None) -> int | None:
        if value is None:
            return value
        if value < 0:
            msg = "mention_count must be non-negative"
            raise ValueError(msg)
        return value


class DigestSourceBreakdown(ContractModel):
    source: str
    type: str
    item_count: int = 0
    effective_item_count: int = 0

    @field_validator("source", "type")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "source breakdown requires non-blank source and type"
            raise ValueError(msg)
        return value

    @field_validator("item_count", "effective_item_count")
    @classmethod
    def validate_non_negative_counts(cls, value: int) -> int:
        if value < 0:
            msg = "source breakdown counts must be non-negative"
            raise ValueError(msg)
        return value


class DigestTopTopic(ContractModel):
    topic: str
    topic_scope: str
    stance: str = "neutral_or_mixed"
    mention_count: int = 0
    llm_digest: str | None = None

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        if not value:
            msg = "topic must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("topic_scope")
    @classmethod
    def validate_topic_scope(cls, value: str) -> str:
        if value not in {"target_linked", "market_wide"}:
            msg = "topic_scope must be 'target_linked' or 'market_wide'"
            raise ValueError(msg)
        return value

    @field_validator("mention_count")
    @classmethod
    def validate_mention_count(cls, value: int) -> int:
        if value < 0:
            msg = "mention_count must be non-negative"
            raise ValueError(msg)
        return value


class DigestDimensionSidecar(ContractModel):
    metadata: DigestSidecarMetadata
    coverage_status: SurfacedCoverageStatus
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
    coverage_window: str | None = None
    derived_metrics: dict[str, Any] = Field(default_factory=dict)


def structured_artifact_naming(dimension_id: str, slug: str) -> ArtifactNaming:
    filename = f"{dimension_id}_{slug}.json"
    path = f"dimensions/{filename}"
    return ArtifactNaming(
        artifact_id=f"{dimension_id}.{slug}",
        path=path,
        ref=path,
    )


def digest_artifact_naming(
    dimension_id: str,
    *,
    artifact_slug: str,
    digest_filename: str,
    sidecar_filename: str,
) -> DigestArtifactNaming:
    digest_ref = f"dimensions/{digest_filename}"
    sidecar_ref = f"dimensions/{sidecar_filename}"
    artifact_id = f"{dimension_id}.{artifact_slug}"
    return DigestArtifactNaming(
        artifact_id=artifact_id,
        digest=ArtifactNaming(
            artifact_id=artifact_id,
            path=digest_ref,
            ref=digest_ref,
        ),
        sidecar=ArtifactNaming(
            artifact_id=artifact_id,
            path=sidecar_ref,
            ref=sidecar_ref,
        ),
    )


def retain_sources(
    provider_ids: Iterable[str],
    *,
    notes: Mapping[str, str] | None = None,
) -> list[ArtifactSource]:
    retained: list[ArtifactSource] = []
    note_map = dict(notes or {})

    for provider_id in provider_ids:
        try:
            meta = provider_meta(provider_id)
        except KeyError:
            retained.append(ArtifactSource(provider_id=provider_id, note=note_map.get(provider_id)))
            continue

        retained.append(
            ArtifactSource(
                provider_id=provider_id,
                family_name=meta.family_name,
                role=meta.role,
                activation_policy=meta.activation_policy,
                provenance=meta.provenance,
                note=note_map.get(provider_id),
            )
        )

    return retained


def mapping_or_empty(value: Any) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        return {}
    return dict(value)


def list_of_mappings_or_empty(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return []

    normalized: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, Mapping):
            continue
        normalized_item = dict(item)
        if not normalized_item:
            continue
        normalized.append(normalized_item)
    return normalized


def list_of_non_empty_strings_or_empty(value: Any) -> list[str]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes, bytearray)):
        return []

    normalized: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        stripped = item.strip()
        if not stripped:
            continue
        normalized.append(stripped)
    return normalized


def merge_provider_ids(*provider_groups: Any) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()

    for provider_group in provider_groups:
        for provider_id in list_of_non_empty_strings_or_empty(provider_group):
            if provider_id in seen:
                continue
            seen.add(provider_id)
            merged.append(provider_id)

    return merged


def _coverage_status_value(value: SurfacedCoverageStatus) -> str:
    return value.value if isinstance(value, CoverageStatus) else value


def build_state(
    coverage_status: SurfacedCoverageStatus,
    *,
    missing_reasons: Sequence[str] | None = None,
    uncertainty_flags: Sequence[str] | None = None,
    fallback: FallbackContext | None = None,
) -> StructuredArtifactState:
    return StructuredArtifactState(
        coverage_status=coverage_status,
        missing_reasons=list(missing_reasons or []),
        uncertainty_flags=list(uncertainty_flags or []),
        fallback=fallback,
    )


def build_structured_artifact(
    *,
    dimension_id: str,
    slug: str,
    title: str,
    target_context: TargetContext,
    run_id: str,
    coverage_status: SurfacedCoverageStatus,
    data: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    as_of: datetime | None = None,
    generated_at: datetime | None = None,
    source_providers: Sequence[str] | None = None,
    source_notes: Mapping[str, str] | None = None,
    missing_reasons: Sequence[str] | None = None,
    uncertainty_flags: Sequence[str] | None = None,
    fallback: FallbackContext | None = None,
    runtime_mode: RuntimeMode | None = None,
) -> StructuredDimensionArtifact:
    naming = structured_artifact_naming(dimension_id, slug)
    timestamp = generated_at or datetime.now(timezone.utc)
    state = build_state(
        coverage_status,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
        fallback=fallback,
    )
    return StructuredDimensionArtifact(
        metadata=StructuredArtifactMetadata(
            artifact_id=naming.artifact_id,
            dimension_id=dimension_id,
            title=title,
            path=naming.path,
            ref=naming.ref,
            run_id=run_id,
            generated_at=timestamp,
            as_of=as_of,
            target_context=target_context,
        ),
        coverage_status=coverage_status,
        runtime_mode=runtime_mode,
        state=state,
        sources=retain_sources(source_providers or (), notes=source_notes),
        data=mapping_or_empty(data),
        derived_metrics=mapping_or_empty(derived_metrics),
    )



def build_not_applicable_structured_artifact(
    *,
    dimension_id: str,
    slug: str,
    title: str,
    target_context: TargetContext,
    run_id: str,
    data: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    as_of: datetime | None = None,
    generated_at: datetime | None = None,
    missing_reasons: Sequence[str] | None = None,
    uncertainty_flags: Sequence[str] | None = None,
) -> StructuredDimensionArtifact:
    return build_structured_artifact(
        dimension_id=dimension_id,
        slug=slug,
        title=title,
        target_context=target_context,
        run_id=run_id,
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        data=data,
        derived_metrics=derived_metrics,
        as_of=as_of,
        generated_at=generated_at,
        missing_reasons=missing_reasons,
        uncertainty_flags=uncertainty_flags,
    )


def ensure_derived_metrics_reserve(
    value: Mapping[str, Any] | None,
    *,
    reserve_keys: Sequence[str] = (),
) -> dict[str, Any]:
    reserved = {key: None for key in reserve_keys}
    reserved.update(mapping_or_empty(value))
    return reserved


def markdown_anchor(value: str, *, fallback: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    if not normalized:
        normalized = re.sub(r"[^a-z0-9]+", "-", fallback.strip().lower()).strip("-") or "entry"
    return f"#{normalized}"


def build_digest_entry(
    *,
    entry_id: str,
    title: str,
    source: str,
    md_anchor: str | None = None,
    reserve_metric_keys: Sequence[str] = (),
    **kwargs: Any,
) -> DigestSidecarEntry:
    anchor = md_anchor or markdown_anchor(title, fallback=entry_id)
    if not anchor.startswith("#"):
        anchor = f"#{anchor.lstrip('#')}"
    payload = dict(kwargs)
    payload["evidence_refs"] = list_of_non_empty_strings_or_empty(payload.get("evidence_refs"))
    payload["impact_channels"] = list_of_non_empty_strings_or_empty(payload.get("impact_channels"))
    payload["affected_markets"] = list_of_non_empty_strings_or_empty(payload.get("affected_markets"))
    payload["derived_metrics"] = ensure_derived_metrics_reserve(
        payload.get("derived_metrics"),
        reserve_keys=reserve_metric_keys,
    )
    return DigestSidecarEntry(
        entry_id=entry_id,
        title=title,
        source=source,
        md_anchor=anchor,
        **payload,
    )


def _unique_digest_entries(entries: Sequence[DigestSidecarEntry] | None) -> list[DigestSidecarEntry]:
    normalized_entries: list[DigestSidecarEntry] = []
    seen: dict[str, int] = {}

    for entry in entries or ():
        base_anchor = markdown_anchor(entry.md_anchor.lstrip("#"), fallback=entry.entry_id)
        occurrence = seen.get(base_anchor, 0) + 1
        seen[base_anchor] = occurrence
        unique_anchor = base_anchor if occurrence == 1 else f"{base_anchor}-{occurrence}"
        normalized_entries.append(entry.model_copy(update={"md_anchor": unique_anchor}))

    return normalized_entries


def build_digest_sidecar(
    *,
    dimension_id: str,
    artifact_slug: str,
    title: str,
    digest_filename: str,
    sidecar_filename: str,
    target_context: TargetContext,
    run_id: str,
    coverage_status: SurfacedCoverageStatus,
    as_of: datetime | None = None,
    generated_at: datetime | None = None,
    source_providers: Sequence[str] | None = None,
    source_notes: Mapping[str, str] | None = None,
    entries: Sequence[DigestSidecarEntry] | None = None,
    source_breakdown: Sequence[DigestSourceBreakdown] | None = None,
    top_topics: Sequence[DigestTopTopic] | None = None,
    linked_d9_event_ids: Sequence[str] | None = None,
    coverage_window: str | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    missing_reasons: Sequence[str] | None = None,
    uncertainty_flags: Sequence[str] | None = None,
    fallback: FallbackContext | None = None,
    runtime_mode: RuntimeMode | None = None,
) -> DigestDimensionSidecar:
    naming = digest_artifact_naming(
        dimension_id,
        artifact_slug=artifact_slug,
        digest_filename=digest_filename,
        sidecar_filename=sidecar_filename,
    )
    timestamp = generated_at or datetime.now(timezone.utc)
    return DigestDimensionSidecar(
        metadata=DigestSidecarMetadata(
            artifact_id=naming.artifact_id,
            dimension_id=dimension_id,
            title=title,
            path=naming.sidecar.path,
            ref=naming.sidecar.ref,
            digest_ref=naming.digest.ref,
            run_id=run_id,
            generated_at=timestamp,
            as_of=as_of,
            target_context=target_context,
        ),
        coverage_status=coverage_status,
        runtime_mode=runtime_mode,
        missing_reasons=list(missing_reasons or []),
        uncertainty_flags=list(uncertainty_flags or []),
        fallback=fallback,
        sources=retain_sources(source_providers or (), notes=source_notes),
        entries=_unique_digest_entries(entries),
        source_breakdown=list(source_breakdown or []),
        top_topics=list(top_topics or []),
        linked_d9_event_ids=list(linked_d9_event_ids or []),
        coverage_window=coverage_window,
        derived_metrics=ensure_derived_metrics_reserve(derived_metrics),
    )


def render_digest_entry_markdown(entry: DigestSidecarEntry) -> list[str]:
    anchor_id = entry.md_anchor.lstrip("#")
    lines = [f'<a id="{anchor_id}"></a>', f"### {entry.title}"]

    if entry.summary:
        lines.extend(["", entry.summary])

    details: list[str] = []
    if entry.date:
        details.append(f"Date: {entry.date}")
    if entry.event_time:
        details.append(f"Time: {entry.event_time}")
    if entry.event_type:
        details.append(f"Event type: {entry.event_type}")
    if entry.category:
        details.append(f"Category: {entry.category}")
    if entry.region:
        details.append(f"Region: {entry.region}")
    if entry.institution:
        details.append(f"Institution: {entry.institution}")
    if entry.rating:
        details.append(f"Rating: {entry.rating}")
    if entry.rating_action:
        details.append(f"Rating action: {entry.rating_action}")
    if entry.topic:
        details.append(f"Topic: {entry.topic}")
    if entry.topic_scope:
        details.append(f"Topic scope: {entry.topic_scope}")
    if entry.stance:
        details.append(f"Stance: {entry.stance}")
    if entry.mention_count is not None:
        details.append(f"Mention count: {entry.mention_count}")
    details.append(f"Source: {entry.source}")
    if entry.impact_channels:
        details.append(f"Impact channels: {', '.join(entry.impact_channels)}")
    if entry.affected_markets:
        details.append(f"Affected markets: {', '.join(entry.affected_markets)}")
    if entry.evidence_refs:
        details.append(f"Evidence refs: {', '.join(entry.evidence_refs)}")

    if details:
        lines.append("")
        lines.extend(f"- {detail}" for detail in details)

    return lines


def write_digest_sidecar(output_dir: Path | str, *, sidecar: DigestDimensionSidecar, exclude_none: bool = False) -> Path:
    location = ArtifactLocation(
        artifact_id=sidecar.metadata.artifact_id,
        ref=sidecar.metadata.ref,
        path=Path(output_dir) / Path(sidecar.metadata.path),
        format="json",
    )
    if exclude_none:
        persist_json(location, sidecar.model_dump(mode="json", exclude_none=True))
    else:
        persist_json(location, sidecar)
    return location.path


def write_digest_markdown(
    output_dir: Path | str,
    *,
    artifact_id: str,
    digest_ref: str,
    title: str,
    overview: str | None = None,
    sections: Sequence[tuple[str, Sequence[str] | str]] = (),
    generated_at: datetime | None = None,
    as_of: datetime | None = None,
) -> Path:
    lines = [f"# {title}", ""]

    metadata_bits: list[str] = []
    if generated_at is not None:
        metadata_bits.append(f"Generated at: {generated_at.isoformat()}")
    if as_of is not None:
        metadata_bits.append(f"As of: {as_of.isoformat()}")
    if metadata_bits:
        lines.extend(f"- {bit}" for bit in metadata_bits)
        lines.append("")

    if overview:
        lines.extend([overview, ""])

    for section_title, content in sections:
        lines.append(f"## {section_title}")
        lines.append("")
        if isinstance(content, str):
            lines.append(content)
        else:
            content_lines = list(content)
            if content_lines:
                lines.extend(content_lines)
            else:
                lines.append("- No retained items.")
        lines.append("")

    location = ArtifactLocation(
        artifact_id=artifact_id,
        ref=digest_ref,
        path=Path(output_dir) / Path(digest_ref),
        format="md",
    )
    persist_markdown(location, "\n".join(lines).strip())
    return location.path
