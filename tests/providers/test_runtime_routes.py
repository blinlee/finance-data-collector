from finance_data_collector.enums import CoverageStatus
from finance_data_collector.runtime.orchestrator import run_collection, status_for_run


def test_source_gap_requires_attempted_route_evidence(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["coverage_status"] == CoverageStatus.SOURCE_GAP.value
    assert status["runtime_state"] == CoverageStatus.SOURCE_GAP.value
    assert status["attempted_providers"]
    assert any(
        attempt["attempted"] and attempt["outcome"] == "insufficient"
        for attempt in status["provider_attempts"]
    )


def test_representative_scaffold_route_is_demo_fixture_not_attempted(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["coverage_status"] == CoverageStatus.AVAILABLE.value
    assert status["runtime_state"] == "not_attempted_yet"
    assert status["attempted_providers"] == []
    assert any(attempt["outcome"] == "demo_fixture" for attempt in status["provider_attempts"])
    assert not any(attempt["attempted"] for attempt in status["provider_attempts"])


def test_unattempted_route_is_not_reported_as_source_gap(tmp_path):
    result = run_collection("510300", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D11"]

    assert status["runtime_state"] == "not_attempted_yet"
    assert status["coverage_status"] == CoverageStatus.AVAILABLE.value
    assert status["attempted_providers"] == []
    assert any(attempt["outcome"] == "demo_fixture" for attempt in status["provider_attempts"])
