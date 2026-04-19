from finance_data_collector.providers.base import ActivationPolicy, ProviderRole
from finance_data_collector.providers.governance import (
    build_fallback_context,
    can_auto_activate,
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
