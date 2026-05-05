# PLAN — finance-data-collector runtime rebuild

- Date: 2026-05-01
- Project root: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Canonical PRD: `docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
- Canonical SPEC: `docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
- Status: Draft for approval

## 1. Execution intent

This PLAN turns the approved PRD and SPEC into an execution-ordered rebuild program for the runtime substrate.

The goal is not to opportunistically “clean up” files. The goal is to:
- rebuild runtime ownership around dimension-owned execution
- preserve external behavior for the current live wave
- establish full 17-dimension substrate authority
- eliminate central runtime truth ownership
- eliminate test-topology drift that would otherwise pull the runtime back into monolith form

## 2. Execution rules

1. **English artifacts are authority**
   - Implementation, review, and audit must follow the English PRD / SPEC / PLAN.
   - Chinese mirrors are for reading only.

2. **TDD-first**
   - For each task, first define or relocate the verification target before broad implementation movement.
   - No task is complete until its required checks pass.

3. **No hidden dual-truth extension**
   - Temporary bridges are allowed only where the SPEC authorizes them.
   - No task may create an untracked second truth path.

4. **No speculative frameworking**
   - Do not build generalized provider platforms, DSLs, or abstraction systems beyond the thin shared support allowed by the SPEC.

5. **New tests follow target topology immediately**
   - Any newly added semantic regression for a migrated dimension must land in `tests/dimensions/...`.
   - Runtime-level additions are reserved for orchestration/control-plane/integration assertions.

## 3. Required execution artifacts

The implementation sequence must be able to produce these artifacts before final closure:
- registry authority surface reference/path
- dimension-result contract authority surface reference/path
- 17-dimension registry coverage matrix
- live-wave per-dimension cutover signoff records
- before/after parity evidence for migrated live dimensions
- old-central-path deletion inventory
- bridge inventory with owner + deletion trigger + target milestone
- test ownership map (`tests/runtime` vs `tests/dimensions`)
- legacy runtime test monolith disposition inventory
- final audit report against PRD + SPEC

### Execution artifact format requirements
Every required artifact in this PLAN must be:
- written under one canonical execution-artifact storage root defined by the implementation
- use one canonical schema/template family for inventories, matrices, parity reports, signoffs, bridge records, and audit outputs
- follow a stable filename convention that is reviewer-discoverable and machine-auditable
- disk-backed rather than chat-only or scratch-only
- reviewer-auditable and machine-auditable where applicable
- structured consistently enough that later tasks and final audit can reference it without reinterpretation

At minimum, each required artifact must include:
- artifact name
- originating task number
- date
- owner
- scope
- source inputs / compared inputs where applicable
- completion status
- explicit pass/fail findings where applicable

The implementation must define a checked-in artifact schema/template specification plus a command-backed validation target for these execution artifacts.
The final audit must run that validation target and reference the exact command/script target used.

A task is not complete if its required artifact exists only as narrative notes, chat output, or non-canonical scratch files.

## 4. Task sequence

## Task 1 — Establish execution baseline and inventory

### Goal
Create the baseline inventory required to control the rebuild and prevent hidden drift.

### Required outputs
- runtime ownership inventory
- current live-wave entrypoint inventory
- legacy truth-path inventory
- test monolith inventory
- candidate registry authority surface location proposal
- repo-wide ownership map draft
- initial bridge inventory seed
- initial 17-dimension owner-slot baseline matrix

### Required work
- inspect current runtime entrypoints and actual ownership paths
- enumerate current live-wave dimensions and their active runtime truth paths
- identify where central truth still lives in:
  - `runtime/live_fetch.py`
  - `runtime/orchestrator.py`
  - any related helper path that still acts as hidden truth carrier
- identify legacy runtime test monoliths and their disposition candidates:
  - split
  - retain temporarily
  - retire

### Validation
- produce a written inventory under project docs/work artifacts as implementation evidence
- verify inventory covers all 17 dimensions and the full current live wave
- ensure each inventory artifact follows the execution artifact format requirements in section 3

### Completion gate
Task 1 closes only when the rebuild has a concrete inventory baseline that can be referenced by later tasks and reviews.
The Task 1 artifact set must record exact command/script targets used to produce or validate the inventories, invocation date, exit status, and output path.

---

## Task 2 — Define the single auditable authority surfaces

### Goal
Create the auditable authority surfaces required by the SPEC for:
- registry semantics
- dimension-result minimum contract

### Required outputs
- registry authority surface
- dimension-result contract authority surface
- explicit mapping for any approved equivalent naming, if used
- module ownership / boundary record
- checked-in canonical execution-artifact schema/template spec at a stable path
- artifact validation command/script target established before later task artifacts are produced

### Required work
- define one single enumerably auditable registry authority surface for all 17 dimensions
- define one auditable dimension-result minimum contract surface
- ensure the registry authority surface can express at minimum:
  - dimension id
  - owner binding
  - execution classification
  - canonical output kind
  - cutover state
  - migration-wave applicability
- ensure the dimension-result contract can express at minimum:
  - `dimension`
  - `status`
  - `output_artifact`
  - `output_schema_version`
  - `reason_code` / `reason_details`
  - `provider_trace` or declared absence

### TDD expectation
- add or update tests that validate the authority surfaces are discoverable and structurally inspectable
- do not proceed with migration before these authority surfaces are real and reviewable

### Validation
- authority surfaces are referenced by stable file path / module path
- tests or inspection checks prove they are not reconstructed from scattered conventions
- module ownership / boundary record explicitly maps allowed vs forbidden responsibilities for `dimensions/`, `runtime/`, `providers/`, `models/`, `resolve/`, and CLI
- the canonical list of all 17 dimension identifiers is enumerated directly from the registry authority surface, with no separate implicit governing list

### Completion gate
Task 2 closes only when the project has real auditable authority surfaces rather than narrative-only architecture claims.
Migration may not proceed until the module ownership / boundary record exists and is reviewable.
The Task 2 artifact set must record exact command/script targets used to validate authority surfaces, invocation date, exit status, and output path.

---

## Task 3 — Introduce 17-dimension owner slots without new live expansion

### Goal
Ensure all 17 dimensions have explicit runtime ownership slots before broad live-wave migration.

### Required outputs
- complete 17-dimension registry coverage
- explicit `live` / `stub` / `not_applicable` paths
- consistent top-level result envelope for all dimensions

### Required work
- register all 17 dimensions in the auditable registry surface
- ensure non-live dimensions return the same top-level result envelope shape as live dimensions
- ensure stub/not-applicable behavior is callable and explicit
- do **not** expand new live acquisition for non-live dimensions in this task

### Validation
- registry coverage matrix proves all 17 dimensions are represented
- tests or structural checks prove non-live owners do not require orchestrator-side special casing
- tests or structural checks prove every registered owner path (`live`, `stub`, `not_applicable`) emits the canonical dimension-result envelope defined by the Task 2 authority surface, from the owner path itself or a contract-authorized shared constructor, with no runtime/orchestrator/shared-helper envelope reconstruction outside that authority surface

### Completion gate
Task 3 closes only when full-17 substrate presence is established without fake placeholders or hidden central fallback.
Task 3 is not complete unless the registry coverage, non-live owner special-casing validation, and canonical dimension-result envelope validation commands/checks have been executed successfully and recorded in the artifact set.
The Task 3 artifact set must record exact command/script targets used for owner-slot validation, invocation date, exit status, and output path.

---

## Task 4 — Migrate D1 to dimension-owned runtime

### Goal
Move D1 runtime truth out of the central monolith path into its dimension-owned execution path.

### Required work
- relocate D1 acquisition / truth assembly / output ownership to dimension-owned runtime structure
- preserve downstream-visible semantics
- switch downstream delivery for D1 to consume the new dimension-owned output
- remove or bound old central path usage behind tracked migration bridge only if strictly necessary
- move or add D1 semantic regression coverage under `tests/dimensions`

### Required parity proof
- artifact schema parity
- required business-field parity
- empty/missing/uncertainty semantics parity
- provider-governance visibility parity where externally surfaced
- packet/snapshot/index consumption proof

Parity proof must compare old-path and new-path outputs for the same fixture/input set and record an explicit result per required category:
- identical
- intentionally different
- not applicable

Every non-identical case must include an explanation.
No dimension cutover may be signed off with unresolved unexplained differences in required business fields or externally visible semantics.
Where available, parity coverage must include representative success / empty / missing / error / uncertainty fixtures rather than only happy-path samples.

### Validation
- relevant tests pass
- D1 cutover signoff record created
- parity evidence follows the execution artifact format requirements in section 3

### Completion gate
Task 4 closes only when D1 can be treated as canonical on the new path under the SPEC cutover rule, including downstream delivery consumption on the new path.
The Task 4 artifact set must record exact command/script targets used for parity proof and cutover validation, invocation date, exit status, and output path.

---

## Task 5 — Migrate D2 to dimension-owned runtime

Same execution pattern and gates as Task 4, applied to D2, including downstream delivery cutover for D2 before D2 is treated as canonical.
The Task 5 artifact set must record exact command/script targets used for parity proof and cutover validation, invocation date, exit status, and output path.

---

## Task 6 — Migrate D7 to dimension-owned runtime

Same execution pattern and gates as Task 4, applied to D7, including downstream delivery cutover for D7 before D7 is treated as canonical.
The Task 6 artifact set must record exact command/script targets used for parity proof and cutover validation, invocation date, exit status, and output path.

Special caution:
- do not hide D7-specific source/fallback semantics in shared helpers
- ensure migrated tests land in dimension-scoped suites rather than runtime monolith suites

---

## Task 7 — Migrate D10 to dimension-owned runtime

Same execution pattern and gates as Task 4, applied to D10, including downstream delivery cutover for D10 before D10 is treated as canonical.
The Task 7 artifact set must record exact command/script targets used for parity proof and cutover validation, invocation date, exit status, and output path.

---

## Task 8 — Migrate D12 to dimension-owned runtime

Same execution pattern and gates as Task 4, applied to D12, including downstream delivery cutover for D12 before D12 is treated as canonical.
The Task 8 artifact set must record exact command/script targets used for parity proof and cutover validation, invocation date, exit status, and output path.

---

## Task 9 — Migrate D16 to dimension-owned runtime

Same execution pattern and gates as Task 4, applied to D16, including downstream delivery cutover for D16 before D16 is treated as canonical.
The Task 9 artifact set must record exact command/script targets used for parity proof and cutover validation, invocation date, exit status, and output path.

Special caution:
- preserve externally surfaced provider-governance / trace semantics where applicable
- preserve downstream digest/packet/snapshot compatibility under new ownership

---

## Task 10 — Migrate D17 to dimension-owned runtime

Same execution pattern and gates as Task 4, applied to D17, including downstream delivery cutover for D17 before D17 is treated as canonical.
The Task 10 artifact set must record exact command/script targets used for parity proof and cutover validation, invocation date, exit status, and output path.

Special caution:
- preserve staged/deferred semantics that are delivery-visible
- do not re-hide D17 logic in orchestrator or packet assembly glue

---

## Task 11 — Repo-wide delivery cleanup and orchestrator simplification

### Goal
After per-dimension cutovers are complete, simplify orchestrator and delivery layers so the repo-wide runtime path consumes only declared dimension results with no residual central glue.

### Required work
- remove reliance on owner-internal state and hidden intermediate payload structures
- ensure packet/snapshot/index assembly do not interpret dimension business semantics or complete business fields
- ensure orchestrator remains routing/lifecycle/delivery coordinator only

### Validation
- downstream truth-boundary checks pass
- orchestrator integration tests pass without requiring hidden central truth reconstruction
- no runtime/orchestrator/delivery module populates missing dimension business fields that are absent from dimension-owned outputs
- no runtime/orchestrator/delivery module branches on dimension-specific business meaning except through declared routing metadata from the authority surfaces
- no shared helper or runtime-adjacent support module outside dimension owners interprets dimension-specific business semantics, derives missing business fields, or reconstructs canonical dimension truth on behalf of downstream assembly
- truth-boundary checks cover indirect helper paths, not only modules named `runtime/orchestrator/delivery`
- these constraints are covered by explicit negative tests and/or static audit checks

### Completion gate
Task 11 closes only when the delivery layers no longer act as a second truth assembler.
Task 11 is not complete unless the truth-boundary validation commands/checks and orchestrator integration checks have been executed successfully and recorded in the artifact set.
The Task 11 artifact set must record exact command/script targets used for truth-boundary validation, invocation date, exit status, and output path.

---

## Task 12 — Retire central runtime truth paths

### Goal
Remove or hard-bound the old central monolith truth paths.

### Required work
- delete retired logic where possible
- where temporary bridges remain, ensure each one has:
  - owner
  - creation reason
  - deletion trigger
  - target milestone
- produce old-central-path deletion inventory

### Validation
- no migrated live dimension still depends on old central path as authoritative truth
- bridge inventory is complete and reviewable
- bridge inventory records current state (`open`, `triggered`, `expired`, `removed`) and last-reviewed date for each bridge

### Completion gate
Task 12 closes only when central runtime truth no longer exists as an unbounded operating mode.
Any bridge in `triggered` or `expired` state blocks the next task unless it is removed or covered by a written exception.
The Task 12 artifact set must record exact command/script targets used for bridge review, invocation date, exit status, and output path.

---

## Task 13 — Reshape tests to match target topology

### Goal
Bring test topology into compliance with the rebuilt runtime topology.

### Required work
- move migrated-dimension semantic assertions into `tests/dimensions`
- split or shrink legacy runtime monolith suites
- ensure retained temporary runtime test monolith files are read-only except for authorized migration-safety reasons
- update test ownership map
- update legacy runtime test monolith disposition inventory

### Required outcome sequence inside this task
1. migrate semantic assertions for already migrated dimensions out of legacy mixed runtime suites
2. split orchestration/runtime integration tests by concern class
3. reduce remediation suites to remediation/migration scope only
4. rename or retire any legacy runtime test file whose filename hides actual scope

Any temporarily retained legacy runtime test file must declare owner, deletion trigger, and target removal milestone.

### Validation
- no new migrated-dimension semantic regression lives by default in runtime monolith suites
- retained temporary legacy runtime test files contain no newly added cross-dimension semantic assertions
- test ownership map and disposition inventory are current
- a command/static audit check enumerates retained frozen legacy runtime test files and fails if new test cases/assertions are added outside allowed migration-safety patterns
- the audit check consumes a checked-in rule source that defines the allowed file set and allowed migration-safety change classes

Any retained temporary legacy runtime test file is frozen against new semantic coverage except for changes that remove, relocate, or narrowly preserve pre-existing migration-safety assertions.
Any such change must record owner, reason, deletion trigger, and target removal milestone in the disposition inventory in the same change.
Adding new cross-dimension semantic assertions to retained legacy runtime test files is prohibited.

### Completion gate
Task 13 closes only when test topology no longer structurally encourages runtime re-centralization.
The Task 13 artifact set must record exact command/script targets used for freeze enforcement and topology validation, invocation date, exit status, and output path.

---

## Task 14 — Final cutover closure and full audit

### Goal
Prove the rebuild is complete against the canonical PRD and SPEC.

### Required work
- verify all live-wave dimensions have per-dimension cutover signoff
- verify repo-level final cutover conditions are met
- verify every remaining bridge is either removed or covered by a current written exception with current reviewed status, and that no bridge remains in a closure-blocking state
- verify every written exception is recorded in the canonical checked-in exception inventory/schema under the execution-artifact root, not in ad hoc documents
- verify every written exception includes owner, approver/reviewer, date, reason, and next review date, and is current at final closure
- verify no retained temporary runtime test monolith violates the final-cutover freeze rule
- write final audit report to disk

### Final audit must explicitly check
- PRD scope compliance
- SPEC authority surface compliance
- 17-dimension registry coverage
- dimension-result envelope compliance
- downstream truth-boundary compliance
- central runtime truth retirement
- bridge inventory completeness and staleness status
- test topology compliance
- legacy runtime test monolith disposition compliance
- central-file regrowth / multi-concern ownership check
- shared abstraction thinness check
- runtime file-size governance exception inventory
- failure status for any bridge whose deletion trigger is already satisfied, whose owner is missing, or whose target milestone is absent or past due without written exception
- failure status for any bridge whose current state remains `triggered` or `expired` at final closure without removal or written exception
- failure status if any relied-on written exception sits outside the canonical execution-artifact exception record set

### Rework rule
If final audit finds any critical/high violation against the canonical PRD or SPEC:
- implementation is not complete
- required rework must be performed
- final audit must be rerun

### Completion gate
Task 14 closes only when the rebuild has passed full-audit closure against the canonical PRD and SPEC, repo-level final cutover is met, and no bridge remains in a closure-blocking state (`triggered`, `expired`, satisfied deletion trigger, missing owner, or missing/past-due milestone) unless covered by a current written exception with recorded owner, approver/reviewer, review date, reason, and next review date.
The Task 14 artifact set must record exact command/script targets used for final audit validation, invocation date, exit status, and output path.

## 5. Suggested validation commands / checks

Each required validation surface must resolve to a named, repeatable command or script target checked into the repo, or to an explicitly documented generated command that is stable enough for reviewer reuse.
The final audit must reference the exact command or script target used for each required validation surface.
Manual reviewer judgment may supplement but not replace required command-backed validation where this PLAN requires a check.

The plan expects command-backed validation for:
- targeted pytest runs for migrated dimensions
- runtime/control-plane pytest runs
- registry coverage checks
- artifact parity checks
- cutover signoff evidence generation
- final audit generation

If a needed validation command does not yet exist, creating that validation surface is part of the relevant task, not an optional follow-up.

## 6. Review and execution discipline

- Each task must be reviewed against the canonical SPEC before the next task begins.
- Narrow reviewer findings should be fixed in place rather than bouncing the work unnecessarily across roles.
- No task may declare success based only on code movement without the required evidence artifacts.
- No next task may start before the current task clears its stated completion gate.

## 7. Handoff intent

After approval, this PLAN is intended to drive downstream execution with bounded tasks, explicit validation, and a final audit closure loop.

It is not itself implementation. It is the execution authority for implementation sequencing.
