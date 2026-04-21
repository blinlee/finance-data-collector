from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field, field_validator, model_validator

from finance_data_collector.enums import ArtifactFormat, CoverageStatus
from finance_data_collector.models.common import ArtifactRef, ContractModel
from finance_data_collector.models.identity import TargetContext


class SnapshotArtifactRef(ArtifactRef):
    dimension_id: str
    format: ArtifactFormat

    @field_validator("dimension_id")
    @classmethod
    def validate_dimension_id(cls, value: str) -> str:
        if not value:
            msg = "dimension_id must not be blank"
            raise ValueError(msg)
        return value


class SharedSnapshotMetadata(ContractModel):
    target_context: TargetContext
    ticker: str | None = None
    identity_registry_ref: str
    selected_analysts: list[str] = Field(default_factory=list)
    snapshot_immutable: bool = True
    shared_inputs_precomputed: bool = True
    packet_builders_must_remain_snapshot_only: bool = True
    dimension_artifacts: list[SnapshotArtifactRef] = Field(default_factory=list)
    dimension_matrix: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="summary-plane mirror of dimension runtime state; artifact_index remains authoritative for control-plane lookup",
    )

    @field_validator("ticker", "identity_registry_ref")
    @classmethod
    def validate_identity_registry_ref(cls, value: str | None, info) -> str | None:
        if info.field_name == "ticker":
            if value == "":
                msg = "ticker must not be blank when provided"
                raise ValueError(msg)
            return value
        if not value:
            msg = "identity_registry_ref must not be blank"
            raise ValueError(msg)
        return value


class SharedSnapshotCoverage(ContractModel):
    ticker: str | None = None
    request_window: str | None = None
    datasets: dict[str, CoverageStatus] = Field(default_factory=dict)
    dimensions: dict[str, CoverageStatus | Literal["not_attempted_yet", "gated_before_enablement"]] = Field(default_factory=dict)


class SharedSnapshot(ContractModel):
    schema_version: str
    run_id: str
    request_ref: str
    generated_at: datetime
    market_data: dict[str, Any] = Field(default_factory=dict)
    financial_data: dict[str, Any] = Field(default_factory=dict)
    news_or_sentiment: dict[str, Any] = Field(default_factory=dict)
    metadata: SharedSnapshotMetadata
    data_sources: dict[str, Any] = Field(default_factory=dict)
    coverage: SharedSnapshotCoverage

    @field_validator("schema_version", "run_id", "request_ref")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "shared snapshot fields must not be blank"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def validate_semantic_content(self) -> "SharedSnapshot":
        has_semantic_content = any(
            (
                bool(self.market_data),
                bool(self.financial_data),
                bool(self.news_or_sentiment),
                bool(self.data_sources),
                bool(self.metadata.dimension_artifacts),
                bool(self.coverage.datasets),
                bool(self.coverage.dimensions),
            )
        )
        if not has_semantic_content:
            msg = "shared snapshot must retain semantic content or explicit dimension refs"
            raise ValueError(msg)
        return self
