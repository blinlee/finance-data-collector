# PRD — finance-data-collector A-share remaining dimensions rebuild

- Date: 2026-05-05
- Project root: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector`
- Scope type: Brownfield dimension rebuild / live-fetch truth alignment
- Status: Draft for review

## 1. Background / problem statement

`finance-data-collector` already has a frozen V3 design baseline and has completed one verified live-rebuild wave around A-share dimensions `D1/D2/D7/D10/D12/D16/D17`.

That earlier wave established two important realities:

1. The project can no longer be judged by schema shape or test greenness alone.
2. The hardest failures in this system are often not total fetch failure, but truth drift hidden behind plausible-looking outputs.

During the live verification and source audit work, multiple systemic failure patterns were confirmed:

- treating weekdays as trading days rather than using real trading calendars
- accepting provider wrappers that scan whole-market tables and then locally filter a single target
- letting multi-layer fallback chains independently retry dates and providers without shared control
- accepting non-empty data that is stale, semantically wrong, or route-misaligned
- silently drifting away from frozen V3 routes or field matrices once implementation pressure rises
- allowing tests to prove shape legality without proving truth alignment

The remaining major A-share dimensions still need to be rebuilt under the V3 frozen contract:

- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15

At this stage, the problem is not “how to quickly make the remaining dimensions return something.”
The problem is:

> **How to rebuild the remaining A-share dimensions so that each surface is route-correct, truth-backed, fresh, schema-aligned, extension-safe for future HK/US work, and resistant to the failure patterns already discovered in the first live wave.**

## 2. User / operator / consumer context

### Primary operator
The primary operator is the maintainer of `finance-data-collector`, who is using the project as a real analysis-grade data substrate rather than a demo fetch script.

### Downstream consumers
Downstream consumers include:

- runtime artifact assembly flows
- child analyst / downstream analysis chains
- reviewers performing V3-based acceptance audits
- future maintainers extending the same dimension system to HK / US markets

### Reviewer context
Reviewers are expected to validate against the frozen V3 document itself, not merely against tests or task-level completion claims.

That means any rebuilt surface must be reviewable through:

- the exact V3 section that defines it
- the exact frozen field matrix entries that constrain it
- the exact frozen route / function-chain rules that authorize it

## 3. Goals / desired outcomes

### G1. Rebuild the remaining in-scope A-share dimensions under the V3 frozen contract
The system must rebuild the following dimensions for A-share:

- D3 Fundamentals / issuer information
- D4 Valuation / financial ratios
- D5 Industry / board / concept
- D6 Fund flow
- D8 Market sentiment / heat
- D9 News / announcement / events
- D14 Internal benchmark / regime observation
- D15 Convertible linkage / conditional dimension

For this wave, D14 is limited to the frozen V3 A-share internal benchmark / regime-observation surface only, and does not expand into generalized benchmark analytics, cross-market regime modeling, or discretionary research features.

### G2. Make each rebuilt surface acceptance-ready at the schema level
Success is not dimension-level rough completion.
Each rebuilt surface must be acceptance-ready at the frozen schema level, including:

- required fields present
- correct field names and nesting
- correct provider-direct vs local-derived ownership
- preserved `applicable` / `partial` / `missing` / `unresolved` / uncertainty semantics where required
- digest-first surfaces placed in the correct artifact / sidecar / metadata surfaces rather than flattened or silently dropped

### G3. Preserve frozen route truth unless explicitly disproven
Implementation must use the V3 frozen route / function / method chain unless the team can explicitly prove that the frozen route is objectively wrong, broken, or unavailable.
No route may be silently replaced because it seems more convenient.

### G4. Make outputs genuinely live and truth-backed
Rebuilt outputs must be supported by real endpoint data.
This work must reject:

- placeholder data
- invented values
- static fixtures masquerading as live outputs
- thin digest shells that look structurally complete but carry no real informational value
- stale samples or caches presented as current truth

### G5. Preserve honesty under incompleteness
If full data cannot be obtained, the system must fail honestly through the frozen partial / missing / unresolved / uncertainty semantics rather than pretending completeness.

### G6. Preserve the architecture seam between shared dimension semantics and market-specific realization
This wave must preserve a strict separation between:

- frozen V3 dimension contract / field semantics / artifact semantics as the shared authority layer
- market-specific route / provider / acquisition realization as the market-owned implementation layer

A-share-specific acquisition logic must not redefine shared dimension semantics.

### G7. Avoid rebuilding the same class of mistakes into future HK/US expansion
Although this phase is A-share-only, the implementation style must preserve clean future extension boundaries for HK / US expansion.
This phase must create extension-safe seams for future HK/US implementations, but it does **not** require shared cross-market runtime behavior, common provider abstraction, or cross-market parity in this wave.

### G8. Rebuild for truth and quality, not just throughput
This phase does not require maximum performance optimization, but it does require elimination of already known “stupid paths,” including wasteful whole-market scans, fake trading-date heuristics, repeated unshared fallback loops, and obvious slow-path negligence.

## 4. In scope

This PRD covers:

1. A-share rebuild of:
   - D3
   - D4
   - D5
   - D6
   - D8
   - D9
   - D14
   - D15
2. field/route/schema alignment work needed to make those dimensions conform to V3
3. runtime/live-fetch truth alignment for those dimensions
4. artifact-level correctness for both JSON-first and digest-first surfaces
5. dimension-level runtime behavior necessary to support honest partial/missing/unresolved semantics
6. review-governance artifacts required to close unmet frozen requirements honestly
7. quality controls intended to prevent:
   - silent route drift
   - placeholder outputs
   - stale truth masquerading as live
   - repeated known failure patterns from the earlier live wave
8. extension-safe implementation boundaries for future HK / US work, as long as that does not expand this phase into actual HK / US live-fetch delivery

## 5. Out of scope / non-goals

This phase does **not** aim to:

1. rebuild D11 in this wave
2. build D13 live support for A-share in this wave
3. expand the phase into HK / US live-fetch implementation
4. reopen the V3 product model or dimension system itself
5. treat “test green” as a substitute for V3-grounded acceptance
6. optimize every dimension to the theoretical performance maximum
7. silently shrink frozen scope when implementation becomes difficult
8. accept thin coverage as a disguised completion strategy
9. legalize placeholder digests, fake payloads, or shell-only outputs
10. rebuild the framework into a giant patch pile or mega-file system

### Explicit exclusions
- **D11 is not part of this rebuild wave.**
- **D13 is not part of this rebuild wave because A-share is not the applicable target market for that dimension in this phase.**

## 6. Decision boundaries

### User-decided boundaries
The human has explicitly decided:

- this wave is **A-share only**
- the in-scope rebuild dimensions are `D3/D4/D5/D6/D8/D9/D14/D15`
- `D11` is excluded from this wave as a **wave exclusion**
- `D13` is excluded from this wave as an **A-share applicability exclusion** for this phase
- `D15` remains a conditional dimension:
  - it may enter the real data path only when an authoritative convertible mapping is available through approved route truth
  - heuristic linkage, inferred linkage, or convenience mapping does not qualify
  - when authoritative mapping is absent, the surface must say `not_applicable`
  - when mapping status is ambiguous, conflicting, unavailable because of provider failure, or route-blocked after mapping discovery, the surface must use the correct frozen incomplete-state semantics rather than collapsing all cases into `not_applicable`
- all mandatory V3 obligations for each in-scope dimension must be satisfied, or explicitly closed through evidence-backed exception handling
- performance is not the top-level product goal, but known stupid paths are forbidden
- materially slow dimension fetch paths may not be ignored or hand-waved away in this wave
- known failure patterns from the first live wave must be treated as hard anti-patterns, not rediscovered casually during implementation

### Delegable boundaries
The implementation/design process may decide:

- exact module boundaries
- exact test layout
- exact runtime wiring and helper boundaries
- exact fallback shape, as long as frozen semantics remain intact

## 7. Constraints

### C1. V3 is the hard acceptance baseline
`docs/finance-data-collector-final-freeze-V3.md` is the final acceptance baseline for:

- field presence
- route/family correctness
- artifact ownership
- schema semantics
- dimension boundaries

### C2. Route correctness has priority over convenience
Frozen routes must be followed unless explicitly disproven with evidence.
The system may not silently substitute another route because it is easier to implement.

### C2.1 Exception decision rule for frozen-route disputes
A frozen-route exception is not self-approved by the implementer.
If a frozen route is claimed to be objectively broken, mismatched, or unavailable, that claim must be supported by reviewer-auditable evidence and resolved through the downstream review flow rather than by silent local substitution.

### C3. Truth must come from real endpoint data
Outputs must be backed by real live/provider data rather than placeholders, invented values, stale snapshots, or fake fixtures pretending to be runtime truth.

### C4. Freshness matters independently from non-emptiness
A field having a value is insufficient if the underlying truth is stale, date-misaligned, or semantically old relative to the live surface being claimed.

### C4.1 Freshness must be declared by dimension class
Freshness may not be judged by one global rule.
Each rebuilt dimension must declare its freshness basis using the dimension-appropriate rule class, such as:

- `real-time`
- `trading-day`
- `filing-period`
- `event-time`
- another explicitly justified class compatible with the frozen surface

Reviewer-visible acceptance artifacts must make the chosen freshness basis and staleness rule explicit.

### C5. Honest failure semantics are mandatory
Any incomplete or blocked path must use explicit frozen semantics rather than hiding incompleteness behind structurally full-looking outputs.

### C6. Runtime provenance must stay visible
Top-level runtime assembly must preserve provenance and route-family truth instead of washing it flat.

### C7. Tests must prove truth alignment, not just shape legality
A green suite is only meaningful if it helps demonstrate alignment with the frozen V3 truth contract.

### C8. Acceptance must be schema-level, not rough dimension-level
Review and implementation must resolve down to the schema level, not stop at “this dimension mostly exists.”

### C9. Blocked frozen requirements require review-governance evidence artifacts
If a frozen field or route cannot be implemented, the repo must produce a concrete evidence packet rather than silently weakening the scope.
That packet is a review-governance artifact used to support acceptance, partial acceptance, or blocking decisions in later review.

### C10. Known anti-patterns are forbidden
The rebuild must explicitly avoid the already discovered bad patterns, including:

- weekday-as-trading-day heuristics
- whole-market scan + local filter when source-level filtering is available
- independent repeated fallback chains without shared control
- fake completeness over honest partiality
- implementation drift caused by skipping source docs / source code / route validation

### C11. Coverage is expected to be meaningful, not nominal
No dimension in scope should be allowed to pass with a deliberately thin shell merely because the artifact shape exists.
This is especially important for digest-first dimensions like D9.

## 8. Success metrics / acceptance signals

This rebuild is successful when:

1. each in-scope dimension (`D3/D4/D5/D6/D8/D9/D14/D15`) is rebuilt for A-share under the V3 frozen contract
2. each rebuilt surface can be explicitly mapped back to its governing V3 section, field matrix entries, and frozen route/family constraints
3. required frozen fields exist with correct names, nesting, ownership semantics, and applicability semantics
4. runtime outputs are supported by retained live verification evidence rather than plausible shells or narrative claims
5. stale truth is not presented as current live truth, according to an explicit freshness basis declared for each rebuilt dimension
6. tests materially support frozen truth alignment rather than only schema permissiveness
7. any unmet frozen requirement is accompanied by a concrete review-governance evidence packet rather than silent downgrade
8. the implementation does not reintroduce today’s known anti-patterns
9. future HK / US expansion is enabled by preserving the shared-semantics / market-specific-realization seam rather than by prematurely building cross-market abstractions in this wave
10. reviewers can judge pass/fail through explicit acceptance artifacts rather than narrative-only completion claims

## 9. Current implementation status

Brownfield status at the start of this PRD:

- A prior rebuild wave has already focused on `D1/D2/D7/D10/D12/D16/D17`
- V3 remains the canonical frozen design baseline
- A-share-only acceptance was already established as the practical focus for current live-fetch rebuild work
- multiple runtime/provider pitfalls were discovered and partially abstracted into explicit anti-pattern knowledge
- remaining dimensions still need rebuild work under the same truth-discipline standard rather than under a weaker “just make it return something” standard

## 10. Remaining in-scope work

The remaining in-scope work is:

1. rebuild D3 for A-share under V3 field/route truth
2. rebuild D4 for A-share under V3 field/route truth
3. rebuild D5 for A-share under V3 field/route truth
4. rebuild D6 for A-share under V3 field/route truth
5. rebuild D8 for A-share under V3 field/route truth
6. rebuild D9 for A-share under V3 digest-first truth
7. rebuild D14 for A-share under V3 internal benchmark/regime truth
8. rebuild D15 for A-share as a conditional dimension under explicit mapping/applicability rules
9. add evidence-packet handling wherever frozen requirements cannot be landed cleanly
10. ensure the implementation route avoids the known bad patterns and preserves future market-extension boundaries

## 11. Acceptance criteria

### AC-001 — In-scope dimension coverage
The rebuilt wave covers exactly:
- D3
- D4
- D5
- D6
- D8
- D9
- D14
- D15
for A-share.

### AC-002 — Excluded dimension discipline
`D11` is not delivered in this wave as a wave-excluded dimension.
`D13` is not delivered in this wave as an A-share-applicability-excluded dimension.
Shared refactors may touch adjacent code paths if necessary, but no D11 or D13 surface may be claimed delivered by this rebuild.

### AC-003 — Frozen-route discipline
Each rebuilt surface uses its V3-frozen route / function / method chain unless an explicit evidence-backed exception is produced and recorded through the required exception artifact path.

### AC-004 — Live verification discipline
Each rebuilt surface has reviewer-auditable live verification evidence showing that the claimed output is backed by real endpoint/provider data rather than placeholder or narrative-only completion claims.

### AC-005 — Freshness discipline
Each rebuilt dimension declares its freshness basis and staleness rule using the appropriate class (such as `real-time`, `trading-day`, `filing-period`, or `event-time`), and rebuilt outputs do not violate that declared rule.

### AC-006 — Schema-level compliance
Required field presence, names, nesting, ownership, and applicability semantics are aligned at the schema level rather than only dimension-summary level.

### AC-007 — Honest failure discipline
Incomplete/blocked paths preserve explicit partial / missing / unresolved / uncertainty semantics where required.

### AC-008 — Provenance discipline
Top-level runtime outputs preserve provenance and route-family truth rather than washing them flat.

### AC-009 — Test credibility discipline
Tests for rebuilt dimensions are linked to specific frozen obligations and materially support V3 truth alignment rather than acting only as generic shape legality gates.

### AC-010 — Evidence-packet discipline
Any frozen requirement that cannot be implemented as written produces a concrete evidence packet that supports reviewer judgment on blocker cause, fallback behavior, and release consequence.

### AC-011 — Reviewer traceability discipline
Each in-scope dimension has reviewer-auditable traceability back to its governing V3 section, relevant frozen obligations, live verification evidence, freshness basis, and any exception artifacts required for acceptance.

### AC-012 — D15 conditional-state discipline
D15 acceptance must explicitly verify the full conditional state space relevant to this wave, including:

- authoritative mapping available → eligible to enter the real conditional path
- no authoritative mapping → `not_applicable`
- ambiguous/conflicting mapping or provider/route failure after mapping discovery → correct frozen incomplete-state semantics rather than `not_applicable`

### AC-013 — Anti-pattern prevention
The resulting implementation does not reintroduce the known bad patterns discovered in the earlier live wave.

## 12. User / operator stories

### Operator story 1
As the maintainer, I want each remaining A-share dimension rebuilt against the real V3 truth contract so that acceptance means actual correctness rather than cosmetic completion.

### Operator story 2
As a reviewer, I want every rebuilt surface to be traceable back to the exact V3 section, field matrix, and route family that authorize it, so review is grounded in frozen design rather than local implementation claims.

### Operator story 3
As a downstream consumer, I want runtime outputs to preserve provenance, correctness, freshness, and honest failure semantics so the analysis chain can trust what it receives.

### Operator story 4
As a future maintainer extending to HK / US, I want the A-share rebuild style to preserve clean extension boundaries so that future market expansion does not repeat the same classes of mistakes already discovered.

### Operator story 5
As an owner of a truth-sensitive data system, I want blocked requirements to produce evidence packets rather than silent scope shrinkage, so the project remains intellectually honest under pressure.

## 13. Pressure-pass conclusion

This wave must not use “shape completion,” “basic availability,” or “thin digest coverage” as disguised completion criteria.
The project has already accumulated enough evidence that the dangerous failure mode is plausible-looking drift, not obvious emptiness.

Therefore this rebuild wave is only successful if it treats truth discipline, schema-level V3 alignment, meaningful coverage, explicit reviewer traceability, and evidence-backed exceptions as first-class closure conditions.