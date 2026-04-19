import json

import pytest
from typer.testing import CliRunner

from finance_data_collector.cli import app


@pytest.fixture()
def runner() -> CliRunner:
    return CliRunner()


def test_cli_exposes_required_command_families(runner: CliRunner):
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    for name in ["resolve", "run", "status", "locate", "read", "explain"]:
        assert name in result.stdout


def test_cli_run_returns_compact_control_plane_payload(runner: CliRunner, tmp_path):
    result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["action"] == "run"
    assert payload["ok"] is True
    assert payload["run_id"].startswith("run_")
    assert payload["artifact_count"] == 16
    assert len(payload["artifact_refs"]) == payload["artifact_count"]
    assert payload["packet_ref"] is None
    assert "request" not in payload
    assert "shared_snapshot" not in payload


def test_cli_status_surfaces_matrix_and_deferred_dimension(runner: CliRunner, tmp_path):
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
    assert payload["dimension_matrix"]["D13"]["runtime_state"] == "deferred_runtime"
    assert payload["dimension_matrix"]["D15"]["runtime_state"] == "not_applicable"


def test_cli_read_returns_preview_surface_instead_of_full_bulk_body(runner: CliRunner, tmp_path):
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
    assert payload["preview"]["data_keys"] == ["quote_snapshot", "trading_session"]
    assert "data" not in payload
