from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Sequence

from pydantic import Field, field_validator, model_validator

from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.common import ContractModel, validate_relative_artifact_path
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.base import ActivationPolicy, FallbackContext, ProviderRole, ProvenanceClass
from finance_data_collector.providers.registry import provider_meta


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
    coverage_status: CoverageStatus
    missing_reasons: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    fallback: FallbackContext | None = None


class StructuredDimensionArtifact(ContractModel):
    metadata: StructuredArtifactMetadata
    coverage_status: CoverageStatus
    state: StructuredArtifactState
    sources: list[ArtifactSource] = Field(default_factory=list)
    data: dict[str, Any] = Field(default_factory=dict)
    derived_metrics: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_coverage_alignment(self) -> "StructuredDimensionArtifact":
        if self.coverage_status is not self.state.coverage_status:
            msg = "coverage_status must stay aligned with state.coverage_status"
            raise ValueError(msg)
        return self

    @property
    def fallback(self) -> FallbackContext | None:
        return self.state.fallback


def structured_artifact_naming(dimension_id: str, slug: str) -> ArtifactNaming:
    filename = f"{dimension_id}_{slug}.json"
    path = f"dimensions/{filename}"
    return ArtifactNaming(
        artifact_id=f"{dimension_id}.{slug}",
        path=path,
        ref=path,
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


def build_state(
    coverage_status: CoverageStatus,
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
    coverage_status: CoverageStatus,
    data: Mapping[str, Any] | None = None,
    derived_metrics: Mapping[str, Any] | None = None,
    as_of: datetime | None = None,
    generated_at: datetime | None = None,
    source_providers: Sequence[str] | None = None,
    source_notes: Mapping[str, str] | None = None,
    missing_reasons: Sequence[str] | None = None,
    uncertainty_flags: Sequence[str] | None = None,
    fallback: FallbackContext | None = None,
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
        state=state,
        sources=retain_sources(source_providers or (), notes=source_notes),
        data=mapping_or_empty(data),
        derived_metrics=mapping_or_empty(derived_metrics),
    )
