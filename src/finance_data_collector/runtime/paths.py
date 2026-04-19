from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from finance_data_collector.models.common import validate_relative_artifact_path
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
    registry: ArtifactLocation
    request: ArtifactLocation
    artifact_index: ArtifactLocation
    shared_snapshot: ArtifactLocation

    def dimension_location(self, artifact_id: str, format: str) -> ArtifactLocation:
        filename = f"{artifact_id}.{format}"
        path = self.dimensions_dir / filename
        return ArtifactLocation(
            artifact_id=artifact_id,
            ref=_ref(self.root, path),
            path=path,
            format=format,
        )

    def rule_packet_location(self, master_id: str) -> ArtifactLocation:
        path = self.rule_packets_dir / f"{master_id}.json"
        return ArtifactLocation(
            artifact_id=master_id,
            ref=_ref(self.root, path),
            path=path,
            format="json",
        )


def _ref(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def build_runtime_layout(root: Path | str = ARTIFACTS_ROOT, *, run_id: str) -> RuntimeLayout:
    root_path = Path(root)
    shared_dir = root_path / "shared"
    runs_dir = root_path / "runs"
    run_dir = runs_dir / run_id
    dimensions_dir = run_dir / "dimensions"
    rule_packets_dir = run_dir / "rule_packets"

    for directory in (shared_dir, runs_dir, run_dir, dimensions_dir, rule_packets_dir):
        directory.mkdir(parents=True, exist_ok=True)

    registry_path = shared_dir / "shared_canonical_identity_registry.json"
    request_path = run_dir / "request.json"
    artifact_index_path = run_dir / "artifact_index.json"
    shared_snapshot_path = run_dir / "shared_snapshot.json"

    return RuntimeLayout(
        root=root_path,
        run_id=run_id,
        shared_dir=shared_dir,
        runs_dir=runs_dir,
        run_dir=run_dir,
        dimensions_dir=dimensions_dir,
        rule_packets_dir=rule_packets_dir,
        registry=ArtifactLocation(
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
    )


def locate_from_ref(root: Path | str, ref: str, *, artifact_id: str | None = None) -> ArtifactLocation:
    root_path = Path(root)
    safe_ref = validate_relative_artifact_path(ref)
    path = root_path / Path(safe_ref)
    suffix = path.suffix.lstrip(".") or None
    return ArtifactLocation(
        artifact_id=artifact_id or path.stem,
        ref=safe_ref,
        path=path,
        format=suffix,
    )
