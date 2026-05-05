from finance_data_collector.enums import CoverageStatus
from finance_data_collector.models.common import ProviderAttempt
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole
from finance_data_collector.runtime.explain import explain_runtime_state, explain_status, status_payload


def test_explain_status_for_available_primary_route():
    message = explain_status(CoverageStatus.AVAILABLE, primary="akshare", fallback=None)

    assert "available" in message
    assert "akshare" in message


def test_status_payload_keeps_fallback_semantics_machine_readable():
    payload = status_payload(
        CoverageStatus.SOURCE_GAP,
        primary="akshare",
        fallback="efinance",
    )

    assert payload.status is CoverageStatus.SOURCE_GAP
    assert payload.primary_provider == "akshare"
    assert payload.fallback_provider == "efinance"
    assert payload.fallback_role is ProviderRole.BACKUP
    assert payload.fallback_activation_policy is ActivationPolicy.DEFAULT_PARTIAL
    assert payload.fallback_limitation == "fallback route is not fully hardened"
    assert payload.fallback_allowed is True

    message = explain_status(CoverageStatus.SOURCE_GAP, primary="akshare", fallback="efinance")
    assert "efinance" in message
    assert "default_partial" in message


def test_status_payload_marks_degraded_or_research_routes_as_ineligible_fallbacks():
    payload = status_payload(
        CoverageStatus.SOURCE_GAP,
        primary="akshare",
        fallback="tradingeconomics_public_page",
    )

    assert payload.status is CoverageStatus.SOURCE_GAP
    assert payload.primary_provider == "akshare"
    assert payload.fallback_provider == "tradingeconomics_public_page"
    assert payload.fallback_role is ProviderRole.ENHANCEMENT
    assert payload.fallback_activation_policy is ActivationPolicy.DEFAULT_DEGRADED
    assert payload.fallback_allowed is False
    assert payload.fallback_limitation == "route is only approved for degraded or enhancement usage"

    message = explain_status(
        CoverageStatus.SOURCE_GAP,
        primary="akshare",
        fallback="tradingeconomics_public_page",
    )
    assert "fallback candidate" in message
    assert "default_degraded" in message


def test_explain_status_for_requirement_gap_without_provider_context():
    message = explain_status(CoverageStatus.REQUIREMENT_GAP, primary=None, fallback=None)

    assert "requirement" in message
    assert "not been frozen enough" in message


def test_explain_runtime_state_for_attempted_source_gap_mentions_attempts():
    message = explain_runtime_state(
        runtime_state="source_gap",
        coverage_status=CoverageStatus.SOURCE_GAP,
        attempted_providers=["akshare"],
        provider_attempts=[
            ProviderAttempt(
                provider="akshare",
                route_role="mainline_public",
                attempted=True,
                outcome="insufficient",
                detail="public research route returned no usable reports",
            )
        ],
    )

    assert "source_gap" in message
    assert "akshare" in message
    assert "attempted" in message


def test_explain_runtime_state_for_demo_fixture_does_not_claim_source_gap():
    message = explain_runtime_state(
        runtime_state="not_attempted_yet",
        coverage_status=CoverageStatus.AVAILABLE,
        attempted_providers=[],
        provider_attempts=[
            ProviderAttempt(
                provider="representative_fixture",
                route_role="demo_fixture",
                attempted=False,
                outcome="demo_fixture",
                detail="representative sentiment samples retained for scaffold visibility",
            )
        ],
    )

    assert "not_attempted_yet" in message
    assert "demo fixture" in message
    assert "source_gap" not in message


def test_explain_runtime_state_for_gated_route_prefers_governance_truth_over_source_gap():
    message = explain_runtime_state(
        runtime_state="gated_before_enablement",
        coverage_status=CoverageStatus.SOURCE_GAP,
        attempted_providers=[],
        provider_attempts=[
            ProviderAttempt(
                provider="jin10_etf_flows",
                route_role="gated_fallback",
                attempted=False,
                outcome="gated_before_enablement",
                detail="jin10 route remains governance-gated before formal enablement",
            )
        ],
    )

    assert "gated_before_enablement" in message
    assert "jin10" in message
    assert "source_gap" not in message


def test_explain_runtime_state_for_unmapped_cn_a_d15_not_applicable_mentions_mapping_gap():
    message = explain_runtime_state(
        runtime_state="not_applicable",
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        attempted_providers=[],
        provider_attempts=[],
        missing_reasons=[
            "convertible bond mapping is not available for this target, so convertible linkage is not applicable in P1"
        ],
    )

    assert "convertible bond mapping is unavailable" in message
    assert "CN A-share" in message
    assert "decontaminated baseline" in message
    assert "does not match this dimension's applicability rules" not in message


def test_explain_runtime_state_for_d13_not_applicable_mentions_frozen_v2_scope_limit():
    message = explain_runtime_state(
        runtime_state="not_applicable",
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        attempted_providers=[],
        provider_attempts=[],
        missing_reasons=[
            "commodity-special semantics are not part of the current A/H runtime scope in the frozen v2 contract"
        ],
    )

    assert "commodity-special semantics" in message
    assert "Task 6 decontamination" in message
    assert "D13" in message
    assert "does not match this dimension's applicability rules" not in message


def test_explain_runtime_state_for_d13_not_applicable_mentions_decontamination_scope_limit():
    message = explain_runtime_state(
        runtime_state="not_applicable",
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        attempted_providers=[],
        provider_attempts=[],
        missing_reasons=[
            "commodity-special semantics are intentionally limited to the applicability_context skeleton during Task 6 decontamination"
        ],
    )

    assert "commodity-special semantics" in message
    assert "Task 6 decontamination" in message
    assert "D13" in message
    assert "does not match this dimension's applicability rules" not in message


def test_explain_runtime_state_for_hk_d15_not_applicable_mentions_cn_a_scope_limit():
    message = explain_runtime_state(
        runtime_state="not_applicable",
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        attempted_providers=[],
        provider_attempts=[],
        missing_reasons=[
            "D15 convertible linkage remains not applicable outside CN A-share equity targets during the V3 decontamination baseline."
        ],
    )

    assert "outside CN A-share equity scope" in message
    assert "V3 decontamination baseline" in message
    assert "does not match this dimension's applicability rules" not in message


def test_explain_runtime_state_for_nonmatching_target_keeps_generic_not_applicable_wording():
    message = explain_runtime_state(
        runtime_state="not_applicable",
        coverage_status=CoverageStatus.NOT_APPLICABLE,
        attempted_providers=[],
        provider_attempts=[],
    )

    assert "requested target class" in message
    assert "convertible bond mapping is unavailable" not in message
