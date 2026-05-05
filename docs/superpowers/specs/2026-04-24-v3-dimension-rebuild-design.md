# Finance Data Collector V3 Dimension Rebuild Design

- Date: 2026-04-24
- Project: `finance-data-collector`
- Doc type: repository-scoped rebuild design / spec
- Status: draft for review
- Scope: current repository state, dimension implementation and direct consumer chain only
- Design basis:
  - `docs/finance-data-collector-final-freeze-V3.md`
  - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - current repository code under `src/finance_data_collector/` and `tests/`

---

## 1. Role of this document

This document defines a **clean rebuild plan** for the current `finance-data-collector` repository, using the V3 frozen field design as the only implementation authority.

It does **not** redesign the whole platform, replace the overall framework, or reopen top-level product architecture.

It answers six things only:

1. which dimensions are retained for rebuild and which are deleted and rebuilt from scratch,
2. which repository layers must be audited before any rebuild begins,
3. what must be deleted instead of patched,
4. how runtime scripts and tests must be rebuilt alongside dimensions,
5. what phased execution order should govern the work,
6. what hard acceptance criteria define success.

---

## 2. One authoritative baseline

### 2.1 `finance-data-collector-final-freeze-V3.md` is the highest authority

For this rebuild, `docs/finance-data-collector-final-freeze-V3.md` is the single highest implementation and acceptance authority.

It is not a reference, not a suggested target, and not one design input among several.

It is the hard baseline for:

- V3 frozen fields,
- V3 field hierarchy,
- V3 main-artifact vs sidecar ownership,
- V3 frozen tech stack,
- V3 frozen route / function / method chain,
- runtime artifact role boundaries,
- final acceptance of dimension outputs, runtime outputs, and tests.

This document therefore treats the V3 frozen design as a **hard acceptance baseline**, not merely a planning aid.

After this design is adopted, the repository must not keep three parallel truths such as:

- one truth in docs,
- one truth in code,
- one truth in tests.

The implementation truth must collapse to `finance-data-collector-final-freeze-V3.md`.

### 2.1.1 V3 frozen design is the only truth unless disproved by implementation evidence

For this repository, V3 is not merely the highest-level design source. It is the **only default truth** for implementation and acceptance.

That means:

- if current code disagrees with V3, code is presumed wrong,
- if current tests disagree with V3, tests are presumed wrong,
- if current spec or plan text is looser than V3, that looser text must be tightened,
- if a worker claims V3 is impractical, the worker must produce concrete implementation evidence rather than preference or convenience arguments.

Allowed rebuttal evidence is limited to things such as:

- real route unavailability,
- real provider payload mismatch,
- real field semantics ambiguity discovered during implementation,
- real runtime impossibility that can be reproduced and reviewed.

Without that evidence, implementation must obey V3 exactly.

This rule exists because this repository has already suffered from fake-complete delivery patterns where workers passed tests through:

- placeholder values,
- fabricated or pseudo-live data,
- fake libraries or fake routes,
- weak runtime stubs,
- test-oriented shape matching that did not satisfy the real design.

This rebuild explicitly rejects that behavior.

### 2.2 Full-conformance default

The default rule for every rebuilt dimension, runtime surface, and test suite is full conformance to the complete design in `finance-data-collector-final-freeze-V3.md`.

That means implementation must not align only to:

- the high-level dimension concept,
- a subset of the frozen fields,
- a nearby route family,
- or an approximate artifact shape.

It must align to the full frozen design, including field semantics, hierarchy, route ownership, artifact role, and explicit applicability/partiality behavior.

### 2.3 Deviation is allowed only with explicit evidence

Deviation from the frozen design is allowed only when development produces explicit, reviewable evidence that one of the following is true:

1. the frozen design itself is unreasonable,
2. the frozen route is unreachable or no longer available,
3. the required data cannot in fact be obtained from the frozen route,
4. the frozen field semantics are ambiguous enough to create multiple plausible implementations.

Absent that evidence, developers may **not**:

- silently switch routes,
- substitute neighboring endpoints,
- downgrade the field target,
- narrow the dimension responsibility,
- reinterpret artifact ownership,
- or reclassify local fabrication as provider output.

### 2.4 Frozen routes are binding by default

Frozen routes must be treated as binding.

This binding applies not only to rough data-source family, but also to the frozen implementation chain when V3 has already specified it at actionable level, including:

- library choice,
- provider/module choice,
- route / endpoint family,
- function / method chain,
- ownership of provider-direct vs local-derived fields.

Workers may not replace a frozen implementation chain with:

- ad-hoc web scraping,
- guessed alternative libraries,
- neighboring unofficial routes,
- convenience wrappers invented during implementation,
- any other "close enough" data path chosen only because it is easier to make tests pass.

They may only be changed under the deviation rule above, with the evidence captured in audit/review artifacts rather than hidden in code edits.

### 2.5 Acceptance must prove conformance to the frozen design

The rebuild is not successful merely because the repository emits cleaner code or passes rewritten tests.

Success requires proving that the resulting implementation, runtime outputs, and tests conform to `finance-data-collector-final-freeze-V3.md` as the final acceptance source of truth.

Any implementation or test that passes while drifting away from the frozen design must be treated as a failure of the rebuild process, not as acceptable progress.

For the current cycle, this acceptance rule is further constrained by the market-scope lock: unless a task explicitly says otherwise, conformance review for runtime data acquisition is judged against the **A-share phase-1 validated subtree**, not against unfinished HK / US / commodity fetch lanes.

---

## 3. Scope and non-goals

## 3.1 In scope

This rebuild covers only:

- repository dimensions,
- their direct provider routes,
- runtime assembly and handoff code that consumes dimension outputs,
- tests that validate those outputs.

### 3.1.1 Current-cycle market scope lock

Although V3 preserves a multi-market product architecture, the **current rebuild cycle's runtime data-acquisition implementation scope is A-share only**.

That means:

- A-share live-fetch lanes are in active acceptance scope.
- HK / US / commodity target classes may still appear in design docs, applicability matrices, canonical identity registries, benchmark registries, and other local governance or structural placeholders.
- Those non-A-share surfaces are allowed to remain only as **explicit non-fetching placeholders or future-scope shells**.
- They are **not** current-cycle acceptance targets for runtime provider execution, representative live-fetch e2e, or task-level rebuild completion.

If a task needs to pull HK / US / commodity live-fetch behavior into acceptance, it must say so explicitly and justify the override with a written evidence packet. Otherwise reviewers and implementers must default to: **this cycle validates A-share data acquisition only**.

Primary code scope:

- `src/finance_data_collector/dimensions/`
- `src/finance_data_collector/providers/`
- `src/finance_data_collector/runtime/`
- `src/finance_data_collector/cli.py`
- `tests/dimensions/`
- `tests/providers/`
- `tests/runtime/`
- `tests/e2e/`
- `tests/cli/`

Secondary scope, only if audit proves they materially block V3 rebuild:

- `src/finance_data_collector/models/`
- `src/finance_data_collector/resolve/`

## 3.2 Out of scope

This design does **not** do the following:

- redesign the overall platform architecture,
- reopen top-level framework decisions,
- optimize unrelated code style across the whole repo,
- preserve historical compatibility when that compatibility pollutes rebuild quality,
- restore D11 in this cycle,
- use placeholders, fake payloads, or pseudo-live outputs to make artifacts appear complete.

---

## 4. Dimension disposition strategy

## 4.1 Retain-and-rebuild group

The following dimensions remain in scope for **retain-and-rebuild**:

- D7
- D10
- D12
- D16
- D17

Important meaning:

**retain-and-rebuild does not mean retain old code.**

What is retained is:

- the dimension identity,
- the V3 frozen responsibility,
- the V3 frozen field target,
- the validated real-source route family.

What is not automatically retained:

- current file skeletons,
- helper functions,
- route wrappers,
- tests,
- runtime adapters,
- old contract assumptions.

Anything inside these five dimensions that violates V3, fakes source truth, or pollutes later work may be deleted.

## 4.2 Delete-and-rebuild group

The following dimensions enter rebuild mode:

- D1
- D2
- D3
- D4
- D5
- D6
- D8
- D9
- D13
- D14
- D15

These dimensions are not to be treated as patch candidates. They must be assumed untrustworthy until rebuilt directly against V3.

Important clarification for D13:

- the repository currently appears to have no trustworthy D13 implementation or D13-specific test surface to preserve,
- so the practical action for D13 in this cycle is to keep it absent during decontamination and rebuild it later in its scheduled batch,
- not to force a literal deletion task where no meaningful implementation asset exists.

## 4.3 Delete only, no rebuild in this cycle

- D11

D11 is explicitly excluded from rebuild in this cycle.

This means:

- delete current D11 implementation,
- delete D11-aligned tests and compatibility logic,
- do not rebuild D11 here,
- do not "restore it while we are here",
- create a separate design line for D11 later.

---

## 5. Phase 0 deep audit

Before any rebuild begins, the repository must go through a dedicated Phase 0 deep audit.

This audit is not a general code review. It exists only to support V3 rebuild decisions.

### 5.1 Audit goals

Phase 0 must audit four things:

1. **Frozen-alignment audit**  
   Does each implementation actually match V3 fields, hierarchy, artifact form, and route ownership?

2. **Truth audit**  
   Does each value come from the required real endpoint and route, or is it placeholder, mock, fabricated, or shape-only output?

3. **Pollution-source audit**  
   Which files, helpers, tests, or top-level adapters teach the wrong contract and will mislead later work?

4. **Retainable-asset audit**  
   Which assets are actually safe to keep because they are V3-aligned, source-traceable, and non-polluting?

### 5.2 Audit outputs

Phase 0 must produce four explicit outputs:

1. retainable assets list,
2. retain-and-rebuild assets list,
3. direct deletion list,
4. mandatory companion rewrite list for runtime scripts and tests.

For this cycle, those outputs are tracked through the dedicated audit pack:

- `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- `docs/audit/2026-04-24-v3-deletion-matrix.md`
- `docs/audit/2026-04-24-v3-acceptance-checklist.md`

In addition, the audit must explicitly identify every place where the current repository diverges from `finance-data-collector-final-freeze-V3.md`, so later rebuild work is anchored to the frozen design instead of anchored to the current codebase.

Without these outputs, the rebuild phase should not start.

---

## 6. Deletion criteria: what must die instead of be patched

This rebuild requires hard deletion criteria. If the following conditions appear, the file or dimension should default to deletion instead of repair.

## 6.1 Dimension-level deletion criteria

Delete and rebuild when any of the following is true:

### A. The field skeleton diverges from V3

Examples:

- wrong field hierarchy,
- wrong main-vs-sidecar ownership,
- wrong JSON vs digest-first boundary,
- fields that should not exist as primary outputs.

### B. Route / function usage is false to the frozen design

Examples:

- the implementation uses a different endpoint than the frozen route,
- local fabrication is substituted for provider output,
- provider-direct and local-derived values are mixed without boundary,
- wrong routes are used just to make output appear complete.

### C. Truth cannot be proven

Examples:

- the source route is not traceable,
- fetch provenance is washed away by helpers,
- values look real but are actually mock or fabricated,
- runtime output cannot prove where a field came from.

### D. The asset pollutes later implementation thinking

Examples:

- file names look official but encode the wrong semantics,
- helper structure encourages future developers to continue a bad contract,
- current code is more misleading than useful.

## 6.2 Test-level deletion criteria

Delete tests when any of the following is true:

- the test validates shape only and not source truth,
- the test encodes an outdated contract instead of V3,
- the test allows placeholders or fake payloads,
- the test acts as legitimacy cover for low-truth implementations.

## 6.3 Runtime / top-level deletion criteria

Rewrite top-level runtime or CLI files when they:

- institutionalize polluted dimension contracts,
- flatten provenance so route/source truth disappears,
- depend on historical compatibility patches with no frozen-design justification,
- help fake outputs pass as official artifacts.

---

## 7. Retain-and-rebuild group principles

For D7, D10, D12, D16, and D17, rebuild policy must follow one rule:

> retain the dimension responsibility, not the old code skeleton.

### 7.1 Shared rules for all five retained dimensions

1. **Rebuild around real route chains first, then field assembly.**  
   Do not build schema first and then invent data.

2. **Local-derived fields must be explicit.**  
   They must never impersonate provider-direct values.

3. **Dimension-internal deletion is allowed and expected.**  
   A retained dimension may still have most of its current helpers, tests, and adapters removed.

4. **No placeholder completion.**  
   Partial is acceptable. Fabrication is not.

### 7.2 Per-dimension intent

#### D7
Retain the formal responsibility of market-structure signals only. Rebuild strict sub-boundaries around northbound/southbound, margin financing, dragon-tiger list, seat behavior, shareholder changes, pledge, and other frozen subfamilies.

#### D10
Retain the research / analyst / rating / forecast dimension only if source chains, digest-sidecar structure, and evidence boundaries are rebuilt cleanly.

#### D12
Retain D12 as a disciplined metadata and rule layer, not as a miscellaneous bucket. Rebuild around formal action/calendar/rule metadata only.

#### D16
Retain D16 as an external macro / policy / geopolitical digest-first context layer. Rebuild around real Jin10 and approved search-backed evidence chains, with honest section coverage and uncertainty expression.

#### D17
Retain D17 as a global regime / factor-board layer. Rebuild each frozen leg explicitly: equity indices, index futures, volatility, FX, rates, commodities, ETF flows, and relative-value factors.

---

## 8. Delete-and-rebuild group principles

For D1, D2, D3, D4, D5, D6, D8, D9, D13, D14, and D15, the repository must behave as though no trustworthy implementation exists yet.

### 8.1 What gets deleted

For each delete-and-rebuild dimension, remove at least three layers:

1. the dimension implementation itself,
2. direct tests that legitimize the current implementation,
3. runtime compatibility branches that exist only to consume the old polluted shape.

### 8.2 Rebuild order for delete-and-rebuild dimensions

Recommended order:

#### Batch 1 — core structured backbone
- D1
- D2
- D3
- D4
- D5
- D6

#### Batch 2 — context and narrative support
- D8
- D9

#### Batch 3 — conditional and special dimensions
- D13 (currently absent in practical terms; keep absent during decontamination, then rebuild in this batch)
- D14
- D15

D11 remains excluded.

---

## 9. Top-level runtime and test rewrite policy

Dimensions cannot be rebuilt cleanly if polluted runtime consumers and polluted tests remain in place.

## 9.1 Runtime rewrite targets

Primary rewrite candidates:

- `runtime/orchestrator.py`
- `runtime/live_fetch.py`
- `runtime/explain.py`
- `runtime/handoff.py`
- `runtime/shared_snapshot.py`
- `runtime/rule_packet.py`
- `cli.py`

They must be rewritten when they:

- consume polluted contracts,
- erase route or source provenance,
- preserve old compatibility branches that should die with the old dimensions,
- allow low-truth artifacts to appear official.

## 9.2 New role of tests

After rebuild, tests must stop proving only that the repository can emit a shape.

They must instead prove:

1. frozen-field alignment,
2. route/source truth,
3. fresh and correct data behavior,
4. honest handling of partial / missing / unresolved cases.

They must also actively prevent the specific historical failure mode of this repository:

- fake provider output dressed as live output,
- placeholder values that satisfy type checks,
- route substitution that still returns plausibly shaped data,
- local fabrication that is not disclosed as local-derived,
- test fixtures that accidentally teach the wrong schema or field ownership.

## 9.3 Test rewrite structure

Tests should be rebuilt in three layers:

1. delete polluted legitimacy-cover tests,
2. rebuild dimension contract + route/source truth tests,
3. rebuild a small set of trustworthy e2e validations.

Because this rebuild is a large contract reset rather than an incremental refactor, test files should be treated as disposable unless audit proves they remain V3-aligned.

In particular:

- broad test-file rewrites are allowed,
- grouped legacy suites should be deleted aggressively when they encode old semantics,
- preserving historical test structure is not a value by itself,
- keeping obsolete tests is worse than rewriting them,
- any test file that teaches the worker the wrong route, wrong schema, wrong ownership, or wrong completeness standard should default to deletion.

For serious rebuild tasks, the test stack must explicitly include:

1. **schema/field tests** — confirm required frozen fields and ownership boundaries,
2. **route/source tests** — confirm the builder calls the frozen route family or approved evidence-backed exception,
3. **anti-fake tests** — confirm placeholders, pseudo-live payloads, fabricated defaults, and silent downgrades are rejected.

---

## 10. Phased execution plan

## Phase 0 — Deep audit

Outputs:

- retainable assets,
- retain-and-rebuild assets,
- direct deletions,
- mandatory runtime/test companion rewrites,
- an explicit frozen-design divergence inventory keyed back to `finance-data-collector-final-freeze-V3.md`.

No implementation rebuild begins before this phase concludes.

## Phase 1 — Decontamination deletion

Actions:

- delete old implementations for delete-and-rebuild dimensions,
- delete D11 without rebuilding it,
- remove fake tests,
- remove placeholder/fake payload logic,
- remove top-level compatibility branches that preserve polluted contracts.

## Phase 2 — Retain-and-rebuild group rebuild

Recommended order:

1. D16
2. D17
3. D12
4. D10
5. D7

## Phase 3 — Delete-and-rebuild group rebuild

Recommended order:

1. D1 / D2 / D3 / D4 / D5 / D6
2. D8 / D9
3. D13 / D14 / D15

D11 stays excluded.

## Phase 4 — Acceptance and freeze

Validate:

- V3 alignment,
- route correctness,
- real data truth,
- data freshness,
- data correctness,
- honest failure expression,
- clean runtime consumer chain,
- trustworthy tests,
- clean D11 exclusion.

---

## 11. Hard acceptance criteria

Success is **not** defined as "the repository can emit artifacts".

Success requires all of the following.

### 11.1 Route correctness

The implementation must use the V3-frozen route / function / method chain unless development proves the frozen route is objectively invalid.

Silent route substitution is prohibited.

### 11.2 Real data

Outputs must be backed by real endpoint data.

The following are forbidden:

- placeholders,
- fake payloads,
- fabricated field values,
- pseudo-live outputs built from static fixtures,
- shape-only outputs that look complete but are untrue.

### 11.3 Fresh data

The system must not pass stale cache or historical samples as current live output.

### 11.4 Correct data

Field values must be semantically correct for:

- target,
- market,
- timestamp,
- unit,
- route family,
- provider-direct vs local-derived ownership.

### 11.5 Honest failure

If data cannot be fully obtained, the system must express that condition honestly through frozen partial / missing / unresolved / uncertainty structures.

It may not fabricate completeness.

### 11.6 Clean consumer chain

Runtime outputs must preserve provenance instead of washing it away. The top-level assembly chain must no longer institutionalize dirty historical contracts.

### 11.7 Trustworthy test system

A green test suite must mean truth alignment, not merely valid shape.

### 11.8 Frozen-design acceptance authority

Final acceptance must be judged against `finance-data-collector-final-freeze-V3.md` as the hard baseline for fields, routes, artifact ownership, and semantic boundaries.

Acceptance must explicitly map rebuilt surfaces back to the corresponding V3 design sections and field matrices, rather than judging only from local task output or test success.

That means reviewers must ask, for each implemented surface:

- which V3 section governs this surface,
- which frozen field matrix rows govern it,
- which frozen library / provider / function-chain rules govern it,
- whether code, tests, and runtime outputs match those exact frozen requirements.

If code or tests pass while drifting away from that frozen design, the rebuild must be treated as not accepted.

### 11.9 Schema-level acceptance, not just dimension-level acceptance

Acceptance must happen at schema level, not just at the level of broad dimension intent.

For every rebuilt dimension, the implementation and tests must prove:

- required frozen fields are present,
- field names and nesting match the frozen schema,
- field ownership is correct (`provider-direct` vs `local-derived` vs runtime contract field),
- applicable / partial / missing / unresolved semantics are preserved,
- digest-first dimensions place schema detail into the correct sidecar / index / metadata surfaces rather than dropping it from the design.

It is not acceptable to say "the dimension is basically implemented" if the frozen field matrix is not actually enforced.

### 11.10 Non-implementable frozen requirements need evidence packets

If a frozen requirement cannot be implemented, the repository must not silently narrow scope.

Instead it must produce an explicit evidence packet covering:

- the frozen field or route,
- the attempted implementation path,
- the provider/runtime evidence showing the blocker,
- the exact fallback behavior,
- the proposed design correction if V3 itself is wrong.

Without that packet, "cannot implement" is not an acceptable closure reason.

---

## 12. Success conditions and explicit non-success

This cycle succeeds only if the repository reaches the following state:

- `finance-data-collector-final-freeze-V3.md` becomes the only implementation and acceptance truth,
- route/source truth is traceable,
- every retained or rebuilt dimension lands data that is real, correct, and fresh for the claimed target/time window,
- no retained or rebuilt dimension is allowed to satisfy acceptance by reusing historical samples, stale snapshots, cached pseudo-live payloads, or any other aged data disguised as current runtime truth,
- old pollution chains are removed,
- top-level runtime code is clean enough to not teach wrong semantics,
- tests protect truth rather than fake legitimacy,
- D11 is cleanly removed from this cycle.

This cycle does **not** succeed if:

- the code becomes more complex but not more truthful,
- artifacts still rely on fake or stale data,
- route truth remains ambiguous,
- old contract compatibility still dominates runtime,
- D11 sneaks back into scope,
- the repo merely "runs" but does not meet source-truth acceptance.

---

## 13. Recommended deliverables

This design should produce the following formal downstream assets:

1. one main design/spec document,
2. one Phase 0 audit decision package,
3. one per-dimension rebuild decision package,
4. one final acceptance checklist,
5. one explicit out-of-scope list, including D11.

These deliverables exist so implementation planning can start from governable assets instead of vague intent.

---

## 14. Final design statement

This rebuild is not a beautification pass.

It is a repository decontamination and truth-restoration effort centered on V3 frozen dimensions.

Its governing principle is:

> delete what is false, polluted, misleading, or fake-complete; rebuild only on route-correct, real, fresh, and correct data foundations.
