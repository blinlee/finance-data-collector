import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from finance_data_collector.cli import app


@pytest.fixture()
def runner() -> CliRunner:
    return CliRunner()


def test_project_skill_assets_exist():
    assert Path("SKILL.md").exists()
    assert Path("references/quickstart.md").exists()
    assert Path("references/artifact-interpretation.md").exists()
    assert Path("references/known-limitations.md").exists()


def test_runtime_docs_describe_latest_run_and_shared_registry_truthfully():
    text = Path("references/known-limitations.md").read_text()

    assert "shared_canonical_identity_registry" in text
    assert "latest run" in text.lower()


def test_operator_docs_match_hardened_representative_runtime_truths():
    quickstart = Path("references/quickstart.md").read_text()
    limitations = Path("references/known-limitations.md").read_text()

    assert "most default-enabled dimensions currently surface `source_gap` with `real_fetch`" in quickstart
    assert (
        "`D15` currently surfaces `source_gap`; for `600519` that comes from an attempted-provider miss, "
        "while other A-share targets can reach the same honesty state because convertible-linkage mapping "
        "cannot be resolved"
    ) in quickstart
    assert "fdc read 600519 rule_packet:technical_analyst --out artifacts" in quickstart
    assert "`D6` currently surfaces `gated_before_enablement`" in quickstart
    assert "`D4`, `D7`, and `D10` currently surface `source_gap`" in quickstart
    assert "`D16` and `D17` also surface attempted-provider `source_gap` via `fred` and `local_derived`" in quickstart

    assert "`D6` fund flow currently surfaces `gated_before_enablement`" in limitations
    assert "`D4` currently surfaces `source_gap`" in limitations
    assert "`D4`, `D7`, `D10` currently surface `source_gap`" in limitations
    assert "most default-enabled mainline dimensions currently surface attempted-provider `source_gap`" in limitations
    assert "`D16` / `D17` default routes now map to `fred` / `local_derived`" in limitations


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
    assert payload["dimension_matrix"]["D1"]["runtime_state"] == "source_gap"
    assert payload["dimension_matrix"]["D1"]["runtime_mode"] == "real_fetch"
    assert payload["dimension_matrix"]["D1"]["attempted_providers"] == ["akshare"]
    assert payload["dimension_matrix"]["D1"]["source_providers"] == ["akshare"]
    assert payload["dimension_matrix"]["D1"]["fixture_source_providers"] == []
    assert payload["dimension_matrix"]["D13"]["runtime_state"] == "deferred_runtime"
    assert payload["dimension_matrix"]["D13"]["runtime_mode"] == "deferred_runtime"
    assert payload["dimension_matrix"]["D13"]["ref"] is None
    assert payload["dimension_matrix"]["D13"]["path"] is None
    assert payload["dimension_matrix"]["D13"]["planned_ref"] == f"runs/{run_payload['run_id']}/dimensions/D13_commodity_special.json"
    assert payload["dimension_matrix"]["D13"]["planned_path"] == "dimensions/D13_commodity_special.json"
    assert payload["dimension_matrix"]["D15"]["runtime_state"] == "source_gap"
    assert payload["dimension_matrix"]["D15"]["attempted_providers"] == ["akshare"]
    assert payload["dimension_matrix"]["D15"]["source_providers"] == ["akshare"]


def test_cli_deferred_dimension_keeps_planned_metadata_off_real_locators(runner: CliRunner, tmp_path):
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

    assert locate_payload["ref"] is None
    assert locate_payload["path"] is None
    assert locate_payload["planned_ref"] == f"runs/{run_payload['run_id']}/dimensions/D13_commodity_special.json"
    assert locate_payload["planned_path"] == "dimensions/D13_commodity_special.json"

    assert read_payload["ref"] is None
    assert read_payload["preview"]["runtime_state"] == "deferred_runtime"
    assert read_payload["preview"]["planned_ref"] == locate_payload["planned_ref"]
    assert read_payload["preview"]["planned_path"] == "dimensions/D13_commodity_special.json"

    assert explain_payload["ref"] is None
    assert explain_payload["runtime_state"] == "deferred_runtime"
    assert explain_payload["planned_ref"] == locate_payload["planned_ref"]
    assert explain_payload["planned_path"] == "dimensions/D13_commodity_special.json"



def test_cli_status_keeps_unknown_cn_a_convertible_mapping_honest(runner: CliRunner, tmp_path):
    run_result = runner.invoke(app, ["run", "SZ000001", "--out", str(tmp_path)])
    run_payload = json.loads(run_result.stdout)

    result = runner.invoke(app, ["status", run_payload["run_id"], "--out", str(tmp_path)])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    d15_payload = payload["dimension_matrix"]["D15"]
    assert d15_payload["runtime_state"] == "source_gap"
    assert d15_payload["attempted_providers"] == ["akshare"]
    assert d15_payload["source_providers"] == ["akshare"]
    assert d15_payload["missing_reasons"] == [
        "convertible bond mapping could not be resolved for this CN A-share target"
    ]
    assert d15_payload["uncertainty_flags"] == ["convertible_mapping_unresolved"]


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
    assert payload["preview"]["coverage_status"] == "source_gap"
    assert payload["preview"]["runtime_mode"] == "real_fetch"
    assert payload["preview"]["attempted_providers"] == ["akshare"]
    assert payload["preview"]["source_providers"] == ["akshare"]
    assert payload["preview"]["fixture_source_providers"] == []
    assert payload["preview"]["data_keys"] == ["quote_snapshot", "trading_session"]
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
    assert read_payload["preview"]["coverage_status"] == "source_gap"

    assert explain_payload["dimension_id"] == "D1"
    assert explain_payload["ref"] == locate_payload["ref"]
    assert explain_payload["runtime_state"] == "source_gap"
