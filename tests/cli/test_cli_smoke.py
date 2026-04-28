import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from finance_data_collector.cli import app
from finance_data_collector.enums import AssetType, Market
from finance_data_collector.runtime import live_fetch as runtime_live_fetch
from finance_data_collector.runtime import orchestrator as runtime_orchestrator


REMOVED_SENTIMENT_DIMENSION = "`D" + str(11) + "`"


@pytest.fixture()
def runner() -> CliRunner:
    return CliRunner()


def _install_stub_runtime_fetches(monkeypatch: pytest.MonkeyPatch) -> None:
    def available_attempt(provider: str, detail: str):
        return runtime_orchestrator.ProviderAttempt(
            provider=provider,
            route_role="mainline_public",
            attempted=True,
            outcome="available",
            detail=detail,
        )

    def fake_d1_payload(target_context):
        if target_context.asset_type is not AssetType.EQUITY or target_context.market is not Market.CN_A:
            return runtime_live_fetch.D1RuntimePayload(
                quote={},
                orderbook_lite={},
                trading_status={},
                meta={},
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_live_fetch.D1RuntimePayload(
            quote={
                "last_price": 1688.0,
                "prev_close": 1672.3,
                "open": 1675.0,
                "high": 1692.5,
                "low": 1668.2,
                "change_amount": 15.7,
                "change_pct": 0.939,
                "volume_shares": 3520180,
                "turnover_amount": 5943000000,
                "quote_timestamp": "2026-04-27T09:35:00+08:00",
                "trade_date": "2026-04-27",
                "currency": "CNY",
            },
            orderbook_lite={
                "bids": [{"level": 1, "price": 1687.9, "volume_shares": 3200}],
                "asks": [{"level": 1, "price": 1688.1, "volume_shares": 2100}],
                "best_bid": 1687.9,
                "best_ask": 1688.1,
            },
            trading_status={
                "is_halted": False,
                "tradable": True,
                "limit_state": "normal",
            },
            meta={
                "provider_observed_at": "2026-04-27T01:35:00+00:00",
                "quote_source_family": "akshare.stock_bid_ask_em",
                "orderbook_lite_source_family": "akshare.stock_bid_ask_em",
                "trading_status_source_family": "akshare.stock_bid_ask_em+stock_tfp_em",
            },
            provider_attempts=[
                available_attempt("akshare", "AKShare stock_bid_ask_em D1 quote snapshot route executed"),
                available_attempt("akshare", "AKShare stock_tfp_em D1 halt registry route executed"),
            ],
            source_providers=["akshare"],
        )

    def fake_d7_payload(target_context):
        if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
            return runtime_live_fetch.D7RuntimePayload(
                northbound={},
                southbound={},
                margin={},
                dragon_tiger=[],
                shareholder_changes=[],
                pledge={},
                seat_or_structure_meta={},
                derived_metrics={},
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_live_fetch.D7RuntimePayload(
            northbound={"holding_value": 12000000000},
            southbound={
                "applicable": False,
                "reason": "southbound holdings apply to Hong Kong targets only",
                "current_target_market": "cn_a",
            },
            margin={"financing_balance": 2800000000},
            dragon_tiger=[{"trade_date": "2026-04-17", "net_buy": 95000000}],
            shareholder_changes=[],
            pledge={"pledged_share_pct_of_total": 0.0},
            seat_or_structure_meta={},
            derived_metrics={
                "populated_block_count": 5,
                "expected_block_count": 7,
                "provider_backed_block_count": 4,
                "path_governance": {"sync_path": "available", "enrich_path": "not_attempted"},
                "delivery_governance": {
                    "coverage_status_mapping": {"internal_partial": "source_gap"},
                    "block_delivery": {
                        "shareholder_changes": {"delivery_class": "enrich", "enrich_pending": True},
                        "seat_or_structure_meta": {"delivery_class": "enrich", "enrich_pending": True},
                    },
                },
            },
            provider_attempts=[available_attempt("akshare", "AKShare D7 route executed")],
            source_providers=["akshare"],
        )

    def fake_d10_payload(target_context):
        if target_context.market is not Market.CN_A or target_context.asset_type is not AssetType.EQUITY:
            return runtime_live_fetch.D10RuntimePayload(
                entries=[],
                source_breakdown=[],
                top_topics=[],
                linked_d9_event_ids=[],
                coverage_window=None,
                uncertainty_flags=[],
                provider_attempts=[],
                source_providers=[],
            )
        return runtime_live_fetch.D10RuntimePayload(
            entries=[
                {
                    "report_id": "rpt-001",
                    "date": "2026-04-17",
                    "institution": "Test Securities",
                    "rating": "Buy",
                    "rating_action": "maintain",
                    "title": "Moutai refresh",
                    "source": "Eastmoney Data Center / 个股研报",
                    "summary": "Research coverage stub for Task 12 CLI smoke tests.",
                    "target_price_cny": 1920.0,
                    "eps_fy1": 74.2,
                    "eps_fy2": 81.5,
                    "forecast_revision_direction": "up",
                    "derived_metrics": {"importance": 0.88},
                }
            ],
            source_breakdown=[
                {
                    "source": "Eastmoney Data Center / 个股研报",
                    "type": "research_report",
                    "item_count": 1,
                    "effective_item_count": 1,
                }
            ],
            top_topics=[
                {
                    "topic": "渠道动销",
                    "topic_scope": "target_linked",
                    "stance": "bullish",
                    "mention_count": 1,
                }
            ],
            linked_d9_event_ids=[],
            coverage_window={"start": "2026-04-17", "end": "2026-04-17"},
            uncertainty_flags=["linked_d9_event_ids_unavailable"],
            provider_attempts=[available_attempt("akshare", "AKShare D10 route executed")],
            source_providers=["akshare"],
        )

    def fake_external_bundle(target_context):
        return runtime_live_fetch.ExternalRuntimeBundle(
            macro_bundle={
                **runtime_orchestrator._representative_macro_bundle(target_context),
                "source_breakdown": [
                    {"source": "jin10_calendar", "type": "macro_release", "item_count": 2, "effective_item_count": 2},
                    {"source": "jin10_event", "type": "policy_or_geopolitical", "item_count": 1, "effective_item_count": 1},
                ],
                "top_topics": [
                    {"topic": "Fed guidance", "topic_scope": "market_wide", "stance": "neutral_or_mixed", "mention_count": 2},
                ],
                "macro_releases": [{"text": "Fed speakers stressed patience and data dependence.", "event_time": "2026-04-19T02:00:00+00:00"}],
                "policy_risk_events": [{"text": "Tariff rhetoric may keep export-sensitive sectors volatile.", "event_time": "2026-04-19T05:00:00+00:00"}],
                "holiday_context": [{"text": "No major market holiday mismatch today.", "event_time": "2026-04-19T00:00:00+00:00"}],
                "background_explainers": [{"text": "A softer dollar impulse can partially offset tariff-driven pressure for Hong Kong risk assets.", "event_time": "2026-04-19T06:00:00+00:00"}],
                "linked_d9_event_ids": [],
                "coverage_window": {
                    "start": "2026-04-16T09:30:00+00:00",
                    "end": "2026-04-19T09:30:00+00:00",
                },
            },
            global_inputs=runtime_orchestrator._representative_global_inputs(target_context),
            dimension_attempts={
                "D16": [available_attempt("jin10_public_macro", "Jin10 D16 route executed")],
                "D17": [available_attempt("yfinance", "YFinance D17 route executed")],
            },
            dimension_sources={"D16": ["jin10_public_macro"], "D17": ["yfinance"]},
        )

    def fake_d12_payload(_target_context):
        return runtime_live_fetch.D12RuntimePayload(
            actions=[{"action_type": "dividend", "effective_date": "2026-04-20"}],
            earnings_calendar={"schedule": [{"date": "2026-04-30", "period": "2026Q1"}]},
            contract_specs={},
            rolling_schedule={},
            delivery_rules={},
            trading_rules={"lot_size": 100},
            derived_metrics={"price_limit_pct": 0.1},
            provider_attempts=[available_attempt("akshare", "AKShare D12 route executed")],
            source_providers=["akshare"],
        )

    monkeypatch.setattr(runtime_orchestrator, "fetch_d1_runtime_payload", fake_d1_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d7_runtime_payload", fake_d7_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d10_runtime_payload", fake_d10_payload)
    monkeypatch.setattr(runtime_orchestrator, "fetch_external_runtime_bundle", fake_external_bundle)
    monkeypatch.setattr(runtime_orchestrator, "fetch_a_share_d12_runtime_payload", fake_d12_payload)


@pytest.fixture(autouse=True)
def stub_runtime_fetches(monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest):
    if request.node.get_closest_marker("live_provider_smoke") is not None:
        return
    _install_stub_runtime_fetches(monkeypatch)


def test_project_skill_assets_exist():
    assert Path("SKILL.md").exists()
    assert Path("references/quickstart.md").exists()
    assert Path("references/artifact-interpretation.md").exists()
    assert Path("references/known-limitations.md").exists()


def test_runtime_docs_describe_latest_run_and_shared_registry_truthfully():
    text = Path("references/known-limitations.md").read_text()

    assert "shared_canonical_identity_registry" in text
    assert "latest run" in text.lower()


def test_active_entry_docs_match_persisted_d13_runtime_truth():
    readme = Path("README.md").read_text()
    skill = Path("SKILL.md").read_text()

    assert "D13 persists as a real `not_applicable` artifact with surfaced `delivery_class = conditional_must_implement`" in readme
    assert "representative runs currently return `artifact_count = 16`, including the persisted D13 artifact" in readme
    assert "per-dimension `delivery_class`" in readme
    assert "dimensions/D13_commodity_special.json" in readme
    assert "runtime_state = not_applicable" in readme
    assert "deferred_runtime" not in readme
    assert "planned_ref" not in readme
    assert "planned_path" not in readme
    assert "does not materialize a runtime file" not in readme

    assert "run the representative 16-artifact collection flow" in skill
    assert "Explaining honesty states such as `partial`, `source_gap`, and `not_applicable`." in skill
    assert "Read `delivery_class`, `runtime_state`, `coverage_status`, and provider-governance metadata together." in skill
    assert "`D13` surfaces `delivery_class = conditional_must_implement` and `runtime_state = not_applicable` in the current runtime." in skill
    assert (
        "`locate` / `read` / `explain` resolve a real `dimensions/D13_commodity_special.json` artifact for D13; "
        "this is a persisted scope-truth artifact, not a planned placeholder."
    ) in skill
    assert "A representative `run` returns **16 indexed artifacts**, including the persisted D13 `not_applicable` artifact." in skill
    assert "deferred_runtime" not in skill
    assert "planned_ref" not in skill
    assert "planned_path" not in skill
    assert "**17 indexed artifacts**" not in skill


def test_operator_docs_match_hardened_representative_runtime_truths():
    quickstart = Path("references/quickstart.md").read_text()
    limitations = Path("references/known-limitations.md").read_text()
    artifact_interpretation = Path("references/artifact-interpretation.md").read_text()

    assert "artifact_count` (currently `16`, including the persisted D13 `not_applicable` artifact)" in quickstart
    assert "`D16/D17` now default to `partial + real_fetch`; status/read/explain agree on the same partial truth instead of claiming `available + source_gap`" in quickstart
    assert (
        "`D13` persists as a `not_applicable` artifact with a real ref/path, because commodity-special semantics "
        "are outside the current frozen v2 A/H runtime scope"
    ) in quickstart
    assert (
        "`D15` follows a split contract: mapped CN A-share names can surface `source_gap` or `available`, "
        "while unmapped CN A-share names (including `600519` in the current fixture set) surface `not_applicable` "
        "because convertible bond mapping is unavailable"
    ) in quickstart
    assert "fdc read 600519 rule_packet:technical_analyst --out artifacts" in quickstart
    assert REMOVED_SENTIMENT_DIMENSION not in quickstart
    assert "`D7` now restores provider-backed A-share market-structure payloads; `D6/D9` still stay honest until their own provider-backed route is actually restored, and `D12` carries provider-backed A-share actions / earnings calendar / trading rules payloads" in quickstart
    assert "`D6` still surfaces `gated_before_enablement` and is not mislabeled as a successful fetch" in quickstart
    assert "`D16/D17` now default to `partial + real_fetch`" in quickstart
    assert "deferred_runtime" not in quickstart
    assert "planned_ref" not in quickstart
    assert "planned_path" not in quickstart
    assert "artifact_count` (currently `17`" not in quickstart

    assert "`D13` (`commodity_special`) stays in the dimension matrix as `runtime_state = not_applicable`." in limitations
    assert "`run` returns `artifact_count = 16`, including D13" in limitations
    assert "dimensions/D13_commodity_special.json" in limitations
    assert "commodity-special semantics are outside the current frozen v2 A/H runtime scope" in limitations
    assert "`D6` fund flow currently surfaces `gated_before_enablement`" in limitations
    assert REMOVED_SENTIMENT_DIMENSION not in limitations
    assert "the restored core path (`D1/D2/D3/D4/D5/D8/D10/D14`) now surfaces provider-backed runtime truth" in limitations
    assert "`D16` / `D17` currently surface honest `partial + real_fetch`" in limitations
    assert (
        "`D15` uses a split contract: mapped CN A-share names may surface `source_gap` or `available`; "
        "unmapped CN A-share names surface `not_applicable`"
    ) in limitations
    assert "D17 retains explicit `block_coverage` for the frozen floor" in limitations
    assert "deferred_runtime" not in limitations
    assert "planned_ref" not in limitations
    assert "planned_path" not in limitations
    assert "no actual D13 artifact file is written" not in limitations

    assert "- `D13`" in artifact_interpretation
    assert "`D13` is part of the persisted structured-artifact set in the current runtime." in artifact_interpretation
    assert "it appears in `dimension_matrix` with `runtime_state = not_applicable`" in artifact_interpretation
    assert "`read` previews `coverage_status = not_applicable`" in artifact_interpretation
    assert "dimensions/D13_commodity_special.json" in artifact_interpretation
    assert "commodity-special semantics are outside the current frozen v2 A/H runtime scope" in artifact_interpretation
    assert "artifact_count == 16" in artifact_interpretation
    assert "deferred_runtime" not in artifact_interpretation
    assert "planned_ref" not in artifact_interpretation
    assert "planned_path" not in artifact_interpretation
    assert "no materialized runtime artifact file for D13" not in artifact_interpretation
    assert "artifact_count == 17" not in artifact_interpretation


def test_cli_exposes_required_command_families(runner: CliRunner):
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    command_names = {
        match.group(1)
        for line in result.stdout.splitlines()
        if (match := re.match(r"^│\s+([a-z]+)\s{2,}", line))
    }
    assert command_names == {"resolve", "run", "status", "locate", "read", "explain"}


def test_python_module_entry_runs_cli_help(tmp_path):
    env = os.environ.copy()
    src_path = Path(__file__).resolve().parents[2] / "src"
    env["PYTHONPATH"] = str(src_path) + os.pathsep + env.get("PYTHONPATH", "")

    result = subprocess.run(
        [sys.executable, "-m", "finance_data_collector.cli", "--help"],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Finance Data Collector CLI." in result.stdout
    assert "resolve" in result.stdout


def test_doctor_script_reports_guarded_worktree_import_paths():
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [str(root / "scripts" / "doctor")],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "IMPORT_OK" in result.stdout
    assert f"PACKAGE_FILE= {root / 'src' / 'finance_data_collector' / '__init__.py'}" in result.stdout


def test_cli_run_returns_compact_control_plane_payload(runner: CliRunner, tmp_path):
    result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["action"] == "run"
    assert payload["ok"] is True
    assert payload["run_id"].startswith("run_")
    assert payload["target_scope_id"].startswith("scope_")
    assert payload["target_scope_id"] != payload["run_id"]
    assert payload["artifact_count"] == 16
    assert len(payload["artifact_refs"]) == payload["artifact_count"]
    assert payload["packet_ref"] is None
    assert "request" not in payload
    assert "shared_snapshot" not in payload


def test_cli_run_supports_dimension_scoped_execution(runner: CliRunner, tmp_path, stub_runtime_fetches):
    result = runner.invoke(app, ["run", "600519", "--dimension", "D1", "--out", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["artifact_count"] == 1
    assert payload["selected_dimensions"] == ["D1"]
    assert payload["shared_snapshot_ref"] is None
    assert payload["runtime_profile_ref"].endswith("runtime_profile.json")

    status_result = runner.invoke(app, ["status", payload["run_id"], "--out", str(tmp_path)])
    status_payload = json.loads(status_result.stdout)
    assert set(status_payload["dimension_matrix"]) == {"D1"}


@pytest.mark.live_provider_smoke
@pytest.mark.skipif(os.getenv("FDC_ENABLE_LIVE_SMOKE") != "1", reason="live-provider smoke is opt-in")
def test_cli_run_live_provider_smoke_isolated_from_default_acceptance(runner: CliRunner, tmp_path):
    result = runner.invoke(app, ["run", "600519", "--dimension", "D1", "--out", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["artifact_count"] == 1
    assert payload["selected_dimensions"] == ["D1"]
    assert payload["runtime_profile_ref"].endswith("runtime_profile.json")


@pytest.mark.parametrize(
    "args",
    [
        ["run", "600519", "--dimension", "D1", "--packet", "--out", "ARTIFACTS"],
        ["run", "600519", "--dimension", "D1", "--packet-master-id", "technical_analyst", "--out", "ARTIFACTS"],
    ],
)
def test_cli_rejects_packet_flags_for_dimension_scoped_runs(runner: CliRunner, tmp_path, args):
    normalized_args = [str(tmp_path) if value == "ARTIFACTS" else value for value in args]
    result = runner.invoke(app, normalized_args)

    assert result.exit_code != 0


def test_cli_status_surfaces_matrix_and_persisted_d13_artifact(runner: CliRunner, tmp_path):
    run_result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)

    result = runner.invoke(
        app,
        ["status", run_payload["run_id"], "--out", str(tmp_path)],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["action"] == "status"
    assert payload["dimension_matrix"]["D1"]["runtime_state"] == "available"
    assert payload["dimension_matrix"]["D1"]["runtime_mode"] == "real_fetch"
    assert payload["dimension_matrix"]["D13"]["delivery_class"] == "conditional_must_implement"
    assert payload["dimension_matrix"]["D13"]["runtime_state"] == "not_applicable"
    assert payload["dimension_matrix"]["D13"]["runtime_mode"] == "deferred_runtime"
    assert payload["dimension_matrix"]["D13"]["ref"] == f"runs/{run_payload['run_id']}/dimensions/D13_commodity_special.json"
    assert payload["dimension_matrix"]["D13"]["path"] == "dimensions/D13_commodity_special.json"
    assert payload["dimension_matrix"]["D13"]["missing_reasons"] == [
        "commodity-special semantics are not part of the current A/H runtime scope in the frozen v2 contract"
    ]
    assert "commodity-special semantics" in payload["dimension_matrix"]["D13"]["message"]
    assert "does not match this dimension's applicability rules" not in payload["dimension_matrix"]["D13"]["message"]
    assert payload["dimension_matrix"]["D15"]["runtime_state"] == "not_applicable"
    assert payload["dimension_matrix"]["D15"]["attempted_providers"] == []
    assert payload["dimension_matrix"]["D15"]["source_providers"] == []


def test_cli_status_surfaces_rebuilt_d1_provider_stack(runner: CliRunner, tmp_path, stub_runtime_fetches):
    run_result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)

    result = runner.invoke(app, ["status", run_payload["run_id"], "--out", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["dimension_matrix"]["D1"]["runtime_state"] == "available"
    assert payload["dimension_matrix"]["D1"]["runtime_mode"] == "real_fetch"
    assert payload["dimension_matrix"]["D1"]["attempted_providers"] == ["akshare"]
    assert payload["dimension_matrix"]["D1"]["source_providers"] == ["akshare"]
    assert payload["dimension_matrix"]["D1"]["fixture_source_providers"] == []



def test_cli_persisted_d13_artifact_surfaces_true_scope_limit_message(runner: CliRunner, tmp_path):
    run_result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)

    locate_result = runner.invoke(app, ["locate", run_payload["run_id"], "D13", "--out", str(tmp_path)])
    read_result = runner.invoke(app, ["read", run_payload["run_id"], "D13", "--out", str(tmp_path)])
    explain_result = runner.invoke(app, ["explain", run_payload["run_id"], "D13", "--out", str(tmp_path)])

    assert locate_result.exit_code == 0
    assert read_result.exit_code == 0
    assert explain_result.exit_code == 0

    locate_payload = json.loads(locate_result.stdout)
    read_payload = json.loads(read_result.stdout)
    explain_payload = json.loads(explain_result.stdout)

    assert locate_payload["ref"] == f"runs/{run_payload['run_id']}/dimensions/D13_commodity_special.json"
    assert locate_payload["path"].endswith("D13_commodity_special.json")

    assert read_payload["ref"] == locate_payload["ref"]
    assert read_payload["preview"]["runtime_state"] == "not_applicable"
    assert read_payload["preview"]["coverage_status"] == "not_applicable"
    assert read_payload["preview"]["missing_reasons"] == [
        "commodity-special semantics are not part of the current A/H runtime scope in the frozen v2 contract"
    ]

    assert explain_payload["ref"] == locate_payload["ref"]
    assert explain_payload["runtime_state"] == "not_applicable"
    assert "commodity-special semantics" in explain_payload["message"]
    assert "frozen v2" in explain_payload["message"]
    assert "D13" in explain_payload["message"]
    assert "does not match this dimension's applicability rules" not in explain_payload["message"]



def test_cli_status_keeps_unknown_cn_a_convertible_mapping_honest(runner: CliRunner, tmp_path):
    run_result = runner.invoke(app, ["run", "SZ000001", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)

    result = runner.invoke(app, ["status", run_payload["run_id"], "--out", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    d15_payload = payload["dimension_matrix"]["D15"]
    assert d15_payload["runtime_state"] == "not_applicable"
    assert d15_payload["attempted_providers"] == []
    assert d15_payload["source_providers"] == []
    assert d15_payload["missing_reasons"] == [
        "convertible bond mapping is not available for this target, so convertible linkage is not applicable in P1"
    ]
    assert "convertible bond mapping is unavailable" in d15_payload["message"]
    assert "does not match this dimension's applicability rules" not in d15_payload["message"]
    assert d15_payload["uncertainty_flags"] == []



def test_cli_explain_distinguishes_unmapped_cn_a_d15_from_generic_target_class_mismatch(runner: CliRunner, tmp_path):
    cn_a_run = runner.invoke(app, ["run", "SZ000001", "--out", str(tmp_path)])
    hk_run = runner.invoke(app, ["run", "00700.HK", "--out", str(tmp_path)])

    cn_a_payload = json.loads(cn_a_run.stdout)
    hk_payload = json.loads(hk_run.stdout)

    cn_a_explain = runner.invoke(app, ["explain", cn_a_payload["run_id"], "D15", "--out", str(tmp_path)])
    hk_explain = runner.invoke(app, ["explain", hk_payload["run_id"], "D15", "--out", str(tmp_path)])

    assert cn_a_explain.exit_code == 0
    assert hk_explain.exit_code == 0

    cn_a_message = json.loads(cn_a_explain.stdout)["message"]
    hk_message = json.loads(hk_explain.stdout)["message"]

    assert "convertible bond mapping is unavailable" in cn_a_message
    assert "CN A-share" in cn_a_message
    assert "does not match this dimension's applicability rules" not in cn_a_message

    assert "convertible linkage semantics are not established for this target in P1" in hk_message
    assert "convertible bond mapping is unavailable" not in hk_message
    assert "requested target class" not in hk_message


def test_cli_read_returns_preview_surface_instead_of_full_bulk_body(runner: CliRunner, tmp_path, stub_runtime_fetches):
    run_result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)

    result = runner.invoke(
        app,
        ["read", run_payload["run_id"], "D1", "--out", str(tmp_path)],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["artifact_id"] == "D1.quote_snapshot"
    assert "preview" in payload
    assert payload["preview"]["coverage_status"] == "available"
    assert payload["preview"]["runtime_mode"] == "real_fetch"
    assert payload["preview"]["attempted_providers"] == ["akshare"]
    assert payload["preview"]["source_providers"] == ["akshare"]
    assert payload["preview"]["fixture_source_providers"] == []
    assert payload["preview"]["data_keys"] == ["meta", "orderbook_lite", "quote", "trading_status"]
    assert "data" not in payload



def test_cli_status_by_target_uses_latest_execution_without_stale_packet_leakage(runner: CliRunner, tmp_path):
    first_result = runner.invoke(app, ["run", "600519", "--packet", "--out", str(tmp_path)])
    second_result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])

    first_payload = json.loads(first_result.stdout)
    second_payload = json.loads(second_result.stdout)

    status_result = runner.invoke(app, ["status", "600519", "--out", str(tmp_path)])

    assert status_result.exit_code == 0
    payload = json.loads(status_result.stdout)
    assert payload["run_id"] == second_payload["run_id"]
    assert payload["run_id"] != first_payload["run_id"]
    assert payload["rule_packet"] is None


def test_cli_dimension_lookup_uses_artifact_index_without_shared_snapshot(runner: CliRunner, tmp_path):
    run_result = runner.invoke(app, ["run", "CSI300", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)
    (tmp_path / run_payload["shared_snapshot_ref"]).unlink()

    locate_result = runner.invoke(app, ["locate", run_payload["run_id"], "D1", "--out", str(tmp_path)])
    read_result = runner.invoke(app, ["read", run_payload["run_id"], "D1", "--out", str(tmp_path)])
    explain_result = runner.invoke(app, ["explain", run_payload["run_id"], "D1", "--out", str(tmp_path)])

    assert locate_result.exit_code == 0
    assert read_result.exit_code == 0
    assert explain_result.exit_code == 0

    locate_payload = json.loads(locate_result.stdout)
    read_payload = json.loads(read_result.stdout)
    explain_payload = json.loads(explain_result.stdout)

    assert locate_payload["dimension_id"] == "D1"
    assert locate_payload["artifact_id"] == "D1.quote_snapshot"
    assert locate_payload["ref"] == f"runs/{run_payload['run_id']}/dimensions/D1_quote_snapshot.json"

    assert read_payload["dimension_id"] == "D1"
    assert read_payload["ref"] == locate_payload["ref"]
    assert read_payload["preview"]["coverage_status"] == "not_attempted_yet"

    assert explain_payload["dimension_id"] == "D1"
    assert explain_payload["ref"] == locate_payload["ref"]
    assert explain_payload["runtime_state"] == "not_attempted_yet"
