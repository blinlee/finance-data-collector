from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CLI = [sys.executable, "-m", "finance_data_collector.cli"]
BASE_ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
REMOVED_SENTIMENT_DIMENSION = "D" + str(11)


def _cli_json(tmp_path: Path, *args: str) -> dict[str, object]:
    result = subprocess.run(
        [*CLI, *args, "--out", str(tmp_path)],
        cwd=ROOT,
        env=BASE_ENV,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def _run_and_status(tmp_path: Path, target: str, *, packet: bool = False) -> tuple[dict[str, object], dict[str, object]]:
    run_args = ["run", target]
    if packet:
        run_args.extend(["--packet", "--packet-master-id", "technical_analyst"])
    run_payload = _cli_json(tmp_path, *run_args)
    status_payload = _cli_json(tmp_path, "status", target)
    return run_payload, status_payload


@pytest.mark.e2e
def test_a_share_equity_restores_real_fetch_mainline(tmp_path: Path) -> None:
    run_payload, status_payload = _run_and_status(tmp_path, "600519", packet=True)

    assert run_payload["ok"] is True
    dimension_matrix = status_payload["dimension_matrix"]

    d1 = dimension_matrix["D1"]
    assert d1["coverage_status"] in {"available", "source_gap", "runtime_failed"}
    assert d1["runtime_mode"] == "real_fetch"
    assert d1["attempted_providers"] == ["akshare"]
    assert d1["provider_attempts"][0]["attempted"] is True

    for dimension_id in ("D2", "D3", "D4", "D5", "D8", "D14"):
        dimension = dimension_matrix[dimension_id]
        assert dimension["coverage_status"] == "available"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"], dimension_id
        assert dimension["provider_attempts"][0]["attempted"] is True

    assert dimension_matrix["D16"]["coverage_status"] == "available"
    assert dimension_matrix["D16"]["runtime_state"] == "available"

    for dimension_id in ("D17",):
        dimension = dimension_matrix[dimension_id]
        assert dimension["coverage_status"] == "partial"
        assert dimension["runtime_state"] == "partial"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"], dimension_id

    assert status_payload["coverage_summary"]["datasets"]["market_data"] == "partial"
    assert dimension_matrix["D6"]["coverage_status"] == "not_attempted_yet"
    assert dimension_matrix["D7"]["coverage_status"] in {"available", "partial"}
    assert dimension_matrix["D7"]["runtime_mode"] == "real_fetch"
    assert dimension_matrix["D7"]["attempted_providers"]

    assert REMOVED_SENTIMENT_DIMENSION not in dimension_matrix

    packet_path = tmp_path / status_payload["rule_packet"]
    packet = json.loads(packet_path.read_text())
    assert packet["key_metrics"]["pe_ttm"] > 0
    assert "quote_snapshot" not in packet["sub_analyses"]["market"]
    assert packet["sub_analyses"]["market"]["quote"]["last_price"] > 0
    assert packet["sub_analyses"]["macro"]["global_regime"]["global_risk_mode"] in {"risk_on", "mixed", "risk_off"}


@pytest.mark.e2e
def test_hk_equity_restores_real_fetch_mainline_without_masking_hk_gate(tmp_path: Path) -> None:
    _, status_payload = _run_and_status(tmp_path, "00700.HK", packet=True)
    dimension_matrix = status_payload["dimension_matrix"]

    d1 = dimension_matrix["D1"]
    assert d1["coverage_status"] in {"available", "source_gap", "runtime_failed"}
    assert d1["runtime_mode"] == "real_fetch"
    assert d1["attempted_providers"] == ["akshare"]

    for dimension_id in ("D2", "D3", "D4", "D5", "D8", "D14"):
        dimension = dimension_matrix[dimension_id]
        assert dimension["coverage_status"] == "available"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"], dimension_id

    assert dimension_matrix["D16"]["coverage_status"] == "available"
    assert dimension_matrix["D16"]["runtime_state"] == "available"

    for dimension_id in ("D17",):
        dimension = dimension_matrix[dimension_id]
        assert dimension["coverage_status"] == "partial"
        assert dimension["runtime_state"] == "partial"
        assert dimension["runtime_mode"] == "real_fetch"
        assert dimension["attempted_providers"], dimension_id

    assert dimension_matrix["D6"]["coverage_status"] == "gated_before_enablement"
    assert dimension_matrix["D6"]["runtime_mode"] == "deferred_runtime"
    assert dimension_matrix["D7"]["coverage_status"] == "not_applicable"
    assert REMOVED_SENTIMENT_DIMENSION not in dimension_matrix
    assert status_payload["coverage_summary"]["datasets"]["market_data"] == "partial"


@pytest.mark.e2e
@pytest.mark.parametrize(
    ("target", "expected_not_attempted", "expected_not_applicable"),
    [
        ("CSI300", {"D1", "D2", "D4", "D5", "D8", "D9", "D12", "D14"}, {"D3", "D6", "D7", "D10", "D13", "D15"}),
        ("510300", {"D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D12", "D14"}, {"D13", "D15"}),
    ],
)
def test_non_equity_targets_do_not_claim_source_gap_as_success(
    tmp_path: Path,
    target: str,
    expected_not_attempted: set[str],
    expected_not_applicable: set[str],
) -> None:
    _, status_payload = _run_and_status(tmp_path, target)
    dimension_matrix = status_payload["dimension_matrix"]
    assert REMOVED_SENTIMENT_DIMENSION not in dimension_matrix

    for dimension_id in expected_not_attempted:
        assert dimension_matrix[dimension_id]["coverage_status"] == "not_attempted_yet"
        assert dimension_matrix[dimension_id]["runtime_mode"] == "deferred_runtime"
        assert dimension_matrix[dimension_id]["attempted_providers"] == []

    for dimension_id in expected_not_applicable:
        assert dimension_matrix[dimension_id]["coverage_status"] == "not_applicable"

    assert dimension_matrix["D16"]["coverage_status"] == "available"
    assert dimension_matrix["D17"]["coverage_status"] == "partial"
