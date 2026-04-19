import pytest

from finance_data_collector.runtime.orchestrator import (
    explain_artifact,
    locate_artifact,
    read_artifact,
    run_collection,
    status_for_run,
)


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
