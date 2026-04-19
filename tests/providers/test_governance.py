import pytest

from finance_data_collector.providers.base import ActivationPolicy, ProviderRole, ProvenanceClass
from finance_data_collector.providers.governance import (
    build_fallback_context,
    can_auto_activate,
    provider_governance_details,
)
from finance_data_collector.providers.registry import provider_meta


def test_gated_provider_cannot_be_treated_as_default_enabled():
    meta = provider_meta("jin10_etf_flows")

    assert meta.activation_policy is ActivationPolicy.GATED_BEFORE_ENABLEMENT
    assert can_auto_activate(meta) is False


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
        (
            "jin10_etf_flows",
            ProviderRole.GATED,
            ActivationPolicy.GATED_BEFORE_ENABLEMENT,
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
