# Task 16 — Phase 1 legacy runtime dependency audit summary

## Verdict

`runtime/live_fetch.py` is **not** a production execution authority anymore.
What still blocks physical deletion is narrower and more concrete:

1. **test/bootstrap imports** still use the module namespace;
2. **shared contract/state re-exports** still leak through `live_fetch` (`D*RuntimePayload`, `_ROUTE_FAILURE_MEMORY`);
3. **dimension-private helper patch points** for D2/D7/D10/D16/D17 are still reached through the legacy module in tests;
4. **source/doc artifacts** still describe the file as an open compatibility bridge.

## Remaining real dependencies before deletion

### Real code/test/tooling blockers
- `scripts/fdc`, `scripts/test`, `scripts/doctor`, `tests/conftest.py`
  - bootstrap/import-guard strings still require `finance_data_collector.runtime.live_fetch`
- `tests/runtime/test_runtime_remediation.py`
  - forwarder-only retirement suite; safe to delete once replacement/retirement commit lands
- `tests/runtime/test_runtime_rebuild_final_audit.py`
  - currently asserts the file still exists as a thin forwarder shell
- `tests/providers/test_runtime_routes.py`
  - still patches D16 macro helper hooks through `live_fetch`
- `tests/e2e/test_external_truth_validation.py`
  - still calls D2/D7/D10 legacy fetch entrypoints and patches D2/D10 helper hooks there
- `tests/cli/test_cli_smoke.py`, `tests/runtime/test_orchestrator.py`, `tests/dimensions/test_{d1,d2,d7,d10,d12,d16,d17}_*.py`
  - still pull payload dataclasses and/or `_ROUTE_FAILURE_MEMORY` from `live_fetch`

### Source/doc governance blockers
- `src/finance_data_collector/runtime_rebuild_artifacts.py`
  - still generates inventories that name `runtime/live_fetch.py` as current fetch owner / legacy path
- active retirement/audit artifacts in `docs/execution-artifacts/runtime-rebuild/task-12/`, `task-13/`, `task-15/`, plus `docs/audit/2026-05-03-runtime-rebuild-prd-spec-source-audit.md`
  - still record live_fetch as an explicit bounded bridge state

## Most dangerous delete points

1. **`tests/e2e/test_external_truth_validation.py`**
   - danger: drops executable parity proof for `D2/D7/D10`
2. **`tests/providers/test_runtime_routes.py` + `tests/dimensions/test_d16_external_context.py` + `tests/dimensions/test_d17_global_regime_factor_board.py`**
   - danger: breaks D16/D17 route-governance, enrich, and deferred-block capability evidence
3. **`_ROUTE_FAILURE_MEMORY` consumers across dimension tests + CLI smoke**
   - danger: tests become flaky or stop isolating provider-governance state honestly
4. **bootstrap guards (`scripts/*`, `tests/conftest.py`)**
   - danger: suite/CLI fail before meaningful validation even starts
5. **`tests/runtime/test_runtime_rebuild_final_audit.py`**
   - danger: deletion commit fails unless audit expectations flip from “forwarder exists” to “retirement complete”

## Recommended Phase 2 migration order

1. **Kill forwarder-only suite first**
   - retire or rewrite `tests/runtime/test_runtime_remediation.py`
2. **Move re-export consumers off `live_fetch`**
   - payload dataclasses + route failure state -> explicit `live_support` split
3. **Move helper-hook tests to canonical owners**
   - D2 helpers -> `d2_price_window_runtime`
   - D7 helpers -> `d7_market_structure_runtime`
   - D10 helpers -> `d10_research_digest_runtime`
   - D16 helpers -> `d16_external_context_runtime`
   - D17 helpers -> `d17_global_regime_factor_board_runtime`
4. **Drop bootstrap guard references**
   - remove `extra_modules=("finance_data_collector.runtime.live_fetch",)` once no caller imports it
5. **Refresh source/doc governance artifacts**
   - rewrite bridge inventories and final-audit expectations to post-retirement state
6. **Then delete `runtime/live_fetch.py`**

## Capability-preservation judgment

If deletion happens **after** the above migration order, the 2026-05-01 PRD/SPEC live-wave capability line can remain intact.
If deletion happens **before** that order, the highest-risk losses are not production fetch truth itself, but **acceptance evidence and deterministic runtime-governance tests** for `D2/D7/D10/D16/D17`.
