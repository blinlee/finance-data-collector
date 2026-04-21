# A/H Runtime Truth Remediation Design

- Date: 2026-04-20
- Project: `finance-data-collector`
- Type: v2-alignment remediation spec
- Status: Draft for review
- Scope: A-share + Hong Kong equity only
- Primary audit input: `docs/audits/2026-04-20-full-runtime-truth-audit.md`
- Frozen design authorities:
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`

---

## 1. Document role

This document is **not** a redesign of the product, the dimension semantics, or the v2 execution contract.

This document exists to define how the implementation must be corrected so that the default runtime finally matches the already-frozen v2 design.

In plain terms:

> v2 already defined the intended A/H data collector behavior.
> The current implementation drifted into representative/scaffold/demo-driven runtime behavior.
> This spec defines how to remove that drift and restore a real A/H truth-based collector runtime.

Therefore this document focuses on four things only:

1. implementation deviations from v2;
2. remediation principles;
3. phased remediation work;
4. anti-cheating acceptance criteria.

It intentionally does **not** restate the full v2 product semantics except where needed to anchor a correction.

---

## 2. Problem statement

The current default runtime is not acceptable as an A/H real-data collector runtime.

According to the audit (`docs/audits/2026-04-20-full-runtime-truth-audit.md`), the core contradiction is:

> the repository contains meaningful structural skeletons and useful contract-level design,
> but the default runtime path still produces large amounts of representative/scaffold/demo-driven output instead of live, current, externally verifiable market data.

The most important failure modes are:

1. default runtime still injects representative payloads in the orchestrator;
2. provider registry still routes many dimensions through demo fixture defaults;
3. provider execution is often described/governed but not actually executed;
4. shared truth can look more optimistic at dataset level than the underlying dimension-level execution facts justify;
5. `rule_packet` exists but remains an unintegrated shell drifting from the frozen contract;
6. tests currently allow fake/default representative behavior to pass as expected runtime behavior;
7. output validation does not sufficiently enforce freshness and external reality checks.

This remediation must fix those problems **without** re-opening or re-designing the frozen v2 functional semantics.

---

## 3. Scope and non-goals

### 3.1 In scope

This remediation covers:

- A-share and Hong Kong equity only;
- default runtime behavior for D1-D17 as they apply to A/H analysis;
- default provider execution path;
- dimension-level truth derivation;
- `artifact_index`, `shared_snapshot`, and `rule_packet` alignment;
- anti-cheating and freshness-aware validation;
- test baseline replacement so representative/demo defaults can no longer pass as the expected behavior.

### 3.2 Out of scope

This remediation does **not**:

- redesign dimension semantics already frozen in v2;
- redesign non-A/H market scope;
- create a new product architecture disconnected from v2;
- preserve representative/demo/scaffold runtime mode as an official default or quasi-default path.

### 3.3 Explicit boundary

This remediation is a **truth-correction program**, not a feature-expansion program.

If a change does not contribute directly to removing fake runtime behavior and restoring real current data behavior, it should not be included in this workstream.

---

## 4. Source-of-truth hierarchy

The implementation must follow this authority order:

1. `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
2. `docs/2026-04-18-d16-d17-supplement-design-v2.md`
3. `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
4. this remediation spec
5. code

Implication:

- the code is wrong when it conflicts with the v2 documents;
- this spec may clarify remediation mechanics, sequencing, and anti-cheating rules;
- this spec must not silently change v2 semantics.

---

## 5. Remediation principles

### 5.1 Preserve valid skeletons, remove false execution paths

This work is not a total rewrite.

The repository already contains reusable structural assets, including parts of:

- artifact and dimension schemas;
- dimension builder skeletons;
- normalization and local-derived logic;
- shared registry / identity scaffolding;
- artifact role separation (`dimensions/*`, `artifact_index`, `shared_snapshot`, `rule_packet`).

Those should be preserved where valid.

What must be removed or corrected are the execution-path distortions:

- representative payload injection in default runtime;
- demo fixture default routing for mainline runtime;
- fake/default mappings that hide real applicability or missing-data truth;
- optimistic dataset truth derived from shape presence instead of execution truth;
- packet shells that look integrated but are not.

### 5.2 Default `run` must mean real runtime

The meaning of the default CLI/runtime path must be restored.

Default `run` may only produce dimension content from:

1. real provider fetch results;
2. real local derived calculations built on real inputs;
3. honest empty/error/not-applicable/gated states.

Default `run` must never produce:

- representative payloads;
- demo fixture mainline bodies;
- scaffold digest entries;
- fake “looks valid” values used to keep downstream structure green.

### 5.3 Truth must be execution-derived

`coverage_status`, `runtime_state`, `provider_attempts`, `attempted_providers`, `missing_reasons`, and `uncertainty_flags` must be derived from execution facts.

They must not be inferred from:

- presence of a non-empty section;
- representative body presence;
- route metadata alone;
- historical/sample defaults.

### 5.4 Handoff assets must be consistent and trustworthy

`artifact_index`, `shared_snapshot`, and `rule_packet` must all be generated from the same execution truth model.

They must no longer disagree in ways such as:

- dimensions look not-attempted while datasets appear available;
- packet exists but is still an integration shell;
- artifact index shape implies a stronger truth state than the execution facts support.

### 5.5 Anti-cheating validation is part of the product contract

The remediation is not complete unless the system becomes resistant to future fake-success regressions.

That means:

- tests must stop protecting representative/demo defaults;
- runtime acceptance must explicitly fail on fake body / fake truth / fake packet / stale-real-data masquerading as current runtime data.

---

## 6. Required implementation corrections

### 6.1 Remove representative/demo defaults from the main runtime path

The following behaviors must be eliminated from default runtime execution:

- orchestrator-injected representative payloads for D1-D17;
- provider registry override logic that makes demo fixture routes the default mainline path;
- local representative mappings that hide real applicability truth.

This does **not** require deleting every helper or fixture immediately if they are still useful for isolated development/testing.

It **does** require that none of them remain reachable through the default user-facing runtime path.

### 6.2 Convert providers from governance-only shells into executable fetch paths

Where v2 expects real provider-backed runtime behavior, the implementation must expose real executable adapters.

The codebase may still retain governance/route planning layers, but those are insufficient by themselves.

A route plan is not a successful data collector.

For A/H remediation, real fetch execution must be established for the dimensions prioritized in the phased plan below.

### 6.3 Correct truth aggregation

Dimension truth and dataset truth must be aligned.

In particular:

- dataset-level `available` must not be inferred merely from section object presence;
- representative/default placeholder content must not elevate dataset truth;
- dimensional truth and dataset truth must not tell contradictory stories.

### 6.3A Correct shared snapshot / packet contract drift

The audit identified not only truth aggregation distortion, but also drift risk between runtime artifacts and the frozen execution contract.

This remediation must therefore do more than make runtime truth more honest.

It must also explicitly converge runtime-facing `shared_snapshot` and `rule_packet` semantics back toward the frozen contract authority.

Implications:

- contract-faithful field/status semantics are the target state;
- compatibility shims or temporary transitional fields are acceptable only as migration aids;
- transitional compatibility must not become the new steady-state runtime contract;
- planning must assume the drift is to be closed, not merely documented.

### 6.4 Correct applicability semantics

Where v2 explicitly defines applicability behavior, implementation must follow it exactly.

The audit identifies D15 as the highest-priority example:

- A-share target with no convertible mapping must be `not_applicable`;
- non-applicable Hong Kong targets must remain `not_applicable`;
- only a target with a valid mapping but missing downstream truth may surface as `source_gap` or runtime failure.

### 6.5 Integrate `rule_packet` to contract intent

`rule_packet` must stop being an integration shell.

The implementation must align it with the frozen execution artifact contract so that downstream consumers can actually rely on it as a meaningful handoff object.

### 6.6 Replace fake-success tests with truth-runtime tests

Any test that treats representative/demo runtime behavior as expected default behavior must be removed or rewritten.

New tests must prove:

- real provider execution occurred;
- real values were persisted;
- truth states are execution-faithful;
- dataset truth is not inflated;
- packet/snapshot/index stay consistent;
- freshness-sensitive dimensions fail if they drift into stale or sample-backed behavior.

---

## 7. Phased remediation plan

### Phase 0 — Kill fake default paths

Purpose: stop the default runtime from continuing to emit fake-success artifacts.

Required outcomes:

- remove default representative/scaffold/demo payload generation from orchestrator path;
- remove default demo fixture route overrides from provider registry for A/H runtime path;
- remove representative local mappings that hide applicability truth;
- ensure that dimensions not yet backed by a real path fail honestly instead of emitting fake body content.

Exit criteria:

- default `run 600519` and `run 00700.HK` no longer produce representative/sample body content;
- default runtime no longer allows fake body + `not_attempted_yet` coexistence.

### Phase 1 — Restore the A/H core market-data spine

Priority dimensions:

- D1 Quote Snapshot
- D2 Price Window
- D3 Fundamentals
- D4 Valuation
- D5 Industry / Board / Concept
- D8 Market Heat
- D14 Index Benchmark / Breadth

Purpose:

- establish the real core A/H analysis spine;
- ensure basic market, issuer, valuation, context, and benchmark truth come from live/provider-backed execution.

Exit criteria:

- representative A-share and Hong Kong samples execute real provider paths for these dimensions;
- provider attempts show real execution;
- dimension bodies contain real externally checkable values;
- `shared_snapshot` no longer inflates availability for these datasets.

### Phase 2 — Restore A/H market-structure semantics

Priority dimensions:

- D6 Fund Flow
- D7 Market Structure
- D12 Event / Rule Metadata
- D15 Convertible Linkage

Purpose:

- restore dimensions that drive market-structure interpretation and instrument applicability.

Exit criteria:

- D15 semantics are correct across mapped A-share / unmapped A-share / Hong Kong non-applicable cases;
- D6/D7/D12 stop being mostly governance-state placeholders and become real execution-backed dimensions.

### Phase 3 — Restore information and context layers

Priority dimensions:

- D9 News / Events
- D10 Research Digest
- D11 Sentiment Digest
- D16 External Context
- D17 Global Regime

Additional frozen-floor requirement for D17:

- block-level truth may be partial and must remain honest;
- however, the default runtime remediation target still inherits the frozen phase-1 D17 floor from the v2 supplement;
- implementation and planning must therefore preserve the expected 8 core blocks as the remediation baseline, not a smaller opportunistic subset.

Purpose:

- restore the explanatory and cross-context layers as real data-backed inputs rather than representative content.

Exit criteria:

- D9/D10/D11 entries are based on real source items;
- D16 and D17 are driven by real upstream inputs aligned with frozen supplement expectations;
- D17 block-level availability is truth-based and may be partial, but never representative-inflated.

### Phase 4 — Repair downstream handoff truth

Required outcomes:

- `shared_snapshot` dataset truth derives from dimension truth;
- `artifact_index` returns to locator/discovery responsibility only;
- `rule_packet` becomes actually integrated and contract-faithful.

Exit criteria:

- downstream consumers reading packet/snapshot are not misled into believing data is available when it is not.

### Phase 5 — Install anti-cheating regression protection

Required outcomes:

- remove tests that encode representative runtime as the expected default;
- add tests that fail on fake body, fake truth, fake availability, fake packet, and stale-real-data masquerading as current runtime truth.

Exit criteria:

- CI fails on any regression that reintroduces sample/scaffold truth into default runtime.

---

## 8. Freshness and real-world verifiability requirements

This remediation is not complete if values are merely “technically sourced” but stale, lagging, or unverifiable against current external reality.

The highest-priority acceptance rule added by this work is:

> after the program generates output, reviewers must be able to go online and verify that the key values correspond to current, real external facts within the expected freshness window.

### 8.1 Freshness requirements

For any dimension whose semantics carry time sensitivity, the produced artifact must make freshness understandable and reviewable.

The runtime and/or artifacts must make it possible to answer:

- what time the value corresponds to;
- whether it is real-time, same-day, latest close, or rolling-window-derived;
- whether the current value is still within the acceptable freshness window for that dimension.

### 8.2 Real-world cross-check requirement

For representative acceptance samples, reviewers must cross-check key output values against external sources.

This applies especially to:

- prices and price moves;
- timestamps or market session references;
- benchmark/index values;
- fundamentals and valuation fields where freshness/release context matters;
- D16 event timing;
- D17 regime-board values and block recency.

Exact formatting parity is not required.

Required is:

- same instrument / same topic;
- same time window semantics;
- materially consistent values within reasonable tolerance;
- no obvious stale sample, wrong-day, wrong-symbol, or copied placeholder behavior.

### 8.3 Freshness failure rule

Even if a value originally came from a real provider, it must not pass acceptance if:

- it is stale relative to the runtime expectation;
- it lacks sufficient freshness semantics for review;
- it clearly does not match the current external reality window.

---

## 8A. Dimension-to-phase matrix

To avoid in-scope dimensions falling through the cracks, planning and implementation must follow this explicit mapping:

| Dimension | Phase |
|---|---|
| D1 | Phase 1 |
| D2 | Phase 1 |
| D3 | Phase 1 |
| D4 | Phase 1 |
| D5 | Phase 1 |
| D6 | Phase 2 |
| D7 | Phase 2 |
| D8 | Phase 1 |
| D9 | Phase 3 |
| D10 | Phase 3 |
| D11 | Phase 3 |
| D12 | Phase 2 |
| D13 | Phase 4 handoff/truth clarification only; for A/H scope it must be explicitly resolved as not-applicable or other frozen-contract-consistent handling rather than left as ambiguous deferred scaffold |
| D14 | Phase 1 |
| D15 | Phase 2 |
| D16 | Phase 3 |
| D17 | Phase 3 |

## 9. Acceptance criteria

### 9.1 Default runtime truth acceptance

For representative A-share and Hong Kong runs:

- default runtime output bodies must come from real provider fetch or real derived logic;
- provider execution must be visible in execution facts;
- failures must surface honestly;
- no representative/sample/demo content may appear in default runtime artifacts.

### 9.2 Dimension truth acceptance

For every in-scope dimension:

- truth fields must match execution facts;
- applicability semantics must match v2;
- D15 must pass mapped/unmapped/non-applicable scenario checks.

### 9.3 Dataset/shared snapshot acceptance

- dataset `available` must be justified by underlying dimension truth;
- dataset truth must not be more optimistic than dimension truth.

### 9.4 Packet/index/snapshot consistency acceptance

- `artifact_index`, `shared_snapshot`, and `rule_packet` must be mutually consistent and execution-faithful;
- `rule_packet` must no longer be an unintegrated shell;
- runtime-facing `shared_snapshot` and `rule_packet` semantics must converge back to the frozen execution contract, with any compatibility shim treated as transitional rather than steady-state.

### 9.5 D16/D17 acceptance

- D16 and D17 default runtime inputs must be real, not representative;
- D17 block-level truth must be honest, including partial states;
- D17 remediation does not lower the frozen floor: the default runtime must still target the expected 8 core phase-1 blocks defined by the v2 supplement, even when some blocks surface honest partial states.

### 9.6 Test/CI acceptance

CI must fail if any of the following reappears in default runtime behavior:

- representative/sample body content;
- fake truth states;
- inflated dataset availability;
- shell packet behavior;
- stale-real-data masquerading as current runtime truth.

### 9.7 Freshness and external verification acceptance

This is the highest-priority acceptance area in the entire remediation.

The central risk of the current codebase is not merely malformed structure. The central risk is that fake, stale, sample-backed, or internally self-consistent but externally false output can still masquerade as successful runtime behavior.

Therefore no remediation phase may be called complete based only on:

- internal code-path inspection;
- provider-attempt metadata;
- artifact generation success;
- green tests that do not verify current external reality.

The runtime must prove itself against the outside world.

#### 9.7.1 External-reality validation is mandatory, not advisory

For representative acceptance runs, reviewers must take generated output and validate it against live/current external sources.

This is a release-blocking requirement, not a nice-to-have.

A dimension, dataset, packet, or overall phase must not be accepted as complete if its claimed runtime truth cannot be cross-checked against current external facts.

#### 9.7.2 What must be checked

At minimum, acceptance must include external verification of the most decision-relevant and time-sensitive fields, including where applicable:

- quote last price / latest trade-like value;
- price change / percent change;
- timestamp, session marker, trading date, or freshness marker;
- benchmark or index reference values;
- valuation and fundamentals fields whose semantics depend on current published state;
- D16 event timing, event recency, and whether the event still belongs to the claimed context window;
- D17 block values and whether each block corresponds to current or correctly-declared recent context.

#### 9.7.3 What “pass” means

Acceptance does not require byte-for-byte formatting parity with a third-party page.

It does require all of the following:

- the output corresponds to the correct instrument/topic;
- the output corresponds to the correct time window semantics;
- the values are materially consistent with external reality within reasonable tolerance;
- the freshness declaration is understandable and reviewable;
- the output is not obviously derived from stale cache, historical sample, wrong-date data, wrong-symbol data, or fixture literals.

#### 9.7.4 What definitely fails

The following are explicit acceptance failures:

- a value is internally plausible but externally inconsistent with current market reality;
- a value was once real, but is stale relative to the runtime claim;
- the artifact does not expose enough timing/freshness semantics for a reviewer to judge whether it is current enough;
- different artifacts in the same run imply different freshness states for the same supposed fact;
- the system can only prove “provider was called” but cannot prove that the produced value corresponds to current real-world truth.

#### 9.7.5 Freshness is a first-class truth dimension

For this remediation, truth is two-dimensional:

1. factual correctness; and
2. temporal correctness.

A value that is factually sourced but temporally stale does not satisfy runtime truth.

Likewise, a value that is recent-looking but externally unverifiable does not satisfy runtime truth.

#### 9.7.6 Minimum review expectation per phase

Every remediation phase that claims meaningful completion must include at least one representative A-share sample and one representative Hong Kong sample whose critical fields are externally checked after runtime generation.

Green unit tests alone are insufficient.

Planner and implementer outputs must leave reviewers with enough evidence to answer:

- Is this the right symbol/topic?
- Is this the right current or declared recency window?
- Is this what the outside world currently says?
- If not exact, is the delta explainable and acceptable?

If those questions cannot be answered, the phase is not done.

---

## 10. Definition of done

This remediation is complete only when all of the following are true:

1. default runtime no longer emits representative/demo/scaffold fake data;
2. A/H D1-D17 default runtime behavior is corrected according to the phased remediation scope and truth semantics;
3. `shared_snapshot`, `artifact_index`, and `rule_packet` are aligned with dimension-level execution truth;
4. tests are rebuilt to prevent fake-success regressions;
5. representative A-share and Hong Kong runs prove that fake default paths are gone and real execution paths are in place;
6. key output values are externally verifiable as both real and sufficiently fresh;
7. completion claims are supported by explicit external-reality validation evidence, not only by internal runtime/state/test evidence.

The last two items are not secondary checks. They are the strongest guardrail against repeating the exact failure mode that created this remediation: code and tests claiming success while the produced data is not truly current real-world truth.

Therefore the final completion standard is:

> no phase, dimension group, or full remediation may be declared done unless the produced outputs survive external reality checks for correctness and freshness.

If any item above is missing, the work may be called partial remediation or phase completion, but it must not be called final completion.

---

## 11. Open implementation note

The audit already demonstrates that this repository contains meaningful reusable skeletons.

Therefore implementation should prefer:

- preserving valid schemas and structural roles;
- repairing the execution path;
- removing fake-default logic;
- rebuilding runtime truth and anti-cheating tests.

This is a correction campaign, not a speculative redesign.
