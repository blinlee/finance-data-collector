# 2026-05-03 runtime rebuild PRD / SPEC source audit

- Worktree: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Audit authority inputs:
  1. `docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
  2. `docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
  3. `docs/audit/2026-05-03-legacy-runtime-physical-retirement-plan.md`
- Audit method: **source-first audit**
- Audit stance: source code truth over checked-in historical green artifacts.
- Verdict: **PASS — live-wave authority remains dimension-owned and legacy runtime is physically retired**

---

## Executive summary

Current source reality:

1. `src/finance_data_collector/dimensions/registry.py` remains runtime dispatch authority.
2. `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records` still loops registry entries and dispatches owner bindings instead of hand-building live-wave payload trees.
3. Live-wave runtime fetch / fallback / normalization authority for `D1/D2/D7/D10/D12/D16/D17` remains in dimension-owned runtime surfaces under `src/finance_data_collector/dimensions/`.
4. `src/finance_data_collector/runtime/live_fetch.py` is now gone; callers use dimension-owned entrypoints or explicit support modules instead of compatibility forwarders.
5. Runtime-level tests retain only control-plane coverage; forwarder-only compatibility coverage has been retired with the legacy file.

---

## Source-first judgment

### 1. Registry-driven runtime authority

**PASS**

Evidence:
- `src/finance_data_collector/dimensions/registry.py`
- `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records`

Observed source behavior:
- registry owner bindings target `execute_*_owner` entrypoints;
- orchestrator iterates `DIMENSION_REGISTRY` and resolves `load_owner_binding(entry.owner_binding)`;
- orchestrator no longer hardcodes live-wave build branches in the sync build hot path.

### 2. Live-wave dimensions still own fetch + truth assembly + output shaping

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

### 3. Legacy runtime shell is physically retired

**PASS**

Evidence:
- absence of `src/finance_data_collector/runtime/live_fetch.py`
- `src/finance_data_collector/runtime/support/payloads.py`
- `src/finance_data_collector/runtime/support/governance.py`
- `src/finance_data_collector/runtime/support/http.py`
- `src/finance_data_collector/runtime/support/parse.py`
- `src/finance_data_collector/runtime/support/market.py`
- `tests/runtime/test_runtime_rebuild_final_audit.py`

Observed source behavior:
- payload contracts, route-governance state, HTTP/source helpers, parse/normalize helpers, and low-semantic market utilities now resolve through explicit support modules instead of accumulating in `runtime/live_support.py`;
- helper-hook tests patch canonical dimension/runtime modules directly rather than dual-patching orchestrator aliases;
- no source/test/bootstrap path imports `finance_data_collector.runtime.live_fetch`.

### 4. Orchestrator is still coordinator-only

**PASS**

Evidence:
- `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records`
- `tests/runtime/test_orchestrator.py`

Observed source behavior:
- build hot path creates `DimensionOwnerContext`, dispatches owner, persists returned artifact, records execution truth;
- no live-wave field-by-field assembly reappeared in `_build_dimension_records`.

### 5. Runtime/control-plane tests match the post-retirement topology

**PASS**

Evidence:
- `tests/runtime/test_orchestrator.py`
- `tests/runtime/test_runtime_rebuild_final_audit.py`
- `tests/dimensions/test_d1_quote_snapshot.py`
- `tests/dimensions/test_d7_market_structure.py`
- `tests/dimensions/test_d10_research_digest.py`
- `tests/dimensions/test_d13_commodity_special.py`
- `tests/dimensions/test_d16_external_context.py`
- `tests/dimensions/test_d17_global_regime_factor_board.py`

Observed source behavior:
- `tests/runtime/test_runtime_remediation.py` retired with the deleted legacy file;
- runtime-level coverage now checks topology / control-plane closure rather than forwarder survival;
- D13 no longer relies on a private orchestrator helper in tests and is exercised through its registry-owned owner binding;
- live-wave route semantics remain validated under dimension-owned suites.

---

## Validation run

Targeted source-first verification executed:

```bash
pytest -q \
  tests/dimensions/test_d1_quote_snapshot.py \
  tests/dimensions/test_d2_price_window.py \
  tests/dimensions/test_d7_market_structure.py \
  tests/dimensions/test_d10_research_digest.py \
  tests/dimensions/test_d12_event_rule_metadata.py \
  tests/dimensions/test_d13_commodity_special.py \
  tests/dimensions/test_d16_external_context.py \
  tests/dimensions/test_d17_global_regime_factor_board.py \
  tests/providers/test_runtime_routes.py \
  tests/cli/test_cli_smoke.py \
  tests/e2e/test_external_truth_validation.py \
  tests/runtime/test_orchestrator.py \
  tests/runtime/test_runtime_rebuild_artifacts.py \
  tests/runtime/test_runtime_rebuild_final_audit.py
```

Result: **PASS**

---

## Final verdict

**PASS**

Closure conditions satisfied for this runtime rebuild + retirement pass:
- live-wave runtime authority remains dimension-owned;
- registry is real runtime dispatch authority;
- orchestrator build hot path is coordinator-only;
- legacy runtime shell is physically deleted;
- replacement support surfaces are explicit and reviewable;
- runtime-level topology tests no longer encode a compatibility-forwarder survival assumption.
