# Test SPEC — finance-data-collector runtime rebuild

- Date: 2026-05-01
- Project root: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Related PRD: `docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
- Status: Draft for review

## 1. Purpose and authority

This SPEC is the implementation-authority document for the runtime rebuild described in the approved PRD.

Authority order for this work:
1. Approved English PRD
2. Approved English SPEC
3. Approved English PLAN
4. Current code/tests/docs

If current code conflicts with this SPEC, implementation and review should treat the approved PRD+SPEC as authoritative unless an explicit deviation is approved.

## 2. Scope relationship to PRD

This SPEC translates the approved PRD into implementation authority for:

- repo-wide runtime substrate reshaping
- 17-dimension runtime ownership establishment
- migration of the current live wave (`D1/D2/D7/D10/D12/D16/D17`)
- final elimination of monolithic central runtime truth ownership
- anti-regression governance preventing giant-file recurrence

This SPEC does **not** authorize:

- new live dimension implementation beyond the approved migration wave
- provider-platform over-abstraction
- persistence-model redesign except where required for ownership-preserving migration
- speculative framework work outside the approved runtime rebuild goals

## 3. Architecture decision record (ADR)

### ADR-001 — Runtime truth becomes dimension-owned
Decision:
- Dimension runtime truth must be owned by dimension-specific runtime modules rather than by central runtime monolith files.

Why:
- Dimension semantics differ materially across the 17-dimension system.
- Centralized runtime truth has already caused maintenance and AI-execution failure modes.

Consequence:
- `dimensions/` becomes the formal home of per-dimension runtime ownership or the formal center of a dimension-owned module group.

### ADR-002 — Shared runtime layer stays intentionally thin
Decision:
- Shared runtime code is restricted to thin utilities and must not grow into a general provider abstraction platform or central truth manager.

Why:
- Providers are heterogeneous and not good candidates for aggressive unifying abstraction.
- Over-abstraction would recreate complexity under a more elegant name.

Consequence:
- Shared modules may provide HTTP/retry/cache/attempt metadata/normalization helpers, but not provider-truth orchestration.

### ADR-003 — Orchestrator is execution router and delivery coordinator only
Decision:
- Orchestrator may route, iterate, and assemble delivery objects, but may not own dimension truth, provider fallback truth, or dimension payload assembly.

Why:
- The current orchestrator became a hidden business script for the runtime system.

Consequence:
- Any design that reintroduces dimension-specific logic into orchestrator is out of spec.

### ADR-004 — Full 17-dimension substrate first, live-wave migration second
Decision:
- The rebuilt runtime substrate must be shaped for the full 17-dimension system even though only seven live dimensions are migrated in this phase.

Why:
- Prevents another partial architecture that only fits the current live subset.

Consequence:
- Non-live dimensions require explicit runtime ownership slots, even without live provider/data implementations.

### ADR-005 — Authority should be minimal-but-explicit, not over-frozen
Decision:
- This SPEC defines minimum authority boundaries and contracts needed to prevent hidden re-centralization, while preserving implementation freedom where multiple sound realizations are possible.

Why:
- The rebuild must be strict enough to prevent drift, but not so rigid that one mistaken early freeze forces mechanical misimplementation later.

Consequence:
- Contracts in this SPEC should be read as minimum required shapes/semantics, not as a mandate for unnecessary framework ceremony.

### ADR-006 — Registry and dimension-result envelopes must be machine-auditable
Decision:
- Registry entries and dimension results must expose a minimum inspectable envelope strong enough for audit, cutover review, and downstream consumption without hidden central glue.

Why:
- Without a machine-auditable registry/result shape, implementation can appear compliant while re-centralizing through packet/snapshot/index glue or nominal placeholder registrations.

Consequence:
- Registry and dimension-result minimum contracts are mandatory authority surfaces, not informal conventions.

## 4. Requirement set

### R-001 — Repo-wide runtime ownership map must be explicit
The repository must expose a clear ownership model in which:
- `dimensions/` owns dimension runtime truth
- `runtime/` owns orchestration, lifecycle, and thin shared runtime support
- `providers/` is limited to thin provider support/helpers and must not become the truth center
- `models/` owns structural definitions, not runtime execution
- `resolve/` owns target/identity resolution only
- CLI owns invocation only

### R-002 — Every dimension must have a formal runtime ownership slot
All 17 dimensions must have a formal runtime ownership slot in the rebuilt structure.

Minimum support for a non-live dimension means:
- explicit runtime registration/ownership
- explicit execution path classification (`live`, `stub`, or `not_applicable`/equivalent)
- explicit output/schema ownership
- no hidden dependence on monolithic central runtime files

This phase does not require live provider/data implementation for non-live dimensions.

### R-003 — Live-wave dimensions must migrate to the new substrate
The following dimensions must migrate onto the new substrate in this phase:
- D1
- D2
- D7
- D10
- D12
- D16
- D17

For each migrated live dimension, runtime truth must be owned outside the old central monolith path.

### R-004 — Dimension runtime modules must own the full dimension execution chain
For each dimension, the formal ownership chain must cover:
- acquisition/fetch responsibility
- truth assembly responsibility
- frozen schema/artifact output responsibility

Physical layout may vary, but these responsibilities must not remain split ambiguously between dimension surfaces and central runtime monoliths.

### R-005 — Orchestrator may not own dimension-specific business truth
Orchestrator may:
- read registry
- route to dimension owners
- coordinate lifecycle
- persist artifacts
- build index/snapshot/packet from dimension outputs

Orchestrator may not:
- define provider routes for a dimension
- assemble dimension truth
- encode dimension fallback semantics
- patch dimension fields during delivery

### R-006 — Shared runtime code must remain thin
Shared runtime modules may contain only low-semantic, reusable support such as:
- HTTP/retry/timeout wrappers
- cache utilities
- provider-attempt metadata helpers
- common normalization helpers
- common exceptions

Shared runtime modules must not become:
- a unified provider abstraction platform
- a central dimension truth builder
- a hidden global fetch pipeline

### R-007 — Provider-specific route logic stays dimension-local unless trivially generic
Provider route details for heterogeneous libraries/sources (e.g. akshare, yfinance, efinance, eastmoney, jin10, etc.) should remain in dimension-owned runtime modules unless a helper is truly low-semantic and reused without forcing false unification.

A practical admissibility test applies here: if removing dimension names/business branches still leaves the helper genuinely useful, it may qualify as thin shared support; if it encodes source preference, fallback priority, field completion logic, or dimension-specific route choice, it is not thin and must remain dimension-local.

### R-008 — Shared delivery objects consume dimension outputs only
`artifact_index`, `shared_snapshot`, `packet`, and related delivery-layer artifacts must consume dimension-produced outputs.
They must not become alternative truth sources or depend on hidden central runtime intermediate payloads.

Downstream consumers may read only:
- declared dimension-result envelope fields
- frozen dimension artifact payloads

They may not read owner-internal state, ad hoc local variables, or undeclared intermediate payload structures to recover business semantics.

### R-009 — Brownfield migration must treat current live behavior as discovered truth
During migration, current live behavior must be treated as discovered brownfield truth unless an intentional deviation is explicitly documented and approved.

If frozen docs and current live runtime behavior diverge, the migration must surface and resolve the divergence explicitly.

### R-010 — Central monolithic runtime truth must be eliminated
The final state must remove permanent duplicate runtime truth paths.
At completion:
- no central file may remain the implicit execution truth for multiple unrelated concerns
- migrated live dimensions may not still depend on the old monolith path for authoritative truth
- temporary bridges must either be removed or reduced to minimal, explicit, short-lived compatibility shims with deletion criteria

### R-011 — Anti-regression governance must be built into the design
The resulting structure must include governance constraints that prevent recurrence of giant-file runtime ownership.
These constraints must be strong enough to support future review and plan gates.

### R-012 — Minimum interface authority must be explicit
The rebuilt design must define a minimum contract surface for:
- dimension registry entries
- dimension runtime owner entrypoints
- execution-path classification semantics
- dimension output artifact shape consumed by downstream delivery layers
- allowed error/empty/not-supported semantics

This requirement is intentionally minimal: it exists to prevent incompatible hidden glue designs, not to force a heavy framework.

### R-013 — Canonical downstream truth boundary must be explicit
Dimension output artifacts are the sole authoritative downstream truth for delivery-layer consumers.

Raw provider payloads, fetched intermediate payloads, and debug/support payloads may exist, but:
- they are not authoritative downstream truth
- downstream layers may not infer missing business semantics from them
- they may only be retained or exposed as support/debug material unless explicitly promoted through dimension-owned truth assembly

### R-014 — Migration cutover authority must be explicit
The rebuilt design must define minimum cutover authority for:
- when a single migrated dimension becomes canonical on the new path
- when repo-level final cutover is allowed
- what evidence is required before retiring an old truth path
- how temporary rollback is bounded to migration-only use

### R-015 — Non-live dimension contract must be explicit
For any non-live dimension, the rebuilt design must still provide a minimum usable contract comprising:
- registry presence
- a callable owner path
- explicit execution classification/status
- explicit output placeholder/absence contract
- explicit reason semantics for `stub` / `not_applicable` / equivalent states

`stub` and `not_applicable` results must return the same top-level dimension-result envelope shape used by live dimensions, rather than forcing orchestrator-only special cases.

### R-016 — Module-level scope boundaries must be explicit
Beyond global in-scope/out-of-scope rules, the rebuilt design must make module-level non-goals explicit for the main repo areas involved in runtime rebuilding, so implementation does not drift merely because the global scope was interpreted too loosely.

### R-017 — Test topology must match runtime topology
The rebuilt repo must separate runtime/control-plane verification from dimension semantic verification.

At minimum:
- `tests/runtime` may cover orchestration, lifecycle, persistence/control-plane surfaces, shared execution governance, runtime profile/budget behavior, and selected-dimension gating
- `tests/dimensions` must cover dimension artifact truth, schema semantics, coverage/missing-reason honesty, uncertainty flags, dimension-local fallback semantics, and provider-governance visibility as exposed in dimension artifacts
- dimension business-truth regressions must not default to `run_collection`-level tests unless the purpose is explicitly orchestration integration
- any newly added dimension semantic regression test for a migrated dimension must default to `tests/dimensions/<dimension>/...`; a runtime-level test may cover the same path only when asserting orchestration/integration contract

### R-018 — Runtime test suites must not remain monolithic central-truth proxies
The rebuilt test topology must not preserve giant runtime test files as hidden substitutes for the old runtime monolith.

At minimum:
- file naming must reflect actual dimension/concern scope
- concern classes such as orchestration, artifact readers/control-plane, shared registry, runtime profile/budgeting, and route-governance must not be indefinitely mixed in one runtime test file
- misleading legacy filenames that no longer match actual test scope are non-compliant and must be renamed or split during migration

## 5. Required component shape

## 5.1 Dimension-owned runtime layer
The rebuilt repo must expose dimension-owned runtime modules such that each dimension has a formal owner for:
- fetch/acquisition
- truth assembly
- output/schema mapping

The SPEC does not force exact filenames here, but the design must preserve unambiguous dimension ownership.

## 5.2 Thin orchestration layer
The rebuilt `runtime/` layer must contain:
- orchestration entrypoints
- dimension registry wiring
- lifecycle control
- delivery-object assembly order
- thin shared runtime helpers only

## 5.3 Thin provider-support layer
The rebuilt `providers/` layer may contain:
- thin provider helpers
- provider metadata/governance helper structures
- narrowly reusable source utilities

It must not become the canonical center of dimension runtime truth.

## 5.4 Formal dimension registry
A registry-like mechanism must exist so orchestrator can discover dimension owners for all 17 dimensions.
This mechanism must support `live`, `stub`, and `not_applicable`/equivalent execution paths without hiding logic in central files.

## 5.5 Minimum interface authority
The rebuild must define, at minimum, the following contract surfaces.

### Registry entry minimum contract
Each dimension registry entry must minimally identify:
- dimension identity
- owner path/owner binding
- execution classification (`live`, `stub`, `not_applicable`, or approved equivalent)
- output mode/classification if relevant to delivery coordination
- canonical output kind
- cutover state (`legacy`, `bridged`, `canonical_new`, or approved equivalent)
- migration-wave applicability

The SPEC does not require one exact data structure, but these semantics must be present, inspectable, and machine-auditable across all 17 dimensions.

For compliance, these registry semantics must be discoverable from a single enumerably auditable authority surface rather than requiring reviewer reconstruction from multiple files, comments, or implicit conventions.

### Dimension owner entrypoint minimum contract
Each dimension owner must expose a callable entrypoint or equivalent invocation surface that accepts the normalized runtime target context and returns a formal dimension result.

The exact function/class/module shape may vary, but the owner path must be explicit and callable without hidden central-file business glue.

### Execution classification minimum semantics
At minimum:
- `live` means the dimension has an active runtime acquisition/truth/output path for this phase
- `stub` means the dimension is intended for the relevant target class/architecture slot, but this phase does not yet provide full live acquisition implementation
- `not_applicable` means the dimension is formally defined, but the current target/context makes it inapplicable even in the mature architecture

If classification depends on target/context, it may be computed at runtime, but the resulting semantics must remain explicit in the returned dimension result.

Equivalent naming is allowed if the semantics remain materially identical.
If approved equivalent naming is used, the same auditable authority surface must include an explicit mapping back to the canonical terms defined in this SPEC.

### Dimension result minimum contract
A dimension result must minimally carry:
- `dimension`
- `status`
- `output_artifact`
- `output_schema_version`
- `reason_code` and/or `reason_details` when the result is `stub`, `not_applicable`, empty, unsupported, or failed in a declared manner
- `provider_trace`, or an explicit declared absence of provider trace when not relevant

The exact object/schema shape may vary, but downstream delivery must be able to consume it without re-deriving business truth from hidden payloads.

All delivery-visible business semantics required by downstream consumers must be represented in `output_artifact` (or its declared schema), not in debug/support/raw-reference fields.
Support/debug fields are non-authoritative by rule and may not be required for downstream semantic interpretation.

This same top-level envelope must be used by live, `stub`, and `not_applicable` results.

### Error / empty / unsupported minimum semantics
The design must distinguish between at least:
- valid live output
- valid but empty result
- stub result
- not-applicable result
- unsupported/unavailable/failed path where relevant

The exact representation may vary, but the semantics must not be left implicit.

## 5.6 Module-level scope boundaries
The rebuilt design must preserve the following boundary intent:

| Area | May own | Must not own in this rebuild |
|---|---|---|
| `dimensions/` | dimension acquisition, dimension truth assembly, dimension output/schema ownership | central orchestration for unrelated dimensions |
| `runtime/` | lifecycle, routing, registry wiring, delivery coordination, thin runtime helpers | dimension-specific truth assembly, provider-route truth, hidden business completion glue, dimension semantic interpretation or business-field completion during packet/snapshot/index assembly |
| `providers/` | thin provider helpers, metadata, narrow reusable source helpers | canonical dimension truth ownership, heavy provider unification framework |
| `models/` | shared structure/type definitions | runtime execution ownership |
| `resolve/` | target normalization and identity resolution | dimension acquisition/business semantics |
| CLI/entry layer | invocation and user-facing entry behavior | dimension truth ownership or provider-route business logic |

These boundaries are authoritative in intent, while still allowing reasonable implementation variation.

## 6. Execution flow authority

The authorized execution flow is:
1. CLI/external entry receives request
2. `resolve/` establishes normalized target + canonical identity context
3. orchestrator reads registry and selects the appropriate dimension owner path
4. dimension owner executes acquisition + truth assembly + output shaping
5. dimension owner returns final dimension output artifact(s)
6. orchestrator coordinates persistence and shared delivery objects from dimension outputs only

Unauthorized execution flow patterns include:
- central monolith assembling dimension truth after dimension fetch
- shared snapshot/packet/index consuming hidden central intermediate payloads as truth
- orchestrator patching or completing dimension semantics

## 7. Migration and compatibility authority

### 7.1 Migration phases (authoritative sequence)
1. establish repo-wide ownership map
2. establish formal ownership slots for all 17 dimensions
3. migrate the seven live dimensions onto the new substrate
4. switch delivery-layer consumption to the new dimension-owned outputs
5. remove/retire old central runtime truth paths

### 7.2 Compatibility rule
Temporary dual-path operation is allowed only as a migration state, not as a final architecture.
Any temporary bridge must declare:
- purpose
- creation reason
- owner
- deletion condition
- latest deletion phase
- review deadline or target milestone

### 7.3 Migration cutover rule
The migration design must define both per-dimension cutover and repo-level final cutover.

#### Per-dimension cutover gate
A migrated live dimension may only be treated as canonical on the new path once:
- its new owner path is callable through the approved runtime flow
- required behavior comparison evidence exists
- downstream delivery for that dimension is consuming the new dimension-owned output
- the old truth path for that dimension has entered bounded retirement/bridge status
- an explicit per-dimension signoff record exists

Minimum cutover proof for a live dimension includes:
- artifact schema parity
- required business-field parity
- empty/missing/uncertainty semantics parity
- provider-governance visibility parity where externally surfaced
- downstream packet/snapshot/index consumption proof

#### Repo-level final cutover gate
Repo-level final cutover may only occur once:
- all live-wave dimensions have passed per-dimension cutover
- shared delivery objects consume the new dimension-owned outputs
- remaining old central truth paths are removed or explicitly identified as short-lived bridges with deletion triggers

#### Rollback bound
Rollback is permitted only as a bounded migration-phase safety action. It must not become a long-lived dual-truth operating mode.

#### Bridge traceability rule
Each temporary bridge must identify:
- old truth source
- new owner destination
- deletion trigger/phase

By repo-level final cutover, no retained temporary runtime test monolith may continue to host newly added cross-dimension semantic assertions.
Any temporarily retained legacy runtime test file must be read-only except for deletion-oriented edits, explicit bridge coverage, or migration-safety assertions, and must declare an owner, deletion trigger, and target removal milestone.

### 7.4 Non-live compatibility rule
Non-live dimensions must still participate in the ownership map and registry through explicit stub/not-applicable paths.
Those paths must remain callable and semantically explicit rather than being empty placeholders with no usable contract.

## 8. Acceptance criteria IDs

- AC-001: Full 17-dimension runtime ownership map exists and is unambiguous.
- AC-002: Non-live dimensions have explicit ownership/registration/execution slots without hidden monolith dependence.
- AC-003: Live-wave dimensions (`D1/D2/D7/D10/D12/D16/D17`) are migrated onto the rebuilt substrate.
- AC-004: Each live dimension has an unambiguous execution entrypoint and responsibility owner.
- AC-005: No single runtime ownership file remains the implicit truth holder for multiple unrelated concerns.
- AC-006: Shared delivery objects consume dimension outputs rather than hidden central runtime truth payloads.
- AC-007: Final runtime state has a single canonical ownership path for live runtime truth, with no unbounded duplicate truth paths.
- AC-008: Temporary migration bridges are either removed or explicitly bounded with deletion criteria.
- AC-009: Anti-regression governance exists for file-size, responsibility, and central-file regrowth control.
- AC-010: Minimum interface authority is explicit enough to prevent hidden orchestrator/runtime glue truth.
- AC-011: Migration cutover and bridge-deletion authority are explicit enough to prevent indefinite dual-truth drift.
- AC-012: Canonical downstream truth boundary is explicit and prevents intermediate payloads from becoming hidden second truth sources.
- AC-013: Test topology cleanly separates runtime/control-plane verification from dimension semantic verification.
- AC-014: No giant runtime test file remains as a de facto central-monolith proxy for cross-dimension business truth.

### AC evidence matrix

| AC | Minimum proof |
|---|---|
| AC-001 | repo/dimension ownership map record + registry coverage matrix + reviewer traceability from each of 17 dimensions to owner path + single auditable authority surface reference/path |
| AC-002 | non-live dimension registry entries + callable owner-path evidence + explicit status/output placeholder contract + single auditable authority surface reference/path |
| AC-003 | migrated live-wave dimension inventory + before/after comparison records |
| AC-004 | dimension owner entrypoint evidence + runtime flow trace showing orchestrator routes to that owner |
| AC-005 | central-runtime cleanup audit + old-central-path deletion inventory showing no remaining multi-concern truth holder |
| AC-006 | delivery-layer dependency/consumption audit proving packet/snapshot/index consume only formal dimension outputs |
| AC-007 | final ownership-path audit showing live runtime truth has one canonical path and no unbounded duplicate truth paths |
| AC-008 | bridge inventory with deletion condition/phase/trigger for each temporary bridge |
| AC-009 | explicit governance rule locations in the approved docs + evidence that the rebuilt structure respects them |
| AC-010 | minimum interface contract definition + evidence that delivery/orchestration can consume owner results without hidden glue truth + single auditable authority surface reference/path |
| AC-011 | per-dimension cutover status + repo-level final cutover evidence + bridge deletion/retirement evidence |
| AC-012 | downstream truth-boundary evidence showing intermediate payloads are not consumed as authoritative truth |
| AC-013 | test ownership map showing which assertions live in `tests/runtime` vs `tests/dimensions`, plus representative migrated examples |
| AC-014 | runtime test suite inventory showing large mixed-scope legacy files were split, reduced, or retired, with no file remaining as a cross-dimension truth proxy |

## 9. Verification strategy

### 9.1 Verification for live-wave migration
For each migrated live dimension, signoff requires a documented before/after comparison covering:
- artifact semantics
- route semantics
- provider-attempt semantics
- packet/snapshot/index handoff semantics
- enumerated intentional diffs, if any

#### Behavior parity and intentional deviation semantics
Behavior parity in this rebuild is judged primarily at:
- dimension output artifact semantics
- delivery-visible semantics consumed by downstream layers

It is **not** defined as byte-for-byte identity of every internal payload or intermediate representation.

Provider-attempt ordering, metadata, or similar runtime details only count as parity-relevant when they are externally surfaced or relied upon by downstream delivery/consumers.

Per-dimension cutover proof must explicitly cover:
- artifact schema parity
- required business-field parity
- empty/missing/uncertainty semantics parity
- provider-governance visibility parity where externally surfaced
- downstream packet/snapshot/index consumption proof

Any intentional deviation must be recorded in the before/after comparison artifact with:
- rationale
- impacted semantics
- approval reference

A bug fix that changes delivery-visible semantics still counts as an intentional deviation for documentation/signoff purposes.

### 9.2 Verification for full-17 substrate support
Verification must prove that all 17 dimensions have:
- registry/ownership presence
- execution-path classification
- output ownership
- no requirement to reintroduce hidden monolith truth to extend later

### 9.3 Verification for central-truth elimination
Verification must prove:
- migrated dimensions no longer rely on central monolith truth
- orchestrator does not assemble dimension truth
- shared delivery objects do not consume hidden central intermediate payloads as truth
- old logic is removed or explicitly temporary with deletion gates

### 9.4 Governance verification
Verification must include checks that:
- no central runtime file has resumed multi-concern truth ownership
- routine dimension/provider changes can be localized to bounded modules
- shared abstractions have not grown beyond thin-utility scope

### 9.5 Test-topology verification
Verification must include checks that:
- dimension semantic assertions default to `tests/dimensions` rather than giant runtime integration suites
- `tests/runtime` covers orchestration/control-plane/shared-governance concerns rather than serving as the default home for dimension business truth
- large mixed-scope legacy test files have been split, reduced, or retired
- file names reflect actual dimension/concern scope

## 10. Required verification artifacts

The implementation must be capable of producing at least these artifact classes:

1. live-dimension before/after comparison records for the migration wave
2. full 17-dimension ownership coverage record
3. central-runtime cleanup audit / bridge-deletion record
4. dimension registry coverage matrix
5. dimension ownership map / repo ownership map record
6. old-central-path deletion inventory
7. bridge inventory with expiry/deletion trigger
8. test ownership map (`tests/runtime` vs `tests/dimensions`)
9. runtime test suite split/reduction inventory for legacy monolith files
10. per-dimension cutover signoff records for the live migration wave (at minimum: dimension, old/new path reference, parity evidence refs, intentional deviation refs if any, signoff owner/status)
11. legacy runtime test monolith disposition inventory (`retained temporarily` / `split` / `retired`) with reason and deletion trigger where temporary

These artifacts are intended to prove architecture authority and migration closure without over-prescribing one implementation style.

## 11. Anti-regression governance rules

### G-AR-001 — Central runtime files may not reabsorb dimension truth
New dimension truth logic must default to dimension-owned modules, not central files.

### G-AR-002 — File-size governance must exist
Suggested governance thresholds for runtime ownership files:
- 0–400 lines: normal
- 400–800 lines: caution
- 800–1200 lines: review-required explanation
- >1200 lines: abnormal unless explicitly justified and reviewed
- 3000+ lines: governance failure signal

Thresholds are governance triggers, not style trivia.

### G-AR-003 — Responsibility-count governance must exist
A single file may not remain the long-term owner of multiple unrelated concern classes such as:
- provider acquisition
- fallback/governance truth
- dimension truth assembly
- orchestration
- persistence/index wiring

### G-AR-004 — Shared abstraction admission must be strict
Any new shared abstraction must demonstrate:
- real multi-dimension reuse
- low semantic disagreement
- lower maintenance cost than dimension-local ownership

### G-AR-005 — Review must include anti-regression checks
Future review gates must check for:
- central-file regrowth
- unnecessary shared abstraction
- false provider unification
- cross-layer leakage
- undeleted temporary bridges
- stale temporary bridges that have missed their declared review deadline or target milestone

### G-AR-006 — Runtime tests must not re-centralize dimension truth
`run_collection`-level and orchestrator-level tests are integration/control-plane tests, not the default home for dimension semantic regressions.

Dimension payload truth, coverage semantics, missing reasons, uncertainty flags, dimension-local fallback semantics, and provider-governance visibility must default to per-dimension suites under `tests/dimensions` unless the assertion is specifically about orchestration or cross-artifact handoff.

For migrated dimensions, any newly added semantic regression test must default to `tests/dimensions/<dimension>/...`; mirroring the same path in runtime-level tests is allowed only when the assertion target is orchestration/integration behavior.

### G-AR-007 — Runtime test files need bounded concern scope
No single runtime test file may indefinitely mix multiple unrelated concern classes such as:
- orchestration flow
- artifact readers/control-plane
- shared registry persistence
- runtime profile/budgeting
- route-governance mechanics
- cross-dimension business-truth semantics

Large mixed-scope legacy files must be split, reduced, or retired during migration.

### G-AR-008 — Test file naming must reflect actual scope
Test filenames must match their actual dimension/concern scope.
A misleading legacy filename is a governance failure signal because it hides real ownership and encourages future scope creep.

## 12. Coverage gaps / deferred items

Deferred from this phase by design:
- new live acquisition for non-live dimensions
- broad provider-platform redesign
- broad persistence redesign
- broad test-platform rewrite

These deferments do not reduce the requirement to establish the full 17-dimension substrate ownership map in this phase.

## 13. Final implementation authority summary

This rebuild is compliant only if it produces a repo-wide runtime substrate in which dimension truth becomes formally dimension-owned, orchestration becomes thin, shared runtime support remains thin, the seven current live dimensions migrate with preserved behavior evidence, all 17 dimensions receive explicit ownership slots, and the old central monolithic runtime truth path is retired rather than cosmetically wrapped.
