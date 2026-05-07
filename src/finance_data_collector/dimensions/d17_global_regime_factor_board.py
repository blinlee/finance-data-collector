from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import TYPE_CHECKING, Any, Mapping

from finance_data_collector.dimensions.base import StructuredDimensionArtifact, build_structured_artifact
from finance_data_collector.models.identity import TargetContext
from finance_data_collector.providers.global_regime import build_global_regime_board

if TYPE_CHECKING:
    from finance_data_collector.runtime.support.payloads import D17RuntimePayload


def build_d17(
    global_inputs: Mapping[str, Any],
    *,
    run_id: str,
    as_of: datetime | None = None,
) -> StructuredDimensionArtifact:
    target_context = global_inputs.get("target_context")
    if not isinstance(target_context, TargetContext):
        msg = "global_inputs must include a TargetContext under 'target_context'"
        raise TypeError(msg)

    board = build_global_regime_board(global_inputs)

    return build_structured_artifact(
        dimension_id="D17",
        slug="global_regime_factor_board",
        title="Global Regime / Factor Board",
        target_context=target_context,
        run_id=run_id,
        as_of=as_of,
        coverage_status=board.coverage_status,
        source_providers=board.source_providers,
        data=board.data,
        derived_metrics=board.derived_metrics,
        missing_reasons=board.missing_reasons,
        uncertainty_flags=board.uncertainty_flags,
    )


def representative_d17_global_inputs(target_context: TargetContext) -> dict[str, Any]:
    return {"target_context": target_context}


def rehydrate_d17_global_inputs(payload: Mapping[str, Any]) -> dict[str, Any]:
    target_context = TargetContext.model_validate(payload["metadata"]["target_context"])
    global_inputs = deepcopy(payload.get("data") or {})
    global_inputs["target_context"] = target_context
    global_inputs["derived_metrics"] = deepcopy(payload.get("derived_metrics") or {})
    state = payload.get("state") or {}
    global_inputs["uncertainty_flags"] = list(state.get("uncertainty_flags") or [])
    global_inputs["provider_stack"] = list((global_inputs.get("provider_governance") or {}).keys())
    return global_inputs


def fetch_d17_global_core(target_context: TargetContext) -> "D17RuntimePayload":
    from finance_data_collector.dimensions import d17_global_regime_factor_board_runtime as runtime_surface
    from finance_data_collector.runtime.support.governance import _attempt
    from finance_data_collector.runtime.support.payloads import D17RuntimePayload

    yfinance_bundle, yfinance_attempt = _attempt(
        "yfinance",
        runtime_surface._fetch_yfinance_bundle,
        detail="yfinance global regime route executed",
        route="_fetch_yfinance_bundle",
        memory_scope="global_regime_core",
    )
    fred_bundle, fred_attempt = _attempt(
        "fred",
        runtime_surface._fetch_fred_bundle,
        detail="FRED rates / broad USD route executed",
        route="_fetch_fred_bundle",
        memory_scope="global_regime_core",
    )
    akshare_bundle, akshare_attempt = _attempt(
        "akshare",
        runtime_surface._fetch_akshare_bundle,
        detail="AKShare global board route executed",
        route="_fetch_akshare_bundle",
        memory_scope="global_regime_core",
    )
    exact_dxy_bundle, exact_dxy_attempt = _attempt(
        "eastmoney_public",
        runtime_surface._fetch_exact_dxy_public_bundle,
        detail="Eastmoney exact DXY backup route executed",
        route="_fetch_exact_dxy_public_bundle",
        memory_scope="global_regime_core",
    )
    stooq_dxy_bundle, stooq_dxy_attempt = _attempt(
        "stooq_public",
        runtime_surface._fetch_exact_dxy_stooq_bundle,
        detail="Stooq exact DXY backup route executed",
        route="_fetch_exact_dxy_stooq_bundle",
        memory_scope="global_regime_core",
    )
    jin10_etf_bundle, jin10_etf_attempt = _attempt(
        "jin10_etf_flows",
        runtime_surface._fetch_jin10_etf_bundle,
        detail="Jin10 ETF DataCenter route executed",
        route="_fetch_jin10_etf_bundle",
        memory_scope="global_regime_core",
    )

    yfinance_bundle = yfinance_bundle or {"equity_indices": [], "volatility": {"vix": {}, "vix_backup": {}}}
    fred_bundle = fred_bundle or {"equity_indices": [], "rates": {}, "fx": {}, "volatility": {"vix": {}, "vix_backup": {}}}
    akshare_bundle = akshare_bundle or {"equity_indices": [], "fx": {}, "index_futures": [], "commodities": []}
    exact_dxy_bundle = exact_dxy_bundle or {"fx": {}}
    stooq_dxy_bundle = stooq_dxy_bundle or {"fx": {}}
    jin10_etf_bundle = jin10_etf_bundle or {"etf_flows": []}

    fx_payload = {
        **(fred_bundle.get("fx") or {}),
        **(akshare_bundle.get("fx") or {}),
        **(exact_dxy_bundle.get("fx") or {}),
        **(stooq_dxy_bundle.get("fx") or {}),
    }
    exact_history_available = False
    if fx_payload:
        dxy_payload = fx_payload.get("dxy") or {}
        exact_history_available = (dxy_payload.get("history_status") == "available")
        selected_provider = (
            runtime_surface._provider_id(dxy_payload.get("provider"))
            or runtime_surface._provider_id((fx_payload.get("broad_usd_proxy") or {}).get("provider"))
        )
        fallback_provider = (
            runtime_surface._provider_id(((stooq_dxy_bundle.get("fx") or {}).get("dxy") or {}).get("provider"))
            or runtime_surface._provider_id(((exact_dxy_bundle.get("fx") or {}).get("dxy") or {}).get("provider"))
            or runtime_surface._provider_id(((fred_bundle.get("fx") or {}).get("broad_usd_proxy") or {}).get("provider"))
        )
        fx_payload["source_resolution"] = {
            "primary_provider": "akshare",
            "fallback_provider": fallback_provider,
            "selected_provider": selected_provider,
            "fallback_used": bool(selected_provider and selected_provider != "akshare"),
            "uses_proxy_history": bool(fx_payload.get("broad_usd_proxy")) and not exact_history_available,
        }

    uncertainty_flags: list[str] = []
    if not exact_history_available:
        uncertainty_flags.append("exact_dxy_history_partial")

    global_inputs = {
        "target_context": target_context,
        "equity_indices": runtime_surface._merge_equity_indices(
            list(yfinance_bundle.get("equity_indices") or []),
            list(fred_bundle.get("equity_indices") or []),
            list(akshare_bundle.get("equity_indices") or []),
        ),
        "index_futures": list(akshare_bundle.get("index_futures") or []),
        "volatility": runtime_surface._merge_volatility_blocks(
            yfinance_bundle.get("volatility") or {"vix": {}, "vix_backup": {}},
            fred_bundle.get("volatility") or {"vix": {}, "vix_backup": {}},
        ),
        "fx": fx_payload,
        "rates": fred_bundle.get("rates") or {},
        "commodities": list(akshare_bundle.get("commodities") or []),
        "etf_flows": list(jin10_etf_bundle.get("etf_flows") or []),
        "provider_stack": ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
        "derived_metrics": {},
        "uncertainty_flags": uncertainty_flags,
    }
    if not (global_inputs["volatility"].get("vix") or {}).get("last"):
        global_inputs["uncertainty_flags"].append("vix_primary_unavailable")
    global_inputs["derived_metrics"] = {
        **runtime_surface._derive_global_metrics(global_inputs),
        "sync_deferred_blocks": [],
    }

    return D17RuntimePayload(
        global_inputs=global_inputs,
        provider_attempts=[yfinance_attempt, fred_attempt, akshare_attempt, exact_dxy_attempt, stooq_dxy_attempt, jin10_etf_attempt],
        source_providers=runtime_surface._global_input_providers(global_inputs),
    )


def enrich_d17_global_core(target_context: TargetContext, global_inputs: dict[str, Any]) -> "D17RuntimePayload":
    from finance_data_collector.dimensions import d17_global_regime_factor_board_runtime as runtime_surface
    from finance_data_collector.models.common import ProviderAttemptOutcome
    from finance_data_collector.runtime.support.governance import _attempt
    from finance_data_collector.runtime.support.parse import (
        _provider_attempt_outcome_value,
        _remove_string_flag,
        _unique_non_empty_strings,
    )
    from finance_data_collector.runtime.support.payloads import D17RuntimePayload

    enriched_inputs = deepcopy(global_inputs)
    provider_attempts: list[Any] = []
    derived_metrics = dict(enriched_inputs.get("derived_metrics") or {})
    sync_deferred_blocks = _unique_non_empty_strings(derived_metrics.get("sync_deferred_blocks"))
    uncertainty_flags = _unique_non_empty_strings(enriched_inputs.get("uncertainty_flags"))
    should_enrich_etf = (
        "etf_flows" in sync_deferred_blocks
        or "sync_deferred_block:etf_flows" in uncertainty_flags
    )

    if should_enrich_etf:
        etf_bundle, etf_attempt = _attempt(
            "jin10_etf_flows",
            runtime_surface._fetch_jin10_etf_bundle,
            detail="Jin10 ETF DataCenter staged enrich route executed",
            route="_fetch_jin10_etf_bundle",
            memory_scope="global_regime_enrich",
        )
        provider_attempts.append(etf_attempt)
        if etf_bundle is not None:
            enriched_inputs["etf_flows"] = list((etf_bundle or {}).get("etf_flows") or [])
        if _provider_attempt_outcome_value(etf_attempt) in {
            ProviderAttemptOutcome.AVAILABLE.value,
            ProviderAttemptOutcome.INSUFFICIENT.value,
        }:
            sync_deferred_blocks = _remove_string_flag(sync_deferred_blocks, "etf_flows")
            uncertainty_flags = _remove_string_flag(uncertainty_flags, "sync_deferred_block:etf_flows")

    derived_metrics["sync_deferred_blocks"] = sync_deferred_blocks
    enriched_inputs["derived_metrics"] = derived_metrics
    enriched_inputs["uncertainty_flags"] = uncertainty_flags
    enriched_inputs["target_context"] = target_context
    enriched_inputs["provider_stack"] = _unique_non_empty_strings(
        enriched_inputs.get("provider_stack"),
        ["yfinance", "fred", "akshare", "jin10_etf_flows", "local_derived"],
    )

    return D17RuntimePayload(
        global_inputs=enriched_inputs,
        provider_attempts=provider_attempts,
        source_providers=runtime_surface._global_input_providers(enriched_inputs),
    )

def execute_d17_owner(context):
    from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
    from finance_data_collector.enums import RuntimeMode

    payload = fetch_d17_global_core(context.target_context)
    artifact = build_d17(payload.global_inputs, run_id=context.run_id, as_of=context.as_of)
    return DimensionOwnerResult(
        artifact=artifact,
        execution_truth=DimensionExecutionTruth(
            source_providers=list(payload.source_providers),
            provider_attempts=list(payload.provider_attempts),
            runtime_mode=RuntimeMode.REAL_FETCH,
        ),
    )
