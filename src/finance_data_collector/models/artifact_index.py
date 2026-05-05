from __future__ import annotations

from datetime import datetime
from pydantic import Field, field_validator, model_validator

from finance_data_collector.enums import ArtifactFormat, ExecutionRole, RuntimeMode, SurfacedCoverageStatus
from finance_data_collector.models.common import ContractModel, ProviderAttempt, validate_relative_artifact_path


ArtifactCoverageStatus = SurfacedCoverageStatus


def _derive_legacy_dimension_runtime_mode(payload: dict[str, object]) -> RuntimeMode:
    runtime_state = payload.get("runtime_state")
    if runtime_state == RuntimeMode.DEFERRED_RUNTIME.value:
        return RuntimeMode.DEFERRED_RUNTIME

    fixture_sources = payload.get("fixture_source_providers")
    if isinstance(fixture_sources, list) and fixture_sources:
        return RuntimeMode.REPRESENTATIVE_FIXTURE

    provider_attempts = payload.get("provider_attempts")
    if isinstance(provider_attempts, list):
        for attempt in provider_attempts:
            if not isinstance(attempt, dict):
                continue
            if attempt.get("route_role") == "demo_fixture":
                return RuntimeMode.REPRESENTATIVE_FIXTURE
            if attempt.get("outcome") == "demo_fixture":
                return RuntimeMode.REPRESENTATIVE_FIXTURE
            if attempt.get("provider") == "representative_fixture":
                return RuntimeMode.REPRESENTATIVE_FIXTURE

    return RuntimeMode.REAL_FETCH


class ArtifactIndexEntry(ContractModel):
    artifact_id: str
    dimension_id: str
    title: str
    format: ArtifactFormat
    path: str
    execution_role: ExecutionRole
    coverage_status: ArtifactCoverageStatus
    runtime_mode: RuntimeMode
    included_in_shared_snapshot: bool
    included_in_rule_packets: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    as_of: datetime | None = None

    @field_validator("artifact_id", "dimension_id", "title", "path")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "artifact entry fields must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("path")
    @classmethod
    def validate_relative_path(cls, value: str) -> str:
        return validate_relative_artifact_path(value)


class ArtifactDimensionEntry(ContractModel):
    artifact_id: str
    dimension_id: str
    title: str
    delivery_class: str
    applicability_code: str
    runtime_state: str
    runtime_mode: RuntimeMode
    coverage_status: ArtifactCoverageStatus | None = None
    format: ArtifactFormat
    path: str | None = None
    planned_path: str | None = None
    source_providers: list[str] = Field(default_factory=list)
    fixture_source_providers: list[str] = Field(default_factory=list)
    attempted_providers: list[str] = Field(default_factory=list)
    provider_attempts: list[ProviderAttempt] = Field(default_factory=list)
    missing_reasons: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    enrich_pending: list[str] = Field(default_factory=list)
    provider_governance: dict[str, object] = Field(default_factory=dict)
    message: str
    included_in_shared_snapshot: bool = True

    @model_validator(mode="before")
    @classmethod
    def backfill_legacy_runtime_mode(cls, data: object) -> object:
        if not isinstance(data, dict) or data.get("runtime_mode") is not None:
            return data

        normalized = dict(data)
        normalized["runtime_mode"] = _derive_legacy_dimension_runtime_mode(normalized).value
        return normalized

    @field_validator(
        "artifact_id",
        "dimension_id",
        "title",
        "delivery_class",
        "applicability_code",
        "runtime_state",
        "message",
    )
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "artifact dimension entry fields must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("path", "planned_path")
    @classmethod
    def validate_optional_relative_path(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_relative_artifact_path(value)

    @model_validator(mode="after")
    def validate_locator_paths(self) -> "ArtifactDimensionEntry":
        if self.runtime_state == "deferred_runtime":
            if self.path is not None:
                msg = "deferred_runtime dimension entries must not expose a concrete path"
                raise ValueError(msg)
            if self.planned_path is None:
                msg = "deferred_runtime dimension entries must retain planned_path"
                raise ValueError(msg)
            return self

        if self.path is None:
            msg = "dimension entries must expose a concrete path unless runtime_state is deferred_runtime"
            raise ValueError(msg)
        if self.planned_path is not None:
            msg = "non-deferred dimension entries must not expose planned_path"
            raise ValueError(msg)
        return self


class ArtifactIndex(ContractModel):
    schema_version: str
    run_id: str
    generated_at: datetime
    request_ref: str
    shared_snapshot_ref: str | None
    artifacts: list[ArtifactIndexEntry] = Field(default_factory=list)
    dimensions: dict[str, ArtifactDimensionEntry] = Field(default_factory=dict)

    @field_validator("schema_version", "run_id", "request_ref")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "artifact index fields must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("shared_snapshot_ref")
    @classmethod
    def validate_optional_shared_snapshot_ref(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value:
            msg = "artifact index fields must not be blank"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def validate_dimensions(self) -> "ArtifactIndex":
        for dimension_id, entry in self.dimensions.items():
            if dimension_id != entry.dimension_id:
                msg = "artifact index dimension keys must match entry.dimension_id"
                raise ValueError(msg)
        return self

    def resolve_dimension(self, identifier: str) -> ArtifactDimensionEntry | None:
        entry = self.dimensions.get(identifier)
        if entry is not None:
            return entry

        for candidate in self.dimensions.values():
            if candidate.artifact_id == identifier:
                return candidate
        return None
