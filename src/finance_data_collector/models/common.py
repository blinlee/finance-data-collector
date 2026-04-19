from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from pathlib import PurePosixPath

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


_WILDCARD_CHARS = frozenset("*?[]")


def _normalize_non_blank(value: str, *, field_name: str) -> str:
    normalized = value.strip()
    if not normalized:
        msg = f"{field_name} must not be blank"
        raise ValueError(msg)
    return normalized


def _contains_wildcards(value: str) -> bool:
    return any(char in value for char in _WILDCARD_CHARS)


def validate_runtime_identifier(value: str, *, field_name: str) -> str:
    normalized = _normalize_non_blank(value, field_name=field_name)
    if normalized in {".", ".."}:
        msg = f"{field_name} must be an explicit identifier, not '.' or '..'"
        raise ValueError(msg)
    if normalized.startswith(("/", "\\")):
        msg = f"{field_name} must stay within the runtime workspace"
        raise ValueError(msg)
    if "/" in normalized or "\\" in normalized:
        msg = f"{field_name} must be a single explicit identifier, not a path"
        raise ValueError(msg)
    if _contains_wildcards(normalized):
        msg = f"{field_name} must not use wildcards"
        raise ValueError(msg)
    if normalized.startswith("."):
        msg = f"{field_name} must not be dot-prefixed"
        raise ValueError(msg)
    return normalized


def validate_relative_artifact_path(value: str) -> str:
    normalized = _normalize_non_blank(value, field_name="artifact refs")
    if normalized.startswith(("/", "\\")):
        msg = "artifact refs must stay relative to the run workspace"
        raise ValueError(msg)
    if normalized.endswith("/"):
        msg = "artifact refs must point to an explicit file, not a directory"
        raise ValueError(msg)
    if "\\" in normalized:
        msg = "artifact refs must use forward-slash relative paths only"
        raise ValueError(msg)
    if _contains_wildcards(normalized):
        msg = "artifact refs must not use wildcards"
        raise ValueError(msg)
    if normalized == "." or normalized.startswith("./") or "/./" in normalized or normalized.endswith("/."):
        msg = "artifact refs must point to an explicit file, not a directory-ish ref"
        raise ValueError(msg)

    path = PurePosixPath(normalized)
    if not path.parts:
        msg = "artifact refs must point to an explicit file, not a directory"
        raise ValueError(msg)
    if ".." in path.parts:
        msg = "artifact refs must not escape the run workspace"
        raise ValueError(msg)

    filename = path.name
    if filename in {"", ".", ".."} or filename.startswith(".") or "." not in filename:
        msg = "artifact refs must point to an explicit file, not a directory-ish ref"
        raise ValueError(msg)
    return normalized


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


class ProviderAttemptRouteRole(str, Enum):
    MAINLINE_PUBLIC = "mainline_public"
    GATED_FALLBACK = "gated_fallback"
    DEMO_FIXTURE = "demo_fixture"
    NOT_APPLICABLE = "not_applicable"


class ProviderAttemptOutcome(str, Enum):
    AVAILABLE = "available"
    INSUFFICIENT = "insufficient"
    RUNTIME_FAILED = "runtime_failed"
    NOT_ATTEMPTED = "not_attempted"
    GATED_BEFORE_ENABLEMENT = "gated_before_enablement"
    NOT_APPLICABLE = "not_applicable"
    DEMO_FIXTURE = "demo_fixture"


class ProviderAttempt(ContractModel):
    provider: str
    route_role: ProviderAttemptRouteRole
    attempted: bool
    outcome: ProviderAttemptOutcome
    detail: str | None = None

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        return _normalize_non_blank(value, field_name="provider")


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
