import json

import pytest

from finance_data_collector.runtime.orchestrator import run_collection
from finance_data_collector.runtime.readers import explain_artifact, locate_artifact, read_artifact, status_for_run


def test_run_collection_preserves_required_runtime_order_and_returns_lightweight_payload(tmp_path):
    result = run_collection("600519", root=tmp_path)

    assert result["stage_order"] == ["request", "resolve", "build", "index", "snapshot"]
    assert result["packet_ref"] is None
    assert result["request_ref"] == f"runs/{result['run_id']}/request.json"
    assert result["artifact_index_ref"] == f"runs/{result['run_id']}/artifact_index.json"
    assert result["shared_snapshot_ref"] == f"runs/{result['run_id']}/shared_snapshot.json"
    assert result["artifact_count"] == 0
    assert "request" not in result
    assert "shared_snapshot" not in result
    assert (tmp_path / result["request_ref"]).exists()
    assert (tmp_path / result["artifact_index_ref"]).exists()
    assert (tmp_path / result["shared_snapshot_ref"]).exists()


def test_run_collection_can_optionally_cut_a_rule_packet(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    assert result["stage_order"] == ["request", "resolve", "build", "index", "snapshot", "packet"]
    assert result["packet_ref"] == f"runs/{result['run_id']}/rule_packets/technical_analyst.json"
    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))
    assert packet["master_id"] == "technical_analyst"
    assert packet["input_refs"]["request"] == result["request_ref"]
    assert packet["input_refs"]["shared_snapshot"] == result["shared_snapshot_ref"]
    assert packet["input_refs"]["artifacts"] == []


def test_runtime_readers_keep_locate_read_and_explain_separate_from_bulk_artifact_bodies(tmp_path):
    result = run_collection("600519", root=tmp_path)

    location = locate_artifact(tmp_path, result["run_id"], "shared_snapshot")
    assert location["artifact_id"] == "shared_snapshot"
    assert location["ref"] == result["shared_snapshot_ref"]
    assert location["path"].endswith("shared_snapshot.json")

    preview = read_artifact(tmp_path, result["run_id"], "shared_snapshot")
    assert preview["artifact_id"] == "shared_snapshot"
    assert preview["ref"] == result["shared_snapshot_ref"]
    assert "preview" in preview
    assert "market_data" not in preview
    assert set(preview["preview"]) == {"target_context", "coverage", "dimension_refs"}

    explanation = explain_artifact(tmp_path, result["run_id"], "shared_snapshot")
    assert explanation["artifact_id"] == "shared_snapshot"
    assert "compact cross-dimension view" in explanation["message"]


@pytest.mark.parametrize(
    ("name", "invoke"),
    [
        ("status", lambda root: status_for_run("run_cn_equity_600519", root=root)),
        ("locate", lambda root: locate_artifact(root, "600519", "request")),
        ("read", lambda root: read_artifact(root, "600519", "request")),
        ("explain", lambda root: explain_artifact(root, "600519", "request")),
    ],
)
def test_runtime_readers_fail_for_missing_runs_without_creating_directories(tmp_path, name, invoke):
    with pytest.raises(FileNotFoundError, match=r"run not found: run_cn_equity_600519"):
        invoke(tmp_path)

    assert not (tmp_path / "shared").exists(), name
    assert not (tmp_path / "runs").exists(), name


def test_runtime_readers_reject_ambiguous_generic_rule_packet_lookup(tmp_path):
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


def test_runtime_readers_support_explicit_rule_packet_selection(tmp_path):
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
