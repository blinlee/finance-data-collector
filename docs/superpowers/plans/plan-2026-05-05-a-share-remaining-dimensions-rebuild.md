# PLAN — finance-data-collector A-share remaining dimensions rebuild

> Canonical English file: `docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.md`
> Chinese mirror: `docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.zh-CN.md`
> Status: Draft
> This file is the execution handoff layer.

## Goal

Execute the approved A-share remaining-dimensions rebuild in a way that:
- rebuilds `D3/D4/D5/D6/D8/D9/D14/D15` under the frozen V3 contract
- preserves dimension-owned runtime truth
- defaults implementation work to `src/finance_data_collector/dimensions/`
- forbids silent re-centralization of dimension logic into `runtime/`, `runtime/support/`, `providers/`, or `orchestrator`
- forbids creation of a new cross-dimension truth center under `src/finance_data_collector/dimensions/`
- produces reviewer-discoverable evidence bundles strong enough to close schema-level acceptance against frozen V3

## Implementation Truth Hierarchy
1. PRD
2. TEST-SPEC
3. PLAN
4. Current code/tests/docs

## Canonical / Mirror Rule
- Files under `docs/superpowers/` are the only canonical authored artifacts for this workflow.
- Any `.omx/plans/*` files are mirror-only handoff bridges and may not override the canonical PRD / TEST-SPEC / PLAN set.

## Binding Artifacts
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- PLAN: `docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/optimization-audit-v3.md`
  - `docs/trading-calendar-module-design.md`

## Stale / Superseded Artifacts
- `docs/superpowers/plans/plan-2026-05-01-runtime-rebuild.md`
- `docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
- Any earlier worktree-specific execution notes tied to `.worktrees/fdc-v3-rebuild-20260426`

## Global Execution Rules
1. **Dimension-owned default**
   - This wave defaults to `src/finance_data_collector/dimensions/` changes only.
   - Any non-`dimensions/` touch is an exception-class change and must produce `non-dimensions-exception.json`.
2. **No cross-dimension truth center**
   - No task may introduce a new shared semantic/truth hub under `src/finance_data_collector/dimensions/`.
   - A task may touch only the current dimension owner files plus declared thin neutral helpers.
3. **Per-task ordered gate is mandatory**
   - Every implementation task must run in this order:
     1. read frozen inputs
     2. add/update TDD
     3. implement
     4. run verification commands
     5. spec review
     6. code review
     7. write evidence bundle + update manifest
     8. close only if completion gate is fully satisfied
4. **No task may inherit execution contract by implication**
   - “same as T03”, “same regime as T05”, “as applicable”, and similar shorthand are forbidden.
5. **Manifest discoverability is per-task, not deferred**
   - Every dimension task must update `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json` as part of its own closure.
6. **Final audit is a real task, not a narrative epilogue**
   - Any C/H finding forces rework and then a rerun of the full final audit.

## Task List

### Task T01: Establish execution baseline and touched-surface inventory for the remaining wave

**Goal:**
- Produce the execution baseline for the remaining A-share dimensions before any rebuild work starts.

**Source / reason this task exists:**
- The PRD and TEST-SPEC both require boundary discipline, frozen-route accountability, discoverable evidence, and anti-drift protection before implementation begins.

**Depends on:**
- Approved PRD
- Approved TEST-SPEC

**Files:**
- Create:
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/inventory.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/in-scope-dimension-matrix.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json`
  - `tests/runtime/test_a_share_execution_baseline.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T01.json`
- Modify:
  - none required by default
- Test:
  - `tests/runtime/test_a_share_execution_baseline.py`

**Requirements:**
- RQ-001
- RQ-001A
- RQ-004
- RQ-015
- RQ-017

**Acceptance Criteria:**
- AC-001
- AC-004
- AC-010
- AC-014

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `## 6A. Wave acceptance baseline`
  - `### RQ-001`, `### RQ-001A`, `### RQ-004`, `### RQ-015`, `### RQ-017`
  - `### AC-001`, `### AC-004`, `### AC-010`, `### AC-014`
  - `## 7. Components / modules`
  - `## 9. Data flow`
  - `## 13. Verification strategy`
- Existing code to read first:
  - `src/finance_data_collector/dimensions/`
  - `src/finance_data_collector/runtime/`
  - `src/finance_data_collector/providers/`
  - `src/finance_data_collector/runtime/orchestrator.py`
- Existing tests to read first:
  - `tests/dimensions/`
  - `tests/runtime/`
- Frozen constraints:
  - in-scope wave is only `D3/D4/D5/D6/D8/D9/D14/D15`
  - default implementation surface is `src/finance_data_collector/dimensions/`
  - non-`dimensions/` touches are exception-class changes and must be explicitly declared
  - baseline must be machine-auditable rather than chat-only

**TDD Tests To Add or Update:**
- artifact-schema validation for baseline inventory presence
- manifest discoverability validation
- in-scope dimension registration shape validation

**Implementation Sequence:**
1. Extract remaining-wave scope and boundary obligations from PRD + TEST-SPEC.
2. Add or update `tests/runtime/test_a_share_execution_baseline.py` so the baseline inventory, root manifest, pre-wave file snapshot, and git baseline are validated through one pinned test surface.
3. Generate the baseline inventory, touched-surface inventory, runtime-boundary baseline, pre-wave file snapshot, and git baseline anchor.
4. Run task-local verification commands.
5. Run spec review against the canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Persist the baseline artifacts to disk and write `final-audit/task-ledger/T01.json` with the exact T01 touched files and any exception-proof refs.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/runtime/test_a_share_execution_baseline.py`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If artifact validation fails, return to implementation/artifact generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- required artifacts are written to disk
- `final-audit/task-ledger/T01.json` is written with task-scoped touched-file evidence
- bundle root and manifest are discoverable at canonical paths

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T02: Freeze shared evidence schema and exception-path enforcement

**Goal:**
- Implement the artifact/evidence contract required to enforce field-block proof, exception-class proof, and reviewer discoverability across the whole wave.

**Source / reason this task exists:**
- The TEST-SPEC makes evidence layout, field-block proof, non-`dimensions/` exception proof, and machine-auditable discoverability mandatory rather than optional.

**Depends on:**
- T01

**Files:**
- Create:
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/schema/field-block-trace.schema.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/schema/non-dimensions-exception.schema.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/schema/acceptance-checklist.schema.json`
  - `scripts/plan_artifacts/build_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/validate_a_share_dimension_bundle.py`
  - `tests/runtime/test_a_share_dimension_bundle_validation.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T02.json`
- Modify:
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
- Test:
  - task-local schema validation target(s) created here

**Requirements:**
- RQ-001A
- RQ-007
- RQ-008
- RQ-011
- RQ-015

**Acceptance Criteria:**
- AC-005B
- AC-006
- AC-007
- AC-010

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-007`, `### RQ-008`, `### RQ-011`, `### RQ-015`
  - `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-010`
  - `### 7.4 Reviewer evidence artifacts`
  - `### 8.2 Reviewer evidence bundle contract`
  - `### 8.3 Exception artifact minimum contract`
  - `### 8.4A Frozen-route and field-block proof unit contract`
- Existing code/tests to read first:
  - `tests/runtime/test_a_share_execution_baseline.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/inventory.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json`
  - `scripts/fdc`
  - `scripts/dev-python`
- Frozen constraints:
  - `field-block-trace.json` is canonical and mandatory for applicable frozen field blocks
  - `non-dimensions-exception.json` is mandatory when non-`dimensions/` files are touched
  - missing field-block proof must fail acceptance
  - schema definitions created here become mandatory for downstream tasks

**TDD Tests To Add or Update:**
- schema validation for `field-block-trace.json`
- schema validation for `non-dimensions-exception.json`
- schema validation for `acceptance-checklist.json`
- manifest references to those files
- bundle-builder / bundle-validator contract tests for the newly created `scripts/plan_artifacts/*.py`

**Implementation Sequence:**
1. Extract evidence and exception obligations from the TEST-SPEC.
2. Add or update schema validation tests for field-block, exception, and checklist artifacts.
3. Implement the schema files, manifest support, and the canonical bundle-builder / bundle-validator scripts required by downstream dimension tasks.
4. Add or update tests that prove the new bundle-builder / bundle-validator contract against fixture bundles.
5. Run task-local verification commands.
6. Run spec review against the canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
7. Run code review after spec review passes.
8. Persist schema artifacts, helper scripts, and manifest updates to disk, and write `final-audit/task-ledger/T02.json` with the exact T02 touched files and any exception-proof refs.
9. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/runtime/test_a_share_dimension_bundle_validation.py -k "field_block_trace or non_dimensions_exception or acceptance_checklist or bundle"`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If schema validation fails, return to implementation/schema generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- schema artifacts, bundle-builder script, and bundle-validator script are written to disk
- `final-audit/task-ledger/T02.json` is written with task-scoped touched-file evidence
- root manifest remains canonical and discoverable

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T03: Rebuild D3 fundamentals

**Goal:**
- Rebuild D3 as a dimension-owned, schema-level, truth-backed A-share surface.

**Source / reason this task exists:**
- D3 defines issuer/fundamental truth obligations that downstream valuation and market-context dimensions depend on.

**Depends on:**
- T02

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D3/`:
  - `../final-audit/task-ledger/T03.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
- Modify:
  - `src/finance_data_collector/dimensions/d3_fundamentals.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only minimal non-`dimensions/` files if exception-class justified
- Test:
  - `tests/dimensions/test_d3_fundamentals.py`

**Requirements:**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D3 section and field matrix
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d3_fundamentals.py`
  - `tests/dimensions/test_d3_fundamentals.py`
- Frozen constraints:
  - D3 must remain dimension-owned rather than orchestrator-owned
  - provider-direct vs local-derived ownership must remain explicit
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- schema-level field presence and nesting
- provider-direct vs local-derived ownership boundaries
- freshness downgrade behavior
- honest incomplete-state semantics
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D3 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Add or update TDD coverage for D3 frozen fields, ownership boundaries, freshness, and incomplete-state semantics.
3. Implement D3 using `src/finance_data_collector/dimensions/d3_fundamentals.py` as the default truth surface.
4. Run task-local verification commands and inspect the resulting evidence bundle.
5. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Write/refresh `final-audit/task-ledger/T03.json` and all required D3 evidence artifacts and update `bundle-manifest.json`.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d3_fundamentals.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D3`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D3 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D3 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T03.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D3 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D3 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D3 bundle anchor files are written to disk
- `final-audit/task-ledger/T03.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D3 bundle registration/status
- D3 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D3
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T04: Rebuild D4 valuation ratios

**Goal:**
- Rebuild D4 as a dimension-owned, schema-level, truth-backed A-share surface.

**Source / reason this task exists:**
- D4 carries the valuation/ratio layer that must stay semantically aligned with D3 while preserving independent frozen-route proof.

**Depends on:**
- T03

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D4/`:
  - `../final-audit/task-ledger/T04.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
- Modify:
  - `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only exception-class non-`dimensions/` files if justified
- Test:
  - `tests/dimensions/test_d4_valuation_ratios.py`

**Requirements:**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D4 section and field matrix
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
  - `tests/dimensions/test_d4_valuation_ratios.py`
- Frozen constraints:
  - D4 must remain dimension-owned rather than orchestrator-owned
  - provider-direct vs local-derived ratio ownership must remain explicit
  - freshness basis and stale downgrade behavior must match frozen semantics
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- D4 schema fields
- ownership boundaries
- freshness behavior
- incomplete-state semantics
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D4 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Add or update TDD coverage for D4 frozen fields, ownership boundaries, freshness, and incomplete-state semantics.
3. Implement D4 using `src/finance_data_collector/dimensions/d4_valuation_ratios.py` as the default truth surface.
4. Run task-local verification commands and inspect the resulting evidence bundle.
5. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Write/refresh `final-audit/task-ledger/T04.json` and all required D4 evidence artifacts and update `bundle-manifest.json`.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d4_valuation_ratios.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D4`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D4 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D4 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T04.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D4 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D4 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D4 bundle anchor files are written to disk
- `final-audit/task-ledger/T04.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D4 bundle registration/status
- D4 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D4
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T05: Rebuild D5 industry / board / concept

**Goal:**
- Rebuild D5 under frozen route truth while preventing hidden route drift and fake single-target truth.

**Source / reason this task exists:**
- D5 is a frequent failure surface for whole-market-scan shortcuts, fuzzy board/concept semantics, and route drift masked by plausible labels.

**Depends on:**
- T04

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D5/`:
  - `../final-audit/task-ledger/T05.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
- Modify:
  - `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only exception-class non-`dimensions/` files if justified
- Test:
  - `tests/dimensions/test_d5_industry_board_concept.py`

**Requirements:**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D5 section and field matrix
  - `docs/optimization-audit-v3.md`
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
  - `tests/dimensions/test_d5_industry_board_concept.py`
- Frozen constraints:
  - D5 must not clear by disguised whole-market scans when route truth allows tighter targeting
  - route truth, ownership split, and incomplete-state semantics must remain field-block-reviewable
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- exact field-block route ownership
- anti-pattern guardrails against disguised whole-market scans
- slow-path visibility evidence presence where applicable
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D5 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Add or update TDD coverage for D5 route ownership, anti-scan guardrails, freshness, and incomplete-state semantics.
3. Implement D5 using `src/finance_data_collector/dimensions/d5_industry_board_concept.py` as the default truth surface.
4. Run task-local verification commands and inspect the resulting evidence bundle.
5. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Write/refresh `final-audit/task-ledger/T05.json` and all required D5 evidence artifacts and update `bundle-manifest.json`.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d5_industry_board_concept.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D5`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D5 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D5 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T05.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D5 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D5 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D5 bundle anchor files are written to disk
- `final-audit/task-ledger/T05.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D5 bundle registration/status
- D5 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D5
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T06: Rebuild D6 fund flow

**Goal:**
- Rebuild D6 under frozen route truth while preserving honest local-derived ownership where total/aggregate fields are assembled locally.

**Source / reason this task exists:**
- D6 is the remaining structured flow surface where local aggregation honesty and slow-path evidence are core acceptance risks.

**Depends on:**
- T05

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D6/`:
  - `../final-audit/task-ledger/T06.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
- Modify:
  - `src/finance_data_collector/dimensions/d6_fund_flow.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only exception-class non-`dimensions/` files if justified
- Test:
  - `tests/dimensions/test_d6_fund_flow.py`

**Requirements:**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D6 section and field matrix
  - `docs/optimization-audit-v3.md`
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d6_fund_flow.py`
  - `tests/dimensions/test_d6_fund_flow.py`
- Frozen constraints:
  - D6 must preserve explicit ownership split between provider-direct fields and locally assembled aggregate fields
  - route truth must remain field-block-reviewable
  - slow-path visibility must be surfaced when materially relevant
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- exact field-block route ownership
- local-derived aggregate declaration correctness
- slow-path visibility evidence presence
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D6 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Add or update TDD coverage for D6 route ownership, local-derived aggregate declaration, freshness behavior, and incomplete-state semantics.
3. Implement D6 using `src/finance_data_collector/dimensions/d6_fund_flow.py` as the default truth surface.
4. Run task-local verification commands and inspect the resulting evidence bundle.
5. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Write/refresh `final-audit/task-ledger/T06.json` and all required D6 evidence artifacts and update `bundle-manifest.json`.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d6_fund_flow.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D6`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D6 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D6 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T06.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D6 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D6 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D6 bundle anchor files are written to disk
- `final-audit/task-ledger/T06.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D6 bundle registration/status
- D6 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D6
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T07: Rebuild D8 market heat

**Goal:**
- Rebuild D8 while preserving structured heat semantics and honest incomplete-state handling.

**Source / reason this task exists:**
- D8 must stay structured and truthful rather than degrading into vague sentiment commentary or loosely justified heat proxies.

**Depends on:**
- T06

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D8/`:
  - `../final-audit/task-ledger/T07.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
- Modify:
  - `src/finance_data_collector/dimensions/d8_market_heat.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only exception-class non-`dimensions/` files if justified
- Test:
  - `tests/dimensions/test_d8_market_heat.py`

**Requirements:**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D8 section and field matrix
  - `docs/optimization-audit-v3.md`
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d8_market_heat.py`
  - `tests/dimensions/test_d8_market_heat.py`
- Frozen constraints:
  - D8 must preserve structured heat semantics instead of collapsing into vague market commentary
  - frozen route truth, freshness basis, and incomplete-state semantics must remain field-block-reviewable
  - slow-path visibility must be surfaced when materially relevant
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- structured heat field-block coverage
- freshness / incomplete-state behavior
- requirement-to-verification traceability for D8
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D8 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Add or update TDD coverage for D8 structured heat field blocks, freshness behavior, and incomplete-state semantics.
3. Implement D8 using `src/finance_data_collector/dimensions/d8_market_heat.py` as the default truth surface.
4. Run task-local verification commands and inspect the resulting evidence bundle.
5. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Write/refresh `final-audit/task-ledger/T07.json` and all required D8 evidence artifacts and update `bundle-manifest.json`.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d8_market_heat.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D8`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D8 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D8 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T07.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D8 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D8 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D8 bundle anchor files are written to disk
- `final-audit/task-ledger/T07.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D8 bundle registration/status
- D8 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D8
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T08: Rebuild D9 news / events digest

**Goal:**
- Rebuild D9 while preserving digest-first artifact semantics, provenance visibility, and honest incomplete-state handling.

**Source / reason this task exists:**
- D9 is the digest-first surface where semantic-authority separation, provenance visibility, and sidecar integrity can easily drift if not frozen explicitly.

**Depends on:**
- T07

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D9/`:
  - `../final-audit/task-ledger/T08.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
- Modify:
  - `src/finance_data_collector/dimensions/d9_news_digest.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only exception-class non-`dimensions/` files if justified
- Test:
  - `tests/dimensions/test_d9_news_digest.py`

**Requirements:**
- RQ-001A
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-012
- RQ-013
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-012
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-012`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-012`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D9 section and field matrix
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d9_news_digest.py`
  - `tests/dimensions/test_d9_news_digest.py`
- Frozen constraints:
  - D9 must remain digest-first
  - sidecar/index/metadata surfaces cannot be silently flattened or dropped
  - provenance must remain visible
  - semantic-authority seam must remain explicit for digest-first output
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- digest-first preservation
- sidecar/index integrity
- provenance visibility
- semantic-authority seam preservation
- incomplete-state semantics under partial truth
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D9 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Add or update TDD coverage for D9 digest-first preservation, provenance visibility, semantic-authority separation, and incomplete-state semantics.
3. Implement D9 using `src/finance_data_collector/dimensions/d9_news_digest.py` as the default truth surface.
4. Run task-local verification commands and inspect the resulting evidence bundle.
5. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Write/refresh `final-audit/task-ledger/T08.json` and all required D9 evidence artifacts and update `bundle-manifest.json`.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d9_news_digest.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D9`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D9 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D9 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T08.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D9 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D9 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D9 bundle anchor files are written to disk
- `final-audit/task-ledger/T08.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D9 bundle registration/status
- D9 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D9
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T09: Rebuild D14 narrow benchmark / regime observation

**Goal:**
- Rebuild D14 while keeping the scope strictly narrow and frozen.

**Source / reason this task exists:**
- D14 has the highest scope-creep risk among the remaining dimensions and must stay inside the frozen narrow benchmark / regime-observation surface.

**Depends on:**
- T08

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D14/`:
  - `../final-audit/task-ledger/T09.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
- Modify:
  - `src/finance_data_collector/dimensions/d14_index_benchmark.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only exception-class non-`dimensions/` files if justified
- Test:
  - `tests/dimensions/test_d14_index_benchmark.py`

**Requirements:**
- RQ-001A
- RQ-002
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-002
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-002`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-016`, `### RQ-017`
  - `### AC-002`, `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `## 13. Verification strategy`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D14 section and field matrix
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d14_index_benchmark.py`
  - `tests/dimensions/test_d14_index_benchmark.py`
- Frozen constraints:
  - D14 must remain narrow and frozen to the approved A-share internal benchmark / regime-observation surface
  - D14 must not expand into generalized benchmark analytics, cross-market regime modeling, or broader research augmentation
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- D14 scope narrowness
- field-block proof coverage
- freshness failure behavior under D14's declared freshness basis
- incomplete-state behavior if the frozen D14 surface cannot be fully realized without violating route truth
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D14 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Add or update TDD coverage for D14 narrowness, field-block coverage, freshness, and incomplete-state semantics.
3. Implement D14 using `src/finance_data_collector/dimensions/d14_index_benchmark.py` as the default truth surface.
4. Run task-local verification commands and inspect the resulting evidence bundle.
5. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
6. Run code review after spec review passes.
7. Write/refresh `final-audit/task-ledger/T09.json` and all required D14 evidence artifacts and update `bundle-manifest.json`.
8. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d14_index_benchmark.py`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D14`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D14 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D14 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T09.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D14 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D14 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D14 bundle anchor files are written to disk
- `final-audit/task-ledger/T09.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D14 bundle registration/status
- D14 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D14
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T10: Rebuild D15 convertible linkage

**Goal:**
- Rebuild D15 with fully auditable authoritative-linkage ownership and state-matrix closure.

**Source / reason this task exists:**
- D15 is the highest-risk remaining dimension for linkage-authority drift, hidden semantic centralization, and incorrect terminal-state semantics.

**Depends on:**
- T09

**Files:**
- Create under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D15/`:
  - `../final-audit/task-ledger/T10.json`
  - `trace.json`
  - `field-block-trace.json`
  - `live-verification.json`
  - `freshness.json`
  - `acceptance-checklist.json`
  - `exceptions/`
  - `non-dimensions-exception.json` when applicable
  - `d15-review-matrix.json`
- Modify:
  - `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
  - only exception-class non-`dimensions/` touches if justified
- Test:
  - `tests/dimensions/test_d15_convertible_linkage.py`

**Requirements:**
- RQ-001A
- RQ-003
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-013
- RQ-014
- RQ-014A
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-003
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-011
- AC-011A
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001A`, `### RQ-003`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-013`, `### RQ-014`, `### RQ-014A`, `### RQ-016`, `### RQ-017`
  - `### AC-003`, `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-011`, `### AC-011A`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `### 7.3 Shared runtime support`
  - `### 7.4 Reviewer evidence artifacts`
  - `### 8.2 Reviewer evidence bundle contract`
  - `### 8.3 Exception artifact minimum contract`
  - `### 8.5 D15 conditional-state verification contract`
  - `### 8.6 Freshness declaration contract`
  - `### 10.4 D15 failure handling`
  - `## 13. Verification strategy`
  - `## 15. Coverage gaps`
- Supporting docs:
  - `docs/finance-data-collector-final-freeze-V3.md` — D15 section and field matrix
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/inventory.json`
  - `docs/issues/2026-04-22-600519-v2-17-dimension-issue.md`
- Existing code/tests:
  - `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
  - `tests/dimensions/test_d15_convertible_linkage.py`
- Frozen constraints:
  - D15 authoritative linkage cannot be heuristic or hidden in shared helpers
  - syntax-level normalization and semantic linkage ownership must remain separated
  - D15 must prove mapping-present, mapping-absent, ambiguous/conflicting, and post-discovery failure branches as required
  - `600519` is the mapping-absent / `not_applicable` proof target and may not be reused as the mapping-present live proof target
  - one explicit mapping-present live target must be named and verified separately from the mapping-absent target
  - ambiguous/conflicting and post-discovery provider-failure branches may use controlled proof, but the exact command/test path and matrix evidence refs must be declared here rather than guessed during implementation
  - no future-dimension owner file may be modified without declared exception proof
  - no cross-dimension truth center may be introduced under `src/finance_data_collector/dimensions/`

**TDD Tests To Add or Update:**
- D15 authoritative-linkage ownership
- D15 state-matrix branches
- D15 incomplete-state distinctions
- explicit mapping-present live-target coverage
- explicit mapping-absent live-target coverage
- controlled-proof coverage for ambiguous/conflicting and post-discovery failure branches
- prohibition on hidden shared linkage machinery
- prohibition on cross-dimension semantic centralization

**Implementation Sequence:**
1. Extract frozen D15 field/routing obligations from PRD + TEST-SPEC into task notes/tests before coding.
2. Freeze the D15 proof set up front: one explicit mapping-present live target, one explicit mapping-absent live target (`600519`), plus controlled-proof paths for ambiguous/conflicting and post-discovery provider-failure / route-block branches.
3. Add or update TDD coverage for D15 authoritative-linkage ownership, state-matrix branches, incomplete-state distinctions, hidden-linkage prohibition, and the frozen proof-set targets/paths.
4. Implement D15 using `src/finance_data_collector/dimensions/d15_convertible_linkage.py` as the default truth surface.
5. Generate all D15 reviewer evidence artifacts, including `d15-review-matrix.json`, and bind every branch to a concrete `proof_mode`, `trigger_condition`, `required_evidence_refs`, and `linkage_authority_surface`.
6. Run task-local verification commands and inspect the resulting evidence bundle.
7. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and relevant test evidence.
8. Run code review after spec review passes.
9. Write/refresh `final-audit/task-ledger/T10.json` and all required D15 evidence artifacts and update `bundle-manifest.json`.
10. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d15_convertible_linkage.py`
- `scripts/fdc run 000651 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D15`
- `scripts/fdc run 600519 --out docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --dimension D15`
- `scripts/test tests/dimensions/test_d15_convertible_linkage.py -k "ambiguous or provider_failure or route_block"`
- `scripts/dev-python scripts/plan_artifacts/build_a_share_dimension_bundle.py --dimension D15 --run-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D15 --ledger docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger/T10.json`
- `scripts/dev-python scripts/plan_artifacts/validate_a_share_dimension_bundle.py --dimension D15 --bundle-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D15 --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json --require-d15-matrix`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- relevant test evidence

**Failure Loop:**
- If TDD fails, return to implementation, then rerun TDD before any review.
- If spec review fails, return to implementation, then rerun TDD, then rerun spec review.
- If code review fails, return to implementation, then rerun TDD, then rerun spec review, then rerun code review.
- If evidence bundle validation fails, return to implementation/evidence generation, then rerun TDD and both review gates as needed.

**Completion Gate:**
- TDD passes
- spec review passes
- code review passes
- all D15 bundle anchor files are written to disk
- `final-audit/task-ledger/T10.json` is written with task-scoped touched-file evidence
- `bundle-manifest.json` is updated with the D15 bundle registration/status
- D15 has no uncovered applicable frozen field block
- `acceptance-checklist.json` is fully resolved for D15
- any non-`dimensions/` touch is fully justified by `non-dimensions-exception.json`
- `d15-review-matrix.json` proves all required D15 branches rather than merely existing
- one mapping-present live proof target and one mapping-absent live proof target are both evidenced and cited in the matrix
- ambiguous/conflicting and post-discovery failure branches are each evidenced by declared controlled-proof paths with concrete refs in the matrix
- no undeclared other-dimension owner file is modified
- no cross-dimension truth center is introduced under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task may start until this task fully clears its completion gate.

### Task T11: Cross-wave audit, anti-drift closure, and final acceptance report

**Goal:**
- Audit the full remaining-wave implementation against the canonical PRD and TEST-SPEC, write the persisted audit report, and force rework on any C/H issue.

**Source / reason this task exists:**
- No prior task can self-certify whole-wave closure. This task is the mandatory stop gate for touched-file ownership, runtime-boundary drift, field-block proof completeness, and final acceptance integrity.

**Depends on:**
- T10

**Files:**
- Create:
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-report.md`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-summary.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-touched-file-ledger.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/touched-file-ownership-audit.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/runtime-boundary-audit.json`
- Modify:
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
- Create:
  - `scripts/plan_artifacts/audit_a_share_wave.py`
  - `tests/runtime/test_a_share_wave_final_audit.py`
- Modify:
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
- Test:
  - full-wave audit validation target(s) created here or earlier in the wave

**Requirements:**
- RQ-001
- RQ-001A
- RQ-002
- RQ-003
- RQ-004
- RQ-004A
- RQ-005
- RQ-006
- RQ-007
- RQ-008
- RQ-009
- RQ-010
- RQ-011
- RQ-012
- RQ-013
- RQ-014
- RQ-014A
- RQ-015
- RQ-016
- RQ-017

**Acceptance Criteria:**
- AC-001
- AC-002
- AC-003
- AC-004
- AC-004A
- AC-005
- AC-005A
- AC-005B
- AC-006
- AC-007
- AC-008
- AC-009
- AC-010
- AC-011
- AC-011A
- AC-012
- AC-013
- AC-014
- AC-015

**Before Coding — Required Reading and Frozen Inputs:**
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- TEST-SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - `### RQ-001`, `### RQ-001A`, `### RQ-002`, `### RQ-003`, `### RQ-004`, `### RQ-004A`, `### RQ-005`, `### RQ-006`, `### RQ-007`, `### RQ-008`, `### RQ-009`, `### RQ-010`, `### RQ-011`, `### RQ-012`, `### RQ-013`, `### RQ-014`, `### RQ-014A`, `### RQ-015`, `### RQ-016`, `### RQ-017`
  - `### AC-001`, `### AC-002`, `### AC-003`, `### AC-004`, `### AC-004A`, `### AC-005`, `### AC-005A`, `### AC-005B`, `### AC-006`, `### AC-007`, `### AC-008`, `### AC-009`, `### AC-010`, `### AC-011`, `### AC-011A`, `### AC-012`, `### AC-013`, `### AC-014`, `### AC-015`
  - `## 6A. Wave acceptance baseline`
  - `## 7. Components / modules`
  - `## 8. Interfaces / contracts`
  - `## 10. Failure / error handling`
  - `### 10.1 Frozen-route failure`
  - `### 10.2 Incomplete-state handling`
  - `### 10.3 Freshness failure`
  - `### 10.4 D15 failure handling`
  - `### 10.5 Slow path handling`
  - `## 13. Verification strategy`
  - `## 14. Requirement-to-verification mapping`
  - `## 15. Coverage gaps`
- Supporting docs:
  - all dimension evidence bundles under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json`
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json`
- Existing code/tests:
  - all touched files from T01-T10
  - all updated/added task-relevant suites from T01-T10
  - `scripts/plan_artifacts/build_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/validate_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/audit_a_share_wave.py`
- Frozen constraints:
  - audit the full implementation, not only the last diff
  - any C/H finding forces rework
  - after rework, rerun the full audit
  - the wave is not complete until the full audit reports no C/H finding
  - final audit must prove no undeclared non-`dimensions/` touches exist
  - final audit must prove no new cross-dimension truth center exists under `src/finance_data_collector/dimensions/`
  - final audit must prove no new dimension-specific logic has been re-centralized under `runtime/`, `runtime/support/`, `providers/`, or `orchestrator`

**TDD Tests To Add or Update:**
- final audit validation for manifest traversal
- final audit validation for field-block proof coverage
- final audit validation for exception-class proof coverage
- final audit validation for discoverability and checklist completeness
- final audit validation for undeclared non-`dimensions/` touches
- final audit validation for no new dimension-specific logic under `runtime/`, `runtime/support/`, `providers/`, or `orchestrator`
- final audit validation for no cross-dimension truth center under `src/finance_data_collector/dimensions/`
- final audit validation for D14 scope boundary integrity
- final audit validation for D15 linkage-authority integrity

**Implementation Sequence:**
1. Collect all task outputs from T01-T10, including bundle-manifest registrations, evidence bundles, tests, exception artifacts, and the exact touched-file set for each task.
2. Generate `task-touched-file-ledger.json` as the canonical wave-level touched-file ledger keyed by `task_id`, with exact touched files and explicit exception-proof refs for every non-`dimensions/` touch in T01-T10.
3. Derive the actual wave touched-file set from repo state plus the frozen baseline anchors in `execution-baseline/pre-wave-file-snapshot.json` and `execution-baseline/git-baseline.json`, compare it against the union recorded in `task-touched-file-ledger.json`, and fail the audit on any undeclared delta before ownership review proceeds.
4. Generate `touched-file-ownership-audit.json` from the reconciled touched-file universe, classify each touched file by owner zone, and fail if any non-`dimensions/` touch lacks exception-proof linkage.
5. Generate `runtime-boundary-audit.json` from the reconciled touched-file universe plus `execution-baseline/runtime-boundary-baseline.json`; compare only T01-T10 touched files under `runtime/`, `runtime/support/`, `providers/`, and `orchestrator` against the frozen baseline and fail only on newly introduced forbidden recentralization patterns.
6. Run the full-wave verification commands.
7. Derive `final-audit-summary.json` and `final-audit-report.md` strictly from the actual audit/test results produced in steps 3-5 and the full-wave verification outputs from step 6; never predeclare pass status before those checks resolve.
8. Run spec review against canonical PRD, canonical TEST-SPEC, current task definition, relevant code/diff, and full-wave test/audit evidence.
9. Run code review after spec review passes.
10. Write or refresh the persisted final-audit artifacts to disk if any verification output changed during review fixes.
11. If T11-driven rework touches files owned by T01-T10, reopen the affected task(s) and regenerate their task ledger entries, evidence bundles, `bundle-manifest.json` registrations, and any dependent verification evidence before rerunning T11.
12. If any C/H issue exists, rework the implementation and rerun the full final audit from the beginning.
13. Close the task only after every completion-gate item is true.

**Verification Commands:**
- `scripts/test tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py`
- `scripts/test tests/runtime/test_a_share_dimension_bundle_validation.py tests/runtime/test_a_share_wave_final_audit.py`
- `scripts/dev-python scripts/plan_artifacts/audit_a_share_wave.py --root docs/execution-artifacts/a-share-remaining-dimensions-rebuild --baseline docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json --pre-wave-snapshot docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json --git-baseline docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json --manifest docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json --task-ledger-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger --final-audit-root docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit`

**Spec Review Inputs:**
- canonical PRD
- canonical TEST-SPEC
- current task definition
- relevant code/diff
- full-wave test evidence
- full-wave audit evidence

**Failure Loop:**
- If TDD/full verification fails, return to implementation, then rerun full verification before any review.
- If spec review fails, return to implementation, then rerun full verification, then rerun spec review.
- If code review fails, return to implementation, then rerun full verification, then rerun spec review, then rerun code review.
- If final audit finds any touched-file delta between repo/baseline reality and `task-touched-file-ledger.json`, fail the audit, repair the affected task ledger coverage, and rerun the entire final audit from the beginning.
- If T11-driven rework touches files owned by T01-T10, regenerate the affected task ledger entries, evidence bundles, manifest registrations, and dependent verification evidence before rerunning T11.
- If final audit finds any C/H issue, return to implementation, repair, and rerun the entire final audit from the beginning.
- If final audit artifacts are incomplete or undiscoverable, return to implementation/evidence generation, then rerun full verification and both review gates as needed.

**Completion Gate:**
- TDD/full verification passes
- spec review passes
- code review passes
- full audit report is written to disk
- full audit reports no C-level or H-level issue
- task-ledger union matches the actual wave touched-file set with no undeclared delta
- touched-file ownership audit is complete and reviewer-discoverable
- runtime-boundary audit is complete and reviewer-discoverable
- no undeclared non-`dimensions/` touch exists
- no cross-dimension truth center exists under `src/finance_data_collector/dimensions/`

**Next-Task Unblock Rule:**
- No next task exists. The PLAN is not complete until this task fully clears its completion gate.

## Validation / Verification Matrix

| Task | Primary Verification Surface |
| --- | --- |
| T01 | baseline inventory + manifest validation |
| T02 | schema validation + evidence contract tests |
| T03 | D3 tests + D3 evidence bundle |
| T04 | D4 tests + D4 evidence bundle |
| T05 | D5 tests + D5 evidence bundle |
| T06 | D6 tests + D6 evidence bundle |
| T07 | D8 tests + D8 evidence bundle |
| T08 | D9 tests + D9 digest evidence |
| T09 | D14 tests + D14 evidence bundle |
| T10 | D15 tests + D15 review matrix |
| T11 | full audit report + rework loop |

## Ralph / Team Follow-up Hints
- Ralph entry: generate only after PLAN review and user approval
- Team entry: downstream implementation must consume the English canonical PRD/SPEC/PLAN only
- Verification path: use the manifest-driven evidence root plus per-task verification commands and final audit command

## Review Notes
- Architect: pending
- Reviewer: pending

## Approval
- Approved by: pending
- Approved at: pending
- Notes: pending
