from finance_data_collector.enums import CoverageStatus
from finance_data_collector.providers.ah_public import build_ah_public_route
from finance_data_collector.providers.governance import build_provider_attempts_from_routes, derive_runtime_state
from finance_data_collector.providers.registry import resolve_runtime_routes
from finance_data_collector.runtime.orchestrator import run_collection, status_for_run


import pytest


REMOVED_SENTIMENT_DIMENSION = "D" + str(11)


def test_source_gap_requires_attempted_route_evidence():
    attempts = build_provider_attempts_from_routes(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status=CoverageStatus.SOURCE_GAP,
    )

    assert attempts[0].attempted is True
    assert attempts[0].outcome == "insufficient"
    assert derive_runtime_state(CoverageStatus.SOURCE_GAP, attempts) == CoverageStatus.SOURCE_GAP.value


def test_default_runtime_route_restores_a_share_research_digest_with_real_fetch(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]
    assert [attempt["provider"] for attempt in status["provider_attempts"]] == ["akshare"]
    assert all(attempt["outcome"] == "available" for attempt in status["provider_attempts"])
    assert all(attempt["attempted"] is True for attempt in status["provider_attempts"])


def test_default_runtime_route_is_not_reported_as_available_for_etf_digest_without_execution(tmp_path):
    result = run_collection("510300", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D10"]

    assert status["runtime_state"] == "not_attempted_yet"
    assert status["coverage_status"] == "not_attempted_yet"
    assert status["attempted_providers"] == []
    assert all(attempt["outcome"] == "not_attempted" for attempt in status["provider_attempts"])


def test_runtime_route_plan_for_default_dimensions_is_mainline_public_truth():
    routes = resolve_runtime_routes("D1", "a_share_equity")
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.AVAILABLE)

    assert [route.provider for route in routes] == ["eastmoney_public", "tencent_quote"]
    assert all(route.attempt_evidence == "coverage_status" for route in routes)
    assert [attempt.provider for attempt in attempts] == ["eastmoney_public", "tencent_quote"]
    assert all(attempt.attempted is True for attempt in attempts)
    assert all(attempt.outcome == "available" for attempt in attempts)


def test_runtime_route_plan_can_surface_gated_before_enablement_without_attempted_source_gap():
    routes = resolve_runtime_routes("D6", "hk_equity")
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.SOURCE_GAP)

    assert [route.provider for route in routes] == ["jin10_etf_flows"]
    assert routes[0].attempt_evidence == "gated_before_enablement"
    assert attempts[0].provider == "jin10_etf_flows"
    assert attempts[0].attempted is False
    assert attempts[0].outcome == "gated_before_enablement"
    assert derive_runtime_state(CoverageStatus.SOURCE_GAP, attempts) == "gated_before_enablement"


def test_deferred_route_evidence_is_derived_from_route_plan_without_claiming_execution(tmp_path):
    result = run_collection("CSI300", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D4"]

    assert status["coverage_status"] == "not_attempted_yet"
    assert status["runtime_state"] == "not_attempted_yet"
    assert status["source_providers"] == []
    assert status["fixture_source_providers"] == []
    assert status["attempted_providers"] == []
    assert [attempt["provider"] for attempt in status["provider_attempts"]] == ["eastmoney_public", "tencent_quote"]
    assert all(attempt["attempted"] is False for attempt in status["provider_attempts"])


@pytest.mark.parametrize(
    ("dimension_id", "target_class", "expected_providers"),
    [
        ("D1", "a_share_equity", ["eastmoney_public", "tencent_quote"]),
        ("D9", "a_share_equity", ["akshare"]),
        ("D16", "hk_equity", ["jin10_public_macro"]),
        ("D17", "a_share_equity", ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"]),
    ],
)
def test_default_ah_runtime_routes_do_not_fall_back_to_demo_fixtures(
    dimension_id: str,
    target_class: str,
    expected_providers: list[str],
):
    routes = resolve_runtime_routes(dimension_id, target_class)
    attempts = build_provider_attempts_from_routes(routes, coverage_status=CoverageStatus.SOURCE_GAP)

    assert [route.provider for route in routes] == expected_providers
    assert all(route.attempt_evidence == "coverage_status" for route in routes)
    assert all(route.route_role == "mainline_public" for route in routes)
    assert [attempt.provider for attempt in attempts] == expected_providers
    assert all(attempt.attempted is True for attempt in attempts)
    assert all(attempt.outcome == "insufficient" for attempt in attempts)


def test_removed_sentiment_runtime_routes_are_removed_from_registry():
    assert resolve_runtime_routes(REMOVED_SENTIMENT_DIMENSION, "a_share_equity") == []
    assert resolve_runtime_routes(REMOVED_SENTIMENT_DIMENSION, "hk_equity") == []
