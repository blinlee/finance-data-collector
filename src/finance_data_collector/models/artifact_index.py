from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from finance_data_collector.enums import ArtifactFormat, CoverageStatus, ExecutionRole
from finance_data_collector.models.common import ContractModel, validate_relative_artifact_path


ArtifactCoverageStatus = CoverageStatus | Literal["not_attempted_yet", "gated_before_enablement"]


class ArtifactIndexEntry(ContractModel):
    artifact_id: str
    dimension_id: str
    title: str
    format: ArtifactFormat
    path: str
    execution_role: ExecutionRole
    coverage_status: ArtifactCoverageStatus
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


class ArtifactIndex(ContractModel):
    schema_version: str
    run_id: str
    generated_at: datetime
    request_ref: str
    shared_snapshot_ref: str
    artifacts: list[ArtifactIndexEntry] = Field(default_factory=list)

    @field_validator("schema_version", "run_id", "request_ref", "shared_snapshot_ref")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "artifact index fields must not be blank"
            raise ValueError(msg)
        return value
