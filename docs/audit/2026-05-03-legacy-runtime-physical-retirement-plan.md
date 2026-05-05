# 2026-05-03 legacy runtime physical retirement plan

- Worktree: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Scope: post-closure cleanup for the 2026-05-01 runtime rebuild line
- Goal: physically retire legacy runtime compatibility surfaces, eliminate fallback/dual-truth residue, and reach a cleaner single-path runtime architecture
- Non-goal: reopening the already-passed scoped 2026-05-01 PRD / SPEC closure judgment

---

## 1. Why this plan exists

The 2026-05-01 runtime rebuild line is now considered **PASS** under the scoped PRD / SPEC architecture closure standard.

However, PASS does **not** mean the codebase is yet in its cleanest possible end-state.

Two residue layers still exist:

1. `src/finance_data_collector/runtime/live_fetch.py`
   - now reduced to a bounded compatibility/forwarder shell,
   - but still exists as a legacy runtime artifact.
2. `src/finance_data_collector/runtime/live_support.py`
   - now hosts shared execution/governance/helper utilities,
   - but is still larger than ideal and likely contains a mix of truly shared support vs helper clusters that should live closer to dimension-owned code.

This plan is for **physical retirement and cleanup**, not for proving the prior scoped closure again.

---

## 2. End-state target

The desired clean architecture is:

- `registry.py` remains the single execution authority surface.
- `orchestrator.py` remains coordinator-only.
- live-wave dimensions own their execution truth fully through owner/runtime surfaces.
- no legacy runtime compatibility shell is required for normal execution.
- shared low-semantic primitives live in explicit, narrow support modules.
- no hidden dual-truth or “keep legacy just in case” fallback path remains.

In practical terms:

### Target A — delete `runtime/live_fetch.py`
Completely remove the file once all remaining imports/callers/tests/CLI routes are migrated.

### Target B — split `runtime/live_support.py`
Refactor `live_support.py` into smaller support modules by semantic role, keeping only truly shared low-level primitives centralized.

### Target C — ban fallback-to-legacy runtime behavior
No production/runtime/test path should depend on legacy runtime shim semantics once retirement completes.

---

## 3. Retirement principles

1. **No compat shell without active dependency**
   - If no real callers remain, delete the compatibility shell rather than preserving it “for safety”.

2. **No dual truth**
   - Every execution truth must have one owner.
   - Shared code may assist execution, but must not become a second owner of dimension-specific truth.

3. **Delete after migration, not before**
   - First remove remaining dependencies.
   - Then physically delete the legacy surface.

4. **Source-first verification**
   - Success is not “tests still pass” alone.
   - Success is “source no longer encodes a legacy authority path”.

5. **No patch-style cleanup**
   - This is a structural cleanup pass.
   - Do not keep adding aliases, fallback branches, or shims that postpone deletion.

---

## 4. Execution sequence

## Phase 1 — dependency audit before deletion

### Goal
Produce a complete inventory of anything that still depends on `runtime/live_fetch.py`.

### Required checks
1. Source imports of `finance_data_collector.runtime.live_fetch`
2. Symbol-level imports from `live_fetch.py`
3. CLI / route / enrich / test callsites that still reference live_fetch symbols
4. Any matrices/audits/docs that still treat `live_fetch.py` as a valid compatibility endpoint rather than a retirement candidate
5. Separate **direct compatibility-forwarder callers** from callers that only consume `live_fetch.py` as a re-export shell for shared support symbols (for example payload dataclasses, route-governance state, or dimension-private helper hooks). These are different retirement moves and must not be conflated.

### Required outputs
- `live_fetch_remaining_dependency_inventory.json`
- categorized by:
  - runtime source caller
  - dimension source caller
  - CLI caller
  - test-only caller
  - artifact/doc-only reference

### Completion gate
We must be able to answer:
- Who still imports `live_fetch.py`?
- Why?
- Is that dependency a forwarder call, a shared-support re-export dependency, or a doc/history reference?
- Can that dependency be removed, redirected, support-extracted, or deleted?

---

## Phase 2 — remove final caller dependencies

### Goal
Make `runtime/live_fetch.py` unnecessary.

### Required work
1. Move any remaining legitimate shared low-semantic helpers from `live_fetch.py` into explicit support modules.
2. Extract any remaining `from finance_data_collector.runtime.live_support import *` re-export dependencies that are currently being reached indirectly through `live_fetch.py`, so file deletion is not blocked by callers that never needed legacy runtime authority in the first place.
3. Redirect any remaining callers to:
   - dimension-owned runtime modules, or
   - explicit support modules, or
   - `live_support` split modules.
4. Update tests so they patch/assert against current owner/runtime surfaces, not legacy compatibility shims.
5. Update CLI/runtime route code if any path still hits legacy shims.

### Important rule
If a helper is:
- owner-specific → move it into that dimension runtime module
- widely shared but low-semantic → move it into a narrow support module
- only needed for compatibility → delete it together with the compatibility path

### Completion gate
No production/runtime/test source should require `runtime/live_fetch.py` for normal behavior.

---

## Phase 3 — physically delete `runtime/live_fetch.py`

### Goal
Retire the legacy shell completely.

### Required work
1. Delete `src/finance_data_collector/runtime/live_fetch.py`
2. Remove dead imports, dead tests, dead docs, dead audit assumptions
3. Update retirement matrices and source-first audit to record full physical retirement

### Required validation
- grep/import scan shows no remaining source dependency on `runtime.live_fetch`
- scoped runtime rebuild architecture verification still passes
- any replacement support modules are explicitly documented

### Completion gate
The file is gone and no code path requires it.

---

## Phase 4 — slim and normalize the new shared layer

### Goal
Prevent `live_support.py` from becoming “the new monolith”.

### Required work
Audit `src/finance_data_collector/runtime/live_support.py` and split it into narrower modules, for example:

- `runtime/support/attempt.py`
- `runtime/support/governance.py`
- `runtime/support/http.py`
- `runtime/support/parse.py`
- `runtime/support/market_utils.py`
- `runtime/support/payloads.py`

Final names may differ, but the split must be principle-driven.

### Split rules
- request/governance mechanics → support layer
- generic parsers/formatters → support layer
- market-generic utility math → support layer
- dimension-specific assembly logic → back into dimension runtime modules
- dimension-specific source knowledge → back into dimension runtime modules

### Completion gate
No single support file should again become an authority sink for dimension semantics.

---

## 5. What “done” means

The cleanup is complete only if all are true:

1. `runtime/live_fetch.py` is deleted.
2. No normal runtime path depends on legacy compatibility shims.
3. Shared helper code is split into narrower low-semantic support modules.
4. No support module has silently become a new dimension-truth monolith.
5. Tests no longer encode assumptions about a fallback-to-legacy runtime path.
6. Retirement artifacts and audit docs reflect the new final state.
7. The 2026-05-01 runtime rebuild capability surface remains intact; file deletion does not count as success if required capability/output contracts are lost.

## 5.1 Capability-preservation acceptance gates

Legacy runtime retirement must be accepted at **two layers simultaneously**:

### A. Structural acceptance
- legacy compatibility shell is deleted;
- no fallback-to-legacy runtime path remains;
- no dual-truth path remains;
- support-layer ownership is narrower and cleaner than before.

### B. Capability acceptance
The following live-wave runtime rebuild capability must remain intact after retirement:
- `D1`
- `D2`
- `D7`
- `D10`
- `D12`
- `D16`
- `D17`

For each of these dimensions, retirement must not introduce:
- fetch-path disappearance,
- fallback semantic loss,
- output schema drift,
- artifact/sidecar contract drift,
- enrich-path breakage,
- authority-test regression.

### Required acceptance evidence
Before declaring retirement complete, evidence must show:
1. scoped architecture review for the 2026-05-01 PRD / SPEC still passes;
2. live-wave owner authority tests still pass;
3. dimension contract/output tests for affected dimensions still pass;
4. runtime orchestration/final-audit/topology-freeze checks still pass where they are in-scope;
5. replacement call paths are explicit and reviewable in source.

### Mandatory rule
Success is **not** “the legacy file is gone”.
Success is:
- the legacy file is gone,
- the new call path is explicit,
- and the 2026-05-01 PRD / SPEC runtime rebuild capability remains intact.

---

## 6. Risks to avoid

### Risk A — “keep it just in case” compatibility drift
This recreates dual truth.

### Risk B — moving helpers without rethinking ownership
This simply relocates clutter.

### Risk C — replacing `live_fetch.py` with a new oversized `live_support.py`
This wins the filename battle and loses the architecture battle.

### Risk D — test patch points lagging behind source ownership
This causes false failures or fake compatibility preservation.

---

## 7. Recommended next action

Start with **Phase 1 dependency audit** immediately.
Do not delete `runtime/live_fetch.py` blindly before the remaining caller inventory is explicit.

Once the dependency inventory exists, the remaining work should be executed as a focused retirement pass rather than an open-ended refactor.
