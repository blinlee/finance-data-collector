from finance_data_collector.enums import CoverageStatus
from finance_data_collector.providers.base import ActivationPolicy, ProviderRole
from finance_data_collector.runtime.explain import explain_status, status_payload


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
