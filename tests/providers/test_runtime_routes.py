from finance_data_collector.enums import CoverageStatus
from finance_data_collector.providers.ah_public import build_ah_public_route
from finance_data_collector.providers.governance import build_provider_attempts_from_routes, derive_runtime_state
from finance_data_collector.providers.registry import resolve_runtime_routes
from finance_data_collector.runtime.orchestrator import run_collection, status_for_run


def test_source_gap_requires_attempted_route_evidence():
    attempts = build_provider_attempts_from_routes(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status=CoverageStatus.SOURCE_GAP,
    )

    assert attempts[0].attempted is True
    assert attempts[0].outcome == "insufficient"
    assert derive_runtime_state(CoverageStatus.SOURCE_GAP, attempts) == CoverageStatus.SOURCE_GAP.value


def test_representative_scaffold_route_is_demo_fixture_not_attempted(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["coverage_status"] == "not_attempted_yet"
    assert status["runtime_state"] == "not_attempted_yet"
    assert status["attempted_providers"] == []
    assert any(attempt["outcome"] == "demo_fixture" for attempt in status["provider_attempts"])
    assert not any(attempt["attempted"] for attempt in status["provider_attempts"])


def test_unattempted_route_is_not_reported_as_available_for_demo_fixture_etf_digest(tmp_path):
    result = run_collection("510300", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["runtime_state"] == "not_attempted_yet"
    assert status["coverage_status"] == "not_attempted_yet"
    assert status["attempted_providers"] == []
    assert any(attempt["outcome"] == "demo_fixture" for attempt in status["provider_attempts"])


def test_runtime_route_plan_for_demo_fixture_dimensions_is_explicit_primary_truth():
    routes = resolve_runtime_routes("D1", "a_share_equity")
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.AVAILABLE)

    assert [route.provider for route in routes] == ["representative_fixture"]
    assert routes[0].attempt_evidence == "demo_fixture"
    assert attempts[0].provider == "representative_fixture"
    assert attempts[0].attempted is False
    assert attempts[0].outcome == "demo_fixture"


def test_runtime_route_plan_can_surface_gated_before_enablement_without_attempted_source_gap():
    routes = resolve_runtime_routes("D6", "hk_equity")
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.SOURCE_GAP)

    assert [route.provider for route in routes] == ["jin10_etf_flows"]
    assert routes[0].attempt_evidence == "gated_before_enablement"
    assert attempts[0].provider == "jin10_etf_flows"
    assert attempts[0].attempted is False
    assert attempts[0].outcome == "gated_before_enablement"
    assert derive_runtime_state(CoverageStatus.SOURCE_GAP, attempts) == "gated_before_enablement"


def test_attempted_route_evidence_is_derived_from_route_plan_not_scaffold_sources(tmp_path):
    result = run_collection("CSI300", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D4"]

    assert status["coverage_status"] == "not_attempted_yet"
    assert status["runtime_state"] == "not_attempted_yet"
    assert status["source_providers"] == []
    assert status["fixture_source_providers"] == ["akshare"]
    assert status["attempted_providers"] == []
    assert any(attempt["provider"] == "representative_fixture" for attempt in status["provider_attempts"])
