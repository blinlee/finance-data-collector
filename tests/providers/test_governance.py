import pytest

from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome, ProviderAttemptRouteRole
from finance_data_collector.providers.ah_public import build_ah_public_route
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass
from finance_data_collector.providers.governance import (
    build_fallback_context,
    build_provider_attempts_from_execution,
    build_provider_attempts_from_routes,
    can_auto_activate,
    derive_runtime_state,
    provider_governance_details,
)
from finance_data_collector.providers.registry import provider_meta, resolve_runtime_routes


def test_jin10_etf_provider_stays_governance_gated_for_d17_enrichment():
    meta = provider_meta("jin10_etf_flows")
    details = provider_governance_details("jin10_etf_flows")

    assert meta.role is ProviderRole.GATED
    assert meta.activation_policy is ActivationPolicy.GATED_BEFORE_ENABLEMENT
    assert can_auto_activate(meta) is False
    assert details["role"] == ProviderRole.GATED.value
    assert details["activation_policy"] == ActivationPolicy.GATED_BEFORE_ENABLEMENT.value
    assert details["auto_activate"] is False
    assert details["runtime_guard"] == {"concurrency_cap": 1, "failure_memory_seconds": 90}


def test_primary_provider_metadata_stays_visible():
    meta = provider_meta("akshare")

    assert meta.role is ProviderRole.PRIMARY
    assert meta.activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert "public_api_risk" in meta.risk_tags
    assert "cn_equity" in meta.coverage_scope


def test_fallback_context_preserves_route_and_limitation_semantics():
    context = build_fallback_context(
        primary_provider="akshare",
        fallback_provider="efinance",
        reason="primary provider returned no usable payload",
    )

    assert context.primary_provider == "akshare"
    assert context.fallback_provider == "efinance"
    assert context.fallback_role is ProviderRole.BACKUP
    assert context.fallback_activation_policy is ActivationPolicy.DEFAULT_PARTIAL
    assert context.limitation == "fallback route is not fully hardened"
    assert context.reason == "primary provider returned no usable payload"
    assert context.fallback_allowed is True


def test_local_derived_provider_metadata_is_explicit():
    meta = provider_meta("local_derived")
    details = provider_governance_details("local_derived")

    assert meta.role is ProviderRole.PRIMARY
    assert meta.activation_policy is ActivationPolicy.DEFAULT_ENABLED
    assert meta.provenance is ProvenanceClass.MIXED
    assert "d17" in meta.coverage_scope
    assert "relative_value" in meta.coverage_scope

    assert details["role"] == ProviderRole.PRIMARY.value
    assert details["activation_policy"] == ActivationPolicy.DEFAULT_ENABLED.value
    assert details["provenance"] == ProvenanceClass.MIXED.value
    assert details["auto_activate"] is True
    assert "relative-value factors" in details["notes"]


@pytest.mark.parametrize(
    "provider_id,expected_role,expected_policy",
    [
        (
            "finance_data_reader",
            ProviderRole.RESEARCH_ONLY,
            ActivationPolicy.DEFAULT_PARTIAL,
        ),
        (
            "tradingeconomics_public_page",
            ProviderRole.ENHANCEMENT,
            ActivationPolicy.DEFAULT_DEGRADED,
        ),
    ],
)
def test_non_mainline_routes_cannot_auto_activate_as_formal_fallback(
    provider_id,
    expected_role,
    expected_policy,
):
    meta = provider_meta(provider_id)
    context = build_fallback_context(
        primary_provider="akshare",
        fallback_provider=provider_id,
        reason="primary provider returned no usable payload",
    )

    assert meta.role is expected_role
    assert meta.activation_policy is expected_policy
    assert can_auto_activate(meta) is False
    assert context.fallback_role is expected_role
    assert context.fallback_activation_policy is expected_policy
    assert context.fallback_allowed is False


def test_registry_exposes_runtime_route_plan_surface_for_task3_dimensions():
    routes = resolve_runtime_routes("D6", "hk_equity")

    assert len(routes) == 1
    assert routes[0].dimension_id == "D6"
    assert routes[0].target_class == "hk_equity"
    assert routes[0].provider == "jin10_etf_flows"
    assert routes[0].attempt_evidence == "gated_before_enablement"


def test_registry_exposes_mainline_public_route_plan_for_default_dimensions():
    routes = resolve_runtime_routes("D1", "a_share_equity")

    assert [route.provider for route in routes] == ["akshare"]
    assert all(route.route_role == "mainline_public" for route in routes)
    assert all(route.attempt_evidence == "coverage_status" for route in routes)


def test_governance_materializes_attempts_from_route_plan_without_artifact_sources():
    attempts = build_provider_attempts_from_routes(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status="source_gap",
    )

    assert len(attempts) == 1
    assert attempts[0].provider == "akshare"
    assert attempts[0].attempted is True
    assert attempts[0].outcome == "insufficient"


def test_execution_truth_does_not_claim_attempted_provider_when_mainline_never_ran():
    attempts = build_provider_attempts_from_execution(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status="source_gap",
        mainline_executed=False,
    )

    assert len(attempts) == 1
    assert attempts[0].provider == "akshare"
    assert attempts[0].attempted is False
    assert attempts[0].outcome == "not_attempted"


def test_execution_truth_marks_attempted_provider_when_mainline_did_run():
    attempts = build_provider_attempts_from_execution(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status="source_gap",
        mainline_executed=True,
    )

    assert len(attempts) == 1
    assert attempts[0].provider == "akshare"
    assert attempts[0].attempted is True
    assert attempts[0].outcome == "insufficient"


def test_route_plan_without_execution_facts_does_not_claim_available_success():
    attempts = build_provider_attempts_from_execution(
        [build_ah_public_route(dimension_id="D1", target_class="a_share_equity")],
        coverage_status="available",
        mainline_executed=False,
    )

    assert len(attempts) == 1
    assert attempts[0].provider == "akshare"
    assert attempts[0].attempted is False
    assert attempts[0].outcome == "not_attempted"
    assert derive_runtime_state(CoverageStatus.AVAILABLE, attempts) == "not_attempted_yet"


@pytest.mark.parametrize(
    ("coverage_status", "attempt_outcome", "expected_runtime_state"),
    [
        (CoverageStatus.SOURCE_GAP, ProviderAttemptOutcome.INSUFFICIENT, CoverageStatus.SOURCE_GAP.value),
        (
            CoverageStatus.RUNTIME_FAILED,
            ProviderAttemptOutcome.RUNTIME_FAILED,
            CoverageStatus.RUNTIME_FAILED.value,
        ),
    ],
)
def test_derive_runtime_state_prefers_attempted_route_truth_over_mixed_not_applicable_routes(
    coverage_status,
    attempt_outcome,
    expected_runtime_state,
):
    attempts = [
        ProviderAttempt(
            provider="akshare",
            route_role=ProviderAttemptRouteRole.MAINLINE_PUBLIC,
            attempted=True,
            outcome=attempt_outcome,
            detail="provider route was attempted in runtime",
        ),
        ProviderAttempt(
            provider="representative_fixture",
            route_role=ProviderAttemptRouteRole.NOT_APPLICABLE,
            attempted=False,
            outcome=ProviderAttemptOutcome.NOT_APPLICABLE,
            detail="dimension is not applicable for this alternate route",
        ),
    ]

    assert derive_runtime_state(coverage_status, attempts) == expected_runtime_state


def test_derive_runtime_state_keeps_all_not_applicable_routes_honest_when_nothing_ran():
    attempts = [
        ProviderAttempt(
            provider="route_a",
            route_role=ProviderAttemptRouteRole.NOT_APPLICABLE,
            attempted=False,
            outcome=ProviderAttemptOutcome.NOT_APPLICABLE,
            detail="route A does not apply",
        ),
        ProviderAttempt(
            provider="route_b",
            route_role=ProviderAttemptRouteRole.NOT_APPLICABLE,
            attempted=False,
            outcome=ProviderAttemptOutcome.NOT_APPLICABLE,
            detail="route B does not apply",
        ),
    ]

    assert derive_runtime_state(CoverageStatus.NOT_APPLICABLE, attempts) == CoverageStatus.NOT_APPLICABLE.value
