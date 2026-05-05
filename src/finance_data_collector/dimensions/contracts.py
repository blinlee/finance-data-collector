from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path

from pydantic import Field, field_validator, model_validator

from finance_data_collector.dimensions.base import DigestDimensionSidecar, StructuredDimensionArtifact
from finance_data_collector.enums import ArtifactFormat, CoverageStatus, RuntimeMode
from finance_data_collector.models.common import ContractModel, ProviderAttempt, validate_runtime_identifier
from finance_data_collector.models.identity import TargetContext


class DimensionExecutionClassification(str, Enum):
    LIVE = "live"
    STUB = "stub"
    NOT_APPLICABLE = "not_applicable"


class DimensionOutputKind(str, Enum):
    STRUCTURED_JSON = "structured_json"
    DIGEST_MARKDOWN_SIDECAR = "digest_markdown_sidecar"


class DimensionCutoverState(str, Enum):
    LEGACY = "legacy"
    BRIDGED = "bridged"
    CANONICAL_NEW = "canonical_new"


@dataclass(frozen=True)
class DimensionExecutionTruth:
    source_providers: list[str] = field(default_factory=list)
    fixture_source_providers: list[str] = field(default_factory=list)
    provider_attempts: list[ProviderAttempt] = field(default_factory=list)
    runtime_mode: RuntimeMode = RuntimeMode.DEFERRED_RUNTIME


@dataclass(frozen=True)
class DimensionOwnerContext:
    target_context: TargetContext
    run_id: str
    as_of: datetime
    output_dir: Path
    upstream_dimension_status: dict[str, CoverageStatus] = field(default_factory=dict)


@dataclass(frozen=True)
class DimensionOwnerResult:
    artifact: StructuredDimensionArtifact | DigestDimensionSidecar
    execution_truth: DimensionExecutionTruth | None = None


class DimensionResultArtifactRef(ContractModel):
    artifact_id: str
    path: str
    format: ArtifactFormat

    @field_validator("artifact_id")
    @classmethod
    def validate_artifact_id(cls, value: str) -> str:
        return validate_runtime_identifier(value, field_name="artifact_id")

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        from finance_data_collector.models.common import validate_relative_artifact_path

        return validate_relative_artifact_path(value)


class DimensionResultEnvelope(ContractModel):
    dimension: str
    status: CoverageStatus
    output_artifact: DimensionResultArtifactRef | None = None
    output_schema_version: str
    reason_code: str | None = None
    reason_details: list[str] = Field(default_factory=list)
    provider_trace: list[ProviderAttempt] | None = None
    provider_trace_declared_absent: bool = False

    @field_validator("dimension")
    @classmethod
    def validate_dimension(cls, value: str) -> str:
        return validate_runtime_identifier(value, field_name="dimension")

    @field_validator("output_schema_version")
    @classmethod
    def validate_schema_version(cls, value: str) -> str:
        return validate_runtime_identifier(value, field_name="output_schema_version")

    @field_validator("reason_code")
    @classmethod
    def validate_reason_code(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return validate_runtime_identifier(value, field_name="reason_code")

    @model_validator(mode="after")
    def validate_provider_trace_presence(self) -> "DimensionResultEnvelope":
        has_provider_trace = bool(self.provider_trace)
        if not has_provider_trace and not self.provider_trace_declared_absent:
            raise ValueError("provider_trace must be present or provider_trace_declared_absent must be true")
        if has_provider_trace and self.provider_trace_declared_absent:
            raise ValueError("provider_trace_declared_absent must be false when provider_trace is present")
        return self


def structured_artifact_to_result(
    artifact: StructuredDimensionArtifact,
    *,
    output_schema_version: str = "dimension_result_v1",
) -> DimensionResultEnvelope:
    provider_trace = list(artifact.provider_attempts)
    return DimensionResultEnvelope(
        dimension=artifact.metadata.dimension_id,
        status=artifact.coverage_status,
        output_artifact=DimensionResultArtifactRef(
            artifact_id=artifact.metadata.artifact_id,
            path=artifact.metadata.path,
            format=ArtifactFormat.JSON,
        ),
        output_schema_version=output_schema_version,
        reason_code=artifact.coverage_status.value,
        reason_details=list(artifact.state.missing_reasons),
        provider_trace=provider_trace or None,
        provider_trace_declared_absent=not provider_trace,
    )


def digest_sidecar_to_result(
    sidecar: DigestDimensionSidecar,
    *,
    output_schema_version: str = "dimension_result_v1",
) -> DimensionResultEnvelope:
    provider_trace = list(sidecar.provider_attempts)
    return DimensionResultEnvelope(
        dimension=sidecar.metadata.dimension_id,
        status=sidecar.coverage_status,
        output_artifact=DimensionResultArtifactRef(
            artifact_id=sidecar.metadata.artifact_id,
            path=sidecar.metadata.digest_ref,
            format=ArtifactFormat.MARKDOWN,
        ),
        output_schema_version=output_schema_version,
        reason_code=sidecar.coverage_status.value,
        reason_details=list(sidecar.missing_reasons),
        provider_trace=provider_trace or None,
        provider_trace_declared_absent=not provider_trace,
    )
