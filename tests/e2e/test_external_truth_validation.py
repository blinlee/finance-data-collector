from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
CLI = [sys.executable, "-m", "finance_data_collector.cli"]
BASE_ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
TENCENT_HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://gu.qq.com/"}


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


def _run_and_load_dimensions(tmp_path: Path, target: str, *dimension_ids: str) -> tuple[dict[str, object], list[dict[str, object]]]:
    _cli_json(tmp_path, "run", target, "--packet", "--packet-master-id", "technical_analyst")
    status_payload = _cli_json(tmp_path, "status", target)
    run_id = status_payload["run_id"]
    payloads: list[dict[str, object]] = []
    for dimension_id in dimension_ids:
        dimension_path = tmp_path / f"runs/{run_id}/dimensions/{dimension_id}"
        payloads.append(json.loads(dimension_path.read_text()))
    return status_payload, payloads


def _tencent_symbol(target: str) -> str:
    if target.endswith(".HK"):
        return f"hk{target.split('.')[0]}"
    return f"sh{target[-6:]}"


def _fetch_tencent_quote(symbol: str) -> dict[str, float]:
    response = httpx.get(f"https://qt.gtimg.cn/q={symbol}", headers=TENCENT_HEADERS, timeout=20)
    response.raise_for_status()
    payload = response.text.strip().partition('="')[2].rsplit('"', 1)[0]
    fields = payload.split("~")
    return {
        "last_price": float(fields[3]),
        "pct_change": float(fields[32]),
    }


def _assert_recent_iso(timestamp: str, *, max_age_minutes: int = 30) -> None:
    observed_at = datetime.fromisoformat(timestamp)
    age = datetime.now(timezone.utc) - observed_at.astimezone(timezone.utc)
    assert age <= timedelta(minutes=max_age_minutes)


@pytest.mark.e2e
@pytest.mark.parametrize("target", ["600519", "00700.HK"])
def test_external_truth_validation_against_tencent_and_freshness_guard(tmp_path: Path, target: str) -> None:
    status_payload, (d1_payload, d2_payload) = _run_and_load_dimensions(
        tmp_path,
        target,
        "D1_quote_snapshot.json",
        "D2_price_window.json",
    )

    d1_status = status_payload["dimension_matrix"]["D1"]
    d2_status = status_payload["dimension_matrix"]["D2"]
    assert d1_status["runtime_mode"] == "real_fetch"
    assert d2_status["runtime_mode"] == "real_fetch"
    assert d1_status["coverage_status"] == "available"
    assert d2_status["coverage_status"] == "available"

    quote_snapshot = d1_payload["data"]["quote_snapshot"]
    external_quote = _fetch_tencent_quote(_tencent_symbol(target))
    assert quote_snapshot["last_price"] == pytest.approx(external_quote["last_price"], rel=0.01)
    assert quote_snapshot["pct_change"] == pytest.approx(external_quote["pct_change"], rel=0.05, abs=0.05)
    _assert_recent_iso(quote_snapshot["provider_observed_at"])

    recent_bars = d2_payload["data"]["recent_window"]["bars"]
    assert recent_bars, target
    latest_bar_date = datetime.fromisoformat(recent_bars[-1]["date"])
    assert latest_bar_date >= datetime.now() - timedelta(days=10)
