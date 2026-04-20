from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from finance_data_collector.cli import app
from finance_data_collector.models.identity import SharedCanonicalIdentityRegistry


@pytest.fixture()
def runner() -> CliRunner:
    return CliRunner()


def _invoke_json(runner: CliRunner, args: list[str]) -> dict[str, object]:
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.stdout
    return json.loads(result.stdout)


def _assert_dimension_states(
    dimension_matrix: dict[str, dict[str, object]],
    *,
    available: list[str] = (),
    source_gap: list[str] = (),
    not_attempted: list[str] = (),
    gated_before_enablement: list[str] = (),
    not_applicable: list[str] = (),
) -> None:
    for dimension_id in available:
        assert dimension_matrix[dimension_id]["runtime_state"] == "available"
    for dimension_id in source_gap:
        assert dimension_matrix[dimension_id]["runtime_state"] == "source_gap"
    for dimension_id in not_attempted:
        assert dimension_matrix[dimension_id]["runtime_state"] == "not_attempted_yet"
    for dimension_id in gated_before_enablement:
        assert dimension_matrix[dimension_id]["runtime_state"] == "gated_before_enablement"
    for dimension_id in not_applicable:
        assert dimension_matrix[dimension_id]["runtime_state"] == "not_applicable"



def test_a_share_equity_cli_mainline(tmp_path, runner: CliRunner):
    resolve_payload = _invoke_json(runner, ["resolve", "600519"])
    run_payload = _invoke_json(runner, ["run", "600519", "--out", str(tmp_path)])
    status_payload = _invoke_json(runner, ["status", "600519", "--out", str(tmp_path)])
    scoped_status_payload = _invoke_json(runner, ["status", run_payload["target_scope_id"], "--out", str(tmp_path)])
    locate_payload = _invoke_json(runner, ["locate", "600519", "D1", "--out", str(tmp_path)])
    read_payload = _invoke_json(runner, ["read", "600519", "D1", "--out", str(tmp_path)])
    deferred_locate_payload = _invoke_json(runner, ["locate", "600519", "D13", "--out", str(tmp_path)])
    deferred_read_payload = _invoke_json(runner, ["read", "600519", "D13", "--out", str(tmp_path)])
    explain_payload = _invoke_json(runner, ["explain", "600519", "D13", "--out", str(tmp_path)])
    registry_locate_payload = _invoke_json(
        runner,
        ["locate", "600519", "shared_canonical_identity_registry", "--out", str(tmp_path)],
    )
    registry_read_payload = _invoke_json(
        runner,
        ["read", "600519", "shared_canonical_identity_registry", "--out", str(tmp_path)],
    )

    assert resolve_payload["target_scope_id"] == run_payload["target_scope_id"]
    assert resolve_payload["target_scope_id"].startswith("scope_")
    assert resolve_payload["target_scope_id"] != run_payload["run_id"]
    assert run_payload["artifact_count"] == 16
    assert run_payload["shared_registry_ref"] == "shared/shared_canonical_identity_registry.json"
    assert status_payload["run_id"] == run_payload["run_id"]
    assert scoped_status_payload["run_id"] == run_payload["run_id"]
    assert locate_payload["artifact_id"] == "D1.quote_snapshot"
    assert locate_payload["exists"] is True
    assert read_payload["preview"]["coverage_status"] == "source_gap"
    assert read_payload["preview"]["runtime_mode"] == "real_fetch"
    assert read_payload["preview"]["attempted_providers"] == ["akshare"]
    assert read_payload["preview"]["source_providers"] == ["akshare"]
    assert read_payload["preview"]["fixture_source_providers"] == []
    assert registry_locate_payload["artifact_id"] == "shared_canonical_identity_registry"
    assert registry_locate_payload["ref"] == run_payload["shared_registry_ref"]
    assert registry_read_payload["preview"]["entry_count"] >= 1

    dimension_matrix = status_payload["dimension_matrix"]
    _assert_dimension_states(
        dimension_matrix,
        source_gap=["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D11", "D12", "D14", "D16", "D17"],
        not_applicable=["D15"],
    )
    assert dimension_matrix["D1"]["runtime_mode"] == "real_fetch"
    assert dimension_matrix["D1"]["attempted_providers"] == ["akshare"]
    assert dimension_matrix["D1"]["source_providers"] == ["akshare"]
    assert dimension_matrix["D1"]["fixture_source_providers"] == []
    assert dimension_matrix["D15"]["applicability_code"] == "C"
    assert dimension_matrix["D15"]["attempted_providers"] == []
    assert dimension_matrix["D15"]["source_providers"] == []
    assert dimension_matrix["D16"]["attempted_providers"] == ["fred"]
    assert dimension_matrix["D16"]["source_providers"] == []
    assert dimension_matrix["D17"]["attempted_providers"] == ["local_derived"]
    assert dimension_matrix["D17"]["source_providers"] == ["local_derived"]
    assert dimension_matrix["D13"]["applicability_code"] == "D"
    assert dimension_matrix["D13"]["runtime_state"] == "deferred_runtime"
    assert dimension_matrix["D13"]["ref"] is None
    assert dimension_matrix["D13"]["path"] is None
    assert dimension_matrix["D13"]["planned_ref"] == f"runs/{run_payload['run_id']}/dimensions/D13_commodity_special.json"
    assert dimension_matrix["D13"]["planned_path"] == "dimensions/D13_commodity_special.json"

    assert deferred_locate_payload["runtime_state"] == "deferred_runtime"
    assert deferred_locate_payload["ref"] is None
    assert deferred_locate_payload["path"] is None
    assert deferred_locate_payload["planned_ref"] == dimension_matrix["D13"]["planned_ref"]
    assert deferred_read_payload["preview"]["runtime_state"] == "deferred_runtime"
    assert deferred_read_payload["preview"]["planned_ref"] == dimension_matrix["D13"]["planned_ref"]

    assert explain_payload["runtime_state"] == "deferred_runtime"
    assert explain_payload["ref"] is None
    assert explain_payload["planned_ref"] == dimension_matrix["D13"]["planned_ref"]
    assert "intentionally deferred" in explain_payload["message"]

    for dimension_id in ["D1", "D2", "D3", "D4", "D5", "D8", "D14"]:
        payload = json.loads(
            Path(tmp_path, f"runs/{run_payload['run_id']}/dimensions/{dimension_id}_" + {
                "D1": "quote_snapshot",
                "D2": "price_window",
                "D3": "fundamentals",
                "D4": "valuation_ratios",
                "D5": "industry_board_concept",
                "D8": "market_heat",
                "D14": "index_benchmark",
            }[dimension_id] + ".json").read_text(encoding="utf-8")
        )
        serialized = json.dumps(payload, ensure_ascii=False).lower()
        assert "representative" not in serialized
        assert "sample/demo" not in serialized
        assert "demo placeholder" not in serialized
        assert "placeholder price" not in serialized
        assert "demo data" not in serialized
        assert "仅供演示" not in serialized

    for dimension_id, filename in {
        "D9": "D9_news_events_index.json",
        "D10": "D10_research_index.json",
        "D11": "D11_sentiment_scores.json",
        "D16": "D16_external_macro_events_index.json",
    }.items():
        payload = json.loads(
            Path(tmp_path, f"runs/{run_payload['run_id']}/dimensions/{filename}").read_text(encoding="utf-8")
        )
        serialized = json.dumps(payload, ensure_ascii=False).lower()
        assert payload["coverage_status"] == "source_gap"
        assert serialized.count("representative") == 0
        assert "sample/demo" not in serialized
        assert "demo placeholder" not in serialized

    d17_payload = json.loads(
        Path(tmp_path, f"runs/{run_payload['run_id']}/dimensions/D17_global_regime_factor_board.json").read_text(
            encoding="utf-8"
        )
    )
    assert d17_payload["coverage_status"] == "source_gap"
    assert set(d17_payload["data"].keys()) >= {
        "equity_indices",
        "index_futures",
        "volatility",
        "fx",
        "rates",
        "commodities",
        "etf_flows",
        "relative_value_factors",
    }

    registry = SharedCanonicalIdentityRegistry.model_validate_json(
        Path(tmp_path, run_payload["shared_registry_ref"]).read_text(encoding="utf-8")
    )
    assert {entry.canonical_identity.normalized_code for entry in registry.entries} >= {"600519"}


def test_latest_run_selector_and_artifact_index_lookup_hold_after_snapshot_loss(tmp_path, runner: CliRunner):
    first_payload = _invoke_json(runner, ["run", "600519", "--packet", "--out", str(tmp_path)])
    second_payload = _invoke_json(runner, ["run", "600519", "--out", str(tmp_path)])

    (tmp_path / second_payload["shared_snapshot_ref"]).unlink()

    latest_status_payload = _invoke_json(runner, ["status", "600519", "--out", str(tmp_path)])
    scoped_status_payload = _invoke_json(runner, ["status", second_payload["target_scope_id"], "--out", str(tmp_path)])
    latest_locate_payload = _invoke_json(runner, ["locate", "600519", "D1", "--out", str(tmp_path)])
    registry_payload = _invoke_json(
        runner,
        ["read", "600519", "shared_canonical_identity_registry", "--out", str(tmp_path)],
    )

    assert latest_status_payload["run_id"] == second_payload["run_id"]
    assert latest_status_payload["run_id"] != first_payload["run_id"]
    assert latest_status_payload["rule_packet"] is None
    assert scoped_status_payload["run_id"] == second_payload["run_id"]
    assert latest_locate_payload["ref"] == f"runs/{second_payload['run_id']}/dimensions/D1_quote_snapshot.json"
    assert registry_payload["ref"] == second_payload["shared_registry_ref"]
    assert registry_payload["preview"]["entry_count"] >= 1


@pytest.mark.parametrize(
    (
        "target",
        "expected_available",
        "expected_source_gap",
        "expected_not_attempted",
        "expected_gated_before_enablement",
        "expected_not_applicable",
        "explain_dimension",
        "expected_explain_state",
    ),
    [
        (
            "00700.HK",
            [],
            ["D1", "D2", "D3", "D4", "D5", "D8", "D9", "D10", "D11", "D12", "D14", "D16", "D17"],
            [],
            ["D6"],
            ["D7", "D15"],
            "D6",
            "gated_before_enablement",
        ),
        (
            "CSI300",
            [],
            ["D1", "D2", "D4", "D5", "D8", "D9", "D11", "D12", "D14", "D16", "D17"],
            [],
            [],
            ["D3", "D6", "D7", "D10", "D15"],
            "D3",
            "not_applicable",
        ),
        (
            "510300",
            [],
            ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D11", "D12", "D14", "D16", "D17"],
            [],
            [],
            ["D15"],
            "D7",
            "source_gap",
        ),
    ],
)
def test_hk_equity_index_etf_acceptance_matrix(
    tmp_path,
    runner: CliRunner,
    target: str,
    expected_available: list[str],
    expected_source_gap: list[str],
    expected_not_attempted: list[str],
    expected_gated_before_enablement: list[str],
    expected_not_applicable: list[str],
    explain_dimension: str,
    expected_explain_state: str,
):
    resolve_payload = _invoke_json(runner, ["resolve", target])
    run_payload = _invoke_json(runner, ["run", target, "--out", str(tmp_path)])
    status_payload = _invoke_json(runner, ["status", target, "--out", str(tmp_path)])
    locate_payload = _invoke_json(runner, ["locate", target, "D1", "--out", str(tmp_path)])
    read_payload = _invoke_json(runner, ["read", target, "D1", "--out", str(tmp_path)])
    explain_payload = _invoke_json(runner, ["explain", target, explain_dimension, "--out", str(tmp_path)])

    assert resolve_payload["target_scope_id"] == run_payload["target_scope_id"]
    assert resolve_payload["target_scope_id"].startswith("scope_")
    assert resolve_payload["target_scope_id"] != run_payload["run_id"]
    assert run_payload["shared_registry_ref"] == "shared/shared_canonical_identity_registry.json"
    assert status_payload["run_id"] == run_payload["run_id"]
    assert locate_payload["artifact_id"] == "D1.quote_snapshot"
    assert locate_payload["exists"] is True
    assert read_payload["preview"]["coverage_status"] == "source_gap"
    assert read_payload["preview"]["runtime_mode"] == "real_fetch"
    assert read_payload["preview"]["attempted_providers"] == ["akshare"]
    assert read_payload["preview"]["source_providers"] == ["akshare"]

    dimension_matrix = status_payload["dimension_matrix"]
    _assert_dimension_states(
        dimension_matrix,
        available=expected_available,
        source_gap=expected_source_gap,
        not_attempted=expected_not_attempted,
        gated_before_enablement=expected_gated_before_enablement,
        not_applicable=expected_not_applicable,
    )
    assert dimension_matrix["D13"]["applicability_code"] == "D"
    assert dimension_matrix["D13"]["runtime_state"] == "deferred_runtime"
    assert dimension_matrix["D16"]["attempted_providers"] == ["fred"]
    assert dimension_matrix["D17"]["attempted_providers"] == ["local_derived"]
    if target == "00700.HK":
        gated_dimension = _invoke_json(runner, ["read", target, "D6", "--out", str(tmp_path)])
        shared_snapshot_payload = _invoke_json(runner, ["read", target, "shared_snapshot", "--out", str(tmp_path)])

        assert gated_dimension["preview"]["coverage_status"] == "gated_before_enablement"
        assert gated_dimension["preview"]["attempted_providers"] == []
        assert gated_dimension["preview"]["source_providers"] == []
        assert dimension_matrix["D6"]["source_providers"] == []
        assert shared_snapshot_payload["preview"]["dimension_matrix"]["D6"]["source_providers"] == []
    assert explain_payload["runtime_state"] == expected_explain_state
