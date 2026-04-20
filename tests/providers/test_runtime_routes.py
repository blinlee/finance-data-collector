from finance_data_collector.enums import CoverageStatus
from finance_data_collector.providers.ah_public import build_ah_public_route
from finance_data_collector.providers.governance import build_provider_attempts_from_routes, derive_runtime_state
from finance_data_collector.providers.registry import resolve_runtime_routes
from finance_data_collector.runtime.orchestrator import run_collection, status_for_run


import pytest


def test_source_gap_requires_attempted_route_evidence():
    attempts = build_provider_attempts_from_routes(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status=CoverageStatus.SOURCE_GAP,
    )

    assert attempts[0].attempted is True
    assert attempts[0].outcome == "insufficient"
    assert derive_runtime_state(CoverageStatus.SOURCE_GAP, attempts) == CoverageStatus.SOURCE_GAP.value


def test_default_runtime_route_is_attempted_when_research_digest_returns_no_data(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["coverage_status"] == "source_gap"
    assert status["runtime_state"] == "source_gap"
    assert status["attempted_providers"] == ["akshare"]
    assert any(attempt["outcome"] == "insufficient" for attempt in status["provider_attempts"])
    assert all(attempt["attempted"] for attempt in status["provider_attempts"])


def test_default_runtime_route_is_not_reported_as_available_for_etf_digest_without_data(tmp_path):
    result = run_collection("510300", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["runtime_state"] == "source_gap"
    assert status["coverage_status"] == "source_gap"
    assert status["attempted_providers"] == ["akshare"]
    assert any(attempt["outcome"] == "insufficient" for attempt in status["provider_attempts"])


def test_runtime_route_plan_for_default_dimensions_is_mainline_public_truth():
    routes = resolve_runtime_routes("D1", "a_share_equity")
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.AVAILABLE)

    assert [route.provider for route in routes] == ["akshare"]
    assert routes[0].attempt_evidence == "coverage_status"
    assert attempts[0].provider == "akshare"
    assert attempts[0].attempted is True
    assert attempts[0].outcome == "available"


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

    assert status["coverage_status"] == "source_gap"
    assert status["runtime_state"] == "source_gap"
    assert status["source_providers"] == ["akshare"]
    assert status["fixture_source_providers"] == []
    assert status["attempted_providers"] == ["akshare"]
    assert any(attempt["provider"] == "akshare" for attempt in status["provider_attempts"])


@pytest.mark.parametrize(
    ("dimension_id", "target_class", "expected_provider"),
    [
        ("D1", "a_share_equity", "akshare"),
        ("D9", "a_share_equity", "akshare"),
        ("D11", "hk_equity", "akshare"),
        ("D16", "hk_equity", "fred"),
        ("D17", "a_share_equity", "local_derived"),
    ],
)
def test_default_ah_runtime_routes_do_not_fall_back_to_demo_fixtures(
    dimension_id: str,
    target_class: str,
    expected_provider: str,
):
    routes = resolve_runtime_routes(dimension_id, target_class)
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.SOURCE_GAP)

    assert [route.provider for route in routes] == [expected_provider]
    assert all(route.attempt_evidence == "coverage_status" for route in routes)
    assert all(route.route_role == "mainline_public" for route in routes)
    assert all(attempt.provider == expected_provider for attempt in attempts)
    assert all(attempt.attempted is True for attempt in attempts)
    assert all(attempt.outcome == "insufficient" for attempt in attempts)
