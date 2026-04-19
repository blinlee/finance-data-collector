from __future__ import annotations

from pathlib import Path
from typing import Any

from finance_data_collector.runtime.orchestrator import resolve_run_id
from finance_data_collector.runtime.paths import ArtifactLocation, build_runtime_layout
from finance_data_collector.runtime.storage import load_json
from finance_data_collector.settings import ARTIFACTS_ROOT


def _layout_for(identifier: str, *, root: Path | str = ARTIFACTS_ROOT):
    run_id = resolve_run_id(identifier, root=root)
    return build_runtime_layout(root, run_id=run_id, create=False)


def _rule_packet_location(layout, artifact_id: str) -> ArtifactLocation:
    if artifact_id == "rule_packet":
        packet_files = sorted(layout.rule_packets_dir.glob("*.json"))
        if not packet_files:
            msg = "no rule packet has been generated for this run"
            raise FileNotFoundError(msg)
        if len(packet_files) > 1:
            available_packet_ids = ", ".join(packet_path.stem for packet_path in packet_files)
            msg = (
                f"ambiguous rule_packet for run {layout.run_id}; "
                f"available packet ids: {available_packet_ids}"
            )
            raise ValueError(msg)
        packet_path = packet_files[0]
        return ArtifactLocation(
            artifact_id=packet_path.stem,
            ref=packet_path.relative_to(layout.root).as_posix(),
            path=packet_path,
            format="json",
        )

    if artifact_id.startswith("rule_packet:"):
        return layout.rule_packet_location(artifact_id.split(":", 1)[1])

    msg = f"unsupported artifact_id: {artifact_id}"
    raise KeyError(msg)


def _resolve_location(identifier: str, artifact_id: str, *, root: Path | str = ARTIFACTS_ROOT) -> ArtifactLocation:
    layout = _layout_for(identifier, root=root)
    if artifact_id == "request":
        return layout.request
    if artifact_id == "artifact_index":
        return layout.artifact_index
    if artifact_id == "shared_snapshot":
        return layout.shared_snapshot
    if artifact_id.startswith("rule_packet"):
        return _rule_packet_location(layout, artifact_id)

    msg = f"unsupported artifact_id: {artifact_id}"
    raise KeyError(msg)


def locate_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    location = _resolve_location(identifier, artifact_id, root=root)
    return {
        "action": "locate",
        "ok": True,
        "run_id": resolve_run_id(identifier, root=root),
        "artifact_id": artifact_id,
        "ref": location.ref,
        "path": location.path.as_posix(),
        "format": location.format,
        "exists": location.path.exists(),
    }


def _request_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "target": payload["target"],
        "as_of": payload.get("as_of"),
        "runtime_hints": payload.get("runtime_hints", {}),
    }


def _artifact_index_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "request_ref": payload["request_ref"],
        "shared_snapshot_ref": payload["shared_snapshot_ref"],
        "artifact_count": len(payload.get("artifacts", [])),
        "artifacts": [
            {
                "artifact_id": artifact["artifact_id"],
                "coverage_status": artifact["coverage_status"],
                "path": artifact["path"],
            }
            for artifact in payload.get("artifacts", [])
        ],
    }


def _shared_snapshot_preview(payload: dict[str, Any]) -> dict[str, Any]:
    metadata = payload["metadata"]
    return {
        "target_context": metadata["target_context"],
        "coverage": payload["coverage"],
        "dimension_refs": metadata.get("dimension_artifacts", []),
    }


def _rule_packet_preview(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "master_id": payload["master_id"],
        "run_scope_ref": payload.get("run_scope_ref"),
        "input_refs": payload["input_refs"],
        "uncertainty_flags": payload.get("uncertainty_flags", []),
        "missing_data_flags": payload.get("missing_data_flags", []),
    }


def read_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    location = _resolve_location(identifier, artifact_id, root=root)
    payload = load_json(location)

    preview_builders = {
        "request": _request_preview,
        "artifact_index": _artifact_index_preview,
        "shared_snapshot": _shared_snapshot_preview,
    }
    preview_builder = preview_builders.get(artifact_id, _rule_packet_preview)

    return {
        "action": "read",
        "ok": True,
        "run_id": resolve_run_id(identifier, root=root),
        "artifact_id": artifact_id,
        "ref": location.ref,
        "preview": preview_builder(payload),
    }


def explain_artifact(root: Path | str, identifier: str, artifact_id: str) -> dict[str, Any]:
    location = _resolve_location(identifier, artifact_id, root=root)

    messages = {
        "request": (
            "request captures the fail-fast run input before resolution and should remain small and explicit"
        ),
        "artifact_index": (
            "artifact_index is discovery metadata for locate/status flows rather than the default analysis payload"
        ),
        "shared_snapshot": (
            "shared_snapshot is a compact cross-dimension view; use locate/read for deeper drill-down instead of turning CLI stdout into the data plane"
        ),
    }
    message = messages.get(
        artifact_id,
        "rule_packet is an optional downstream handoff artifact with explicit allowlisted refs",
    )

    return {
        "action": "explain",
        "ok": True,
        "run_id": resolve_run_id(identifier, root=root),
        "artifact_id": artifact_id,
        "ref": location.ref,
        "message": message,
    }


def status_for_run(identifier: str, *, root: Path | str = ARTIFACTS_ROOT) -> dict[str, Any]:
    layout = _layout_for(identifier, root=root)
    artifact_index = load_json(layout.artifact_index)
    shared_snapshot = load_json(layout.shared_snapshot)

    coverage = shared_snapshot.get("coverage", {})
    return {
        "action": "status",
        "ok": True,
        "run_id": layout.run_id,
        "request_ref": artifact_index["request_ref"],
        "shared_snapshot_ref": artifact_index["shared_snapshot_ref"],
        "artifact_count": len(artifact_index.get("artifacts", [])),
        "coverage_summary": {
            "datasets": coverage.get("datasets", {}),
            "dimensions": coverage.get("dimensions", {}),
        },
        "available_artifacts": [artifact["artifact_id"] for artifact in artifact_index.get("artifacts", [])],
    }
