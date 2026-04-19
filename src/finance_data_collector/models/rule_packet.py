from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator

from finance_data_collector.models.common import ArtifactRef, ContractModel, TimeRange


class RulePacketInputRefs(ContractModel):
    request: str
    shared_snapshot: str
    artifacts: list[ArtifactRef]

    @field_validator("request", "shared_snapshot")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "input refs must not be blank"
            raise ValueError(msg)
        return value


class RulePacket(ContractModel):
    schema_version: str
    master_id: str
    target_handle: str
    time_range: TimeRange
    input_refs: RulePacketInputRefs
    sub_analyses: dict[str, Any] = Field(default_factory=dict)
    key_metrics: dict[str, Any] = Field(default_factory=dict)
    uncertainty_flags: list[str] = Field(default_factory=list)
    missing_data_flags: list[str] = Field(default_factory=list)

    @field_validator("schema_version", "master_id", "target_handle")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "rule packet fields must not be blank"
            raise ValueError(msg)
        return value
