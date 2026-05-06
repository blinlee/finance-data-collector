# TEST-SPEC — finance-data-collector A-share remaining dimensions rebuild

> Canonical English file: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
> Chinese mirror: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.zh-CN.md`
> Status: Draft for review

## 1. Relationship to PRD

### Upstream PRD
- `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`

### Scope inherited from PRD
This SPEC converts the approved PRD into implementation authority for the A-share rebuild of:

- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15

This SPEC inherits the following PRD-level boundaries as fixed:

- A-share only for this wave
- D11 excluded as a wave exclusion
- D13 excluded as an A-share applicability exclusion in this phase
- D14 limited to the frozen V3 A-share internal benchmark / regime-observation surface only
- D15 remains a conditional dimension whose acceptance depends on authoritative mapping semantics rather than heuristic linkage
- live truth, freshness, reviewer traceability, and evidence-backed exception handling are required

## 2. Authority / precedence

Authority order for this work:
1. Approved English PRD
2. Approved English SPEC
3. Approved English PLAN
4. Current code/tests/docs

If current code or tests conflict with this SPEC, implementation and review must treat the approved PRD+SPEC as authoritative unless an explicit deviation is approved through the documented exception path.

## 3. Purpose and implementation authority

This SPEC defines the implementation authority for rebuilding the remaining A-share dimensions under the frozen V3 contract.

It exists to answer:
- how the remaining dimensions should be shaped so downstream execution has one truth source
- how shared V3 dimension semantics and market-specific realization must be separated
- what module boundaries, contracts, evidence bundles, freshness rules, and exception semantics are authoritative for this wave

This SPEC does **not** authorize:
- reopening PRD scope
- adding HK / US live delivery in this wave
- broad provider-platform abstraction work beyond thin support helpers
- silent route substitution
- thin-shell closure that satisfies artifact shape but not frozen truth

## 4. Architecture decision record (ADR)

### ADR-001 — Shared dimension semantics remain global authority; market realization remains local authority
**Decision:**
Frozen V3 dimension semantics, field semantics, artifact semantics, and acceptance semantics remain the shared authority layer. A-share provider routes, fetch choreography, fallback behavior, and field realization remain market-local implementation authority.

**Drivers:**
- PRD explicitly protects the seam between shared semantics and market-specific realization.
- Prior live-wave failures showed that letting one market’s implementation redefine shared semantics creates future cross-market corruption.

**Alternatives considered:**
- Full cross-market abstraction first
- A-share-specific implementation with no explicit seam

**Why chosen:**
This preserves future HK/US extensibility without forcing fake unification in the current wave.

**Consequences:**
- Shared semantics live in frozen docs / dimension contracts / artifact rules.
- A-share-specific route truth lives in dimension-owned runtime implementation and dimension-scoped helper layers.

### ADR-002 — Dimension-owned runtime truth remains the only acceptable truth center
**Decision:**
Each rebuilt dimension must own its own acquisition, truth assembly, and final output shaping. Orchestrator and shared layers may not absorb dimension business truth.

**Drivers:**
- The previous runtime monolith already demonstrated hidden-truth drift.
- Remaining dimensions are heterogeneous enough that central runtime truth would recreate the same failure mode.

**Consequences:**
- Each rebuilt dimension gets an explicit owner module surface.
- Shared helpers may remain thin, but dimension truth stays local.

### ADR-003 — Frozen route truth may only be displaced by explicit evidence-backed exception
**Decision:**
V3-frozen route/function/method chains are authoritative by default. Any route exception must be explicit, reviewer-auditable, and tied to a release consequence.

**Drivers:**
- Prior drift frequently began with “temporary convenience route substitutions.”
- PRD requires route correctness over convenience.

**Consequences:**
- Route substitution is never implicit.
- Exception artifacts become first-class implementation outputs.

### ADR-004 — Freshness is dimension-class-based, not one global recency rule
**Decision:**
Freshness must be declared and enforced by dimension class.

**Drivers:**
- Real-time quote, trading-day data, filing-period data, event calendars, and digest-first artifacts have materially different freshness semantics.
- PRD already elevated freshness to a first-class acceptance concern.

**Consequences:**
- Each rebuilt dimension must declare a freshness basis.
- Review evidence must show which staleness rule was applied.

### ADR-005 — Reviewer discoverability is a product-quality requirement; concrete evidence layout is a SPEC concern
**Decision:**
Each in-scope dimension must produce one reviewer-discoverable evidence bundle. PRD only requires the property; this SPEC defines the concrete minimum bundle structure.

**Drivers:**
- Reviewer feedback required less looseness around evidence discoverability.
- PRD intentionally stopped short of freezing the exact template.

**Consequences:**
- One stable evidence bundle per in-scope dimension is mandatory.
- PLAN must later encode exact generation and validation steps.

## 5. Requirement IDs

### RQ-001 — In-scope dimensions must be rebuilt only for the approved A-share wave
This SPEC applies only to A-share delivery for:
- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15

No HK/US live expansion is authorized in this wave.

### RQ-001A — This wave is dimension-development-first, not runtime-substrate-expansion-first
The default implementation surface for this wave is the dimension-owned Python surface of each in-scope dimension.
This wave does not authorize opportunistic runtime-substrate expansion, orchestrator feature growth, or new central runtime business logic unless a narrowly-scoped runtime change is strictly required to preserve an already-frozen contract and is justified as an explicit exception.

Based on the current code state for this project, the remaining-dimensions rebuild must assume the existing runtime entry/registry chain is already sufficient as the default integration path.
Therefore, remaining-dimension implementation must default to `src/finance_data_collector/dimensions/` changes only.
Runtime-layer changes are allowed only as minimal contract-preserving adaptations when the existing runtime surface cannot carry the approved dimension-owned result without such adaptation.

Any touched file outside `src/finance_data_collector/dimensions/` for in-scope dimension implementation is an exception-class change and must produce reviewer-auditable proof before the work can pass.
At minimum, that proof must include:
- touched-file inventory
- file classification (`contract-carrying`, `shared-support`, or other approved exception class)
- why `dimensions/` alone was insufficient
- the exact frozen contract being carried or preserved
- an explicit assertion that no dimension-specific business logic was relocated there
Undeclared non-`dimensions/` implementation touches are auto-fail under this SPEC.

### RQ-002 — D14 must remain narrow and frozen
D14 implementation in this wave is limited to the frozen V3 A-share internal benchmark / regime-observation surface only.
It must not expand into:
- generalized benchmark analytics
- cross-market regime modeling
- discretionary research features
- narrative macro augmentation beyond the frozen D14 surface

### RQ-003 — D15 must use authoritative conditional-linkage semantics
D15 may enter a real data path only when authoritative convertible linkage is available through approved route truth.
Heuristic linkage, inferred linkage, convenience mapping, or name-based approximation are not authoritative.

### RQ-004 — Each rebuilt dimension must have an explicit owner surface
For each in-scope dimension, the repo must expose an explicit dimension-owned runtime surface responsible for:
- acquisition/fetch
- truth assembly
- output artifact shaping
- frozen applicability / incomplete-state semantics

### RQ-004A — Shared semantic authority and market-local realization authority must remain separated
The implementation must preserve a hard ownership seam between:
- shared authority over dimension semantics, field semantics, artifact semantics, and applicability/incomplete-state meaning
- market-local authority over provider routes, acquisition choreography, market-specific identity realization, and local derivation

Market-local code may realize frozen semantics, but may not redefine or mutate shared contract meaning.

### RQ-005 — Output semantics must remain dimension-owned, not orchestrator-owned
Orchestrator may:
- route
- call dimension owners
- coordinate persistence
- assemble downstream delivery objects from dimension outputs

Orchestrator may not:
- define dimension route truth
- patch business fields
- reinterpret dimension applicability semantics
- invent or complete missing truth during packet/snapshot/index assembly
- host dimension-specific fetch logic
- host dimension-specific field shaping logic
- host dimension-specific business fallback logic

### RQ-006 — Shared helpers must remain thin and non-semantic
Shared runtime/provider helpers may support:
- HTTP transport
- retries/timeouts
- low-semantic normalization utilities
- caching helpers
- common parsing primitives
- reviewer/support metadata helpers
- shared contract-neutral support such as generic calendar/time/http/path primitives

They may not become:
- a cross-dimension truth center
- a hidden provider arbitration layer
- a general route-ownership engine
- a dumping ground for per-dimension runtime business logic
- a substitute for dimension-owned fetch/truth/output code
- a home for dimension-specific data acquisition, data stitching, field mapping, or dimension-local semantic judgment
- a home for dimension-specific route tables or field matrices
- a home for dimension-specific fallback chains or linkage resolution
- a home for business completion logic or multi-endpoint stitching outside dimension-owned modules

### RQ-007 — Frozen route truth must remain explicit per field block
For each rebuilt dimension, frozen V3 route truth must be represented clearly enough that review can determine:
- which route/function family is authoritative
- which fields are provider-direct
- which fields are locally derived
- where incomplete-state fallbacks begin

### RQ-008 — Exception handling must produce reviewer-auditable exception artifacts
If any frozen requirement or route cannot be implemented as written, implementation must emit a dimension-scoped exception artifact that records enough evidence for reviewer judgment.
Exact schema is defined below in the evidence contract.

### RQ-009 — Each rebuilt dimension must declare a freshness basis
Each in-scope dimension must declare one freshness basis chosen from:
- `real-time`
- `trading-day`
- `filing-period`
- `event-time`
- `digest-window`
- another explicitly justified class approved in review

### RQ-010 — Freshness enforcement must be dimension-class-consistent
The dimension’s declared freshness basis must drive:
- reviewer evidence expectations
- stale-data rejection or downgrade behavior
- incomplete-state semantics when timely truth cannot be obtained

### RQ-011 — Reviewer-discoverable evidence bundle is mandatory per in-scope dimension
Each in-scope dimension must produce one stable evidence bundle with discoverable references to:
- governing V3 section(s)
- relevant frozen obligations
- live verification evidence
- freshness basis and applied staleness rule
- exception artifact(s), if any

### RQ-012 — Digest-first dimensions must remain digest-first
Digest-first dimensions such as D9 must not be flattened into thin JSON-only shells if the frozen V3 design expects a markdown/digest-led surface.

### RQ-013 — Acceptance must distinguish applicable, partial, missing, unresolved, and not_applicable states honestly
Implementation must preserve the frozen semantic distinctions instead of collapsing multiple failure or absence states into one simplified flag.

### RQ-014 — D15 state matrix must be explicit and testable
D15 must explicitly support and verify at least these states:
- authoritative mapping available → real conditional path eligible
- no authoritative mapping → `not_applicable`
- ambiguous/conflicting mapping → frozen incomplete-state semantics
- provider failure after mapping discovery → frozen incomplete-state semantics
- route-block after mapping discovery → frozen incomplete-state semantics

### RQ-014A — Syntax-level normalization and semantic linkage ownership must remain separated
The implementation must distinguish between:
- syntax-level/common input normalization that may live in shared or resolve-layer code
- market/dimension-owned semantic identity resolution, symbol/code realization, and authoritative linkage resolution

For D15 specifically, authoritative convertible linkage resolution must remain under explicitly named market/dimension-owned route truth, not generic cross-dimension inference or hidden shared linkage machinery.

### RQ-015 — Reviewer evidence discoverability must be stable across dimensions
Reviewer should not need to guess where one dimension’s proof lives or how it differs structurally from another dimension’s proof.
Discoverability must be stable and machine-auditable.

### RQ-016 — Slow paths may not be ignored
This wave does not require maximal optimization, but materially slow dimension fetch paths may not be hand-waved away.
If a path is materially slow and not improved, the evidence bundle or exception/governance note must make that visible for review.

### RQ-017 — Known anti-patterns are forbidden in the rebuilt implementation
At minimum, the implementation must not reintroduce:
- weekday-as-trading-day heuristics
- whole-market scan + local filter when source-side filtering is available
- repeated unshared fallback chains
- fake completeness over honest incompleteness
- route drift caused by skipping source docs/source code/route validation

## 6. Acceptance-Criterion IDs

### AC-001 — Scope discipline
Only the approved A-share dimensions `D3/D4/D5/D6/D8/D9/D14/D15` are implemented in this wave.

### AC-002 — D14 narrowness discipline
D14 implementation and evidence do not expand beyond the frozen V3 A-share internal benchmark / regime-observation surface.

### AC-003 — D15 authoritative-linkage discipline
D15 does not enter a real path on heuristic or convenience linkage.

### AC-004 — Dimension-owner discipline
Each in-scope dimension has a clear owner surface for fetch, truth assembly, and output shaping.

### AC-004A — Shared-semantics vs market-local-realization discipline
Shared semantic meaning remains stable at the shared authority layer, while market-local implementation remains limited to route/provider/acquisition/local-realization concerns.
No market-local implementation may redefine shared field meaning, artifact meaning, or applicability/incomplete-state meaning.

### AC-005 — Orchestrator thinness discipline
No dimension-specific business truth is re-centralized into orchestrator or delivery assembly layers.

### AC-005A — Shared-helper thinness discipline
Shared helpers remain thin and non-semantic.
They may not absorb provider arbitration truth, dimension semantic interpretation, applicability semantics, linkage semantics, or hidden business completion logic.
Reviewer fail conditions include any shared/runtime/provider file that newly contains dimension-specific route tables, field matrices, fallback chains, linkage resolution, business completion, or multi-endpoint stitching for an in-scope dimension.

### AC-005B — No new runtime-monolith growth discipline
This wave must not solve dimension work by growing central runtime scripts into mixed-responsibility monoliths.
Per-dimension business logic must stay in dimension-owned code rather than being accumulated into orchestrator or other shared runtime files.
For reviewer purposes, the default passing implementation pattern for this wave is: dimension-specific fetch, stitching, shaping, and dimension-local fallback behavior live under `src/finance_data_collector/dimensions/`; runtime changes, if any, are narrow contract-carrying adaptations rather than new dimension logic homes.
Any in-scope implementation touch outside `dimensions/` must be accompanied by the required exception-class proof bundle; otherwise the result fails review even if tests are green.

### AC-006 — Route-truth discipline
Each rebuilt dimension is reviewable against its frozen route truth, including provider-direct vs local-derived distinctions.

### AC-007 — Exception discipline
Any frozen requirement that cannot be implemented as written produces a reviewer-auditable exception artifact.

### AC-008 — Freshness declaration discipline
Each rebuilt dimension declares a freshness basis and applies a compatible staleness rule.

### AC-009 — Live verification discipline
Each rebuilt dimension has reviewer-auditable live verification evidence sufficient to support the claimed truth surface.

### AC-010 — Reviewer traceability discipline
Each in-scope dimension has reviewer-discoverable traceability from V3 obligations to implementation evidence.

### AC-011 — D15 conditional-state discipline
D15 explicitly verifies:
- authoritative mapping present
- mapping absent → `not_applicable`
- ambiguous/conflicting mapping
- provider failure after mapping discovery
- route-block after mapping discovery
and uses the correct frozen incomplete-state semantics where required.

### AC-011A — D15 linkage-ownership discipline
D15 authoritative linkage resolution is reviewably owned by an explicitly named market/dimension authority surface rather than by hidden shared inference or generic orchestration glue.

### AC-012 — Digest-first preservation discipline
Digest-first surfaces remain materially compliant with their frozen artifact expectations rather than degrading into nominal shells.

### AC-013 — Honest incomplete-state discipline
Applicable/partial/missing/unresolved/not_applicable semantics remain distinct where frozen V3 requires them.

### AC-014 — Anti-pattern prevention discipline
The rebuilt implementation does not reintroduce known anti-patterns identified in the prior live wave.

### AC-015 — Slow-path visibility discipline
Materially slow dimension paths are either improved or explicitly surfaced in reviewer evidence.

## 6A. Wave acceptance baseline

This section is the explicit acceptance baseline for this wave.
It is intentionally written as a reviewer-facing checklist derived from the frozen source of truth and must be read together with the detailed AC clauses, evidence-bundle contract, D15 review matrix, and requirement-to-verification mapping.

### 6A.1 Route correctness
Implementation must use the frozen V3 route / function / method chain unless the team can explicitly prove that the frozen route is objectively broken, unavailable, or incorrectly specified.
Routes may not be silently changed for convenience.

### 6A.2 Truth-backed data only
Outputs must be supported by real endpoint data.
The implementation must not use placeholders, fake payloads, invented field values, static fixtures masquerading as live outputs, or structurally complete shells that are not materially true.

### 6A.3 Freshness is independent of non-emptiness
The system must not present stale cached samples or historical examples as current live truth.
A field having a value is insufficient if the underlying truth is stale, date-misaligned, or otherwise not fresh enough for the claimed surface.

### 6A.4 Semantic correctness of field values
Field values must be semantically correct with respect to target, market, timestamp/date basis, units, route family, and provider-direct versus local-derived ownership.
A syntactically valid value is not enough if it carries the wrong meaning.

### 6A.5 Honest failure and incomplete-state handling
If the full truth surface cannot be obtained, the system must resolve through the frozen partial / missing / unresolved / uncertainty semantics rather than pretending completeness.
Materially different incomplete states must not be flattened into one generic outcome.

### 6A.6 Clean top-level consumption chain
Runtime output must preserve provenance and source distinctions rather than washing them flat at the top-level assembly layer.
The top-level contract must not institutionalize historical contract pollution.

### 6A.7 Trustworthy verification, not shape-only greenness
A passing test suite is meaningful only if it supports truth alignment rather than merely shape legality.
Tests and review evidence must demonstrate that the rebuilt surfaces preserve truth, semantics, and frozen boundaries.

### 6A.8 Frozen V3 is the hard acceptance baseline
Final acceptance must be performed against the frozen V3 document as the hard baseline.
For each rebuilt surface, review must identify the governing V3 section, the applicable frozen field-matrix obligations, and the frozen route/library/function-chain constraints that bind the implementation.
If code and tests are green but the result has drifted away from frozen V3, the surface is not accepted.

### 6A.9 Acceptance is schema-level, not only dimension-level
Acceptance must land at the schema level.
For each rebuilt dimension, the implementation and its proof set must show that required frozen fields exist, field names and nesting match the frozen schema, ownership is correct, applicable/partial/missing/unresolved semantics are preserved, and any digest-first detail is placed in the correct sidecar/index/metadata surface rather than silently dropped.

### 6A.10 Evidence packet required for unmet frozen obligations
If a frozen obligation cannot be implemented as written, the repository may not silently shrink scope.
Instead it must produce a reviewer-auditable evidence packet that states:
- which frozen field, route, or obligation could not be implemented
- what implementation paths were attempted
- what provider/runtime evidence proves the blocker
- what accurate fallback behavior is currently taken
- what documentation correction is proposed if V3 itself appears wrong
Without that packet, “could not implement” is not a valid closure reason.

## 7. Components / modules

### 7.1 Canonical documents
- PRD: `docs/superpowers/prd/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- SPEC: `docs/superpowers/specs/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
- PLAN: `docs/superpowers/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.md` (to be written)

### 7.2 Dimension owner modules
Expected authority surfaces live under `src/finance_data_collector/dimensions/`.
This SPEC does not force one filename per concern, but every in-scope dimension must expose a clear owner entrypoint and clear runtime responsibility boundary.
For this wave, the default development locus is the dimension-owned Python module surface, not the central runtime layer.

Target dimension families for this wave:
- `d3_*`
- `d4_*`
- `d5_*`
- `d6_*`
- `d8_*`
- `d9_*`
- `d14_*`
- `d15_*`

### 7.3 Shared runtime support
Expected shared utilities may live under:
- `src/finance_data_collector/runtime/support/`
- `src/finance_data_collector/providers/`

But only where helpers remain thin and non-semantic.
This wave does not treat `src/finance_data_collector/runtime/` as the primary development target for in-scope dimension implementation.
Narrow runtime changes are allowed only when necessary to preserve a frozen external contract, remove legacy central-truth leakage, or support already-authorized thin coordination behavior.
Under current project topology, runtime is treated as the carrying layer for orchestration and shared support, not the default home of remaining-dimension rebuild logic.

### 7.4 Reviewer evidence artifacts
This SPEC requires one evidence bundle per in-scope dimension under the canonical execution-artifact root:
- `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/`

Under that root, reviewer discoverability must remain stable through:
- one bundle directory per dimension, keyed by dimension id
- one root manifest file named `bundle-manifest.json`
- stable bundle naming that preserves dimension id and artifact type without reviewer guesswork

The root manifest `bundle-manifest.json` must be JSON and minimally include, for each in-scope dimension:
- `dimension_id`
- `bundle_dir`
- `trace_file`
- `field_block_trace_file`
- `live_verification_file`
- `freshness_file`
- `exception_files`
- `status`
- `last_updated_at`

Each dimension bundle must minimally contain these anchor files:
- `trace.json`
- `field-block-trace.json`
- `live-verification.json`
- `freshness.json`
- `acceptance-checklist.json`
- `exceptions/` (directory; may be empty when no exception artifact exists)

If any non-`dimensions/` implementation touch occurred for that dimension, the bundle must also contain `non-dimensions-exception.json`.

PLAN may define generation commands and step-by-step production flow, but may not relocate this canonical root, rename the canonical root manifest, or remove the required anchor-file set.

## 8. Interfaces / contracts

### 8.1 Dimension owner entrypoint contract
Each in-scope dimension must expose a callable runtime surface that accepts a normalized target context and returns a formal dimension result artifact or digest/output pair compatible with existing dimension architecture.
That owner surface is the default home for per-dimension fetch logic, truth assembly, output shaping, and dimension-local fallback handling in this wave.
Unless a narrow contract-carrying runtime adaptation is explicitly required, the core implementation of each remaining dimension should be completable without modifying the runtime layer outside shared support.

Minimum owner responsibilities:
- input target normalization consumption
- dimension fetch orchestration
- route/fallback truth ownership
- final output shaping
- explicit status/incomplete-state semantics

### 8.2 Reviewer evidence bundle contract
Each in-scope dimension must have one evidence bundle containing, at minimum, stable references to:
- the governing V3 section(s)
- the frozen route family / route notes used for implementation
- live verification evidence
- freshness basis and staleness rule
- exception artifact(s), if any
- acceptance checklist / trace anchor

In addition, discoverability must be stabilized by:
- the root manifest `bundle-manifest.json` pointing to every in-scope dimension bundle
- stable naming conventions for bundle directories and core evidence files
- no per-dimension ad hoc relocation that requires reviewer-side guesswork

Minimum anchor-file semantics:
- `trace.json` must identify governing V3 sections, frozen obligations, authoritative route family, and owner surface
- `field-block-trace.json` must provide the field-block-granular proof unit required by §8.4A
- `live-verification.json` must identify target, source/endpoint, fetch timestamp, and proof sample
- `freshness.json` must identify freshness basis, stale rule, observed recency basis, and downgrade/outcome if freshness is not met
- `acceptance-checklist.json` must map applicable AC IDs to pass/fail/incomplete state with evidence references and must fail if any applicable field block lacks the proof required by §8.4A
- `non-dimensions-exception.json`, when required, must satisfy the exception-class proof requirements in RQ-001A

### 8.3 Exception artifact minimum contract
Each exception artifact must minimally capture:
- dimension id
- disputed frozen obligation or route
- attempted implementation path(s)
- concrete failure / mismatch evidence
- current fallback or blocked behavior
- proposed release consequence (`partial`, `blocked`, etc.)
- whether a V3 documentation correction is suggested

### 8.4 Live verification evidence minimum contract
Each live verification record must minimally capture:
- dimension id
- target identity used for verification
- provider or endpoint source
- fetch timestamp
- artifact/value sample sufficient for reviewer audit
- freshness basis context

### 8.4A Frozen-route and field-block proof unit contract
For every applicable frozen field block in an in-scope dimension, the evidence bundle must include at least one field-block-granular proof row or an explicitly equivalent proof unit.
Each proof row must minimally map:
- frozen obligation id or field-block identifier
- governing V3 section / field-matrix anchor
- authoritative route or family
- provider-direct vs local-derived ownership
- proof reference(s)
- fallback boundary / first incomplete-state boundary
- status (`covered`, `not_applicable`, `exception`, or other approved state)

The canonical location for this proof is `field-block-trace.json`.
A dimension cannot pass acceptance if any applicable frozen field block lacks coverage in this proof unit.
Coarse bundle-level summaries alone are insufficient.

### 8.5 D15 conditional-state verification contract
D15 verification must explicitly prove one or more representative targets or controlled state cases for:
- authoritative mapping success
- no authoritative mapping
- ambiguous/conflicting mapping or equivalent controlled proof condition
- post-discovery provider failure or route-block condition, if naturally reproducible or simulated through controlled test path

In addition, the D15 bundle must contain a reviewer-facing `d15-review-matrix.json` that, for each required branch, records:
- `branch_name`
- `trigger_condition`
- `expected_terminal_state`
- `proof_mode` (`live` or `controlled`)
- `governing_v3_trace`
- `required_evidence_refs`
- `linkage_authority_surface` (exact owning module/function/route)

If a branch uses controlled proof, the matrix and linked evidence must state the controlled trigger mechanism and why live proof is not the authoritative path for that branch in this review cycle.

### 8.6 Freshness declaration contract
Each in-scope dimension must declare:
- freshness basis
- stale threshold or stale-evaluation rule
- downgrade behavior when freshness cannot be satisfied

### 8.7 Downstream truth boundary contract
Downstream delivery surfaces may consume only the formal dimension outputs and declared semantics, not hidden intermediate payloads.

## 9. Data flow

Authoritative data flow for this wave:
1. request enters via existing CLI/runtime entry
2. target is resolved into normalized identity context
3. orchestrator routes to dimension owner
4. dimension owner executes provider fetch / route truth / local derivation
5. dimension owner emits final artifact(s) with explicit status semantics
6. reviewer evidence bundle is generated or refreshed from the same authoritative path
7. downstream delivery layers consume only formal dimension outputs

Unauthorized flow patterns include:
- central runtime/business glue rewriting dimension truth after dimension fetch
- downstream layers inferring business truth from debug/raw payloads
- evidence bundles hand-written without traceability to actual runtime outputs

## 10. Failure / error handling

### 10.1 Frozen-route failure
When the frozen route cannot be implemented as written:
- do not silently substitute convenience routes
- emit exception artifact
- expose correct release consequence
- preserve reviewer traceability

### 10.2 Incomplete-state handling
Where full truth cannot be obtained, use the correct frozen semantics among:
- `partial`
- `missing`
- `unresolved`
- `not_applicable`
- other already-approved surface states

### 10.3 Freshness failure
If the dimension’s freshness rule is violated:
- do not present stale truth as current truth
- downgrade or mark incomplete according to the dimension’s declared rule
- surface the issue in reviewer evidence

### 10.4 D15 failure handling
For D15:
- no authoritative mapping → `not_applicable`
- ambiguous/conflicting mapping → incomplete-state semantics as explicitly named in the D15 review matrix
- mapping discovered but provider/route fails → incomplete-state semantics as explicitly named in the D15 review matrix

### 10.5 Slow path handling
If a materially slow path cannot reasonably be improved in this wave:
- do not hide it
- make it visible in evidence/governance output
- ensure PLAN later encodes how it is reviewed

## 11. Compatibility / migration

### 11.1 Brownfield compatibility
This SPEC assumes the repo already contains existing dimension surfaces and prior live-wave rebuild patterns. Remaining-dimension work must integrate with that brownfield reality rather than pretending the repo is greenfield.

### 11.2 Cross-market compatibility boundary
This wave must preserve a future extension seam for HK/US, but does not require live HK/US delivery, shared cross-market abstractions, or parity in this phase.

### 11.3 Prior live-wave anti-pattern carry-forward
Known lessons from the earlier live wave are part of the migration authority for this wave and may be encoded as reusable rules/helpers only when they remain thin and non-semantic.

## 12. Acceptance semantics

### 12.1 Pass semantics
A dimension passes only when its frozen obligations, route truth, freshness basis, and reviewer evidence are all sufficiently satisfied.

### 12.2 Partial semantics
A dimension may be partially acceptable only when incomplete-state semantics are explicit and reviewer-visible, not hidden behind nominally complete structure.

### 12.3 Blocked semantics
A dimension is blocked when a required frozen obligation cannot be satisfied and no release-compatible incomplete-state closure is valid without further design/approval.

### 12.4 Review discoverability semantics
Evidence is not acceptable if it technically exists but cannot be reliably found or matched back to the dimension’s V3 obligations.

## 13. Verification strategy

### 13.1 Verification layers
Verification for each in-scope dimension must include:
- structural/schema verification
- route-truth verification
- live verification
- freshness verification
- incomplete-state verification where applicable
- reviewer traceability verification

### 13.2 Verification targets by dimension class
- **D3/D4/D5/D6/D8/D14**: primarily structured artifact verification
- **D9**: digest-first artifact verification plus sidecar/metadata checks
- **D15**: structured artifact verification plus conditional-state matrix verification

### 13.3 Test topology rule
Dimension semantic regressions belong by default under `tests/dimensions/...`, not generic runtime integration suites, unless the target of the assertion is specifically orchestration/integration behavior.

### 13.4 Evidence generation rule
Live verification and exception evidence must be reproducible enough that PLAN can later encode concrete commands and output paths.

## 14. Requirement-to-verification mapping

| Requirement ID | Acceptance Criterion ID | Verification Method | Evidence / Command expectation |
|---|---|---|---|
| RQ-001 | AC-001 | scope audit | canonical PRD/SPEC/PLAN + dimension inventory |
| RQ-001A | AC-005B | topology/boundary audit + exception-class proof audit | dimensions-first implementation shape + declared non-dimensions touches |
| RQ-002 | AC-002 | design/review audit | D14 trace row + evidence bundle |
| RQ-003 | AC-003 | targeted semantic tests + live verification | D15 mapping-state evidence |
| RQ-004 | AC-004 | code inspection + targeted tests | owner entrypoint references |
| RQ-004A | AC-004A | seam audit + targeted tests | semantic-authority vs market-local-authority proof |
| RQ-005 | AC-005 | orchestration audit | no business-truth patching in orchestrator |
| RQ-006 | AC-005A / AC-005B | helper-boundary audit + touched-file classification audit | shared-helper scope inspection + explicit fail-condition check |
| RQ-007 | AC-006 | route-truth review + field-block proof audit | V3 mapping + trace bundle + field-block-trace coverage |
| RQ-008 | AC-007 | exception artifact validation | exception bundle existence + schema check |
| RQ-009 | AC-008 | freshness declaration audit | per-dimension freshness metadata |
| RQ-010 | AC-008 / AC-013 | stale/incomplete behavior tests | stale-path evidence or controlled proof |
| RQ-011 | AC-010 | evidence-bundle audit | reviewer-discoverable bundle per dimension + canonical anchor files |
| RQ-012 | AC-012 | artifact-shape and content review | D9 digest artifact + sidecar |
| RQ-013 | AC-013 | semantic-state tests | partial/missing/unresolved/not_applicable checks |
| RQ-014 | AC-011 | D15 state-matrix verification | explicit state proof set |
| RQ-014A | AC-011A | ownership audit + targeted tests | linkage ownership proof + named authority surface in D15 matrix |
| RQ-015 | AC-010 | discoverability audit | stable path/index references |
| RQ-016 | AC-015 | runtime timing evidence | timing notes in evidence bundle |
| RQ-017 | AC-014 | anti-pattern audit + targeted tests | route/date/filter/fallback checks |

## 15. Coverage gaps

Current intentional coverage gaps allowed at SPEC draft stage:
- exact command set for each dimension’s live verification is deferred to PLAN
- exact controlled test mechanics for some D15 failure branches may require implementation discovery before final PLAN freezing
- exact per-dimension stale thresholds may still need one implementation-informed pass, but the freshness-basis contract itself is frozen here

No coverage gap above authorizes skipping the corresponding acceptance property.

## 16. Review notes

### Architect
Pending review.

### Critic
Pending review.

### Supplemental reviewer
Not yet requested.

## 17. User approval

- Approved by: pending
- Approved at: pending
- Notes: pending
