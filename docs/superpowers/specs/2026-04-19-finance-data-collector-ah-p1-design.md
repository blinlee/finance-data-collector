# Finance Data Collector A/H P1 Foundation Design Spec

- Status: Draft for review
- Date: 2026-04-19
- Project: `finance-data-collector`
- Downstream consumer: `invest-analysis`
- Scope type: Greenfield foundation + agent-facing product surface
- Language: English is the execution source of truth

## 1. Purpose

This spec defines the first formal implementation target for the `finance-data-collector` project.

This is **not** a thin wrapper spec for an already-built substrate. The current project is effectively greenfield from an implementation standpoint. Existing v2 documents provide important design assets and frozen semantics, but the actual substrate, artifact runtime, CLI surface, and agent-facing skill shape still need to be built.

Therefore this spec covers **both**:

1. the **substrate layer** previously described by the v2 PRD / artifact-contract documents, and
2. the **product layer** exposed to agents as `CLI + SKILL.md + references`.

## 2. Source Documents and Inheritance

This spec inherits useful semantics from the following design assets, but is allowed to reorganize their structure where needed for CLI/skill productization:

- `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`

Inheritance rule:

- preserve valuable semantics,
- preserve useful artifact concepts,
- preserve D1~D17 as the full design vocabulary,
- **do not** treat previous file shapes or exact document boundaries as sacred.

## 3. Problem Statement

We need a first-phase data foundation for A-share and Hong Kong markets that can serve agent workflows cleanly.

The system must support:

- A-share + H-share priority,
- arbitrary target resolution within the supported asset families,
- D1~D17 full design coverage at the design level,
- honest reporting when something is unavailable, inapplicable, or still a gap,
- local artifact persistence for large/complex datasets,
- a thin CLI control plane for orchestration, lookup, and drill-down,
- an agent-facing skill layer that teaches LLMs how to use the CLI and local artifacts.

The system must **not** degrade into either of these two bad shapes:

1. a giant rule engine with rigid per-cell applicability machinery, or
2. a giant stdout data firehose where the CLI returns huge payloads directly to the model.

## 4. Product Shape

The final product shape for P1 is:

1. **local substrate** for acquisition, normalization, artifact persistence, and evidence tracking,
2. **thin CLI** for orchestration and lookup,
3. **`SKILL.md` + references** for agent-facing usage guidance.

The product is therefore an **agent-facing skill-backed data system**, not just a pile of scripts and not just a raw artifact tree.

## 5. Top-Level Design Principles

### 5.1 Substrate-first

The substrate is more important than the CLI surface in this phase.

Reason:

- the project currently lacks the actual artifact/runtime foundation,
- the CLI and skill are comparatively lighter once the data substrate is well-designed,
- agent usability depends on the substrate being trustworthy.

### 5.2 Skill-first at the product edge

Although the substrate is prioritized during implementation planning, the final external product form must still be:

- CLI for invocation,
- SKILL.md for usage contract,
- references for workflow guidance.

### 5.3 Thin CLI, local data plane

The CLI is a **control plane**, not a large data return plane.

Default CLI outputs should be lightweight:

- status,
- run id,
- target context,
- coverage summary,
- short explanation,
- refs / paths / handles.

Large and complex datasets remain persisted locally in artifacts.

### 5.4 Light governance, not a heavy rule engine

This system should freeze:

- hard scope boundaries,
- minimal contracts,
- honesty discipline,
- stable runtime roles.

It should **not** build a large deterministic applicability engine for every `market × asset_type × dimension` combination.

LLM judgment is allowed inside light guardrails.

### 5.5 Honesty-first output discipline

P1 allows incompleteness, but not ambiguity.

The system may return gaps, inapplicability, or failures, but it must classify them clearly.

### 5.6 From-scratch runtime baseline

P1 defaults to **fresh execution from zero** on each run.

No reuse/freshness/incremental-build complexity is required in this phase.

## 6. Scope

### 6.1 Market scope

P1 primary market scope is:

- **A-share**
- **Hong Kong market**

This is the only primary market scope for this spec.

### 6.2 Target scope

P1 supports arbitrary targets within the supported A/H families.

The primary target asset families are:

- `equity`
- `index`
- `ETF`

`convertible_bond` is **not** a full first-class target family in P1 runtime design. It is included primarily through **D15 linkage semantics** as context for supported stock targets.

### 6.3 Resource boundary

P1 assumes:

- **free / public-first** primary routes,
- default preference for routes that have already been validated as free/public-usable in prior research,
- no default dependence on paid service accounts or terminal licensing for the mainline A/H path.

Fallbacks may exist, but they must be explicit and must not silently redefine the primary design intent.

## 7. Full Dimension Vocabulary

The full design vocabulary remains **D1~D17**.

This spec does **not** reduce the project to a partial subset by pretending unsupported dimensions do not exist.

Instead, the system design must preserve full D1~D17 awareness while freezing a **P1 delivery baseline** for each dimension so implementation planning cannot drift into two incompatible interpretations.

Dimension groups for implementation thinking:

### 7.1 Structured data-first dimensions

These are primarily structured-output substrate dimensions:

- D1 quote / snapshot
- D2 history / intraday windows
- D3 fundamentals / issuer info
- D4 valuation / financial ratios
- D5 industry / board / concept / peer context
- D6 fund flow
- D7 market-structure-style data
- D8 market heat / sentiment proxies
- D12 event / rule metadata
- D14 internal benchmark / market breadth
- D15 convertible linkage context
- D17 global regime / factor board

### 7.2 Digest-first dimensions

These are primarily digest + evidence-ref dimensions:

- D9 news / announcements / events
- D10 research / rating / forecast digest
- D11 sentiment digest
- D16 external macro / geopolitical / policy context

### 7.3 Conditional / specialized dimensions

- D13 commodity-special remains part of the global design vocabulary, but it is **not** a P1 front-line A/H product priority.
- D15 is conditional by definition and must never be misrepresented as universally applicable.

### 7.4 P1 delivery matrix

For planning purposes, every dimension in P1 must be classified as exactly one of the following:

- `must_implement`: P1 must build a real runtime path and artifact contract for semantically applicable supported targets. A concrete run may still return an honest state such as `source_gap` or `runtime_failed`, but the dimension itself is not deferred.
- `conditional_must_implement`: P1 must build the runtime path and artifact contract, but only targets with matching business semantics should invoke it. Non-matching targets should return `not_applicable`, not silent omission.
- `deferred_runtime`: the dimension remains in the full design vocabulary, but P1 does not require a mandatory runtime builder for it.

| Dimension | P1 baseline | Planning note |
|---|---|---|
| D1 | `must_implement` | core quote/snapshot baseline |
| D2 | `must_implement` | core history/time-window baseline |
| D3 | `must_implement` | issuer-style baseline for supported equity targets |
| D4 | `must_implement` | valuation/ratio baseline where semantics exist |
| D5 | `must_implement` | board/sector/concept context baseline |
| D6 | `must_implement` | fund-flow baseline for supported A/H routes |
| D7 | `conditional_must_implement` | strongly A-share-shaped; non-matching targets must return `not_applicable` or explicit gap |
| D8 | `must_implement` | market heat / sentiment proxy baseline |
| D9 | `must_implement` | digest-first news/event baseline |
| D10 | `must_implement` | digest-first research/rating baseline |
| D11 | `must_implement` | digest-first sentiment baseline |
| D12 | `must_implement` | event/rule metadata baseline |
| D13 | `deferred_runtime` | keep contract slot in the vocabulary, but no mandatory P1 runtime builder |
| D14 | `must_implement` | target-market benchmark/breadth baseline |
| D15 | `conditional_must_implement` | only meaningful where convertible linkage semantics exist |
| D16 | `must_implement` | external macro / policy context baseline |
| D17 | `must_implement` | global regime / factor board baseline |

This matrix is the planning truth source for scope interpretation:

- P1 is **not** “implement every dimension richly for every target.”
- P1 is also **not** “build only a shell and leave dimensions unspecified.”
- P1 **does** require a frozen per-dimension delivery baseline plus honest runtime state handling.

### 7.5 P1 target-family × dimension applicability matrix

To prevent planner drift, P1 also freezes a compact applicability matrix for the representative supported target classes.

Legend:

- `A` = artifact expected in P1 for this target class
- `C` = conditional artifact expected; if the predicate is not met, return `not_applicable`
- `G` = semantically meaningful, but market/source-dependent; builder exists and may return artifact or honest `source_gap`
- `N` = `not_applicable` by default in P1
- `D` = deferred runtime in P1

| Target class \ Dimension | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | D11 | D12 | D13 | D14 | D15 | D16 | D17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A-share equity | A | A | A | A | A | A | A | A | A | A | A | A | D | A | C | A | A |
| Hong Kong equity | A | A | A | A | A | G | N | A | A | G | A | A | D | A | N | A | A |
| Index | A | A | N | G | A | N | N | A | A | N | A | A | D | A | N | A | A |
| ETF | A | A | A | G | A | A | G | A | A | G | A | A | D | A | N | A | A |

Applicability notes:

- For `ETF`, D3 means fund/manager/product-basics style artifacts rather than corporate issuer fundamentals.
- For `Index`, D4 is allowed to use index-level aggregate or proxy valuation semantics where the public route supports it; otherwise return honest `source_gap`, not `not_applicable`.
- For `Hong Kong equity`, D6 and D10 are frozen as `G`, not `N`: they remain part of P1 runtime intent, but the planner must budget for source-availability uncertainty.
- For `ETF`, D7 is `G`: the planner must provide a runtime path where exchange/product semantics support market-structure-style output, but may return honest gap where the free/public route is weak.
- For D15, only A-share equities with actual convertible-linkage semantics should produce artifacts; unsupported targets must return `not_applicable`.
- If inherited v2 documents contain broader semantic discussion, this Section 7.5 matrix is the authoritative P1 planning surface when conflicts arise.

## 8. Layered Architecture

P1 is organized into three layers.

### 8.1 Layer A — Substrate / local truth layer

This layer owns:

- target normalization,
- canonical identity resolution,
- source routing,
- provider adapters,
- dimension builders,
- artifact persistence,
- evidence storage,
- run-level indexing.

This is the actual engineering core of P1.

### 8.2 Layer B — Thin CLI facade

This layer owns:

- orchestration,
- status lookup,
- artifact location,
- lightweight reads,
- explanations for gaps/fallbacks.

This layer must not become a full data warehouse interface.

### 8.3 Layer C — Agent-facing skill guidance

This layer owns:

- when to invoke the CLI,
- which command family to use,
- how to interpret lightweight outputs,
- when to drill down into local artifacts,
- how to explain unsupported or missing cases.

## 9. Substrate Design (Greenfield Build Target)

Because the project is not already implemented, P1 must explicitly build the substrate concepts that earlier documents described.

### 9.1 Required shared assets

P1 substrate must create the following shared/runtime artifact concepts:

- `shared_canonical_identity_registry`
- `request`
- `artifact_index`
- `shared_snapshot`
- `dimensions/*`
- `rule_packet` contract reservation, including a stable downstream handoff shape and an addressable output location when such a packet is requested

These names may evolve slightly if implementation ergonomics require it, but their **roles** must exist.

### 9.2 Artifact roles

#### `shared_canonical_identity_registry`

Role:

- single truth source for normalized target identity,
- stable join key source,
- provider-symbol indirection boundary.

#### `request`

Role:

- defines what this run is trying to build,
- captures target, intent, time window, and runtime options.

#### `artifact_index`

Role:

- discovery layer for what artifacts were produced,
- machine-readable run manifest,
- bridge between CLI locate/read and actual local files.

#### `shared_snapshot`

Role:

- compressed shared analysis view for downstream packet/build steps,
- not a giant warehouse dump,
- should privilege concise, high-value, cross-dimension context.

#### `dimensions/*`

Role:

- dimension-level canonical artifacts,
- either structured JSON-first or digest-first depending on dimension semantics.

#### `rule_packet`

Role:

- reserved downstream handoff unit for a specific consumer or master,
- may be generated on demand when a downstream consumer actually requests packetized output,
- is **not** a mandatory always-generated artifact for the earliest P1 mainline acceptance path,
- should remain compatible with downstream consumption needs,
- should not dominate the entire architecture.

### 9.3 Shared-asset boundary discipline

The existence of these objects is not enough; their boundary semantics must also remain frozen.

#### `shared_canonical_identity_registry` boundary

- It is a **run-external shared truth source**, not a per-run scratch artifact.
- Writing responsibility belongs to identity-resolution / adapter-onboarding paths.
- Dimension builders, packet builders, CLI readers, and downstream consumers are default **readers**, not ad-hoc rewriters.
- Compatibility handles such as raw ticker/symbol text may appear in selected artifacts, but canonical routing/join semantics must remain anchored on canonical identity.

#### `request` boundary

- It is the fail-fast input definition for a run.
- Input handles such as ticker / alias are allowed, but route/join/build must resolve them to canonical identity before substantive artifact construction.
- The request object must not rely on silent top-level default filling that changes runtime semantics invisibly.

#### `artifact_index` boundary

- It is more than a file listing.
- It must preserve artifact-discovery, inclusion visibility, source / as-of visibility where relevant, and consumer-routing semantics for locate/read/packet planning.
- It is the orchestration/discovery index around artifacts, not a replacement for the artifacts themselves.

#### `shared_snapshot` boundary

- It remains a shared analysis view assembled from run outputs.
- It must not collapse into a path-only empty manifest.
- It must not become a warehouse dump either; it should hold concise, high-value summaries plus refs needed by downstream consumers.

### 9.4 Downstream handoff and read-boundary discipline

- `rule_packet` remains the direct downstream handoff shape when packetized output is requested.
- `artifact_index` is a discovery/orchestration index, **not** the default direct analysis input for downstream children.
- `shared_snapshot` is a shared analysis view, **not** a free-browse substitute for the entire `dimensions/*` tree.
- Packet builders may read `shared_snapshot` plus selected dimension artifacts in order to cut downstream packets.
- Downstream readers must not freely scan `dimensions/*`; raw artifact access should flow through explicit allowlisted refs equivalent to `input_refs.artifacts` semantics.

### 9.5 Artifact truth rule

Artifacts are the **data plane** and the local source of truth.

The CLI and skill are consumers / orchestrators around this truth plane.

### 9.6 Shape flexibility rule

The previous v2 documents were not designed from a CLI+skill-first implementation shape.

Therefore:

- semantic continuity matters,
- exact folder/file shape does **not** have sacred status,
- internal restructuring is explicitly allowed if it improves substrate clarity, CLI ergonomics, or skill usability.

## 10. Runtime Artifact Strategy

### 10.1 Canonical local persistence

Large and complex data must stay local.

This includes:

- structured dimension datasets,
- large JSON blocks,
- digest markdown,
- evidence caches,
- raw or semi-raw acquisition results where needed.

### 10.2 CLI should not print full artifacts by default

The CLI should not dump:

- full large JSON files,
- long news bodies,
- large research payloads,
- complete multi-dimension bundles.

The correct default behavior is:

- persist locally,
- return lightweight control-plane outputs,
- expose refs/paths/handles for deeper follow-up.

### 10.3 Dimension output modes

P1 should support at least two substrate artifact patterns:

#### structured-first

For dimensions like D1/D2/D3/D4/D5/D6/D7/D8/D12/D14/D15/D17.

Each canonical structured artifact must preserve a minimum metadata reserve so runtime outputs remain explainable and auditable. At minimum this reserve should keep:

- stable artifact identity / ref,
- run / target / dimension traceability,
- time-range or as-of context where meaningful,
- `coverage_status`,
- source visibility,
- missing-cause or uncertainty flags where relevant.

#### digest-first + sidecar index

For dimensions like D9/D10/D11/D16.

The digest is what humans/LLMs read first.
The sidecar index is what the system uses for references and structured lookup.

The sidecar is not decorative. It must preserve, at minimum:

- back-linking from sidecar entries into the human-readable digest (for example `md_anchor` or equivalent),
- `coverage_status`,
- source visibility,
- a structured `derived_metrics` reserve,
- uncertainty/state-cause fields needed by `locate` / `read` / `explain`.

### 10.4 D16 / D17 planning baseline reserve

P1 must keep the following D16 / D17 planning semantics explicit.

#### D16 baseline

- Standard runtime form remains **main digest + sidecar index**, not a free-form macro essay.
- The sidecar should preserve structured impact/explainability slices such as `impact_channels`, `affected_markets`, and derived urgency / risk-bias style fields where derivable.
- When a field cannot yet be derived cleanly, the artifact should preserve that as uncertainty or unresolved status rather than silently omitting the slot.

#### D17 baseline

- D17 remains a structured **global regime / factor board**, not a loose context appendix.
- The planning baseline retains eight core blocks: `equity_indices`, `index_futures`, `volatility`, `fx`, `rates`, `commodities`, `etf_flows`, `relative_value_factors`.
- Bridge-index semantics remain explicit inside `equity_indices`; D17 must not collapse back into a duplicate D14 market-internal board.
- `relative_value_factors` remain a local-derived responsibility, not an optional leftover if raw providers are inconvenient.

#### D16 / D17 governance reserve

- Unresolved items must be governed through explicit activation-policy semantics rather than silent omission.
- Exact file names may evolve, but the planning surface should preserve the semantics represented by provider-priority and provider-health support assets.
- These governance/support assets do **not** need to dominate the earliest CLI happy path, but they remain valid implementation-planning inputs.

## 11. CLI Design

### 11.1 CLI purpose

The CLI exists to make the substrate operable and navigable.

Its job is not to replace artifacts, and not to produce giant terminal payloads.

### 11.2 Minimum command families

P1 freezes the following command semantics:

- `resolve`
- `run`
- `status`
- `locate`
- `read`
- `explain`

Exact command-line syntax may still be refined in implementation planning, but these semantic families must exist.

### 11.3 Command-family semantics

#### `resolve`

Purpose:

- normalize arbitrary A/H target input,
- determine market and supported target family,
- surface ambiguity if present.

#### `run`

Purpose:

- trigger from-scratch build/acquisition for a target and requested runtime scope.

#### `status`

Purpose:

- show run state,
- show produced coverage summary,
- expose what is available vs unavailable.

#### `locate`

Purpose:

- map target / dimension / run context to local artifact references and paths.

#### `read`

Purpose:

- return lightweight slices or concise previews from local artifacts,
- not full bulk dumps.

#### `explain`

Purpose:

- explain not-applicable / gap / fallback / failure conditions,
- clarify why a dimension or route behaved as it did.

### 11.4 Lightweight output contract

Default CLI outputs should be compact and stable.

A typical response object should include only what the control plane needs, such as:

- action
- ok / status
- target_context
- run_id
- artifact_refs / paths
- coverage summary
- short explanation

Not full datasets.

## 12. Skill Design

### 12.1 Skill purpose

The skill exists to teach the agent how to use the CLI and local artifacts.

It should not try to document the entire internal filesystem.

### 12.2 Skill responsibilities

The skill should teach:

- when this project skill is the right tool,
- what target families are supported,
- what the main command families do,
- what is returned directly versus what stays local,
- when to call `locate`, `read`, or `explain`,
- how to interpret honesty-state outputs.

### 12.3 References package

The references package should include:

- common workflows,
- examples by target type,
- artifact interpretation notes,
- known limitations,
- troubleshooting guidance.

## 13. From-Scratch Runtime Flow

P1 defaults to a simple runtime flow.

### 13.1 Default path

`agent intent -> skill chooses command family -> CLI triggers from-scratch build/read action -> artifacts persist locally -> CLI returns lightweight result -> skill optionally performs drill-down`

### 13.2 Standard build order

The product-level flow above must still map to a substrate build order that implementation planning can rely on.

A standard run should be understood as:

1. capture a fail-fast `request`,
2. resolve input handles to canonical identity via the shared identity layer,
3. route providers and build the applicable dimension artifacts,
4. write/update `artifact_index` with artifact, coverage, and source visibility semantics,
5. assemble `shared_snapshot` from the high-value cross-dimension outputs,
6. optionally build `rule_packet` when a downstream consumer explicitly requests packetized handoff,
7. return lightweight CLI results and support drill-down through `locate` / `read` / `explain`.

This is a runtime-stage discipline, not a demand for heavyweight orchestration.

### 13.3 No reuse optimization in P1

P1 does **not** require:

- freshness checks,
- reuse checks,
- incremental rebuild planning,
- cache orchestration,
- smart latest-artifact reuse.

These are later-phase enhancements.

## 14. Honesty, States, and Fallbacks

### 14.1 Required runtime states

P1 must support explicit, distinguishable states such as:

- `available`
- `not_applicable`
- `source_gap`
- `runtime_failed`
- `requirement_gap`

The implementation may retain additional lower-level internal statuses, but these user-meaningful states must remain clearly expressible.

### 14.2 No fake partial-success blur

The system must never hide the real situation behind vague “partial” language.

If something is missing, the runtime should tell whether:

- it does not apply,
- the primary free/public route cannot provide it,
- the runtime failed,
- the requirement has not yet been sufficiently specified.

### 14.3 Fallback discipline

Fallbacks are allowed, but only when they are explicit.

If a fallback route is used, the system must be able to explain:

- what fallback was used,
- why the primary route was not used,
- what limitation the fallback introduces.

### 14.4 State discipline must follow the delivery matrix

The honesty-state model must be interpreted together with the P1 delivery matrix from Section 7.4:

- for `must_implement` dimensions, the runtime path and artifact contract must exist for semantically applicable supported targets, even if a particular execution returns `source_gap` or `runtime_failed`;
- for `conditional_must_implement` dimensions, the runtime must explicitly classify non-matching targets as `not_applicable` instead of silently omitting the dimension;
- for `deferred_runtime` dimensions, P1 may explain that the runtime builder is intentionally deferred rather than pretending the dimension is merely missing.

### 14.5 `requirement_gap` discipline

`requirement_gap` is allowed only for cases where the planning contract has genuinely not been frozen enough to implement responsibly.

It must **not** become a lazy substitute for:

- `not_applicable`,
- `source_gap`,
- `runtime_failed`, or
- explicitly deferred runtime scope.

Once the delivery matrix, applicability matrix, and D16/D17 baseline reserves define expected behavior, the default implementation should prefer those concrete states over falling back to `requirement_gap`.

## 15. Minimal Formal Contracts

P1 should freeze boundaries, not every internal shape.

### 15.1 Skill -> CLI contract

Stable semantic inputs:

- target identity or alias,
- requested action family,
- optional dimension / run / read-depth hints.

Stable semantic outputs:

- action status,
- target context,
- run id or equivalent reference,
- artifact refs/paths/handles,
- coverage and issue summary,
- short explanation.

### 15.2 CLI -> artifact contract

Artifacts must support at least:

1. target/run/dimension traceability,
2. a minimum metadata reserve that keeps stable artifact identity/ref, coverage status, and source/as-of visibility where meaningful,
3. stable locating by CLI,
4. ability to preserve why a dimension is available/gap/failed/inapplicable,
5. uncertainty / missing-cause retention where relevant,
6. for digest-first dimensions, a structured back-link from sidecar entries into the human-readable digest plus a retained `derived_metrics` reserve.

### 15.3 Shape evolution is allowed

As long as these semantic contracts hold, the internal artifact tree may be reorganized.

## 16. Explicit Non-Goals

P1 explicitly does **not** aim to deliver:

- primary-market support beyond A-share and Hong Kong,
- a universal all-asset abstraction engine,
- heavy reuse/cache/incremental orchestration,
- giant stdout payloads from the CLI,
- a heavy rule-engine architecture,
- absolute preservation of previous v2 file shapes,
- a complete end-to-end investment conclusion engine replacing downstream analysis agents.

## 17. Success Criteria

P1 is considered successful when all of the following are true.

### 17.1 Product form success

The project has a recognizable agent-facing shape:

- CLI exists,
- `SKILL.md` exists,
- references exist.

### 17.2 Substrate success

The greenfield substrate foundations are actually built, not just described:

- shared identity layer with frozen write/read boundary,
- request/artifact-index/shared-snapshot concepts with lifecycle discipline,
- dimension artifact generation with retained traceability / coverage / source semantics,
- downstream handoff/read boundary discipline,
- local persistence model,
- D16 main+sidecar baseline and D17 eight-block baseline preserved as implementation inputs.

### 17.3 Delivery-matrix success

Implementation planning and execution must follow the Section 7.4 delivery matrix:

- every `must_implement` dimension has a real runtime path and artifact contract in P1,
- every `conditional_must_implement` dimension has a real runtime path plus explicit `not_applicable` handling,
- every `deferred_runtime` dimension is clearly deferred rather than ambiguously “missing”.

### 17.4 Mainline flow success

The mainline flow is real:

`skill -> CLI -> local artifact`

from a from-scratch baseline.

The implementation also preserves the standard runtime order:

`request -> resolve -> build -> index -> snapshot -> [optional packet] -> locate/read/explain`

Mainline success in P1 does **not** require `rule_packet` to be generated by default for every run.

### 17.5 Representative-target acceptance matrix

To keep planning executable instead of abstract, P1 must prove the mainline on the following representative target classes.

For each row below:

- every `A` cell from Section 7.5 must produce a non-empty artifact,
- every `C` cell must produce either a non-empty artifact or explicit `not_applicable` with the matching predicate explained,
- every `G` cell must produce either a non-empty artifact or explicit `source_gap`,
- every `N` cell must return `not_applicable`,
- every `D` cell must be explained as intentionally deferred in P1 runtime.

| Representative target class | Minimum proof obligation |
|---|---|
| A-share equity | `resolve -> run -> status -> locate -> read` works end-to-end; D1/D2/D3/D4/D5/D6/D7/D8/D9/D10/D11/D12/D14/D16/D17 are `A`; D15 is `C`; D13 is `D` |
| Hong Kong equity | `resolve -> run -> status -> locate -> read` works end-to-end; D1/D2/D3/D4/D5/D8/D9/D11/D12/D14/D16/D17 are `A`; D6/D10 are `G`; D7/D15 are `N`; D13 is `D` |
| Index | `resolve -> run -> status -> locate -> read` works end-to-end; D1/D2/D5/D8/D9/D11/D12/D14/D16/D17 are `A`; D4 is `G`; D3/D6/D7/D10/D15 are `N`; D13 is `D` |
| ETF | `resolve -> run -> status -> locate -> read` works end-to-end; D1/D2/D3/D5/D6/D8/D9/D11/D12/D14/D16/D17 are `A`; D4/D7/D10 are `G`; D15 is `N`; D13 is `D` |

### 17.6 Scope-discipline success

The implementation keeps:

- A/H primary scope,
- thin CLI behavior,
- local artifact truth ownership,
- honesty-first state reporting.

### 17.7 Evolution success

The implementation remains extensible:

- the substrate can be reorganized later,
- the CLI surface is not prematurely over-expanded,
- future reuse/cache extensions remain possible,
- future market expansion remains possible without redoing the whole foundation.

## 18. Recommended Spec Structure for Implementation Planning

Because the substrate matters more than the CLI/skill in this phase, implementation planning should follow this order:

1. substrate foundations,
2. artifact runtime and dimension builders,
3. lightweight CLI facade,
4. `SKILL.md` and references.

This ordering is intentional.

It reflects the project reality that the actual substrate has not yet been built.

## 19. Final Decision Statement

P1 is a **substrate-first, skill-backed, CLI-thin A/H data foundation**.

It must build the missing runtime substrate described by the earlier v2 design assets, while reshaping that foundation into an agent-usable product surface.

The substrate holds the truth.
The CLI orchestrates and locates.
The skill teaches the agent how to use both.
