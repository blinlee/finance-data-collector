from __future__ import annotations

from datetime import date, datetime
from pathlib import PurePosixPath

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def validate_relative_artifact_path(value: str) -> str:
    if value.startswith("/"):
        msg = "artifact refs must stay relative to the run workspace"
        raise ValueError(msg)
    if value.endswith("/"):
        msg = "artifact refs must point to an explicit file, not a directory"
        raise ValueError(msg)
    if "*" in value:
        msg = "artifact refs must not use wildcards"
        raise ValueError(msg)
    if ".." in PurePosixPath(value).parts:
        msg = "artifact refs must not escape the run workspace"
        raise ValueError(msg)
    return value


class TimeRange(ContractModel):
    start_date: date
    end_date: date
    as_of: datetime | None = None

    @model_validator(mode="after")
    def validate_date_order(self) -> "TimeRange":
        if self.end_date < self.start_date:
            msg = "end_date must be on or after start_date"
            raise ValueError(msg)
        return self


class ArtifactRef(ContractModel):
    artifact_id: str
    path: str

    @field_validator("artifact_id", "path")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value:
            msg = "value must not be blank"
            raise ValueError(msg)
        return value

    @field_validator("path")
    @classmethod
    def validate_explicit_file_path(cls, value: str) -> str:
        return validate_relative_artifact_path(value)
