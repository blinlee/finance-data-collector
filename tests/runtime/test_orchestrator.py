from __future__ import annotations

from pathlib import Path

from finance_data_collector.dimensions.contracts import DimensionExecutionTruth, DimensionOwnerResult
from finance_data_collector.dimensions.d1_quote_snapshot import build_d1
from finance_data_collector.dimensions.d11_sentiment_digest import build_d11
from finance_data_collector.dimensions.d16_external_context import build_d16, representative_d16_macro_bundle
from finance_data_collector.dimensions.d17_global_regime_factor_board import build_d17, representative_d17_global_inputs
from finance_data_collector.enums import CoverageStatus, RuntimeMode
from finance_data_collector.models.common import ProviderAttempt, ProviderAttemptOutcome, ProviderAttemptRouteRole
from finance_data_collector.runtime.orchestrator import enrich_run, run_collection
from finance_data_collector.runtime.support import payloads as runtime_payloads


def _real_fetch_truth(provider: str) -> DimensionExecutionTruth:
    return DimensionExecutionTruth(
        source_providers=[provider],
        provider_attempts=[
            ProviderAttempt(
                provider=provider,
                route_role=ProviderAttemptRouteRole.MAINLINE_PUBLIC,
                attempted=True,
                outcome=ProviderAttemptOutcome.AVAILABLE,
            )
        ],
        runtime_mode=RuntimeMode.REAL_FETCH,
    )


def test_run_collection_dispatches_through_registry_owner(monkeypatch, tmp_path: Path) -> None:
    from finance_data_collector.dimensions import d1_quote_snapshot

    def fake_owner(context):
        artifact = build_d1(
            context.target_context,
            run_id=context.run_id,
            as_of=context.as_of,
            quote={"last_price": 1688.0, "trade_date": "2026-05-03", "currency": "CNY"},
            orderbook_lite={"best_bid": 1687.9, "best_ask": 1688.1},
            trading_status={"market_status": "trading", "session_phase": "continuous_auction", "tradable": True},
            meta={"provider_observed_at": "2026-05-03T09:35:00+08:00", "quote_source_family": "test.fake"},
            source_providers=["owner_test"],
        )
        return DimensionOwnerResult(artifact=artifact, execution_truth=_real_fetch_truth("owner_test"))

    monkeypatch.setattr(d1_quote_snapshot, "execute_d1_owner", fake_owner)

    result = run_collection("SH600519", root=tmp_path, selected_dimensions=["D1"])

    assert result["artifact_count"] == 1
    payload = (tmp_path / result["artifact_refs"][0]).read_text(encoding="utf-8")
    assert "owner_test" in payload
    assert "1688.0" in payload


def test_run_collection_supports_d11_owner_slot(monkeypatch, tmp_path: Path) -> None:
    from finance_data_collector.dimensions import d11_sentiment_digest

    def fake_owner(context):
        _, sidecar = build_d11(
            context.target_context,
            run_id=context.run_id,
            output_dir=context.output_dir,
            as_of=context.as_of,
            overview="D11 owner slot exercised through registry dispatch.",
        )
        return DimensionOwnerResult(artifact=sidecar)

    monkeypatch.setattr(d11_sentiment_digest, "execute_d11_owner", fake_owner)

    result = run_collection("SH600519", root=tmp_path, selected_dimensions=["D11"])

    assert result["artifact_count"] == 1
    artifact_path = tmp_path / result["artifact_refs"][0]
    assert artifact_path.exists()
    assert "D11 owner slot exercised through registry dispatch." in artifact_path.read_text(encoding="utf-8")


def test_enrich_run_refreshes_dimension_owned_d16_d17(monkeypatch, tmp_path: Path) -> None:
    from finance_data_collector.dimensions import d16_external_context, d17_global_regime_factor_board

    def fake_d16_owner(context):
        bundle = representative_d16_macro_bundle(context.target_context)
        bundle["enrich_pending"] = ["jin10_jiedu"]
        _, sidecar = build_d16(bundle, run_id=context.run_id, output_dir=context.output_dir, as_of=context.as_of)
        return DimensionOwnerResult(artifact=sidecar, execution_truth=_real_fetch_truth("jin10_public_macro"))

    def fake_d17_owner(context):
        global_inputs = representative_d17_global_inputs(context.target_context)
        global_inputs["derived_metrics"] = {"sync_deferred_blocks": ["etf_flows"]}
        global_inputs["uncertainty_flags"] = ["sync_deferred_block:etf_flows"]
        artifact = build_d17(global_inputs, run_id=context.run_id, as_of=context.as_of)
        return DimensionOwnerResult(artifact=artifact, execution_truth=_real_fetch_truth("global_core_test"))

    def fake_d16_enrich(target_context, macro_bundle):
        return runtime_payloads.D16RuntimePayload(
            macro_bundle={**macro_bundle, "enrich_pending": [], "source_providers": ["jin10_public_macro"]},
            provider_attempts=_real_fetch_truth("jin10_public_macro").provider_attempts,
            source_providers=["jin10_public_macro"],
        )

    def fake_d17_enrich(target_context, global_inputs):
        enriched = dict(global_inputs)
        enriched["derived_metrics"] = {"sync_deferred_blocks": []}
        enriched["uncertainty_flags"] = []
        return runtime_payloads.D17RuntimePayload(
            global_inputs=enriched,
            provider_attempts=_real_fetch_truth("jin10_etf_flows").provider_attempts,
            source_providers=["global_core_test", "jin10_etf_flows"],
        )

    monkeypatch.setattr(d16_external_context, "execute_d16_owner", fake_d16_owner)
    monkeypatch.setattr(d17_global_regime_factor_board, "execute_d17_owner", fake_d17_owner)
    monkeypatch.setattr(d16_external_context, "enrich_d16_fast_context", fake_d16_enrich)
    monkeypatch.setattr(d17_global_regime_factor_board, "enrich_d17_global_core", fake_d17_enrich)

    run_result = run_collection("SH600519", root=tmp_path, selected_dimensions=["D16", "D17"])
    enriched = enrich_run(run_result["run_id"], root=tmp_path, dimensions=["D16", "D17"])

    assert enriched["ok"] is True
    run_dir = tmp_path / "runs" / run_result["run_id"] / "dimensions"
    d16_payload = next(run_dir.glob("D16*_index.json")).read_text(encoding="utf-8")
    d17_payload = next(run_dir.glob("D17*.json")).read_text(encoding="utf-8")
    assert "jin10_public_macro" in d16_payload
    assert "sync_deferred_blocks" in d17_payload
    assert "etf_flows" in d17_payload
