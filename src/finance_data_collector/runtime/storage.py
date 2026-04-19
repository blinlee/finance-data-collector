from __future__ import annotations

import json
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel

ModelT = TypeVar("ModelT", bound=BaseModel)

from finance_data_collector.runtime.paths import ArtifactLocation


def _json_default(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    msg = f"object of type {type(value)!r} is not JSON serializable"
    raise TypeError(msg)


def persist_json(location: ArtifactLocation, payload: Any) -> ArtifactLocation:
    location.path.parent.mkdir(parents=True, exist_ok=True)
    location.path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=_json_default)
        + "\n",
        encoding="utf-8",
    )
    return location


def persist_markdown(location: ArtifactLocation, content: str) -> ArtifactLocation:
    location.path.parent.mkdir(parents=True, exist_ok=True)
    text = content if content.endswith("\n") else f"{content}\n"
    location.path.write_text(text, encoding="utf-8")
    return location


def load_json(location: ArtifactLocation) -> Any:
    return json.loads(location.path.read_text(encoding="utf-8"))


def load_json_if_exists(location: ArtifactLocation) -> Any | None:
    if not location.path.is_file():
        return None
    return load_json(location)


def load_model_if_exists(location: ArtifactLocation, model_type: type[ModelT]) -> ModelT | None:
    payload = load_json_if_exists(location)
    if payload is None:
        return None
    return model_type.model_validate(payload)


def load_text(location: ArtifactLocation) -> str:
    return location.path.read_text(encoding="utf-8")
