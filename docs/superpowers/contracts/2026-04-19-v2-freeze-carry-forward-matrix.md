# V2 Freeze Carry-Forward Matrix

- Date: 2026-04-19
- Project: `finance-data-collector`
- Status: Active carry-forward matrix for A/H P1
- Purpose: record which v2 frozen semantics remain binding, where they now live, and how they must surface during implementation

## 1. How to read this matrix

This matrix exists so the v2 trilogy does not degrade into “historical reading material” once implementation begins.

Each row answers five questions:

1. what was previously frozen,
2. whether it remains active in A/H P1,
3. where its current authoritative home is,
4. how it must surface during implementation,
5. whether it should block plan / code / review if violated.

## 2. Precedence

When the same topic appears in multiple places, precedence is:

1. `docs/superpowers/specs/2026-04-19-finance-data-collector-ah-p1-design.md`
2. contract / annex documents under `docs/superpowers/contracts/`
3. implementation plan under `docs/superpowers/plans/`
4. code comments, ad hoc notes, or reviewer preference

The v2 trilogy remains the historical source material, but this matrix plus the contract pack is the active carry-forward layer for P1.

## 3. Carry-forward table

| Freeze item | v2 source | Active in P1? | Current authority destination | Must surface in implementation as | Severity if violated |
|---|---|---:|---|---|---|
| Shared canonical registry is a run-external shared truth source | PRD v2 §8.3; contract v2 §5.1 | Yes | main spec §9 + shared-runtime-objects-contract | runtime model + writer/reader boundary + tests | High |
| Internal join/routing uses `canonical_id`; ticker stays compatibility-only | PRD v2 §8.3; contract v2 §5.1/5.2/5.4/5.5 | Yes | main spec §9/13/15 + shared-runtime-objects-contract | resolver flow + packet/snapshot shape + tests | High |
| `request` is fail-fast input and must not rely on silent top-level defaults | contract v2 §5.2 | Yes | shared-runtime-objects-contract | model validation + CLI resolve/run path + tests | High |
| `artifact_index` is discovery/orchestration index, not child direct input | contract v2 §5.3; runtime read-boundary rules | Yes | main spec §9 + shared-runtime-objects-contract | artifact index model + downstream boundary tests | High |
| `artifact_index` must preserve artifact refs, coverage, sources, as-of, inclusion semantics | contract v2 §5.3 | Yes | shared-runtime-objects-contract + dimension-artifact-contract | index builder + locate/read behavior + tests | High |
| `shared_snapshot` is a shared analysis view, not empty manifest and not warehouse dump | contract v2 §5.4 | Yes | main spec §9 + shared-runtime-objects-contract | snapshot builder + snapshot tests | High |
| `rule_packet` is direct downstream handoff; child reads packet first | contract v2 §5.5; read-boundary rules | Yes | shared-runtime-objects-contract | packet builder + downstream integration tests | High |
| Raw artifact access for children must be allowlisted (`input_refs.artifacts` semantics) | contract v2 §5.5; read-boundary rules | Yes | main spec §9 + shared-runtime-objects-contract | packet refs + read-boundary tests | High |
| Structured artifacts need stable traceability / coverage / source / uncertainty semantics | contract v2 §4.4, §6 | Yes | main spec §10/15 + dimension-artifact-contract | schema/model layer + tests | High |
| Digest-first dimensions require sidecar back-link semantics (`md_anchor` equivalent) | contract v2 §7.2-7.5 | Yes | dimension-artifact-contract | sidecar builder + read/explain tests | High |
| `derived_metrics` block is reserved even when leaf values are null | contract v2 field-discipline sections | Yes | dimension-artifact-contract | schema defaults + serialization tests | Medium |
| `coverage_status` must be explicit and distinct from missing cause / uncertainty | contract v2 common envelope rules | Yes | dimension-artifact-contract | enums + explain/read behavior + tests | High |
| D15 must first judge applicability, then coverage; no mapping => `not_applicable` | contract v2 §6.1.1; PRD v2 risk/default handling | Yes | main spec §7/14 + dimension-artifact-contract | D15 builder logic + tests | High |
| D16 runtime form is `main digest + sidecar index` | PRD v2 §8.5; D16/D17 supplement; contract v2 §7.5 | Yes | main spec §10 + d16-d17-implementation-annex | D16 builder + artifact tests | High |
| D16 sidecar should preserve impact/explainability slices | contract v2 D16 sidecar fields | Yes | d16-d17-implementation-annex | sidecar fields + explain tests | Medium |
| D17 is a global regime / factor board, not D14 appendix | PRD v2 §2.4, §11; supplement §4 | Yes | main spec §7/10 + d16-d17-implementation-annex | D17 builder structure + tests | High |
| D17 must retain eight core blocks | PRD v2 §11; supplement §4.2/4.4 | Yes | main spec §10 + d16-d17-implementation-annex | schema/model + representative-target tests | High |
| D17 `equity_indices` keeps explicit `target_market`; bridge indices remain in D17 | contract v2 §6.2; supplement §4.5 | Yes | d16-d17-implementation-annex | D17 schema + tests | High |
| D17 `relative_value_factors` are local-derived, not optional leftovers | supplement §4.3/4.4/5.8 | Yes | d16-d17-implementation-annex | derived-layer implementation + tests | High |
| D17 provider stack is explicit multi-source, not single-library fantasy | supplement §4.4/6/11.2 | Yes | d16-d17-implementation-annex + provider-governance-and-activation-policy | provider adapters + governance docs + tests | High |
| `exact DXY history` remains partial / unresolved in phase 1 | PRD v2 §10.2; supplement §8.1/9.4 | Yes | d16-d17-implementation-annex + provider-governance-and-activation-policy | runtime explain + provider state tests | Medium |
| `VIX` backup remains partial | PRD v2 §10.2; supplement §8.2/9.4 | Yes | d16-d17-implementation-annex + provider-governance-and-activation-policy | runtime explain + provider state tests | Medium |
| Jin10 ETF flows are technically viable but governance-gated | PRD v2 §10.2; supplement §5.7/8.3/9.4 | Yes | d16-d17-implementation-annex + provider-governance-and-activation-policy | provider gating logic + explain docs/tests | High |
| WTI / NatGas history should default partial or degraded, not falsely stable | PRD v2 §10.2; supplement §5.6/9.4 | Yes | provider-governance-and-activation-policy | provider activation defaults + explain/tests | Medium |
| Provider roles must distinguish primary / backup / enhancement / research-only / gated | supplement §4.3/6; PRD v2 provider tables | Yes | provider-governance-and-activation-policy | adapter registry + docs/tests | High |

## 4. Operational rule

If an implementation task depends on any row above, the implementation plan must cite the relevant contract/annex explicitly.

If a reviewer finds code or a task plan that contradicts an active row above, that contradiction is not a style suggestion — it is a contract violation.

## 5. Migration-complete condition

This carry-forward effort is considered complete when:

- every `High` row has a live contract/annex home,
- the implementation plan cites those homes as binding inputs,
- the code/test plan contains explicit tasks to embody those rules,
- implementers are no longer expected to “go re-read v2 and infer intent”.
