import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from finance_data_collector.models.identity import SharedCanonicalIdentityRegistry
from finance_data_collector.runtime import orchestrator as runtime_orchestrator
from finance_data_collector.runtime import readers as runtime_readers
from finance_data_collector.runtime.orchestrator import (
    explain_artifact,
    locate_artifact,
    read_artifact,
    run_collection,
    status_for_run,
)
from finance_data_collector.runtime.rule_packet import build_rule_packet_truth


REAL_FETCH_AVAILABLE_DIMENSIONS = ("D2", "D3", "D4", "D5", "D8", "D10", "D11", "D12", "D14", "D16")
REAL_FETCH_PARTIAL_DIMENSIONS = ("D17",)


def test_run_collection_preserves_required_runtime_order_and_returns_lightweight_payload(tmp_path):
    result = run_collection("600519", root=tmp_path)

    assert result["stage_order"] == ["request", "resolve", "build", "index", "shared_registry", "snapshot"]
    assert result["packet_ref"] is None
    assert result["artifact_count"] == 17
    assert len(result["artifact_refs"]) == result["artifact_count"]
    assert (tmp_path / result["request_ref"]).exists()
    assert (tmp_path / result["artifact_index_ref"]).exists()
    assert (tmp_path / result["shared_snapshot_ref"]).exists()

    status = status_for_run(result["run_id"], root=tmp_path)
    assert status["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert status["dimension_matrix"]["D15"]["runtime_state"] == "not_applicable"


def test_run_collection_can_optionally_cut_a_rule_packet_with_real_metrics(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))
    assert packet["master_id"] == "technical_analyst"
    assert packet["input_refs"]["request"] == result["request_ref"]
    assert packet["time_range"]["start_date"]
    assert packet["time_range"]["end_date"]
    assert any(ref.endswith("D16_external_macro_geopolitical_context.md") for ref in packet["input_refs"]["artifacts"])
    assert packet["dimension_states"]["D1"] in {"available", "source_gap", "runtime_failed"}
    assert packet["dimension_states"]["D13"] == "not_applicable"
    if packet["dimension_states"]["D1"] == "available":
        assert packet["key_metrics"]["last_price"] > 0
        assert packet["sub_analyses"]["market"]["quote"]["last_price"] > 0
    assert "quote_snapshot" not in packet["sub_analyses"]["market"]
    assert packet["sub_analyses"]["macro"]["global_regime"]["global_risk_mode"] in {"risk_on", "mixed", "risk_off"}
    assert packet["sub_analyses"]["macro"]["global_regime"]["block_coverage"]["etf_flows"] != "gated_before_enablement"


def test_runtime_helpers_surface_gated_and_not_applicable_states_without_masking_them_as_real_fetch(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    location = locate_artifact(tmp_path, result["run_id"], "D6")
    preview = read_artifact(tmp_path, result["run_id"], "D6")
    explanation = explain_artifact(tmp_path, result["run_id"], "D6")

    assert location["artifact_id"] == "D6.fund_flow"
    assert location["runtime_state"] == "gated_before_enablement"
    assert location["runtime_mode"] == "deferred_runtime"
    assert preview["preview"]["coverage_status"] == "gated_before_enablement"
    assert preview["preview"]["attempted_providers"] == []
    assert explanation["runtime_state"] == "gated_before_enablement"
    assert explanation["runtime_mode"] == "deferred_runtime"

    d13_location = locate_artifact(tmp_path, result["run_id"], "D13")
    d13_preview = read_artifact(tmp_path, result["run_id"], "D13")
    assert d13_location["runtime_state"] == "not_applicable"
    assert d13_preview["preview"]["coverage_status"] == "not_applicable"


def test_runtime_real_fetch_dimensions_are_provider_backed_for_a_share_equity(tmp_path):
    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)

    d1 = status["dimension_matrix"]["D1"]
    assert d1["runtime_mode"] == "real_fetch"
    assert [attempt["provider"] for attempt in d1["provider_attempts"]] == ["akshare"]
    assert "eastmoney_public" not in d1["attempted_providers"]
    assert "tencent_quote" not in d1["attempted_providers"]
    assert d1["coverage_status"] in {"available", "source_gap", "runtime_failed"}

    for dimension_id in REAL_FETCH_AVAILABLE_DIMENSIONS:
        dimension = status["dimension_matrix"][dimension_id]
        assert dimension["coverage_status"] == "available"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"]
        assert any(attempt["attempted"] for attempt in dimension["provider_attempts"])

    for dimension_id in REAL_FETCH_PARTIAL_DIMENSIONS:
        dimension = status["dimension_matrix"][dimension_id]
        assert dimension["coverage_status"] == "partial"
        assert dimension["runtime_state"] == "partial"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"]
        assert any(attempt["attempted"] for attempt in dimension["provider_attempts"])

    dimension = status["dimension_matrix"]["D9"]
    assert dimension["coverage_status"] == "not_attempted_yet"
    assert dimension["runtime_mode"] == "deferred_runtime"
    assert dimension["attempted_providers"] == []

    d12 = status["dimension_matrix"]["D12"]
    assert d12["coverage_status"] == "available"
    assert d12["runtime_mode"] == "real_fetch"
    assert d12["source_providers"] == ["akshare"]
    assert set(d12["attempted_providers"]) == {"akshare"}

    d12_payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D12_event_rule_metadata.json").read_text(encoding="utf-8")
    )
    assert d12_payload["data"]["actions"]
    assert d12_payload["data"]["earnings_calendar"]["schedule"]
    assert d12_payload["data"]["trading_rules"]["lot_size"] == 100
    assert d12_payload["derived_metrics"]["price_limit_pct"] == 0.1


def test_run_collection_restores_d7_real_fetch_payload_for_a_share_equity(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare A-share D7 route executed",
    )

    def fake_ah_bundle(_target_context):
        return SimpleNamespace(
            quote_snapshot={},
            basics={},
            ratios={},
            context={},
            recent_bars=[],
            history_bars=[],
            price_metrics={},
            d7_northbound={"holding_value": 12000000000},
            d7_margin={"financing_balance": 2800000000},
            d7_dragon_tiger=[{"trade_date": "2026-04-17", "net_buy": 95000000}],
            d7_shareholder_changes=[{"holder_name": "Test Holder"}],
            d7_pledge={"pledged_ratio": 0.0},
            d7_seat_or_structure_meta={"trading_seats": [{"seat_name": "机构专用"}]},
            d7_metrics={"populated_block_count": 6, "expected_block_count": 6},
            heat_snapshot={},
            heat_metrics={},
            research_entries=[],
            benchmark_snapshot={},
            relative_strength={},
            benchmark_metrics={},
            dimension_attempts={"D7": [attempted]},
            dimension_sources={"D7": ["akshare"]},
        )

    def fake_external_bundle(target_context):
        return SimpleNamespace(
            macro_bundle=runtime_orchestrator._representative_macro_bundle(target_context),
            global_inputs=runtime_orchestrator._representative_global_inputs(target_context),
            dimension_attempts={},
            dimension_sources={},
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_ah_runtime_bundle", fake_ah_bundle)
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", fake_external_bundle)

    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D7"]

    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]

    payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D7_market_structure.json").read_text(encoding="utf-8")
    )
    assert payload["data"]["northbound"]["holding_value"] == 12000000000
    assert payload["data"]["margin"]["financing_balance"] == 2800000000
    assert payload["data"]["dragon_tiger"][0]["net_buy"] == 95000000
    assert payload["data"]["shareholder_changes"][0]["holder_name"] == "Test Holder"
    assert payload["data"]["pledge"]["pledged_ratio"] == 0.0
    assert payload["data"]["seat_or_structure_meta"]["trading_seats"][0]["seat_name"] == "机构专用"


@pytest.mark.parametrize(
    ("target", "dimension_id", "expected_status"),
    [
        ("CSI300", "D1", "not_attempted_yet"),
        ("CSI300", "D4", "not_attempted_yet"),
        ("510300", "D7", "not_attempted_yet"),
        ("00700.HK", "D6", "gated_before_enablement"),
    ],
)
def test_non_equity_and_gated_dimensions_do_not_claim_route_metadata_as_execution_success(
    tmp_path,
    target: str,
    dimension_id: str,
    expected_status: str,
):
    result = run_collection(target, root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)
    dimension = status["dimension_matrix"][dimension_id]

    assert dimension["coverage_status"] == expected_status
    if expected_status == "gated_before_enablement":
        assert dimension["runtime_mode"] == "deferred_runtime"
    else:
        assert dimension["runtime_mode"] == "deferred_runtime"
        assert dimension["attempted_providers"] == []


def test_dimension_execution_truth_does_not_treat_route_metadata_as_real_execution():
    truth = runtime_orchestrator._dimension_execution_truth(
        dimension_id="D1",
        target_class="a_share_equity",
        coverage_status=runtime_orchestrator.CoverageStatus.AVAILABLE,
        raw_source_providers=[],
    )

    assert truth.runtime_mode == runtime_orchestrator.RuntimeMode.DEFERRED_RUNTIME
    assert truth.source_providers == []
    assert truth.fixture_source_providers == []
    assert [attempt.provider for attempt in truth.provider_attempts] == ["akshare"]
    assert all(attempt.attempted is False for attempt in truth.provider_attempts)
    assert all(attempt.outcome == "not_attempted" for attempt in truth.provider_attempts)
    assert runtime_orchestrator.derive_runtime_state(
        runtime_orchestrator.CoverageStatus.AVAILABLE,
        truth.provider_attempts,
    ) == "not_attempted_yet"


def test_run_collection_emits_real_d10_digest_entries_for_a_share_equity(tmp_path):
    result = run_collection("600519", root=tmp_path)

    sidecar_payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D10_research_index.json").read_text(encoding="utf-8")
    )

    assert sidecar_payload["coverage_status"] == "available"
    assert sidecar_payload["entries"]

    first_entry = sidecar_payload["entries"][0]
    assert first_entry["entry_id"]
    assert first_entry["date"]
    assert first_entry["institution"]
    assert first_entry["rating"]
    assert first_entry["title"]
    assert first_entry["source"] == "Eastmoney Data Center / 个股研报"
    assert first_entry["md_anchor"].startswith("#")



def test_run_collection_wires_real_d11_sentiment_payload_from_a_share_research_entries(tmp_path, monkeypatch):
    attempted = runtime_orchestrator.ProviderAttempt(
        provider="akshare",
        route_role="mainline_public",
        attempted=True,
        outcome="available",
        detail="AKShare Eastmoney research digest route executed",
    )

    def fake_ah_bundle(_target_context):
        return SimpleNamespace(
            quote_snapshot={},
            basics={},
            ratios={},
            context={},
            recent_bars=[],
            history_bars=[],
            price_metrics={},
            d7_northbound={},
            d7_margin={},
            d7_dragon_tiger=[],
            d7_shareholder_changes=[],
            d7_pledge={},
            d7_seat_or_structure_meta={},
            d7_metrics={},
            heat_snapshot={},
            heat_metrics={},
            research_entries=[
                {
                    "report_id": "rp-001",
                    "date": "2026-04-18",
                    "title": "Kweichow Moutai: Demand remains resilient after holiday sell-through",
                    "source": "Eastmoney Data Center / 个股研报",
                    "rating": "买入",
                    "rating_action": "maintain_buy",
                    "summary": "行业=食品饮料 | 渠道动销和宴席需求维持韧性。",
                    "derived_metrics": {"monthly_report_count": 8, "importance": 8},
                    "evidence_refs": ["https://example.com/rp-001.pdf"],
                },
                {
                    "report_id": "rp-002",
                    "date": "2026-04-20",
                    "title": "Kweichow Moutai: Earnings forecast lifted on stronger margin outlook",
                    "source": "Eastmoney Data Center / 个股研报",
                    "rating": "增持",
                    "rating_action": "raise",
                    "summary": "行业=食品饮料 | 盈利预测上修，利润率弹性继续释放。",
                    "derived_metrics": {"monthly_report_count": 6, "importance": 6},
                    "evidence_refs": ["https://example.com/rp-002.pdf"],
                },
            ],
            benchmark_snapshot={},
            relative_strength={},
            benchmark_metrics={},
            dimension_attempts={"D10": [attempted]},
            dimension_sources={"D10": ["akshare"]},
        )

    def fake_external_bundle(target_context):
        return SimpleNamespace(
            macro_bundle=runtime_orchestrator._representative_macro_bundle(target_context),
            global_inputs=runtime_orchestrator._representative_global_inputs(target_context),
            dimension_attempts={},
            dimension_sources={},
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_ah_runtime_bundle", fake_ah_bundle)
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", fake_external_bundle)

    result = run_collection("600519", root=tmp_path)
    status = status_for_run(result["run_id"], root=tmp_path)["dimension_matrix"]["D11"]

    assert status["coverage_status"] == "available"
    assert status["runtime_state"] == "available"
    assert status["runtime_mode"] == "real_fetch"
    assert status["source_providers"] == ["akshare"]
    assert status["attempted_providers"] == ["akshare"]

    sidecar_payload = json.loads(
        (tmp_path / "runs" / result["run_id"] / "dimensions" / "D11_sentiment_scores.json").read_text(encoding="utf-8")
    )
    assert sidecar_payload["source_breakdown"][0]["effective_item_count"] == 2
    assert sidecar_payload["coverage_window"] == "2026-04-18 → 2026-04-20"
    assert sidecar_payload["top_topics"]
    assert sidecar_payload["entries"]
    assert sidecar_payload["linked_d9_event_ids"] == []
    assert sidecar_payload["derived_metrics"]["overall_sentiment"] > 0
    assert sidecar_payload["derived_metrics"]["news_sentiment"] > 0
    assert sidecar_payload["uncertainty_flags"] == [
        "analyst_research_proxy_only",
        "social_sentiment_unavailable",
        "d9_event_linkage_unavailable",
    ]



def test_rule_packet_truth_extracts_gold_from_d17_commodity_list_payloads():
    packet = build_rule_packet_truth(
        records=[],
        payloads={
            "D17": {
                "data": {
                    "commodities": [
                        {"display_name": "Gold Futures", "last": 2388.2},
                        {"display_name": "Silver Futures", "last": 29.9},
                    ],
                    "block_coverage": {"etf_flows": "source_gap"},
                    "unresolved_items": {},
                },
                "derived_metrics": {"global_risk_mode": "mixed"},
            }
        },
    )

    assert packet["key_metrics"]["gold"] == 2388.2
    assert packet["key_metrics"]["global_risk_mode"] == "mixed"
    assert packet["sub_analyses"]["macro"]["global_regime"]["block_coverage"]["etf_flows"] == "source_gap"


def test_shared_snapshot_builder_sees_persisted_registry_for_current_run(tmp_path, monkeypatch):
    original_builder = runtime_orchestrator._build_shared_snapshot
    observed: dict[str, object] = {}

    def wrapped_builder(layout, *, target_context, records, payloads, generated_at, request_as_of=None):
        observed["registry_exists"] = layout.shared_registry.path.exists()
        observed["registry_ref"] = layout.shared_registry.ref
        if layout.shared_registry.path.exists():
            registry = SharedCanonicalIdentityRegistry.model_validate_json(
                layout.shared_registry.path.read_text(encoding="utf-8")
            )
            observed["canonical_ids"] = [entry.canonical_identity.canonical_id for entry in registry.entries]
        return original_builder(
            layout,
            target_context=target_context,
            records=records,
            payloads=payloads,
            generated_at=generated_at,
            request_as_of=request_as_of,
        )

    monkeypatch.setattr(runtime_orchestrator, "_build_shared_snapshot", wrapped_builder)
    result = run_collection("600519", root=tmp_path)

    assert observed["registry_exists"] is True
    assert observed["registry_ref"] == result["shared_registry_ref"]
    assert "equity.cn.600519" in observed["canonical_ids"]


def test_runtime_readers_module_matches_orchestrator_dimension_surfaces(tmp_path):
    result = run_collection("00700.HK", root=tmp_path)

    assert runtime_readers.status_for_run(result["run_id"], root=tmp_path) == status_for_run(
        result["run_id"], root=tmp_path
    )
    assert runtime_readers.locate_artifact(tmp_path, result["run_id"], "D6") == locate_artifact(
        tmp_path, result["run_id"], "D6"
    )
    assert runtime_readers.read_artifact(tmp_path, result["run_id"], "D13") == read_artifact(
        tmp_path, result["run_id"], "D13"
    )
    assert runtime_readers.explain_artifact(tmp_path, result["run_id"], "D13") == explain_artifact(
        tmp_path, result["run_id"], "D13"
    )


def test_runtime_helpers_support_explicit_rule_packet_selection(tmp_path):
    first = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")
    second = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="fundamental_analyst")

    first_location = locate_artifact(tmp_path, first["run_id"], "rule_packet:technical_analyst")
    second_preview = read_artifact(tmp_path, second["run_id"], "rule_packet:fundamental_analyst")
    explanation = explain_artifact(tmp_path, first["run_id"], "rule_packet:technical_analyst")

    assert first_location["ref"] == f"runs/{first['run_id']}/rule_packets/technical_analyst.json"
    assert second_preview["preview"]["master_id"] == "fundamental_analyst"
    assert "explicit allowlisted refs" in explanation["message"]


def test_runtime_helpers_fall_back_to_shared_snapshot_dimension_matrix_when_artifact_index_has_no_dimensions(tmp_path):
    result = run_collection("CSI300", root=tmp_path)
    artifact_index_path = tmp_path / result["artifact_index_ref"]
    persisted_index = json.loads(artifact_index_path.read_text(encoding="utf-8"))
    persisted_index.pop("dimensions", None)
    artifact_index_path.write_text(json.dumps(persisted_index, ensure_ascii=False, indent=2), encoding="utf-8")

    location = locate_artifact(tmp_path, result["run_id"], "D1")
    preview = read_artifact(tmp_path, result["run_id"], "D1")
    explanation = explain_artifact(tmp_path, result["run_id"], "D1")
    status = status_for_run(result["run_id"], root=tmp_path)

    assert location["ref"] == f"runs/{result['run_id']}/dimensions/D1_quote_snapshot.json"
    assert preview["preview"]["coverage_status"] == "not_attempted_yet"
    assert explanation["runtime_state"] == "not_attempted_yet"
    assert status["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"


def test_shared_snapshot_and_rule_packet_handoffs_keep_d13_and_dimension_truth_explicit(tmp_path):
    result = run_collection("600519", root=tmp_path, include_packet=True, packet_master_id="technical_analyst")

    snapshot = json.loads((tmp_path / result["shared_snapshot_ref"]).read_text(encoding="utf-8"))
    packet = json.loads((tmp_path / result["packet_ref"]).read_text(encoding="utf-8"))

    assert snapshot["coverage"]["dimensions"]["D13"] == "not_applicable"
    assert any(ref["dimension_id"] == "D16" and ref["path"].endswith("D16_external_macro_geopolitical_context.md") for ref in snapshot["metadata"]["dimension_artifacts"])
    assert snapshot["metadata"]["dimension_matrix"]["D16"]["path"].endswith("D16_external_macro_geopolitical_context.md")
    assert snapshot["metadata"]["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert packet["dimension_states"]["D13"] == "not_applicable"
    assert packet["dimension_states"]["D1"] in {"available", "source_gap", "runtime_failed"}
    assert packet["dimension_states"]["D12"] == "available"
    assert packet["dimension_states"]["D16"] == "available"
    assert packet["dimension_coverages"]["D16"] == "available"
    assert packet["dimension_coverages"]["D17"] == "partial"
    assert packet["sub_analyses"]["macro"]["global_regime"]["etf_flows_status"] != "gated_before_enablement"
    assert "quote_snapshot" not in snapshot["market_data"]
    if packet["dimension_states"]["D1"] == "available":
        assert snapshot["market_data"]["quote"]["quote"]["last_price"] > 0
    assert "pct_change" not in packet["sub_analyses"]["market"]["quote"]

    assert snapshot["market_data"]["global_regime"]["block_coverage"]["etf_flows"] != "gated_before_enablement"


@pytest.mark.parametrize(
    ("name", "invoke"),
    [
        ("status", lambda root: status_for_run("run_cn_equity_600519", root=root)),
        ("locate", lambda root: locate_artifact(root, "600519", "request")),
        ("read", lambda root: read_artifact(root, "600519", "request")),
        ("explain", lambda root: explain_artifact(root, "600519", "request")),
    ],
)
def test_runtime_helpers_fail_for_missing_runs_without_creating_directories(tmp_path, name, invoke):
    with pytest.raises(FileNotFoundError, match=r"run not found: run_cn_equity_600519"):
        invoke(tmp_path)

    assert not (tmp_path / "shared").exists(), name
    assert not (tmp_path / "runs").exists(), name
