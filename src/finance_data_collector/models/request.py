from __future__ import annotations

from datetime import date, datetime

from pydantic import Field, field_validator, model_validator

from finance_data_collector.enums import Market, TargetHandleType
from finance_data_collector.models.common import ContractModel


class RequestedTargetHandle(ContractModel):
    handle_type: TargetHandleType
    value: str
    market_hint: Market | None = None
    provider_hint: str | None = None

    @field_validator("value")
    @classmethod
    def validate_value(cls, value: str) -> str:
        if not value:
            msg = "target handle value must not be blank"
            raise ValueError(msg)
        return value


class RuntimeHints(ContractModel):
    selected_dimensions: list[str] = Field(default_factory=list)
    selected_consumers: list[str] = Field(default_factory=list)


class Request(ContractModel):
    schema_version: str
    target: RequestedTargetHandle
    start_date: date | None = None
    end_date: date | None = None
    as_of: datetime | None = None
    runtime_hints: RuntimeHints = Field(default_factory=RuntimeHints)

    @field_validator("schema_version")
    @classmethod
    def validate_schema_version(cls, value: str) -> str:
        if not value:
            msg = "schema_version must not be blank"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def validate_scope(self) -> "Request":
        has_start = self.start_date is not None
        has_end = self.end_date is not None

        if has_start != has_end:
            msg = "request date windows require both start_date and end_date"
            raise ValueError(msg)
        if has_start and has_end and self.end_date < self.start_date:
            msg = "end_date must be on or after start_date"
            raise ValueError(msg)
        if self.as_of is None and not (has_start and has_end):
            msg = "request requires either an as_of timestamp or a complete start_date/end_date window"
            raise ValueError(msg)
        return self
