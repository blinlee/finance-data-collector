from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from finance_data_collector.models.common import (
    validate_relative_artifact_path,
    validate_runtime_identifier,
)
from finance_data_collector.settings import ARTIFACTS_ROOT


@dataclass(frozen=True)
class ArtifactLocation:
    artifact_id: str
    ref: str
    path: Path
    format: str | None = None


@dataclass(frozen=True)
class RuntimeLayout:
    root: Path
    run_id: str
    shared_dir: Path
    runs_dir: Path
    run_dir: Path
    dimensions_dir: Path
    rule_packets_dir: Path
    shared_registry: ArtifactLocation
    request: ArtifactLocation
    artifact_index: ArtifactLocation
    shared_snapshot: ArtifactLocation
    runtime_profile: ArtifactLocation

    @property
    def registry(self) -> ArtifactLocation:
        return self.shared_registry

    def dimension_location(self, artifact_id: str, format: str) -> ArtifactLocation:
        safe_artifact_id = validate_runtime_identifier(artifact_id, field_name="artifact_id")
        safe_format = validate_runtime_identifier(format, field_name="format")
        path = _ensure_within_root(self.root, self.dimensions_dir / f"{safe_artifact_id}.{safe_format}")
        return ArtifactLocation(
            artifact_id=safe_artifact_id,
            ref=_ref(self.root, path),
            path=path,
            format=safe_format,
        )

    def rule_packet_location(self, master_id: str) -> ArtifactLocation:
        safe_master_id = validate_runtime_identifier(master_id, field_name="master_id")
        path = _ensure_within_root(self.root, self.rule_packets_dir / f"{safe_master_id}.json")
        return ArtifactLocation(
            artifact_id=safe_master_id,
            ref=_ref(self.root, path),
            path=path,
            format="json",
        )


def latest_run_pointer_location(root: Path | str, *, target_scope_id: str) -> ArtifactLocation:
    root_path = Path(root)
    safe_target_scope_id = validate_runtime_identifier(target_scope_id, field_name="target_scope_id")
    shared_dir = _ensure_within_root(root_path, root_path / "shared")
    latest_runs_dir = _ensure_within_root(root_path, shared_dir / "latest_runs")
    pointer_path = _ensure_within_root(root_path, latest_runs_dir / f"{safe_target_scope_id}.json")
    return ArtifactLocation(
        artifact_id=f"latest_run:{safe_target_scope_id}",
        ref=_ref(root_path, pointer_path),
        path=pointer_path,
        format="json",
    )


def _ensure_within_root(root: Path, path: Path) -> Path:
    resolved_root = root.resolve(strict=False)
    resolved_path = path.resolve(strict=False)
    try:
        resolved_path.relative_to(resolved_root)
    except ValueError as exc:
        msg = f"runtime paths must stay within the artifacts root: {resolved_root}"
        raise ValueError(msg) from exc
    return path


def _ref(root: Path, path: Path) -> str:
    safe_path = _ensure_within_root(root, path)
    return safe_path.relative_to(root).as_posix()


def build_runtime_layout(
    root: Path | str = ARTIFACTS_ROOT,
    *,
    run_id: str,
    create: bool = True,
) -> RuntimeLayout:
    root_path = Path(root)
    safe_run_id = validate_runtime_identifier(run_id, field_name="run_id")

    shared_dir = _ensure_within_root(root_path, root_path / "shared")
    runs_dir = _ensure_within_root(root_path, root_path / "runs")
    run_dir = _ensure_within_root(root_path, runs_dir / safe_run_id)
    dimensions_dir = _ensure_within_root(root_path, run_dir / "dimensions")
    rule_packets_dir = _ensure_within_root(root_path, run_dir / "rule_packets")

    if create:
        for directory in (shared_dir, runs_dir, run_dir, dimensions_dir, rule_packets_dir):
            directory.mkdir(parents=True, exist_ok=True)
    elif not run_dir.is_dir():
        msg = f"run not found: {safe_run_id}"
        raise FileNotFoundError(msg)

    registry_path = _ensure_within_root(root_path, shared_dir / "shared_canonical_identity_registry.json")
    request_path = _ensure_within_root(root_path, run_dir / "request.json")
    artifact_index_path = _ensure_within_root(root_path, run_dir / "artifact_index.json")
    shared_snapshot_path = _ensure_within_root(root_path, run_dir / "shared_snapshot.json")
    runtime_profile_path = _ensure_within_root(root_path, run_dir / "runtime_profile.json")

    return RuntimeLayout(
        root=root_path,
        run_id=safe_run_id,
        shared_dir=shared_dir,
        runs_dir=runs_dir,
        run_dir=run_dir,
        dimensions_dir=dimensions_dir,
        rule_packets_dir=rule_packets_dir,
        shared_registry=ArtifactLocation(
            artifact_id="shared_canonical_identity_registry",
            ref=_ref(root_path, registry_path),
            path=registry_path,
            format="json",
        ),
        request=ArtifactLocation(
            artifact_id="request",
            ref=_ref(root_path, request_path),
            path=request_path,
            format="json",
        ),
        artifact_index=ArtifactLocation(
            artifact_id="artifact_index",
            ref=_ref(root_path, artifact_index_path),
            path=artifact_index_path,
            format="json",
        ),
        shared_snapshot=ArtifactLocation(
            artifact_id="shared_snapshot",
            ref=_ref(root_path, shared_snapshot_path),
            path=shared_snapshot_path,
            format="json",
        ),
        runtime_profile=ArtifactLocation(
            artifact_id="runtime_profile",
            ref=_ref(root_path, runtime_profile_path),
            path=runtime_profile_path,
            format="json",
        ),
    )


def locate_from_ref(root: Path | str, ref: str, *, artifact_id: str | None = None) -> ArtifactLocation:
    root_path = Path(root)
    safe_ref = validate_relative_artifact_path(ref)
    path = _ensure_within_root(root_path, root_path / Path(safe_ref))
    suffix = path.suffix.lstrip(".") or None
    return ArtifactLocation(
        artifact_id=artifact_id or path.stem,
        ref=safe_ref,
        path=path,
        format=suffix,
    )
