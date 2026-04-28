from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator, model_validator

from finance_data_collector.models.common import ContractModel, TimeRange, validate_relative_artifact_path


class RulePacketInputRefs(ContractModel):
    request: str
    shared_snapshot: str
    artifacts: list[str]

    @field_validator("request", "shared_snapshot")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "input refs must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("artifacts")
    @classmethod
    def validate_artifact_refs(cls, value: list[str]) -> list[str]:
        return [validate_relative_artifact_path(path) for path in value]


class RulePacket(ContractModel):
    schema_version: str
    master_id: str
    ticker: str | None = None
    target_handle: str | None = None
    time_range: TimeRange | None = None
    run_scope_ref: str | None = None
    input_refs: RulePacketInputRefs
    sub_analyses: dict[str, Any] = Field(default_factory=dict)
    score: float = 0.0
    max_score: float = 100.0
    preliminary_signal: str = "inconclusive"
    key_metrics: dict[str, Any] = Field(default_factory=dict)
    dimension_states: dict[str, str] = Field(default_factory=dict)
    dimension_coverages: dict[str, str] = Field(default_factory=dict)
    dimension_messages: dict[str, str] = Field(default_factory=dict)
    dimension_governance: dict[str, dict[str, Any]] = Field(default_factory=dict)
    uncertainty_flags: list[str] = Field(default_factory=list)
    missing_data_flags: list[str] = Field(default_factory=list)

    @field_validator("schema_version", "master_id", "ticker", "target_handle", "run_scope_ref", "preliminary_signal")
    @classmethod
    def validate_non_blank(cls, value: str | None) -> str | None:
        if value == "":
            msg = "rule packet fields must not be blank"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def validate_scope(self) -> "RulePacket":
        if self.time_range is None and self.run_scope_ref is None:
            msg = "rule packet requires either time_range or run_scope_ref"
            raise ValueError(msg)
        for dimension_id, runtime_state in self.dimension_states.items():
            if not dimension_id or not runtime_state:
                msg = "rule packet dimension_states must use non-blank dimension ids and runtime states"
                raise ValueError(msg)
        for dimension_id, coverage_status in self.dimension_coverages.items():
            if not dimension_id or not coverage_status:
                msg = "rule packet dimension_coverages must use non-blank dimension ids and coverage states"
                raise ValueError(msg)
        return self
