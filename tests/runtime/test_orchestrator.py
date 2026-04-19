import json

import pytest

from finance_data_collector.runtime.orchestrator import (
    explain_artifact,
    locate_artifact,
    read_artifact,
    run_collection,
    status_for_run,
)


def test_run_collection_preserves_required_runtime_order_and_returns_lightweight_payload(tmp_path):
    result = run_collection("600519", root=tmp_path)

    assert result["stage_order"] == ["request", "resolve", "build", "index", "snapshot"]
    assert result["packet_ref"] is None
    assert result["request_ref"] == f"runs/{result['run_id']}/request.json"
    assert result["artifact_index_ref"] == f"runs/{result['run_id']}/artifact_index.json"
    assert result["shared_snapshot_ref"] == f"runs/{result['run_id']}/shared_snapshot.json"
    assert result["artifact_count"] == 16
    assert len(result["artifact_refs"]) == result["artifact_count"]
    assert "request" not in result
    assert "shared_snapshot" not in result
    assert (tmp_path / result["request_ref"]).exists()
    assert (tmp_path / result["artifact_index_ref"]).exists()
    assert (tmp_path / result["shared_snapshot_ref"]).exists()

    status = status_for_run(result["run_id"], root=tmp_path)
    assert status["dimension_matrix"]["D13"]["runtime_state"] == "deferred_runtime"
    assert status["dimension_matrix"]["D15"]["runtime_state"] == "not_applicable"


def test_run_collection_can_optionally_cut_a_rule_packet(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    assert result["stage_order"] == ["request", "resolve", "build", "index", "snapshot", "packet"]
    assert result["packet_ref"] == f"runs/{result['run_id']}/rule_packets/technical_analyst.json"
    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))
    assert packet["master_id"] == "technical_analyst"
    assert packet["input_refs"]["request"] == result["request_ref"]
    assert packet["input_refs"]["shared_snapshot"] == result["shared_snapshot_ref"]
    assert len(packet["input_refs"]["artifacts"]) == result["artifact_count"]


def test_runtime_helpers_surface_dimension_state_without_dumping_full_artifacts(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    location = locate_artifact(tmp_path, result["run_id"], "D6")
    assert location["artifact_id"] == "D6.fund_flow"
    assert location["dimension_id"] == "D6"
    assert location["exists"] is True
    assert location["path"].endswith("D6_fund_flow.json")

    preview = read_artifact(tmp_path, result["run_id"], "D6")
    assert preview["artifact_id"] == "D6.fund_flow"
    assert preview["preview"]["coverage_status"] == "source_gap"
    assert preview["preview"]["data_keys"] == ["flow_snapshot", "participant_breakdown", "period_flows"]
    assert "data" not in preview

    explanation = explain_artifact(tmp_path, result["run_id"], "D6")
    assert explanation["artifact_id"] == "D6.fund_flow"
    assert explanation["runtime_state"] == "source_gap"
    assert "source_gap" in explanation["message"]

    deferred_location = locate_artifact(tmp_path, result["run_id"], "D13")
    assert deferred_location["artifact_id"] == "D13.commodity_special"
    assert deferred_location["exists"] is False
    assert deferred_location["runtime_state"] == "deferred_runtime"

    deferred_preview = read_artifact(tmp_path, result["run_id"], "D13")
    assert deferred_preview["preview"]["runtime_state"] == "deferred_runtime"
    assert "intentionally deferred" in deferred_preview["preview"]["message"]

    deferred_explanation = explain_artifact(tmp_path, result["run_id"], "D13")
    assert deferred_explanation["runtime_state"] == "deferred_runtime"
    assert "intentionally deferred" in deferred_explanation["message"]


@pytest.mark.parametrize(
    ("name", "invoke"),
    [
        ("status", lambda root: status_for_run("run_cn_equity_600519", root=root)),
        ("locate", lambda root: locate_artifact(root, "600519", "request")),
        ("read", lambda root: read_artifact(root, "600519", "request")),
        ("explain", lambda root: explain_artifact(root, "600519", "request")),
    ],
)
def test_runtime_helpers_fail_for_missing_runs_without_creating_directories(tmp_path, name, invoke):
    with pytest.raises(FileNotFoundError, match=r"run not found: run_cn_equity_600519"):
        invoke(tmp_path)

    assert not (tmp_path / "shared").exists(), name
    assert not (tmp_path / "runs").exists(), name


def test_runtime_helpers_reject_ambiguous_generic_rule_packet_lookup(tmp_path):
    result = run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="technical_analyst",
    )
    run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="fundamental_analyst",
    )

    expected_message = (
        "ambiguous rule_packet for run "
        f"{result['run_id']}; available packet ids: fundamental_analyst, technical_analyst"
    )

    with pytest.raises(ValueError, match=expected_message):
        locate_artifact(tmp_path, result["run_id"], "rule_packet")
    with pytest.raises(ValueError, match=expected_message):
        read_artifact(tmp_path, result["run_id"], "rule_packet")
    with pytest.raises(ValueError, match=expected_message):
        explain_artifact(tmp_path, result["run_id"], "rule_packet")


def test_runtime_helpers_support_explicit_rule_packet_selection(tmp_path):
    result = run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="technical_analyst",
    )
    run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="fundamental_analyst",
    )

    location = locate_artifact(tmp_path, result["run_id"], "rule_packet:technical_analyst")
    assert location["artifact_id"] == "rule_packet:technical_analyst"
    assert location["ref"] == f"runs/{result['run_id']}/rule_packets/technical_analyst.json"

    preview = read_artifact(tmp_path, result["run_id"], "rule_packet:fundamental_analyst")
    assert preview["artifact_id"] == "rule_packet:fundamental_analyst"
    assert preview["preview"]["master_id"] == "fundamental_analyst"

    explanation = explain_artifact(tmp_path, result["run_id"], "rule_packet:technical_analyst")
    assert explanation["artifact_id"] == "rule_packet:technical_analyst"
    assert "explicit allowlisted refs" in explanation["message"]
