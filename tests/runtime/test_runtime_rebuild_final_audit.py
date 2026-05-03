from __future__ import annotations

from pathlib import Path

from finance_data_collector.dimensions.contracts import DimensionCutoverState
from finance_data_collector.dimensions.registry import DIMENSION_REGISTRY, registry_by_dimension, registry_dimensions


ROOT = Path(__file__).resolve().parents[2]


def test_final_audit_registry_surface_remains_complete() -> None:
    assert registry_dimensions() == tuple(f"D{i}" for i in range(1, 18))
    by_dimension = registry_by_dimension()
    for dimension in ("D1", "D2", "D7", "D10", "D12", "D16", "D17"):
        assert by_dimension[dimension].cutover_state is DimensionCutoverState.CANONICAL_NEW
        assert by_dimension[dimension].owner_binding.symbol_name.startswith("execute_")


def test_final_audit_orchestrator_build_path_is_registry_driven() -> None:
    source = (ROOT / "src/finance_data_collector/runtime/orchestrator.py").read_text(encoding="utf-8")
    assert "load_owner_binding(entry.owner_binding)" in source
    assert "for entry in DIMENSION_REGISTRY" in source
    build_section = source.split("def _build_dimension_records", 1)[1].split("return records, payloads", 1)[0]
    assert "build_d1(" not in build_section
    assert "build_d7(" not in build_section
    assert "build_d12(" not in build_section
    assert "build_d17(" not in build_section


def test_final_audit_legacy_live_fetch_file_is_deleted() -> None:
    assert not (ROOT / "src/finance_data_collector/runtime/live_fetch.py").exists()


def test_final_audit_source_and_test_code_no_longer_import_live_fetch() -> None:
    disallowed_tokens = (
        "from finance_data_collector.runtime import live_fetch",
        "finance_data_collector.runtime.live_fetch",
        "runtime.live_fetch",
    )
    current_file = Path(__file__).resolve()
    for base in (ROOT / "src", ROOT / "tests", ROOT / "scripts"):
        for path in base.rglob("*"):
            if path.resolve() == current_file:
                continue
            if path.is_dir() or path.suffix not in {".py", ".sh", ".json", ".md"}:
                continue
            text = path.read_text(encoding="utf-8")
            if path.name in {
                "2026-05-03-legacy-runtime-physical-retirement-plan.md",
                "live_fetch_remaining_dependency_inventory.json",
                "task-16-phase1-legacy-runtime-dependency-audit-summary.md",
            }:
                continue
            assert all(token not in text for token in disallowed_tokens), path


def test_final_audit_runtime_files_shrank_below_monolith_failure_thresholds() -> None:
    assert sum(1 for _ in (ROOT / "src/finance_data_collector/runtime/live_support.py").open("r", encoding="utf-8")) < 200
    assert sum(1 for _ in (ROOT / "src/finance_data_collector/runtime/orchestrator.py").open("r", encoding="utf-8")) < 3000
    assert sum(1 for _ in (ROOT / "src/finance_data_collector/runtime/support/payloads.py").open("r", encoding="utf-8")) < 200
    assert sum(1 for _ in (ROOT / "src/finance_data_collector/runtime/support/governance.py").open("r", encoding="utf-8")) < 500
    assert sum(1 for _ in (ROOT / "src/finance_data_collector/runtime/support/http.py").open("r", encoding="utf-8")) < 250
    assert sum(1 for _ in (ROOT / "src/finance_data_collector/runtime/support/parse.py").open("r", encoding="utf-8")) < 450
    assert sum(1 for _ in (ROOT / "src/finance_data_collector/runtime/support/market.py").open("r", encoding="utf-8")) < 150


def test_final_audit_registry_bindings_are_callable_owner_entrypoints() -> None:
    for entry in DIMENSION_REGISTRY:
        assert entry.owner_binding.module_path.startswith("finance_data_collector.dimensions.")
        assert entry.owner_binding.symbol_name.endswith("_owner")
