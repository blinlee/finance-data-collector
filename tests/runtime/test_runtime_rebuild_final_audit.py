from __future__ import annotations

import ast
from pathlib import Path

from finance_data_collector.dimensions.contracts import DimensionCutoverState
from finance_data_collector.dimensions.registry import DIMENSION_REGISTRY, registry_by_dimension, registry_dimensions


def test_final_audit_registry_surface_remains_complete() -> None:
    assert registry_dimensions() == tuple(f"D{i}" for i in range(1, 18))
    by_dimension = registry_by_dimension()
    for dimension in ("D1", "D2", "D7", "D10", "D12", "D16", "D17"):
        assert by_dimension[dimension].cutover_state is DimensionCutoverState.CANONICAL_NEW
        assert by_dimension[dimension].owner_binding.symbol_name.startswith("execute_")


def test_final_audit_orchestrator_build_path_is_registry_driven() -> None:
    source = Path("src/finance_data_collector/runtime/orchestrator.py").read_text(encoding="utf-8")
    assert "load_owner_binding(entry.owner_binding)" in source
    assert "for entry in DIMENSION_REGISTRY" in source
    build_section = source.split("def _build_dimension_records", 1)[1].split("return records, payloads", 1)[0]
    assert "build_d1(" not in build_section
    assert "build_d7(" not in build_section
    assert "build_d12(" not in build_section
    assert "build_d17(" not in build_section


def test_final_audit_live_fetch_compatibility_shims_are_forwarders_only() -> None:
    source = Path("src/finance_data_collector/runtime/live_fetch.py").read_text(encoding="utf-8")
    module = ast.parse(source)
    shim_names = {
        "fetch_d1_runtime_payload",
        "fetch_d2_runtime_payload",
        "fetch_a_share_d7_runtime_payload",
        "fetch_a_share_d10_runtime_payload",
        "fetch_a_share_d12_runtime_payload",
        "fetch_d16_fast_context",
        "enrich_d16_fast_context",
        "fetch_d17_global_core",
        "enrich_d17_global_core",
        "_fetch_a_share_northbound",
        "_fetch_a_share_margin",
        "_fetch_a_share_dragon_tiger",
        "_fetch_a_share_shareholder_changes",
        "_fetch_a_share_pledge",
        "_fetch_a_share_actions",
        "_fetch_a_share_earnings_calendar",
        "_fetch_a_share_notice_corporate_actions_bundle",
        "_fetch_a_share_share_unlocks_bundle",
        "_fetch_a_share_trading_rules_bundle",
        "_fetch_akshare_cn_a_daily_price_window",
        "_fetch_akshare_cn_a_intraday_price_window",
        "_fetch_jin10_macro_bundle",
        "_fetch_yfinance_bundle",
        "_fetch_fred_bundle",
        "_fetch_akshare_bundle",
        "_fetch_jin10_etf_bundle",
    }
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name in shim_names:
            assert [type(stmt).__name__ for stmt in node.body] == ["ImportFrom", "Return"]


def test_final_audit_dimension_modules_no_longer_import_live_fetch_privates() -> None:
    dimension_sources = [
        Path("src/finance_data_collector/dimensions/d1_quote_snapshot.py"),
        Path("src/finance_data_collector/dimensions/d2_price_window.py"),
        Path("src/finance_data_collector/dimensions/d2_price_window_runtime.py"),
        Path("src/finance_data_collector/dimensions/d7_market_structure.py"),
        Path("src/finance_data_collector/dimensions/d7_market_structure_runtime.py"),
        Path("src/finance_data_collector/dimensions/d10_research_digest.py"),
        Path("src/finance_data_collector/dimensions/d10_research_digest_runtime.py"),
        Path("src/finance_data_collector/dimensions/d12_event_rule_metadata.py"),
        Path("src/finance_data_collector/dimensions/d12_event_rule_metadata_runtime.py"),
        Path("src/finance_data_collector/dimensions/d16_external_context.py"),
        Path("src/finance_data_collector/dimensions/d16_external_context_runtime.py"),
        Path("src/finance_data_collector/dimensions/d17_global_regime_factor_board.py"),
        Path("src/finance_data_collector/dimensions/d17_global_regime_factor_board_runtime.py"),
    ]
    for path in dimension_sources:
        source = path.read_text(encoding="utf-8")
        assert "runtime.live_fetch" not in source, path


def test_final_audit_runtime_files_shrank_below_monolith_failure_thresholds() -> None:
    assert sum(1 for _ in Path("src/finance_data_collector/runtime/live_fetch.py").open("r", encoding="utf-8")) < 400
    assert sum(1 for _ in Path("src/finance_data_collector/runtime/live_support.py").open("r", encoding="utf-8")) < 1400
    assert sum(1 for _ in Path("src/finance_data_collector/runtime/orchestrator.py").open("r", encoding="utf-8")) < 3000


def test_final_audit_registry_bindings_are_callable_owner_entrypoints() -> None:
    for entry in DIMENSION_REGISTRY:
        assert entry.owner_binding.module_path.startswith("finance_data_collector.dimensions.")
        assert entry.owner_binding.symbol_name.endswith("_owner")
