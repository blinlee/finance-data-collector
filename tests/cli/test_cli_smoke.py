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


def test_active_entry_docs_match_persisted_d13_runtime_truth():
    readme = Path("README.md").read_text()
    skill = Path("SKILL.md").read_text()

    assert "D13 persists as a real `not_applicable` artifact with surfaced `delivery_class = conditional_must_implement`" in readme
    assert "representative runs currently return `artifact_count = 17`, including the persisted D13 artifact" in readme
    assert "per-dimension `delivery_class`" in readme
    assert "dimensions/D13_commodity_special.json" in readme
    assert "runtime_state = not_applicable" in readme
    assert "deferred_runtime" not in readme
    assert "planned_ref" not in readme
    assert "planned_path" not in readme
    assert "does not materialize a runtime file" not in readme

    assert "run the representative 17-artifact collection flow" in skill
    assert "Explaining honesty states such as `partial`, `source_gap`, and `not_applicable`." in skill
    assert "Read `delivery_class`, `runtime_state`, `coverage_status`, and provider-governance metadata together." in skill
    assert "`D13` surfaces `delivery_class = conditional_must_implement` and `runtime_state = not_applicable` in the current runtime." in skill
    assert (
        "`locate` / `read` / `explain` resolve a real `dimensions/D13_commodity_special.json` artifact for D13; "
        "this is a persisted scope-truth artifact, not a planned placeholder."
    ) in skill
    assert "A representative `run` returns **17 indexed artifacts**, including the persisted D13 `not_applicable` artifact." in skill
    assert "deferred_runtime" not in skill
    assert "planned_ref" not in skill
    assert "planned_path" not in skill
    assert "**16 indexed artifacts**" not in skill


def test_operator_docs_match_hardened_representative_runtime_truths():
    quickstart = Path("references/quickstart.md").read_text()
    limitations = Path("references/known-limitations.md").read_text()
    artifact_interpretation = Path("references/artifact-interpretation.md").read_text()

    assert "artifact_count` (currently `17`, including the persisted D13 `not_applicable` artifact)" in quickstart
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
    assert "`D11` is derived from retained AKShare / Eastmoney research entries into a topic-first sentiment digest" in quickstart
    assert "`D7` now restores provider-backed A-share market-structure payloads; `D6/D9` still stay honest until their own provider-backed route is actually restored, and `D12` carries provider-backed A-share actions / earnings calendar / trading rules payloads" in quickstart
    assert "`D6` still surfaces `gated_before_enablement` and is not mislabeled as a successful fetch" in quickstart
    assert "`D16/D17` now default to `partial + real_fetch`" in quickstart
    assert "deferred_runtime" not in quickstart
    assert "planned_ref" not in quickstart
    assert "planned_path" not in quickstart
    assert "artifact_count` (currently `16`" not in quickstart

    assert "`D13` (`commodity_special`) stays in the dimension matrix as `runtime_state = not_applicable`." in limitations
    assert "`run` returns `artifact_count = 17`, including D13" in limitations
    assert "dimensions/D13_commodity_special.json" in limitations
    assert "commodity-special semantics are outside the current frozen v2 A/H runtime scope" in limitations
    assert "`D6` fund flow currently surfaces `gated_before_enablement`" in limitations
    assert "the restored core path (`D1/D2/D3/D4/D5/D8/D10/D11/D14`) now surfaces provider-backed runtime truth" in limitations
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
    assert "artifact_count == 17" in artifact_interpretation
    assert "deferred_runtime" not in artifact_interpretation
    assert "planned_ref" not in artifact_interpretation
    assert "planned_path" not in artifact_interpretation
    assert "no materialized runtime artifact file for D13" not in artifact_interpretation
    assert "artifact_count == 16" not in artifact_interpretation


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
    assert payload["artifact_count"] == 17
    assert len(payload["artifact_refs"]) == payload["artifact_count"]
    assert payload["packet_ref"] is None
    assert "request" not in payload
    assert "shared_snapshot" not in payload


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
    d1 = payload["dimension_matrix"]["D1"]
    assert d1["runtime_state"] in {"available", "source_gap", "runtime_failed"}
    assert d1["runtime_mode"] == "real_fetch"
    assert d1["attempted_providers"] == ["akshare"]
    assert d1["fixture_source_providers"] == []
    if d1["coverage_status"] == "available":
        assert d1["source_providers"] == ["akshare"]
    else:
        assert d1["source_providers"] == []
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
    preview = payload["preview"]
    assert preview["coverage_status"] in {"available", "source_gap", "runtime_failed"}
    assert preview["runtime_mode"] == "real_fetch"
    assert preview["attempted_providers"] == ["akshare"]
    assert preview["fixture_source_providers"] == []
    assert preview["data_keys"] == ["quote", "orderbook_lite", "trading_status"]
    if preview["coverage_status"] == "available":
        assert preview["source_providers"] == ["akshare"]
    else:
        assert preview["source_providers"] == []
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
