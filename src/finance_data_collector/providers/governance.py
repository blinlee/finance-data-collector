from __future__ import annotations

from finance_data_collector.providers.base import (
    ActivationPolicy,
    FallbackContext,
    ProviderMeta,
    ProviderRole,
)
from finance_data_collector.providers.registry import provider_meta


_ALLOWED_FALLBACK_ROLES = frozenset({ProviderRole.PRIMARY, ProviderRole.BACKUP})
_ALLOWED_FALLBACK_POLICIES = frozenset(
    {ActivationPolicy.DEFAULT_ENABLED, ActivationPolicy.DEFAULT_PARTIAL}
)


def can_auto_activate(meta_or_provider: ProviderMeta | str) -> bool:
    meta = meta_or_provider if isinstance(meta_or_provider, ProviderMeta) else provider_meta(meta_or_provider)
    return meta.role in _ALLOWED_FALLBACK_ROLES and meta.activation_policy in _ALLOWED_FALLBACK_POLICIES


def activation_limitation(meta_or_provider: ProviderMeta | str) -> str:
    meta = meta_or_provider if isinstance(meta_or_provider, ProviderMeta) else provider_meta(meta_or_provider)
    if meta.activation_policy is ActivationPolicy.DEFAULT_ENABLED:
        return "route is approved for default phase-1 use"
    if meta.activation_policy is ActivationPolicy.DEFAULT_PARTIAL:
        return "fallback route is not fully hardened"
    if meta.activation_policy is ActivationPolicy.DEFAULT_DEGRADED:
        return "route is only approved for degraded or enhancement usage"
    return "route remains governance-gated before formal enablement"


def build_fallback_context(
    *,
    primary_provider: str | None,
    fallback_provider: str,
    reason: str,
) -> FallbackContext:
    meta = provider_meta(fallback_provider)
    return FallbackContext(
        primary_provider=primary_provider,
        fallback_provider=fallback_provider,
        fallback_role=meta.role,
        fallback_activation_policy=meta.activation_policy,
        limitation=activation_limitation(meta),
        reason=reason,
        risk_tags=list(meta.risk_tags),
        fallback_allowed=can_auto_activate(meta),
    )
