"""Compatibility wrappers for the orchestrator-backed runtime read surfaces.

This module remains importable for Python consumers that still use the older
`finance_data_collector.runtime.readers` path, but the public control-plane
behavior now delegates directly to the orchestrator helpers so CLI and Python
imports stay in lockstep, including artifact-index-first dimension lookup,
latest-run-by-target resolution, and explicit historical lookup by concrete
run_id.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from finance_data_collector.runtime.orchestrator import (
    explain_artifact as _explain_artifact,
    locate_artifact as _locate_artifact,
    read_artifact as _read_artifact,
    status_for_run as _status_for_run,
)
from finance_data_collector.settings import ARTIFACTS_ROOT

__all__ = ["locate_artifact", "read_artifact", "explain_artifact", "status_for_run"]


def locate_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    return _locate_artifact(root, identifier, artifact_id)


def read_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    return _read_artifact(root, identifier, artifact_id)


def explain_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    return _explain_artifact(root, identifier, artifact_id)



def status_for_run(identifier: str, *, root: Path | str = ARTIFACTS_ROOT) -> dict[str, Any]:
    return _status_for_run(identifier, root=root)
