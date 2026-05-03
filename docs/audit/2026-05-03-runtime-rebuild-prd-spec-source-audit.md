# 2026-05-03 runtime rebuild PRD / SPEC source audit

- Worktree: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Audit authority inputs:
  1. `docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
  2. `docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
- Audit method: **source-first audit**
- Audit stance: source code truth over checked-in historical green artifacts.
- Verdict: **PASS**

---

## Executive summary

This pass closes the architect-reviewed split-authority failures from the earlier FAIL audit.

Current source reality:

1. `src/finance_data_collector/dimensions/registry.py` is now runtime dispatch authority, not only an audit surface.
2. `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records` now loops registry entries and dispatches owner bindings instead of hand-building D1/D2/D7/D10/D12/D16/D17 payload trees.
3. Live-wave runtime fetch / fallback / normalization authority for `D1/D2/D7/D10/D12/D16/D17` now lives in dimension-owned runtime surfaces under `src/finance_data_collector/dimensions/`.
4. `src/finance_data_collector/runtime/live_fetch.py` no longer holds canonical live-wave provider-route truth for those dimensions; the retained public symbols are compatibility forwarders only.
5. Legacy runtime monolith test files were retired or collapsed to thin control-plane / compatibility suites, while live-wave semantic authority now defaults to `tests/dimensions/...`.

---

## Source-first judgment

### 1. Registry-driven runtime authority

**PASS**

Evidence:
- `src/finance_data_collector/dimensions/registry.py`
- `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records`

Observed source behavior:
- registry owner bindings now target `execute_*_owner` entrypoints;
- orchestrator iterates `DIMENSION_REGISTRY` and resolves `load_owner_binding(entry.owner_binding)`;
- orchestrator no longer hardcodes live-wave build branches in the sync build hot path.

### 2. Live-wave dimensions own fetch + truth assembly + output shaping

**PASS**

Evidence:
- `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- `src/finance_data_collector/dimensions/d2_price_window.py`
- `src/finance_data_collector/dimensions/d7_market_structure.py`
- `src/finance_data_collector/dimensions/d10_research_digest.py`
- `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- `src/finance_data_collector/dimensions/d16_external_context.py`
- `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- companion runtime surfaces:
  - `d2_price_window_runtime.py`
  - `d7_market_structure_runtime.py`
  - `d10_research_digest_runtime.py`
  - `d12_event_rule_metadata_runtime.py`
  - `d16_external_context_runtime.py`
  - `d17_global_regime_factor_board_runtime.py`

Observed source behavior:
- owner entrypoints now fetch locally, build artifacts locally, and return explicit execution truth;
- D16/D17 enrich paths remain dimension-owned and orchestrator only coordinates lifecycle / persistence.

### 3. `runtime/live_fetch.py` no longer acts as live-wave authority reservoir

**PASS**

Evidence:
- `src/finance_data_collector/runtime/live_fetch.py`
- `tests/runtime/test_runtime_rebuild_final_audit.py`
- `tests/runtime/test_runtime_remediation.py`

Observed source behavior:
- moved live-wave route helpers now forward into dimension runtime surfaces;
- compatibility shims remain callable for legacy consumers, but no longer contain canonical live-wave route logic.

### 4. Orchestrator is now build coordinator, not dimension assembly script

**PASS**

Evidence:
- `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records`
- `tests/runtime/test_orchestrator.py`

Observed source behavior:
- build hot path creates `DimensionOwnerContext`, dispatches owner, persists returned artifact, records execution truth;
- no live-wave field-by-field assembly remains in `_build_dimension_records`.

### 5. Legacy runtime tests no longer carry live-wave business truth by default

**PASS**

Evidence:
- `tests/runtime/test_orchestrator.py`
- `tests/runtime/test_runtime_remediation.py`
- `tests/dimensions/test_live_wave_owner_authority.py`
- `docs/execution-artifacts/runtime-rebuild/task-15/task-15-legacy-runtime-test-retirement-matrix.json`

Observed source behavior:
- `tests/runtime/test_live_fetch_d10.py`, `tests/runtime/test_live_fetch_d17.py`, `tests/runtime/test_live_fetch_d7.py`, `tests/runtime/test_d16_runtime_remediation.py`, and `tests/runtime/test_d1_authority_remediation.py` retired;
- `tests/runtime/test_runtime_remediation.py` reduced to compatibility-forwarder checks only;
- `tests/runtime/test_orchestrator.py` reduced to registry / integration / enrich control-plane checks;
- live-wave route semantics now validate under `tests/dimensions/test_d1_quote_snapshot.py`, `test_d7_market_structure.py`, `test_d10_research_digest.py`, `test_d16_external_context.py`, and `test_d17_global_regime_factor_board.py`.

---

## Validation run

Targeted source-first verification executed:

```bash
pytest -q \
  tests/dimensions/test_d1_quote_snapshot.py \
  tests/dimensions/test_d7_market_structure.py \
  tests/dimensions/test_d10_research_digest.py \
  tests/dimensions/test_d16_external_context.py \
  tests/dimensions/test_d17_global_regime_factor_board.py \
  tests/runtime/test_runtime_remediation.py \
  tests/runtime/test_runtime_rebuild_final_audit.py
```

Result: **74 passed**

---

## Final verdict

**PASS**

Closure conditions satisfied for this runtime rebuild pass:
- live-wave runtime authority migrated out of central monolith hot path;
- registry is real runtime dispatch authority;
- orchestrator build hot path is coordinator-only;
- compatibility shims remain bounded and non-authoritative;
- new runtime modules no longer bulk-import private `live_fetch.py` helper authority;
- legacy runtime semantic suites no longer default to business-truth ownership.
