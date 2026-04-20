import json
from pathlib import Path

import pytest

from finance_data_collector.models.identity import SharedCanonicalIdentityRegistry
from finance_data_collector.runtime import orchestrator as runtime_orchestrator
from finance_data_collector.runtime import readers as runtime_readers
from finance_data_collector.runtime.orchestrator import (
    explain_artifact,
    locate_artifact,
    read_artifact,
    run_collection,
    status_for_run,
)


def test_run_collection_preserves_required_runtime_order_and_returns_lightweight_payload(tmp_path):
    result = run_collection("600519", root=tmp_path)

    assert result["stage_order"] == ["request", "resolve", "build", "index", "shared_registry", "snapshot"]
    assert result["packet_ref"] is None
    assert result["request_ref"] == f"runs/{result['run_id']}/request.json"
    assert result["artifact_index_ref"] == f"runs/{result['run_id']}/artifact_index.json"
    assert result["shared_snapshot_ref"] == f"runs/{result['run_id']}/shared_snapshot.json"
    assert result["artifact_count"] == 17
    assert len(result["artifact_refs"]) == result["artifact_count"]
    assert "request" not in result
    assert "shared_snapshot" not in result
    assert (tmp_path / result["request_ref"]).exists()
    assert (tmp_path / result["artifact_index_ref"]).exists()
    assert (tmp_path / result["shared_snapshot_ref"]).exists()

    status = status_for_run(result["run_id"], root=tmp_path)
    assert status["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert status["dimension_matrix"]["D15"]["runtime_state"] == "not_applicable"
    assert status["dimension_matrix"]["D15"]["attempted_providers"] == []
    assert status["dimension_matrix"]["D15"]["source_providers"] == []


def test_run_collection_can_optionally_cut_a_rule_packet(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    assert result["stage_order"] == ["request", "resolve", "build", "index", "shared_registry", "snapshot", "packet"]
    assert result["packet_ref"] == f"runs/{result['run_id']}/rule_packets/technical_analyst.json"
    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))
    assert packet["master_id"] == "technical_analyst"
    assert packet["input_refs"]["request"] == result["request_ref"]
    assert packet["input_refs"]["shared_snapshot"] == result["shared_snapshot_ref"]
    assert len(packet["input_refs"]["artifacts"]) == result["artifact_count"]
    assert packet["dimension_states"]["D1"] == "source_gap"
    assert packet["dimension_states"]["D13"] == "not_applicable"
    assert {artifact["artifact_id"] for artifact in packet["input_refs"]["artifacts"]} >= {
        "D1.quote_snapshot",
        "D13.commodity_special",
    }


def test_run_collection_keeps_unknown_cn_a_convertible_mapping_as_not_applicable(tmp_path):
    result = run_collection("SZ000001", root=tmp_path)

    status = status_for_run(result["run_id"], root=tmp_path)
    d15_status = status["dimension_matrix"]["D15"]

    assert d15_status["runtime_state"] == "not_applicable"
    assert d15_status["attempted_providers"] == []
    assert d15_status["source_providers"] == []
    assert d15_status["missing_reasons"] == [
        "convertible bond mapping is not available for this target, so convertible linkage is not applicable in P1"
    ]
    assert d15_status["uncertainty_flags"] == []


def test_runtime_helpers_surface_dimension_state_without_dumping_full_artifacts(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    location = locate_artifact(tmp_path, result["run_id"], "D6")
    assert location["artifact_id"] == "D6.fund_flow"
    assert location["dimension_id"] == "D6"
    assert location["runtime_mode"] == "real_fetch"
    assert location["exists"] is True
    assert location["path"].endswith("D6_fund_flow.json")

    preview = read_artifact(tmp_path, result["run_id"], "D6")
    assert preview["artifact_id"] == "D6.fund_flow"
    assert preview["preview"]["coverage_status"] == "gated_before_enablement"
    assert preview["preview"]["runtime_mode"] == "real_fetch"
    assert preview["preview"]["data_keys"] == ["flow_snapshot", "participant_breakdown", "period_flows"]
    assert preview["preview"]["attempted_providers"] == []
    assert any(
        attempt["provider"] == "jin10_etf_flows" and attempt["attempted"] is False
        for attempt in preview["preview"]["provider_attempts"]
    )
    assert "data" not in preview

    explanation = explain_artifact(tmp_path, result["run_id"], "D6")
    assert explanation["artifact_id"] == "D6.fund_flow"
    assert explanation["runtime_state"] == "gated_before_enablement"
    assert explanation["runtime_mode"] == "real_fetch"
    assert explanation["attempted_providers"] == []
    assert "gated_before_enablement" in explanation["message"]

    d13_location = locate_artifact(tmp_path, result["run_id"], "D13")
    assert d13_location["artifact_id"] == "D13.commodity_special"
    assert d13_location["exists"] is True
    assert d13_location["runtime_state"] == "not_applicable"
    assert d13_location["ref"] == f"runs/{result['run_id']}/dimensions/D13_commodity_special.json"
    assert d13_location["path"].endswith("D13_commodity_special.json")

    status = status_for_run(result["run_id"], root=tmp_path)
    d10_status = status["dimension_matrix"]["D10"]
    assert d10_status["runtime_state"] == "source_gap"
    assert d10_status["runtime_mode"] == "real_fetch"
    assert d10_status["attempted_providers"] == ["akshare"]
    d13_status = status["dimension_matrix"]["D13"]
    assert d13_status["delivery_class"] == "conditional_must_implement"
    assert d13_status["runtime_state"] == "not_applicable"
    assert d13_status["ref"] == d13_location["ref"]
    assert d13_status["path"] == "dimensions/D13_commodity_special.json"

    d13_preview = read_artifact(tmp_path, result["run_id"], "D13")
    assert d13_preview["ref"] == d13_location["ref"]
    assert d13_preview["preview"]["coverage_status"] == "not_applicable"
    assert d13_preview["preview"]["runtime_state"] == "not_applicable"
    assert d13_preview["preview"]["runtime_mode"] == "real_fetch"
    assert d13_preview["preview"]["attempted_providers"] == []

    d13_explanation = explain_artifact(tmp_path, result["run_id"], "D13")
    assert d13_explanation["runtime_state"] == "not_applicable"
    assert d13_explanation["runtime_mode"] == "real_fetch"
    assert d13_explanation["ref"] == d13_location["ref"]
    assert "not_applicable" in d13_explanation["message"]


def test_runtime_helpers_remain_readable_for_legacy_dimension_entries_without_runtime_mode(tmp_path):
    result = run_collection("600519", root=tmp_path)
    artifact_index_path = tmp_path / result["artifact_index_ref"]
    artifact_index = json.loads(artifact_index_path.read_text(encoding="utf-8"))

    for dimension_id in ["D15", "D10", "D13"]:
        artifact_index["dimensions"][dimension_id].pop("runtime_mode", None)

    artifact_index_path.write_text(json.dumps(artifact_index, ensure_ascii=False, indent=2), encoding="utf-8")

    status = status_for_run(result["run_id"], root=tmp_path)
    assert status["dimension_matrix"]["D15"]["runtime_mode"] == "real_fetch"
    assert status["dimension_matrix"]["D10"]["runtime_mode"] == "real_fetch"
    assert status["dimension_matrix"]["D13"]["runtime_mode"] == "real_fetch"

    location = locate_artifact(tmp_path, result["run_id"], "D10")
    preview = read_artifact(tmp_path, result["run_id"], "D10")
    explanation = explain_artifact(tmp_path, result["run_id"], "D10")

    assert location["runtime_mode"] == "real_fetch"
    assert preview["preview"]["runtime_mode"] == "real_fetch"
    assert explanation["runtime_mode"] == "real_fetch"

    d13_location = locate_artifact(tmp_path, result["run_id"], "D13")
    d13_preview = read_artifact(tmp_path, result["run_id"], "D13")
    d13_explanation = explain_artifact(tmp_path, result["run_id"], "D13")

    assert d13_location["runtime_mode"] == "real_fetch"
    assert d13_preview["preview"]["runtime_mode"] == "real_fetch"
    assert d13_explanation["runtime_mode"] == "real_fetch"


def test_shared_snapshot_and_registry_previews_surface_identity_registry_ref(tmp_path):
    result = run_collection("600519", root=tmp_path)

    snapshot_preview = read_artifact(tmp_path, result["run_id"], "shared_snapshot")
    registry_explanation = explain_artifact(tmp_path, result["run_id"], "shared_canonical_identity_registry")

    assert snapshot_preview["preview"]["identity_registry_ref"] == result["shared_registry_ref"]
    assert registry_explanation["artifact_id"] == "shared_canonical_identity_registry"
    assert registry_explanation["ref"] == result["shared_registry_ref"]
    assert "shared canonical identity registry" in registry_explanation["message"]

    persisted_snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))
    assert persisted_snapshot["metadata"]["identity_registry_ref"] == result["shared_registry_ref"]


def test_shared_snapshot_builder_sees_persisted_registry_for_current_run(tmp_path, monkeypatch):
    original_builder = runtime_orchestrator._build_shared_snapshot
    observed: dict[str, object] = {}

    def wrapped_builder(layout, *, target_context, records, payloads, generated_at):
        observed["registry_exists"] = layout.shared_registry.path.exists()
        observed["registry_ref"] = layout.shared_registry.ref
        if layout.shared_registry.path.exists():
            registry = SharedCanonicalIdentityRegistry.model_validate_json(
                layout.shared_registry.path.read_text(encoding="utf-8")
            )
            observed["canonical_ids"] = [
                entry.canonical_identity.canonical_id for entry in registry.entries
            ]
        return original_builder(
            layout,
            target_context=target_context,
            records=records,
            payloads=payloads,
            generated_at=generated_at,
        )

    monkeypatch.setattr(runtime_orchestrator, "_build_shared_snapshot", wrapped_builder)

    result = run_collection("600519", root=tmp_path)

    assert observed["registry_exists"] is True
    assert observed["registry_ref"] == result["shared_registry_ref"]
    assert "equity.cn.600519" in observed["canonical_ids"]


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


def test_runtime_readers_module_matches_orchestrator_dimension_surfaces(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    assert runtime_readers.status_for_run(result["run_id"], root=tmp_path) == status_for_run(
        result["run_id"], root=tmp_path
    )
    assert runtime_readers.locate_artifact(tmp_path, result["run_id"], "D6") == locate_artifact(
        tmp_path, result["run_id"], "D6"
    )
    assert runtime_readers.locate_artifact(tmp_path, result["run_id"], "D13") == locate_artifact(
        tmp_path, result["run_id"], "D13"
    )
    assert runtime_readers.read_artifact(tmp_path, result["run_id"], "D6") == read_artifact(
        tmp_path, result["run_id"], "D6"
    )
    assert runtime_readers.read_artifact(tmp_path, result["run_id"], "D13") == read_artifact(
        tmp_path, result["run_id"], "D13"
    )
    assert runtime_readers.explain_artifact(tmp_path, result["run_id"], "D13") == explain_artifact(
        tmp_path, result["run_id"], "D13"
    )


def test_runtime_helpers_resolve_generic_rule_packet_to_latest_execution_for_target(tmp_path):
    first = run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="technical_analyst",
    )
    second = run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="fundamental_analyst",
    )

    latest_location = locate_artifact(tmp_path, "600519", "rule_packet")
    latest_preview = read_artifact(tmp_path, "600519", "rule_packet")
    latest_explanation = explain_artifact(tmp_path, "600519", "rule_packet")

    assert latest_location["ref"] == second["packet_ref"]
    assert latest_preview["ref"] == second["packet_ref"]
    assert latest_explanation["ref"] == second["packet_ref"]
    assert latest_location["ref"] != first["packet_ref"]


def test_runtime_dimension_matrix_marks_default_ah_routes_as_attempted_source_gap_when_no_data_returns(tmp_path):
    result = run_collection("600519", root=tmp_path)

    status = status_for_run(result["run_id"], root=tmp_path)

    expected_attempts = {
        "D9": ["akshare"],
        "D10": ["akshare"],
        "D11": ["akshare"],
        "D16": ["fred"],
        "D17": ["local_derived"],
    }
    expected_sources = {
        "D9": [],
        "D10": [],
        "D11": [],
        "D16": [],
        "D17": ["local_derived"],
    }

    for dimension_id in ["D9", "D10", "D11", "D16", "D17"]:
        dimension_status = status["dimension_matrix"][dimension_id]
        assert dimension_status["coverage_status"] == "source_gap"
        assert dimension_status["runtime_state"] == "source_gap"
        assert dimension_status["runtime_mode"] == "real_fetch"
        assert dimension_status["source_providers"] == expected_sources[dimension_id]
        assert dimension_status["fixture_source_providers"] == []
        assert dimension_status["attempted_providers"] == expected_attempts[dimension_id]
        assert any(attempt["outcome"] == "insufficient" for attempt in dimension_status["provider_attempts"])


def test_runtime_surfaces_source_gap_truth_when_default_route_runs_without_data(tmp_path):
    result = run_collection("CSI300", root=tmp_path)

    status = status_for_run(result["run_id"], root=tmp_path)
    d4_status = status["dimension_matrix"]["D4"]
    preview = read_artifact(tmp_path, result["run_id"], "D4")

    assert d4_status["runtime_state"] == "source_gap"
    assert d4_status["runtime_mode"] == "real_fetch"
    assert d4_status["coverage_status"] == "source_gap"
    assert d4_status["source_providers"] == ["akshare"]
    assert d4_status["fixture_source_providers"] == []
    assert status["coverage_summary"]["dimensions"]["D4"] == "source_gap"
    assert preview["preview"]["coverage_status"] == "source_gap"
    assert preview["preview"]["attempted_providers"] == ["akshare"]
    assert any(attempt["outcome"] == "insufficient" for attempt in d4_status["provider_attempts"])


def test_shared_snapshot_preview_keeps_attempted_source_gap_routes_internally_consistent(tmp_path):
    result = run_collection("600519", root=tmp_path)

    snapshot_preview = read_artifact(tmp_path, result["run_id"], "shared_snapshot")
    persisted_snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))

    section_paths = {
        "D9": ("news_or_sentiment", "news_digest", []),
        "D10": ("news_or_sentiment", "research_digest", []),
        "D11": ("news_or_sentiment", "sentiment_digest", []),
        "D16": ("news_or_sentiment", "external_context", []),
        "D17": ("market_data", "global_regime", ["local_derived"]),
    }

    for dimension_id, (section_name, entry_name, expected_sources) in section_paths.items():
        matrix_entry = snapshot_preview["preview"]["dimension_matrix"][dimension_id]
        dimension_preview = read_artifact(tmp_path, result["run_id"], dimension_id)

        assert dimension_preview["preview"]["coverage_status"] == "source_gap"
        assert dimension_preview["preview"]["runtime_mode"] == "real_fetch"
        assert dimension_preview["preview"]["source_providers"] == expected_sources
        assert dimension_preview["preview"]["fixture_source_providers"] == []
        assert snapshot_preview["preview"]["coverage"]["dimensions"][dimension_id] == "source_gap"
        assert persisted_snapshot["coverage"]["dimensions"][dimension_id] == "source_gap"
        assert persisted_snapshot[section_name][entry_name]["coverage_status"] == "source_gap"
        assert persisted_snapshot[section_name][entry_name]["runtime_mode"] == "real_fetch"
        assert persisted_snapshot["data_sources"]["dimensions"][dimension_id] == expected_sources
        assert persisted_snapshot["data_sources"]["fixture_dimensions"] == {}
        assert snapshot_preview["preview"]["coverage"]["dimensions"][dimension_id] == matrix_entry["coverage_status"]
        assert matrix_entry["runtime_state"] == "source_gap"


def test_shared_snapshot_preview_preserves_attempted_source_gap_truth_for_default_routes(tmp_path):
    result = run_collection("600519", root=tmp_path)

    snapshot_preview = read_artifact(tmp_path, result["run_id"], "shared_snapshot")
    persisted_snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))
    d12_matrix_entry = snapshot_preview["preview"]["dimension_matrix"]["D12"]

    assert snapshot_preview["preview"]["coverage"]["dimensions"]["D12"] == "source_gap"
    assert persisted_snapshot["coverage"]["dimensions"]["D12"] == "source_gap"
    assert persisted_snapshot["financial_data"]["event_rule_metadata"]["coverage_status"] == "source_gap"
    assert persisted_snapshot["financial_data"]["event_rule_metadata"]["runtime_mode"] == "real_fetch"
    assert d12_matrix_entry["coverage_status"] == "source_gap"
    assert d12_matrix_entry["runtime_state"] == "source_gap"
    assert d12_matrix_entry["attempted_providers"] == ["akshare"]
    assert d12_matrix_entry["source_providers"] == ["akshare"]
    assert d12_matrix_entry["fixture_source_providers"] == []


def test_dimension_execution_truth_does_not_treat_route_metadata_as_real_execution():
    truth = runtime_orchestrator._dimension_execution_truth(
        dimension_id="D1",
        target_class="a_share_equity",
        coverage_status=runtime_orchestrator.CoverageStatus.AVAILABLE,
        raw_source_providers=[],
    )

    assert truth.runtime_mode == runtime_orchestrator.RuntimeMode.REAL_FETCH
    assert truth.source_providers == []
    assert truth.fixture_source_providers == []
    assert [attempt.provider for attempt in truth.provider_attempts] == ["akshare"]
    assert truth.provider_attempts[0].attempted is False
    assert truth.provider_attempts[0].outcome == "not_attempted"
    assert runtime_orchestrator.derive_runtime_state(
        runtime_orchestrator.CoverageStatus.AVAILABLE,
        truth.provider_attempts,
    ) == "not_attempted_yet"


def test_shared_snapshot_dataset_coverage_does_not_outrun_dimension_truth(tmp_path):
    result = run_collection("600519", root=tmp_path)

    snapshot_preview = read_artifact(tmp_path, result["run_id"], "shared_snapshot")
    persisted_snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))

    assert snapshot_preview["preview"]["coverage"]["dimensions"]["D9"] == "source_gap"
    assert snapshot_preview["preview"]["coverage"]["dimensions"]["D10"] == "source_gap"
    assert snapshot_preview["preview"]["coverage"]["dimensions"]["D11"] == "source_gap"
    assert snapshot_preview["preview"]["coverage"]["dimensions"]["D16"] == "source_gap"
    assert persisted_snapshot["coverage"]["datasets"]["news_or_sentiment"] == "source_gap"


@pytest.mark.parametrize(
    ("dimension_statuses", "expected_dataset_status"),
    [
        (("available", "source_gap"), runtime_orchestrator.CoverageStatus.SOURCE_GAP),
        (("available", "runtime_failed"), runtime_orchestrator.CoverageStatus.RUNTIME_FAILED),
        (("available", "gated_before_enablement"), runtime_orchestrator.CoverageStatus.SOURCE_GAP),
        (("available", "not_attempted_yet"), runtime_orchestrator.CoverageStatus.SOURCE_GAP),
    ],
)
def test_dataset_coverage_mixed_states_do_not_surface_as_available(
    dimension_statuses, expected_dataset_status
):
    dataset_status = runtime_orchestrator._dataset_coverage_from_dimensions(*dimension_statuses)

    assert dataset_status is not runtime_orchestrator.CoverageStatus.AVAILABLE
    assert dataset_status == expected_dataset_status


def test_runtime_helpers_support_explicit_rule_packet_selection(tmp_path):
    first = run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="technical_analyst",
    )
    second = run_collection(
        "600519",
        root=tmp_path,
        include_packet=True,
        packet_master_id="fundamental_analyst",
    )

    first_location = locate_artifact(tmp_path, first["run_id"], "rule_packet:technical_analyst")
    assert first_location["artifact_id"] == "rule_packet:technical_analyst"
    assert first_location["ref"] == f"runs/{first['run_id']}/rule_packets/technical_analyst.json"

    second_preview = read_artifact(tmp_path, second["run_id"], "rule_packet:fundamental_analyst")
    assert second_preview["artifact_id"] == "rule_packet:fundamental_analyst"
    assert second_preview["preview"]["master_id"] == "fundamental_analyst"

    explanation = explain_artifact(tmp_path, first["run_id"], "rule_packet:technical_analyst")
    assert explanation["artifact_id"] == "rule_packet:technical_analyst"
    assert "explicit allowlisted refs" in explanation["message"]


def test_runtime_dimension_matrix_surfaces_gated_before_enablement_without_source_gap_leakage(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    status = status_for_run(result["run_id"], root=tmp_path)
    d6_status = status["dimension_matrix"]["D6"]
    preview = read_artifact(tmp_path, result["run_id"], "D6")
    snapshot_preview = read_artifact(tmp_path, result["run_id"], "shared_snapshot")
    persisted_snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))

    assert d6_status["runtime_state"] == "gated_before_enablement"
    assert d6_status["runtime_mode"] == "real_fetch"
    assert d6_status["coverage_status"] == "gated_before_enablement"
    assert d6_status["attempted_providers"] == []
    assert d6_status["source_providers"] == []
    assert d6_status["fixture_source_providers"] == []
    assert any(attempt["outcome"] == "gated_before_enablement" for attempt in d6_status["provider_attempts"])
    assert preview["preview"]["coverage_status"] == "gated_before_enablement"
    assert preview["preview"]["attempted_providers"] == []
    assert preview["preview"]["source_providers"] == []
    assert status["coverage_summary"]["dimensions"]["D6"] == "gated_before_enablement"
    assert snapshot_preview["preview"]["coverage"]["dimensions"]["D6"] == "gated_before_enablement"
    assert snapshot_preview["preview"]["dimension_matrix"]["D6"]["source_providers"] == []
    assert persisted_snapshot["data_sources"]["dimensions"]["D6"] == []


def test_artifact_index_surfaces_runtime_truth_for_non_executed_routes(tmp_path):
    expectations = [
        ("00700.HK", "D6.fund_flow", "gated_before_enablement"),
        ("CSI300", "D4.valuation_ratios", "source_gap"),
        ("510300", "D7.market_structure", "source_gap"),
    ]

    for target, artifact_id, expected_status in expectations:
        result = run_collection(target, root=tmp_path)
        artifact_index_preview = read_artifact(tmp_path, result["run_id"], "artifact_index")
        persisted_index = json.loads((tmp_path / result["artifact_index_ref"]).read_text(encoding="utf-8"))

        preview_entry = next(artifact for artifact in artifact_index_preview["preview"]["artifacts"] if artifact["artifact_id"] == artifact_id)
        persisted_entry = next(artifact for artifact in persisted_index["artifacts"] if artifact["artifact_id"] == artifact_id)

        assert preview_entry["coverage_status"] == expected_status
        assert persisted_entry["coverage_status"] == expected_status
        assert preview_entry["runtime_mode"] == persisted_entry["runtime_mode"]


@pytest.mark.parametrize(
    ("target", "dimension_id", "expected_status", "snapshot_checks"),
    [
        (
            "00700.HK",
            "D6",
            "gated_before_enablement",
            [("financial_data", "fund_flow", "missing_reasons")],
        ),
        (
            "CSI300",
            "D4",
            "source_gap",
            [],
        ),
        (
            "510300",
            "D7",
            "source_gap",
            [("financial_data", "market_structure", "missing_reasons")],
        ),
    ],
)
def test_dimension_payloads_and_previews_preserve_runtime_truth_metadata(
    tmp_path,
    target: str,
    dimension_id: str,
    expected_status: str,
    snapshot_checks: list[tuple[str, str, str]],
):
    result = run_collection(target, root=tmp_path)

    preview = read_artifact(tmp_path, result["run_id"], dimension_id)
    locate_payload = locate_artifact(tmp_path, result["run_id"], dimension_id)
    persisted_dimension = json.loads(Path(locate_payload["path"]).read_text(encoding="utf-8"))
    persisted_snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))

    assert preview["preview"]["coverage_status"] == expected_status

    assert persisted_dimension["coverage_status"] == expected_status
    assert persisted_dimension["state"]["coverage_status"] == expected_status
    assert persisted_dimension["runtime_state"] in {"source_gap", "gated_before_enablement"}
    assert persisted_dimension["runtime_mode"] == "real_fetch"
    assert persisted_dimension["provider_attempts"]

    if expected_status == "source_gap":
        assert preview["preview"]["missing_reasons"]
        assert persisted_dimension["state"]["missing_reasons"]
        assert persisted_dimension["attempted_providers"]
    else:
        assert preview["preview"]["missing_reasons"] == []
        assert persisted_dimension["state"]["missing_reasons"] == []
        assert persisted_dimension["attempted_providers"] == []

    for section_name, entry_name, field_name in snapshot_checks:
        if expected_status == "source_gap":
            assert persisted_snapshot[section_name][entry_name][field_name]
        else:
            assert persisted_snapshot[section_name][entry_name][field_name] == []


@pytest.mark.parametrize(
    ("target", "dimension_id"),
    [("600519", "D1"), ("600519", "D12"), ("600519", "D14"), ("CSI300", "D4")],
)
def test_runtime_dimension_matrix_keeps_default_routes_honest_about_attempted_source_gap(
    tmp_path,
    target: str,
    dimension_id: str,
):
    result = run_collection(target, root=tmp_path)

    status = status_for_run(result["run_id"], root=tmp_path)
    dimension_status = status["dimension_matrix"][dimension_id]

    assert dimension_status["runtime_state"] == "source_gap"
    assert dimension_status["runtime_mode"] == "real_fetch"
    assert dimension_status["coverage_status"] == "source_gap"
    assert dimension_status["attempted_providers"] == ["akshare"]
    assert dimension_status["source_providers"] == ["akshare"]
    assert dimension_status["fixture_source_providers"] == []
    assert any(
        attempt["provider"] == "akshare"
        and attempt["attempted"] is True
        and attempt["outcome"] == "insufficient"
        for attempt in dimension_status["provider_attempts"]
    )


def test_default_ah_runtime_does_not_persist_representative_placeholder_bodies(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)

    for dimension_id in [
        "D1",
        "D2",
        "D3",
        "D4",
        "D5",
        "D6",
        "D7",
        "D8",
        "D9",
        "D10",
        "D11",
        "D12",
        "D14",
        "D15",
        "D16",
        "D17",
    ]:
        location = locate_artifact(tmp_path, result["run_id"], dimension_id)
        payload = json.loads(Path(location["path"]).read_text(encoding="utf-8"))
        serialized = json.dumps(payload, ensure_ascii=False).lower()
        dimension_status = status["dimension_matrix"][dimension_id]

        assert "representative" not in serialized
        assert "sample/demo" not in serialized
        assert "demo placeholder" not in serialized
        assert "representative_fixture" not in json.dumps(dimension_status, ensure_ascii=False)

    d15_payload = json.loads(
        Path(locate_artifact(tmp_path, result["run_id"], "D15")["path"]).read_text(encoding="utf-8")
    )
    assert d15_payload["data"]["convertible_mapping"] == {}


def test_runtime_helpers_fall_back_to_shared_snapshot_dimension_matrix_when_artifact_index_has_no_dimensions(tmp_path):
    result = run_collection("CSI300", root=tmp_path)
    artifact_index_path = tmp_path / result["artifact_index_ref"]
    persisted_index = json.loads(artifact_index_path.read_text(encoding="utf-8"))
    persisted_index.pop("dimensions", None)
    artifact_index_path.write_text(json.dumps(persisted_index, ensure_ascii=False, indent=2), encoding="utf-8")

    location = locate_artifact(tmp_path, result["run_id"], "D1")
    preview = read_artifact(tmp_path, result["run_id"], "D1")
    explanation = explain_artifact(tmp_path, result["run_id"], "D1")
    status = status_for_run(result["run_id"], root=tmp_path)

    assert location["dimension_id"] == "D1"
    assert location["artifact_id"] == "D1.quote_snapshot"
    assert location["ref"] == f"runs/{result['run_id']}/dimensions/D1_quote_snapshot.json"
    assert location["exists"] is True

    assert preview["dimension_id"] == "D1"
    assert preview["ref"] == location["ref"]
    assert preview["preview"]["coverage_status"] == "source_gap"

    assert explanation["dimension_id"] == "D1"
    assert explanation["ref"] == location["ref"]
    assert explanation["runtime_state"] == "source_gap"

    assert status["dimension_matrix"]["D1"]["artifact_id"] == "D1.quote_snapshot"
    assert status["dimension_matrix"]["D1"]["ref"] == location["ref"]
    assert status["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert status["dimension_matrix"]["D13"]["ref"] == (
        f"runs/{result['run_id']}/dimensions/D13_commodity_special.json"
    )


def test_shared_snapshot_and_rule_packet_handoffs_keep_d13_and_dimension_truth_explicit(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))
    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))

    assert snapshot["coverage"]["dimensions"]["D13"] == "not_applicable"
    assert snapshot["metadata"]["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert snapshot["metadata"]["dimension_matrix"]["D13"]["ref"] == (
        f"runs/{result['run_id']}/dimensions/D13_commodity_special.json"
    )
    assert any(ref["dimension_id"] == "D13" for ref in snapshot["metadata"]["dimension_artifacts"])

    assert packet["dimension_states"]["D13"] == "not_applicable"
    assert packet["dimension_states"]["D6"] == "source_gap"
    assert packet["dimension_states"]["D1"] == "source_gap"


def test_locate_read_and_explain_dimension_use_artifact_index_without_shared_snapshot(tmp_path):
    result = run_collection("CSI300", root=tmp_path)
    (tmp_path / result["shared_snapshot_ref"]).unlink()

    location = locate_artifact(tmp_path, result["run_id"], "D1")
    preview = read_artifact(tmp_path, result["run_id"], "D1")
    explanation = explain_artifact(tmp_path, result["run_id"], "D1")

    assert location["dimension_id"] == "D1"
    assert location["artifact_id"] == "D1.quote_snapshot"
    assert location["ref"] == f"runs/{result['run_id']}/dimensions/D1_quote_snapshot.json"
    assert location["exists"] is True

    assert preview["dimension_id"] == "D1"
    assert preview["ref"] == location["ref"]
    assert preview["preview"]["coverage_status"] == "source_gap"

    assert explanation["dimension_id"] == "D1"
    assert explanation["ref"] == location["ref"]
    assert explanation["runtime_state"] == "source_gap"
