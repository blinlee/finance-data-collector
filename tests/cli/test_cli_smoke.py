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
    assert payload["artifact_count"] == 0
    assert "request" not in payload
    assert "shared_snapshot" not in payload


def test_cli_read_returns_preview_surface_instead_of_full_bulk_body(runner: CliRunner, tmp_path):
    run_result = runner.invoke(app, ["run", "600519", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)

    result = runner.invoke(
        app,
        ["read", run_payload["run_id"], "shared_snapshot", "--out", str(tmp_path)],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["artifact_id"] == "shared_snapshot"
    assert "preview" in payload
    assert "market_data" not in payload
