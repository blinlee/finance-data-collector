import pytest

from finance_data_collector.runtime.orchestrator import (
    derive_run_id,
    explain_artifact,
    locate_artifact,
    read_artifact,
    run_collection,
    status_for_run,
)
from finance_data_collector.runtime.paths import build_runtime_layout
from finance_data_collector.runtime.storage import persist_json


def _create_legacy_historical_run(root, *, target: str) -> str:
    legacy_run_id = derive_run_id(target)
    layout = build_runtime_layout(root, run_id=legacy_run_id)
    persist_json(
        layout.request,
        {
            "schema_version": "legacy-test",
            "target": {"value": target},
            "runtime_hints": {"source": "legacy-history"},
        },
    )
    persist_json(
        layout.artifact_index,
        {
            "request_ref": layout.request.ref,
            "shared_snapshot_ref": layout.shared_snapshot.ref,
            "artifacts": [],
        },
    )
    persist_json(
        layout.shared_snapshot,
        {
            "coverage": {"datasets": {}, "dimensions": {}},
            "metadata": {"dimension_matrix": {}},
        },
    )
    return legacy_run_id


def test_repeated_runs_for_same_target_get_distinct_run_ids(tmp_path):
    first = run_collection("600519", root=tmp_path, include_packet=True)
    second = run_collection("600519", root=tmp_path, include_packet=False)

    assert first["run_id"] != second["run_id"]
    assert (tmp_path / "runs" / first["run_id"]) != (tmp_path / "runs" / second["run_id"])



def test_latest_run_view_does_not_leak_old_packet_when_new_run_skips_packet(tmp_path):
    run_collection("600519", root=tmp_path, include_packet=True)
    second = run_collection("600519", root=tmp_path, include_packet=False)

    latest = status_for_run("600519", root=tmp_path)

    assert latest["run_id"] == second["run_id"]
    assert latest["rule_packet"] is None



def test_default_locate_read_and_explain_follow_latest_run_but_explicit_run_id_can_reach_history(tmp_path):
    first = run_collection("600519", root=tmp_path, include_packet=True)
    second = run_collection("600519", root=tmp_path, include_packet=False)

    assert status_for_run("600519", root=tmp_path)["run_id"] == second["run_id"]

    with pytest.raises(FileNotFoundError, match="no rule packet has been generated for this run"):
        locate_artifact(tmp_path, "600519", "rule_packet")
    with pytest.raises(FileNotFoundError, match="no rule packet has been generated for this run"):
        read_artifact(tmp_path, "600519", "rule_packet")
    with pytest.raises(FileNotFoundError, match="no rule packet has been generated for this run"):
        explain_artifact(tmp_path, "600519", "rule_packet")

    historical_located = locate_artifact(tmp_path, first["run_id"], "rule_packet")
    historical_read = read_artifact(tmp_path, first["run_id"], "rule_packet")
    historical_explain = explain_artifact(tmp_path, first["run_id"], "rule_packet")

    assert historical_located["ref"] == first["packet_ref"]
    assert historical_read["ref"] == first["packet_ref"]
    assert historical_explain["ref"] == first["packet_ref"]



def test_raw_target_identifier_can_still_reach_legacy_history_when_no_latest_pointer_exists(tmp_path):
    legacy_run_id = _create_legacy_historical_run(tmp_path, target="600519")

    historical_status = status_for_run("600519", root=tmp_path)
    historical_located = locate_artifact(tmp_path, "600519", "request")
    historical_read = read_artifact(tmp_path, "600519", "request")
    historical_explain = explain_artifact(tmp_path, "600519", "request")

    assert historical_status["run_id"] == legacy_run_id
    assert historical_located["ref"] == f"runs/{legacy_run_id}/request.json"
    assert historical_read["ref"] == f"runs/{legacy_run_id}/request.json"
    assert historical_explain["ref"] == f"runs/{legacy_run_id}/request.json"



def test_target_scope_identifier_uses_latest_execution_even_when_legacy_run_dir_exists(tmp_path):
    legacy_run_id = _create_legacy_historical_run(tmp_path, target="600519")
    latest = run_collection("600519", root=tmp_path, include_packet=False)

    assert latest["target_scope_id"] != legacy_run_id
    assert status_for_run("600519", root=tmp_path)["run_id"] == latest["run_id"]
    assert status_for_run(latest["target_scope_id"], root=tmp_path)["run_id"] == latest["run_id"]

    latest_located = locate_artifact(tmp_path, latest["target_scope_id"], "request")
    latest_read = read_artifact(tmp_path, latest["target_scope_id"], "request")
    latest_explain = explain_artifact(tmp_path, latest["target_scope_id"], "request")

    assert latest_located["ref"] == latest["request_ref"]
    assert latest_read["ref"] == latest["request_ref"]
    assert latest_explain["ref"] == latest["request_ref"]

    historical_status = status_for_run(legacy_run_id, root=tmp_path)
    historical_located = locate_artifact(tmp_path, legacy_run_id, "request")
    historical_read = read_artifact(tmp_path, legacy_run_id, "request")
    historical_explain = explain_artifact(tmp_path, legacy_run_id, "request")

    assert historical_status["run_id"] == legacy_run_id
    assert historical_located["ref"] == f"runs/{legacy_run_id}/request.json"
    assert historical_read["ref"] == f"runs/{legacy_run_id}/request.json"
    assert historical_explain["ref"] == f"runs/{legacy_run_id}/request.json"
