# 2026-05-03 runtime rebuild PRD / SPEC source audit

- Worktree: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Audit authority inputs:
  1. `docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
  2. `docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
- Audit method: **source-first audit**
- Audit stance: **source code is the truth source for this report**; checked-in test artifacts / final-audit artifacts are treated as evidence to inspect, not as authority that can override contradictory source reality.
- Revision note: **updated after independent architect source review**
- Verdict: **FAIL**

---

## Executive summary

This repository has completed a substantial amount of **surface-level rebuild work**:

- a 17-dimension registry authority surface exists;
- dimension-result contracts exist;
- live-wave dimensions `D1 / D2 / D7 / D10 / D12 / D16 / D17` are labeled as migrated in registry / artifacts;
- audit and exception artifacts are present and internally consistent.

However, after direct source inspection with `cx`, the runtime rebuild still **fails the substantive PRD / SPEC bar**.

The core problem is:

> the project has created a dimension-owned surface, but the old runtime monoliths still retain too much real execution authority.

More concretely:

1. `src/finance_data_collector/runtime/live_fetch.py` is **not** merely a dead legacy shell or a thin compatibility facade; it still holds a large amount of real provider-route, fallback, normalization, governance, and fetch semantics.
2. `src/finance_data_collector/runtime/orchestrator.py` is **not** a thin router/coordinator; it still performs dimension-specific fetch wiring and payload/argument assembly across multiple dimensions.
3. The resulting state is therefore not true dimension-owned runtime execution. It is closer to **surface migration without full authority migration**.

Accordingly, the repository does **not** yet satisfy the real meaning of the 2026-05-01 PRD/SPEC, even if some checked-in audits/tests currently self-report “closure with exceptions”.

---

## Audit scope

This audit judges whether the current repository state has reached the 2026-05-01 runtime rebuild PRD/SPEC requirements, with emphasis on:

- whether runtime truth is actually dimension-owned;
- whether orchestrator has become thin enough;
- whether `live_fetch.py` has ceased to be the hidden execution truth center;
- whether the final ownership path is actually canonical rather than cosmetically re-labeled.

This audit is **not** a generic product-quality review, and it does **not** primarily judge by:

- checked-in parity artifacts,
- checked-in final-audit JSON,
- or green tests alone.

Those are supporting evidence only.

---

## Evidence executed

### Environment / path sanity
- `./scripts/doctor`
- Result: worktree / venv / import guard passed; audit observations below refer to the correct worktree.

### Test evidence (supporting, not authoritative)
- `./scripts/test tests/dimensions/test_registry_authority_surface.py tests/runtime/test_runtime_rebuild_final_audit.py tests/runtime/test_runtime_test_topology_freeze.py tests/runtime/test_orchestrator.py::test_orchestrator_uses_dimension_owned_d1_fetch_entrypoint tests/runtime/test_orchestrator.py::test_run_collection_preserves_d17_sync_deferred_etf_truth_through_artifact_and_packet tests/runtime/test_orchestrator.py::test_enrich_run_refreshes_d16_d17_and_downstream_handoffs tests/runtime/test_orchestrator.py::test_enrich_run_backfills_legacy_runtime_profile_history -q`
- Result: `17 passed`

### Source-navigation evidence (authoritative for this report)
The following source-level inspections were executed with `cx`:

- `cx overview src/finance_data_collector/runtime --full`
- `cx overview src/finance_data_collector/dimensions --full`
- `cx overview src/finance_data_collector/runtime/orchestrator.py`
- `cx overview src/finance_data_collector/runtime/live_fetch.py`
- `cx definition --name _build_dimension_records --from src/finance_data_collector/runtime/orchestrator.py`
- `cx definition --name fetch_d1_runtime_payload --from src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- `cx definition --name fetch_d1_runtime_payload --from src/finance_data_collector/runtime/live_fetch.py`
- `cx definition --name fetch_a_share_d7_runtime_payload --from src/finance_data_collector/dimensions/d7_market_structure.py`
- `cx definition --name fetch_a_share_d12_runtime_payload --from src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- `cx definition --name fetch_d17_global_core --from src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- `cx references --name fetch_d1_runtime_payload --unique`
- `cx references --name build_d1 --unique`

### Direct file-context reads used to confirm cx findings
- `src/finance_data_collector/runtime/orchestrator.py` around `_build_dimension_records`

### Independent architect review incorporated in this revision
An independent architect source review was requested after the initial audit to reduce the chance of reviewer drift.
That review:
- re-read the same PRD / SPEC;
- re-inspected `runtime/live_fetch.py` and `runtime/orchestrator.py` directly from source;
- re-traced at least `D1 / D7 / D12 / D17` through the live-wave call chain;
- reached the same top-level verdict: **FAIL**.

The architect review also sharpened two points that are now treated as part of this unified truth-source report:

1. **`registry.py` is currently closer to an audit/description surface than a runtime execution authority surface.**
   The registry exists, but the runtime hot path is not yet driven by registry-dispatched owner resolution.
2. **Calling the remaining `runtime/live_fetch.py` surface a “bounded compatibility shim” is too soft for the actual code state.**
   Some public `fetch_*` symbols are forwarders, but the dimension modules immediately depend back on the same file's core fetch/governance/normalization logic, so the old monolith still retains substantive authority.

---

## PRD / SPEC requirement judgment

## 1. Requirements judged as substantially met

### 1.1 17-dimension authority surface exists
The repository does expose a formal registry surface for all 17 dimensions.
However, after architect re-review, this report distinguishes between:
- **registry presence** as a positive audit surface, and
- **registry-driven runtime authority** as a stricter execution criterion that is not yet met.

Evidence:
- `src/finance_data_collector/dimensions/registry.py`
- registry includes `D1 ... D17`
- explicit execution classifications (`LIVE`, `STUB`, `NOT_APPLICABLE`) exist

Judgment:
- **PASS** for registry existence / enumerability.

### 1.2 Dimension-result contract surface exists
The repository defines an explicit dimension result envelope.

Evidence:
- `src/finance_data_collector/dimensions/contracts.py`
- includes `dimension`, `status`, `output_artifact`, `output_schema_version`, `reason_code` / `reason_details`, `provider_trace` or declared absence

Judgment:
- **PASS** for contract-surface existence.

### 1.3 Non-live dimensions are not left as invisible future debt
Non-live dimensions now have formal registration slots and callable builders.

Evidence:
- `dimensions/registry.py`
- `dimensions/d3_...` through `d15_...` modules
- `d13_commodity_special.py` explicitly returns `not_applicable`

Judgment:
- **PASS** for substrate slot presence.

---

## 2. Requirements judged as not met in substance

## 2.1 SPEC R-004 is not truly met: dimensions do not own the full execution chain
SPEC R-004 requires each dimension runtime module to own the full chain:
- acquisition/fetch responsibility
- truth assembly responsibility
- output/schema responsibility

### Source reality
Dimension modules do own part of the build/output surface, but the fetch/acquisition side is still heavily dependent on `runtime/live_fetch.py` internals.

#### D1 evidence
`dimensions/d1_quote_snapshot.py::fetch_d1_runtime_payload` is not an independent dimension-owned fetch implementation. It imports `finance_data_collector.runtime.live_fetch as runtime_live_fetch` and directly depends on:

- `_attempt`
- `_fetch_akshare_bid_ask_snapshot`
- `_fetch_cn_a_halt_rows`
- `_fetch_eastmoney_quote`
- `_fetch_tencent_quote`
- `_akshare_quote_payload`
- `_eastmoney_quote_payload`
- `_tencent_quote_payload`
- `_trading_status_payload`
- multiple `_clean_* / _to_float / _price_scale / _quote_has_truth` helpers

This means D1 fetch authority is still materially provided by `runtime/live_fetch.py`.

#### D7 evidence
`dimensions/d7_market_structure.py::fetch_a_share_d7_runtime_payload` still depends on `runtime_live_fetch` for:

- `_attempt`
- `_fetch_a_share_northbound`
- `_fetch_a_share_margin`
- `_fetch_a_share_dragon_tiger`
- `_fetch_a_share_shareholder_changes`
- `_fetch_a_share_pledge`
- `_fetch_a_share_top10_shareholders`
- `_fetch_a_share_restricted_unlock_calendar`
- `_to_float`

This is still a live-fetch-centered implementation, just called from a dimension module wrapper.

#### D12 evidence
`dimensions/d12_event_rule_metadata.py::fetch_a_share_d12_runtime_payload` still depends on `runtime_live_fetch` for:

- `_attempt`
- `_fetch_a_share_actions`
- `_fetch_a_share_earnings_calendar`
- `_fetch_a_share_notice_corporate_actions_bundle`
- `_fetch_a_share_share_unlocks_bundle`
- `_fetch_a_share_trading_rules_bundle`
- `ProviderAttemptOutcome`

Again, the owner surface moved, but the real route/execution semantics still live in old runtime helpers.

#### D17 evidence
`dimensions/d17_global_regime_factor_board.py::fetch_d17_global_core` still depends on:

- `_attempt`
- `_fetch_yfinance_bundle`
- `_fetch_fred_bundle`
- `_fetch_akshare_bundle`
- `_not_attempted_public_attempt`
- `_merge_equity_indices`
- `_merge_volatility_blocks`
- `_derive_global_metrics`
- `_global_input_providers`
- `_provider_id`

This is a direct contradiction of the intended “dimension-owned full execution chain” interpretation.

### Judgment
- **FAIL**

### Why it matters
This is not a style nit. It means runtime authority was not truly migrated; it was only given a new entry surface.

---

## 2.2 SPEC R-005 is not met: orchestrator still owns dimension-specific assembly truth
SPEC R-005 requires orchestrator to remain a router/coordinator only.
It may not own dimension-specific business truth or dimension payload assembly.

### Source reality
`runtime/orchestrator.py::_build_dimension_records` still contains a large, dimension-aware branch tree.

Observed behavior from source:
- directly decides `should_build("D1") / ... / should_build("D17")`
- directly invokes dimension-specific fetch paths for live dimensions
- constructs dimension-specific kwargs by hand
- knows field-level payload structure per dimension

Examples from `_build_dimension_records`:
- D1: assembles `quote`, `orderbook_lite`, `trading_status`, `meta`, `source_providers`
- D2: assembles `recent_bars`, `intraday_window`, `derived_metrics`, `source_providers`
- D7: assembles `northbound`, `southbound`, `margin`, `dragon_tiger`, `shareholder_changes`, `pledge`, `seat_or_structure_meta`, `derived_metrics`
- D10: assembles digest-specific `entries`, `source_breakdown`, `top_topics`, `linked_d9_event_ids`, `coverage_window`, `attempted_providers`, `uncertainty_flags`
- D12: assembles `actions`, `buybacks`, `share_unlocks`, `other_corporate_actions`, `earnings_calendar`, `trading_rules`, `derived_metrics`
- D16/D17 still have bespoke orchestration logic around representative payloads and enrich-related state

This is far beyond a thin registry-driven coordinator.

### Judgment
- **FAIL**

### Why it matters
The orchestrator still knows too much dimension internals. That is exactly the monolith regrowth / hidden-central-truth failure mode that the PRD/SPEC were trying to eliminate.

---

## 2.3 SPEC R-010 / AC-005 / AC-007 are not met in the substantive sense
These requirements collectively require:
- central monolithic runtime truth to be eliminated;
- no single runtime ownership file to remain the implicit truth center;
- final runtime state to have a single canonical ownership path.

### Surface claim
Checked-in audit artifacts claim the remaining `live_fetch.py` bridges are forwarder-only and therefore safe.

### Source reality
That statement is only partially true.

Yes, some public compatibility entrypoints in `runtime/live_fetch.py` are now forwarders.
But the file still contains hundreds of symbols and still acts as the real center for:

- provider route logic
- fetch governance / attempt behavior
- fallback semantics
- normalization helpers
- provider-family-specific payload shaping
- concurrency / route memory / coalescing behavior
- multiple dimension-specific source routines

So while some exported names became shims, the file remains the **practical authority reservoir** for multiple migrated dimensions.

This means:
- the old monolith has not been reduced to a truly thin shared helper layer;
- the system still depends on it as a business-meaningful execution center.

### Judgment
- **FAIL**

---

## 2.4 PRD G3 / G4 / G5 are not truly satisfied
### G3 — rebuild runtime architecture into clean module boundaries
Not satisfied in substance.
Boundary labels improved, but actual execution authority remains entangled.

### G4 — make the runtime AI-friendly
Not satisfied in the important sense.
An AI agent still needs to reason across:
- dimension module facade code,
- `runtime/live_fetch.py` helper internals,
- `runtime/orchestrator.py` assembly logic,
- and sometimes provider helper/state semantics.

This is still a cross-file, cross-layer cognitive knot.

### G5 — finish with a single canonical runtime path
Not satisfied in source reality.
The project has a **declared** canonical path, but not a fully **enforced / realized** one.

### Judgment
- **FAIL**

---

## Major architectural findings

## Finding A — The rebuild currently creates an ownership illusion
The repository now has:
- dimension registry ownership,
- dimension builders,
- cutover artifacts,
- compatibility forwarders.

But source inspection shows that much of the old runtime brain still lives in:
- `runtime/live_fetch.py`
- `runtime/orchestrator.py`

So the rebuild has, in effect, produced a state of:

> dimension-owned surface + old-runtime execution core

This is not the target architecture promised by the PRD/SPEC.

---

## Finding B — `live_fetch.py` still acts as a hidden shared business framework
The PRD/SPEC allowed a thin shared runtime layer.
The current `live_fetch.py` is not thin.

It still contains:
- dimension payload classes,
- provider-governance machinery,
- route memory/coalescing logic,
- many provider-specific routes,
- dimension-specific fetch/normalize helpers,
- global and A-share special-case logic.

This is not just reusable infrastructure. It is still business-loaded runtime execution territory.

---

## Finding C — `orchestrator.py` still acts as a cross-dimension assembly script
The current orchestrator is not just:
- registry read,
- owner invoke,
- artifact persist.

It still does a lot of:
- dimension selection logic,
- dimension payload unpacking,
- dimension-by-dimension assembly,
- execution-truth shaping,
- representative fallback wiring.

That means the orchestrator still contains real dimension knowledge, which the SPEC explicitly tried to forbid.

---

## What *has* been genuinely achieved
This audit is not claiming “nothing was done”.
Real progress exists:

1. the repo now has a formal registry / contract surface;
2. the dimension layer is materially more explicit than before;
3. some build/output truth has moved out of the monoliths;
4. compatibility shims are at least explicit instead of hidden;
5. the audit / artifact discipline is much stronger than before.

But these are not enough to claim PRD/SPEC closure.

---

## Final verdict matrix

| Area | Judgment | Reason |
|---|---|---|
| 17-dimension registry presence | PASS | Formal authority surface exists. |
| Dimension-result contract presence | PASS | Explicit envelope exists. |
| Non-live owner slots | PASS | Formal slots exist. |
| Live-wave dimensions fully migrated in substance | FAIL | Fetch/acquisition authority still materially resides in `runtime/live_fetch.py`. |
| Orchestrator thinness | FAIL | `orchestrator.py` still performs dimension-specific assembly. |
| Central truth retirement | FAIL | Old runtime files remain substantive authority centers, not merely inert shells. |
| Single canonical runtime ownership path | FAIL | Declared path exists, but practical authority is still split. |
| AI-friendly bounded runtime ownership | FAIL | Reasoning still crosses dimension facade + old runtime core + orchestrator glue. |

---

## Final verdict

**FAIL**

The current repository state should **not** be treated as having met the 2026-05-01 runtime rebuild PRD / SPEC.

The project has achieved a meaningful **surface refactor and audit formalization**, but it has **not yet completed real runtime authority migration**.

The most important truth for downstream implementation is:

> The old monoliths are still alive in substance.
> They are no longer the only visible API surface, but they still hold too much real execution power.

That is the core reason this audit fails.

---

## Required remediation direction for FullStackDev

The next repair pass should treat this document as the truth source and target the following outcomes:

### R1. Migrate real fetch authority into dimension-owned modules
Not just wrapper entrypoints.
Move actual route/fallback/normalization/business fetch semantics out of `runtime/live_fetch.py` for migrated live dimensions.

### R2. Reduce `runtime/live_fetch.py` to a genuinely thin shared layer
Allowed content should be limited to low-semantic reusable helpers.
Dimension-specific provider-route truth must leave this file.

### R3. Reduce `runtime/orchestrator.py` to a true router/coordinator
It must stop hand-assembling dimension-specific payload kwargs and stop knowing dimension field internals.

### R4. Re-audit with source-first standards
Future closure claims must not rely primarily on registry state, checked-in exception artifacts, or green topology tests if the source still contradicts the intended architecture.

---

## Instruction to downstream implementer

When this report is delivered with the 2026-05-01 PRD and SPEC, the downstream implementer should treat:

1. `docs/superpowers/prd/prd-2026-05-01-runtime-rebuild.md`
2. `docs/superpowers/specs/test-spec-2026-05-01-runtime-rebuild.md`
3. `docs/audit/2026-05-03-runtime-rebuild-prd-spec-source-audit.md`

as the authoritative triad for the next repair pass.

If current code, tests, artifacts, or exception inventories conflict with the architectural truth stated above, they should be repaired rather than used to dismiss the finding.
