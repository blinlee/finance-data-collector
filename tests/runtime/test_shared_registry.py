from __future__ import annotations

from pathlib import Path

from finance_data_collector.enums import Market
from finance_data_collector.models.identity import SharedCanonicalIdentityRegistry
from finance_data_collector.runtime.orchestrator import locate_artifact, read_artifact, run_collection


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
