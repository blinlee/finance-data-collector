from __future__ import annotations

from finance_data_collector.providers.ah_public import build_ah_public_route
from finance_data_collector.providers.base import (
    ActivationPolicy,
    ProviderMeta,
    ProviderRuntimeRoute,
    ProviderRole,
    ProvenanceClass,
)
from finance_data_collector.providers.jin10 import build_jin10_gated_route


PROVIDER_REGISTRY: dict[str, ProviderMeta] = {
    "jin10_public_macro": ProviderMeta(
        provider_id="jin10_public_macro",
        family_name="Jin10 Public-Only Macro Context",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.PUBLIC_WEB,
        risk_tags=["public_web_api_risk"],
        coverage_scope=["macro_context", "macro_calendar", "policy_event", "holiday_context", "d16"],
        notes=(
            "Frozen D16 primary source family: Jin10 public-only flash/calendar/event/holiday/xnews chain, "
            "with non-Jin10 views allowed only as follow-up enhancement rather than semantic replacement."
        ),
    ),
    "eastmoney_public": ProviderMeta(
        provider_id="eastmoney_public",
        family_name="Eastmoney Public Quote API",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.PUBLIC_API,
        risk_tags=["public_api_risk"],
        coverage_scope=["cn_equity", "hk_equity", "quote_snapshot", "fundamentals", "valuation"],
        notes="Default-enabled public quote/profile route for A/H runtime restoration.",
    ),
    "tencent_quote": ProviderMeta(
        provider_id="tencent_quote",
        family_name="Tencent Public Quote API",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.PUBLIC_API,
        risk_tags=["public_api_risk"],
        coverage_scope=["cn_equity", "hk_equity", "price_window", "benchmark"],
        notes="Default-enabled A/H quote and kline route used for live benchmark and price-window wiring.",
    ),
    "cnbc_quote": ProviderMeta(
        provider_id="cnbc_quote",
        family_name="CNBC Quote Cache",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.PUBLIC_WEB,
        risk_tags=["public_web_quote_cache"],
        coverage_scope=["global_rates", "global_indices", "volatility", "macro_context"],
        notes="Default-enabled public quote cache for U.S. rates / VIX / S&P500 snapshots.",
    ),
    "stooq_public": ProviderMeta(
        provider_id="stooq_public",
        family_name="Stooq Public Quotes",
        role=ProviderRole.PRIMARY,
        activation_policy=ActivationPolicy.DEFAULT_ENABLED,
        provenance=ProvenanceClass.PUBLIC_WEB,
        risk_tags=["public_web_quote_risk"],
        coverage_scope=["global_futures", "commodities", "dxy_proxy", "d17"],
        notes="Default-enabled public quote route for futures / commodities / DXY snapshots.",
    ),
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
        risk_tags=["public_web_api_risk", "terms_review_required"],
        coverage_scope=["etf_flow", "d17"],
        notes="Technically viable D17 ETF-flow enrichment route retained for governance-visible layering, but not default-enabled in phase 1.",
        concurrency_cap=1,
        failure_memory_seconds=90,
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


_DEFAULT_MAINLINE_DIMENSIONS = frozenset(
    {
        "D1",
        "D2",
        "D3",
        "D4",
        "D5",
        "D6",
        "D7",
        "D8",
        "D9",
        "D10",
        "D12",
        "D14",
        "D15",
        "D16",
        "D17",
    }
)

_DEFAULT_ROUTE_PROVIDERS_BY_DIMENSION: dict[str, tuple[str, ...]] = {
    "D1": ("akshare",),
    "D2": ("akshare",),
    "D3": ("eastmoney_public",),
    "D4": ("eastmoney_public", "tencent_quote"),
    "D5": ("eastmoney_public",),
    "D8": ("eastmoney_public", "tencent_quote"),
    "D14": ("tencent_quote",),
    "D16": ("jin10_public_macro",),
    "D17": ("yfinance", "fred", "akshare", "local_derived"),
}

_ROUTE_OVERRIDES: dict[tuple[str, str], list[ProviderRuntimeRoute]] = {
    ("D1", "hk_equity"): [],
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

    if dimension_id == "D1" and target_class != "a_share_equity":
        return []

    if dimension_id in _DEFAULT_MAINLINE_DIMENSIONS:
        providers = _DEFAULT_ROUTE_PROVIDERS_BY_DIMENSION.get(dimension_id, ("akshare",))
        return [
            build_ah_public_route(
                dimension_id=dimension_id,
                target_class=target_class,
                provider=provider,
            )
            for provider in providers
        ]

    return []
