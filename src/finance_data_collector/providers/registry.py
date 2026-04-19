from __future__ import annotations

from finance_data_collector.providers.ah_public import build_ah_public_route, build_demo_fixture_route
from finance_data_collector.providers.base import (
    ActivationPolicy,
    ProviderMeta,
    ProviderRuntimeRoute,
    ProviderRole,
    ProvenanceClass,
)
from finance_data_collector.providers.jin10 import build_jin10_gated_route


PROVIDER_REGISTRY: dict[str, ProviderMeta] = {
    "akshare": ProviderMeta(
        provider_id="akshare",
        family_name="AKShare",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.PUBLIC_API,
        risk_tags=["public_api_risk"],
        coverage_scope=["cn_equity", "cn_index", "cn_etf", "ah_public_first"],
        notes="Primary public-first A-share reinforcement route.",
    ),
    "yfinance": ProviderMeta(
        provider_id="yfinance",
        family_name="yfinance",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.UNOFFICIAL,
        risk_tags=["unofficial_yahoo_risk"],
        coverage_scope=["global_equity", "vix", "d17"],
        notes="Default-enabled with visible unofficial Yahoo-family provenance risk.",
    ),
    "fred": ProviderMeta(
        provider_id="fred",
        family_name="FRED",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.OFFICIAL,
        risk_tags=[],
        coverage_scope=["rates", "macro_proxy", "d17"],
        notes="Official low-risk macro/rates route.",
    ),
    "efinance": ProviderMeta(
        provider_id="efinance",
        family_name="efinance",
        role=ProviderRole.BACKUP,
        activation_policy=ActivationPolicy.DEFAULT_PARTIAL,
        provenance=ProvenanceClass.PUBLIC_API,
        risk_tags=["non_commercial_risk", "operational_risk"],
        coverage_scope=["cn_equity", "cn_etf", "fallback"],
        notes="Backup route with visible partial-support constraints.",
    ),
    "finance_data_reader": ProviderMeta(
        provider_id="finance_data_reader",
        family_name="FinanceDataReader",
        role=ProviderRole.RESEARCH_ONLY,
        activation_policy=ActivationPolicy.DEFAULT_PARTIAL,
        provenance=ProvenanceClass.MIXED,
        risk_tags=["mixed_provenance", "partial_hardening"],
        coverage_scope=["research", "backup_evidence"],
        notes="Mixed-provenance evidence route; do not casually upgrade.",
    ),
    "tradingeconomics_public_page": ProviderMeta(
        provider_id="tradingeconomics_public_page",
        family_name="TradingEconomics Public Page",
        role=ProviderRole.ENHANCEMENT,
        activation_policy=ActivationPolicy.DEFAULT_DEGRADED,
        provenance=ProvenanceClass.PUBLIC_WEB,
        risk_tags=["page_scrape_risk", "commodity_snapshot_only"],
        coverage_scope=["commodity", "qa", "enhancement"],
        notes="Public-page route kept for snapshot and QA only.",
    ),
    "stock_sdk_evidence": ProviderMeta(
        provider_id="stock_sdk_evidence",
        family_name="Stock SDK Evidence",
        role=ProviderRole.ENHANCEMENT,
        activation_policy=ActivationPolicy.DEFAULT_DEGRADED,
        provenance=ProvenanceClass.MIXED,
        risk_tags=["non_python_route", "evidence_only"],
        coverage_scope=["qa", "evidence"],
        notes="Evidence/support route, not a mainline Python baseline.",
    ),
    "jin10_etf_flows": ProviderMeta(
        provider_id="jin10_etf_flows",
        family_name="Jin10 ETF Flows",
        role=ProviderRole.GATED,
        activation_policy=ActivationPolicy.GATED_BEFORE_ENABLEMENT,
        provenance=ProvenanceClass.PUBLIC_WEB,
        risk_tags=["governance_gate", "public_web_api_risk"],
        coverage_scope=["etf_flow", "cn_etf", "gated"],
        notes="Technically viable but governance-gated before formal enablement.",
    ),
    "local_derived": ProviderMeta(
        provider_id="local_derived",
        family_name="Local Derived Layer",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.MIXED,
        risk_tags=[],
        coverage_scope=["d17", "relative_value", "local_derived"],
        notes="First-class D17 local-derived layer for relative-value factors over the frozen provider stack.",
    ),
    "representative_fixture": ProviderMeta(
        provider_id="representative_fixture",
        family_name="Representative Fixture",
        role=ProviderRole.ENHANCEMENT,
        activation_policy=ActivationPolicy.DEFAULT_DEGRADED,
        provenance=ProvenanceClass.MIXED,
        risk_tags=["demo_fixture", "not_mainline_truth"],
        coverage_scope=["demo", "fallback_fixture"],
        notes="Representative/demo literals may remain for scaffold visibility, but they are never the primary mainline runtime truth source.",
    ),
}


_DEFAULT_PUBLIC_DIMENSIONS = frozenset({
    "D1",
    "D2",
    "D3",
    "D4",
    "D5",
    "D6",
    "D7",
    "D8",
    "D10",
    "D12",
    "D14",
    "D15",
})

_DEMO_FIXTURE_ROUTE_DETAILS: dict[tuple[str, str], str] = {
    ("D9", "a_share_equity"): (
        "representative news/event digest items are retained only as fallback demo fixtures "
        "until the mainline digest route is actually attempted"
    ),
    ("D9", "hk_equity"): (
        "representative news/event digest items are retained only as fallback demo fixtures "
        "until the mainline digest route is actually attempted"
    ),
    ("D9", "index"): (
        "representative news/event digest items are retained only as fallback demo fixtures "
        "until the mainline digest route is actually attempted"
    ),
    ("D9", "etf"): (
        "representative news/event digest items are retained only as fallback demo fixtures "
        "until the mainline digest route is actually attempted"
    ),
    ("D10", "a_share_equity"): (
        "representative research digest items are retained only as fallback demo fixtures "
        "until the mainline research route is actually attempted"
    ),
    ("D10", "etf"): (
        "representative research digest items are retained only as fallback demo fixtures "
        "until the mainline research route is actually attempted"
    ),
    ("D11", "a_share_equity"): (
        "representative sentiment samples are retained only as fallback demo fixtures "
        "until the sentiment route is actually attempted"
    ),
    ("D11", "hk_equity"): (
        "representative sentiment samples are retained only as fallback demo fixtures "
        "until the sentiment route is actually attempted"
    ),
    ("D11", "index"): (
        "representative sentiment samples are retained only as fallback demo fixtures "
        "until the sentiment route is actually attempted"
    ),
    ("D11", "etf"): (
        "representative sentiment samples are retained only as fallback demo fixtures "
        "until the sentiment route is actually attempted"
    ),
    ("D16", "a_share_equity"): (
        "representative macro/policy context is retained only as fallback demo fixtures "
        "until the external-context route is actually attempted"
    ),
    ("D16", "hk_equity"): (
        "representative macro/policy context is retained only as fallback demo fixtures "
        "until the external-context route is actually attempted"
    ),
    ("D16", "index"): (
        "representative macro/policy context is retained only as fallback demo fixtures "
        "until the external-context route is actually attempted"
    ),
    ("D16", "etf"): (
        "representative macro/policy context is retained only as fallback demo fixtures "
        "until the external-context route is actually attempted"
    ),
    ("D17", "a_share_equity"): (
        "representative global-regime inputs are retained only as fallback demo fixtures "
        "until the global-regime route is actually attempted"
    ),
    ("D17", "hk_equity"): (
        "representative global-regime inputs are retained only as fallback demo fixtures "
        "until the global-regime route is actually attempted"
    ),
    ("D17", "index"): (
        "representative global-regime inputs are retained only as fallback demo fixtures "
        "until the global-regime route is actually attempted"
    ),
    ("D17", "etf"): (
        "representative global-regime inputs are retained only as fallback demo fixtures "
        "until the global-regime route is actually attempted"
    ),
}

_REPRESENTATIVE_STRUCTURED_ROUTE_SUBJECTS = {
    "D1": "quote snapshot",
    "D2": "price window",
    "D3": "fundamentals",
    "D4": "valuation ratio",
    "D5": "industry/context",
    "D6": "fund-flow",
    "D7": "market-structure",
    "D8": "market-heat",
    "D10": "research",
    "D12": "event/rule metadata",
    "D14": "index benchmark",
}

_REPRESENTATIVE_STRUCTURED_DIMENSIONS_BY_TARGET = {
    "a_share_equity": ("D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D12", "D14"),
    "hk_equity": ("D1", "D2", "D3", "D4", "D5", "D8", "D10", "D12", "D14"),
    "index": ("D1", "D2", "D4", "D5", "D8", "D12", "D14"),
    "etf": ("D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D10", "D12", "D14"),
}

for target_class, dimension_ids in _REPRESENTATIVE_STRUCTURED_DIMENSIONS_BY_TARGET.items():
    for dimension_id in dimension_ids:
        subject = _REPRESENTATIVE_STRUCTURED_ROUTE_SUBJECTS[dimension_id]
        _DEMO_FIXTURE_ROUTE_DETAILS[(dimension_id, target_class)] = (
            f"representative {subject} payloads are retained only as fallback demo fixtures "
            f"until the mainline {subject} route is actually attempted"
        )

_ROUTE_OVERRIDES: dict[tuple[str, str], list[ProviderRuntimeRoute]] = {
    ("D6", "hk_equity"): [
        build_jin10_gated_route(
            dimension_id="D6",
            target_class="hk_equity",
            detail=(
                "hk-equity fund-flow route remains governance-gated before formal enablement; "
                "mainline runtime records the gate instead of claiming an attempted public insufficiency"
            ),
        )
    ],
}

for (dimension_id, target_class), detail in _DEMO_FIXTURE_ROUTE_DETAILS.items():
    _ROUTE_OVERRIDES[(dimension_id, target_class)] = [
        build_demo_fixture_route(
            dimension_id=dimension_id,
            target_class=target_class,
            detail=detail,
        )
    ]


def provider_meta(provider_id: str) -> ProviderMeta:
    try:
        return PROVIDER_REGISTRY[provider_id].model_copy(deep=True)
    except KeyError as exc:
        msg = f"unknown provider metadata for {provider_id!r}"
        raise KeyError(msg) from exc


def resolve_runtime_routes(dimension_id: str, target_class: str) -> list[ProviderRuntimeRoute]:
    routes = _ROUTE_OVERRIDES.get((dimension_id, target_class))
    if routes is not None:
        return [route.model_copy(deep=True) for route in routes]

    if dimension_id in _DEFAULT_PUBLIC_DIMENSIONS:
        return [
            build_ah_public_route(
                dimension_id=dimension_id,
                target_class=target_class,
            )
        ]

    return []
