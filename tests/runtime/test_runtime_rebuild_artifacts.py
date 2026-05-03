from __future__ import annotations

from pathlib import Path

from finance_data_collector.runtime_rebuild_artifacts import (
    EXPECTED_DIMENSIONS,
    LIVE_WAVE,
    build_task1_artifacts,
    validate_task1_artifacts,
)


def test_task1_generator_emits_required_inventory_family(tmp_path: Path) -> None:
    project_root = Path(__file__).resolve().parents[2]
    output_root = tmp_path / "task-01"

    manifest_path = build_task1_artifacts(project_root, output_root)

    assert manifest_path.exists()
    errors = validate_task1_artifacts(project_root, output_root)
    assert errors == []

    import json

    payload = json.loads((output_root / "task-01-runtime-ownership-inventory.json").read_text(encoding="utf-8"))
    assert payload["command_records"]["generate"]["command"] == "scripts/runtime-rebuild-artifacts generate-task1"
    assert payload["command_records"]["validate"]["command"] == "scripts/runtime-rebuild-artifacts validate-task1"


def test_task1_owner_slot_matrix_covers_all_17_dimensions(tmp_path: Path) -> None:
    project_root = Path(__file__).resolve().parents[2]
    output_root = tmp_path / "task-01"
    build_task1_artifacts(project_root, output_root)

    import json

    payload = json.loads((output_root / "task-01-owner-slot-baseline-matrix.json").read_text(encoding="utf-8"))
    ids = [row["dimension"] for row in payload["findings"]["dimensions"]]
    assert ids == EXPECTED_DIMENSIONS
    gaps = {row["dimension"]: row["owner_kind"] for row in payload["findings"]["dimensions"] if row["status"] == "gap"}
    assert gaps["D11"] == "missing_dimension_module"
    assert gaps["D13"] == "orchestrator_only"


def test_task1_live_wave_inventory_tracks_canonical_dimension_owned_fetch_surfaces(tmp_path: Path) -> None:
    project_root = Path(__file__).resolve().parents[2]
    output_root = tmp_path / "task-01"
    build_task1_artifacts(project_root, output_root)

    import json

    payload = json.loads((output_root / "task-01-live-wave-entrypoint-inventory.json").read_text(encoding="utf-8"))
    rows = payload["findings"]["dimensions"]
    ids = [row["dimension"] for row in rows]
    assert ids == LIVE_WAVE
    assert all(row["current_fetch_owner"] == row["dimension_owner_module"] for row in rows)
    assert all(row["status"] == "dimension_owned_canonical" for row in rows)
