from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from finance_data_collector.enums import Market
from finance_data_collector.models.identity import SharedCanonicalIdentityRegistry
from finance_data_collector.runtime import orchestrator as runtime_orchestrator
from finance_data_collector.runtime.orchestrator import locate_artifact, persist_shared_registry, read_artifact, run_collection
from finance_data_collector.runtime.paths import build_runtime_layout


def test_run_materializes_shared_identity_registry(tmp_path):
    result = run_collection("00700", root=tmp_path)
    registry_path = Path(tmp_path, "shared", "shared_canonical_identity_registry.json")

    assert result["shared_registry_ref"] == "shared/shared_canonical_identity_registry.json"
    assert registry_path.exists()

    registry = SharedCanonicalIdentityRegistry.model_validate_json(registry_path.read_text(encoding="utf-8"))
    assert registry.entries
    assert registry.entries[0].canonical_identity.market is Market.HK


def test_shared_registry_merges_multiple_targets_instead_of_rewriting_single_entry(tmp_path):
    run_collection("600519", root=tmp_path)
    run_collection("00700", root=tmp_path)

    registry = SharedCanonicalIdentityRegistry.model_validate_json(
        Path(tmp_path, "shared", "shared_canonical_identity_registry.json").read_text(encoding="utf-8")
    )
    codes = {entry.canonical_identity.normalized_code for entry in registry.entries}

    assert {"600519", "00700"}.issubset(codes)


def test_shared_registry_updates_existing_entry_without_duplicating_target(tmp_path):
    run_collection("600519", root=tmp_path)
    run_collection("600519", root=tmp_path)

    registry = SharedCanonicalIdentityRegistry.model_validate_json(
        Path(tmp_path, "shared", "shared_canonical_identity_registry.json").read_text(encoding="utf-8")
    )
    entries = [
        entry
        for entry in registry.entries
        if entry.canonical_identity.normalized_code == "600519"
    ]

    assert len(entries) == 1
    assert entries[0].provider_symbols[entries[0].primary_source] == "600519"


def test_shared_registry_is_readable_via_runtime_control_plane_artifacts(tmp_path):
    result = run_collection("600519", root=tmp_path)

    location = locate_artifact(tmp_path, result["run_id"], "shared_canonical_identity_registry")
    preview = read_artifact(tmp_path, result["run_id"], "shared_canonical_identity_registry")
    alias_location = locate_artifact(tmp_path, result["run_id"], "shared_registry")

    assert location["artifact_id"] == "shared_canonical_identity_registry"
    assert location["ref"] == "shared/shared_canonical_identity_registry.json"
    assert location["exists"] is True

    assert alias_location == location
    assert preview["artifact_id"] == "shared_canonical_identity_registry"
    assert preview["preview"]["entry_count"] >= 1
    entry_preview = preview["preview"]["entries"][0]
    assert entry_preview["canonical_id"] == "equity.cn.600519"
    assert entry_preview["provider_symbols"] == {"akshare": "600519", "efinance": "600519"}
    assert entry_preview["fallback_sources"] == ["efinance"]
    assert entry_preview["snapshot_capability"] is True
    assert entry_preview["history_capability"] is True


def test_run_collection_migrates_and_merges_legacy_flat_registry_entries(tmp_path):
    registry_path = Path(tmp_path, "shared", "shared_canonical_identity_registry.json")
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(
        json.dumps(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "generated_at": "2026-04-19T09:31:00+08:00",
                "records": [
                    {
                        "canonical_id": "equity.cn.600519",
                        "normalized_code": "600519",
                        "symbol": "SH600519",
                        "display_name": "贵州茅台",
                        "asset_type": "equity",
                        "market": "cn_a",
                        "exchange": "SSE",
                        "currency": "CNY",
                        "timezone": "Asia/Shanghai",
                        "provider_symbols": {"akshare": "600519"},
                        "primary_source": "akshare",
                        "updated_at": "2026-04-19T09:30:00+08:00",
                        "fallback_sources": ["efinance"],
                        "snapshot_capability": True,
                        "history_capability": True,
                    }
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    run_collection("00700", root=tmp_path)

    registry = SharedCanonicalIdentityRegistry.model_validate_json(registry_path.read_text(encoding="utf-8"))
    codes = {entry.canonical_identity.normalized_code for entry in registry.entries}

    assert codes == {"600519", "00700"}


def test_shared_registry_preview_normalizes_legacy_records_alias_before_rewrite(tmp_path):
    result = run_collection("600519", root=tmp_path)
    registry_path = Path(tmp_path, "shared", "shared_canonical_identity_registry.json")
    registry_path.write_text(
        json.dumps(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "generated_at": "2026-04-19T09:31:00+08:00",
                "records": [
                    {
                        "canonical_id": "equity.cn.600519",
                        "normalized_code": "600519",
                        "symbol": "SH600519",
                        "display_name": "贵州茅台",
                        "asset_type": "equity",
                        "market": "cn_a",
                        "exchange": "SSE",
                        "currency": "CNY",
                        "timezone": "Asia/Shanghai",
                        "provider_symbols": {"akshare": "600519"},
                        "primary_source": "akshare",
                        "updated_at": "2026-04-19T09:30:00+08:00",
                        "fallback_sources": ["efinance"],
                        "snapshot_capability": True,
                        "history_capability": True,
                    }
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    preview = read_artifact(tmp_path, result["run_id"], "shared_canonical_identity_registry")
    alias_preview = read_artifact(tmp_path, result["run_id"], "shared_registry")

    assert preview["preview"]["entry_count"] == 1
    assert preview["preview"]["entries"][0]["canonical_id"] == "equity.cn.600519"
    assert alias_preview["preview"] == preview["preview"]


def test_shared_registry_preview_normalizes_flat_entries_inside_modern_entries_before_rewrite(tmp_path):
    result = run_collection("600519", root=tmp_path)
    registry_path = Path(tmp_path, "shared", "shared_canonical_identity_registry.json")
    registry_path.write_text(
        json.dumps(
            {
                "schema_version": "2026-04-19.shared-runtime-v1",
                "generated_at": "2026-04-19T09:31:00+08:00",
                "entries": [
                    {
                        "canonical_id": "equity.cn.600519",
                        "normalized_code": "600519",
                        "symbol": "SH600519",
                        "display_name": "贵州茅台",
                        "asset_type": "equity",
                        "market": "cn_a",
                        "exchange": "SSE",
                        "currency": "CNY",
                        "timezone": "Asia/Shanghai",
                        "provider_symbols": {"akshare": "600519"},
                        "primary_source": "akshare",
                        "updated_at": "2026-04-19T09:30:00+08:00",
                        "fallback_sources": ["efinance"],
                        "snapshot_capability": True,
                        "history_capability": True,
                    }
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    preview = read_artifact(tmp_path, result["run_id"], "shared_canonical_identity_registry")

    assert preview["preview"]["entry_count"] == 1
    entry_preview = preview["preview"]["entries"][0]
    assert entry_preview["canonical_id"] == "equity.cn.600519"
    assert entry_preview["normalized_code"] == "600519"
    assert entry_preview["symbol"] == "SH600519"


def test_persist_shared_registry_serializes_concurrent_updates_without_losing_entries(tmp_path, monkeypatch):
    layout = build_runtime_layout(tmp_path, run_id="run_concurrent_registry")
    generated_at = datetime(2026, 4, 19, 10, 0, tzinfo=timezone.utc)
    original_builder = runtime_orchestrator._build_shared_registry_entry
    start = threading.Event()

    def sleepy_builder(*args, **kwargs):
        start.wait(timeout=1)
        time.sleep(0.1)
        return original_builder(*args, **kwargs)

    monkeypatch.setattr(runtime_orchestrator, "_build_shared_registry_entry", sleepy_builder)

    errors: list[Exception] = []

    def worker(target: str) -> None:
        try:
            normalized = runtime_orchestrator.normalize_target(target)
            persist_shared_registry(
                layout,
                normalized,
                target_context=runtime_orchestrator._build_target_context(normalized),
                generated_at=generated_at,
            )
        except Exception as exc:  # pragma: no cover - surfaced via assertion
            errors.append(exc)

    threads = [
        threading.Thread(target=worker, args=("600519",)),
        threading.Thread(target=worker, args=("00700",)),
    ]
    for thread in threads:
        thread.start()
    start.set()
    for thread in threads:
        thread.join()

    assert not errors
    registry = SharedCanonicalIdentityRegistry.model_validate_json(layout.shared_registry.path.read_text(encoding="utf-8"))
    codes = {entry.canonical_identity.normalized_code for entry in registry.entries}
    assert codes == {"600519", "00700"}
