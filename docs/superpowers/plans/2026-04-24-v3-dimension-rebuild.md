# V3 Dimension Rebuild Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild `finance-data-collector` around the V3 frozen dimension contract, remove fake-complete / polluted behavior, remove D11 from this cycle, and restore runtime outputs that are route-correct, real, fresh, and honest.

**Architecture:** Execute the work in six layers: Phase 0 audit, D11 removal, Phase 1 decontamination for the delete-and-rebuild group, one-dimension-at-a-time rebuild tasks, shared governance/runtime truth realignment, and final acceptance. All retained/rebuilt dimensions get dedicated ownership tests; all delete-and-rebuild dimensions must first prove their old surfaces are removed before new builders are accepted.

**Current cycle scope lock (binding):** Although V3 preserves a multi-market architecture, this rebuild cycle's **data acquisition implementation scope is A-share only**. HK / US / commodity target classes may remain in documentation, local governance matrices, canonical-id mappings, benchmark registries, applicability shells, and other non-fetching structural placeholders, but they are **not** acceptance targets for runtime data-fetch implementation in this cycle. No task in this plan may pull HK / US / commodity live-fetch lanes into acceptance unless that task explicitly overrides this rule with a written evidence packet.

**Tech Stack:** Python 3, pytest, existing `finance_data_collector` runtime/provider/model layers, V3 frozen docs, public-source provider integrations already present in the repo (`akshare`, Tencent/Eastmoney public routes, Jin10, FRED, yfinance, governance helpers), git.

## Execution law for this plan

This plan inherits one non-negotiable law:

> `docs/finance-data-collector-final-freeze-V3.md` is the only default truth for implementation and final acceptance.

Unless implementation produces explicit reviewable evidence that V3 is wrong or impossible on a specific point, workers must obey V3 exactly.

This plan must be executed defensively against the repository's known historical failure mode:

- fake data used to satisfy tests,
- placeholders used to fake completeness,
- fabricated libraries / routes / provider assumptions,
- spec language that is too vague to stop cheating,
- tests that validate broad shape but not real truth.

Therefore every major task below must be interpreted as requiring:

1. field-level truth,
2. route-level truth,
3. provenance honesty,
4. anti-fake acceptance,
5. evidence-backed deviation only.

"Route-level truth" here includes frozen library / module / function-chain truth whenever V3 already specifies them. Workers may not silently substitute ad-hoc scraping, guessed libraries, or easier unofficial paths just to obtain plausibly shaped data.

"Tests pass" is necessary but not sufficient.

## Where V3 schema detail must live

The V3 frozen document contains schema detail at different levels of granularity. This plan must not leave that detail floating outside execution assets.

Schema detail must be anchored in three places:

1. **V3 frozen design** remains the top authority for the final field matrix and semantics.
2. **Spec** must carry the implementation interpretation rules for schema ownership, artifact placement, route obedience, sidecar boundaries, and deviation rules.
3. **Plan** must translate schema truth into task-level execution gates so workers cannot satisfy a task with vague "dimension works" claims.

Concretely:

- broad repository-wide schema/contract laws belong in the spec,
- per-dimension execution obligations belong in the plan,
- if a dimension is digest-first, the plan must still name the sidecar/index/schema duties explicitly,
- if a dimension is JSON-main, the plan must still require field-family acceptance rather than only final artifact existence.

No worker may treat the detailed V3 schema as optional reading outside the implementation task itself.

---

## File Structure / Responsibility Map

### Audit outputs and acceptance governance
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Create/maintain within audit pack: per-dimension field-family acceptance gates tied back to V3 frozen schema

### Dimension modules
- Retained / rebuilt individually: `d7_market_structure.py`, `d10_research_digest.py`, `d12_event_rule_metadata.py`, `d16_external_context.py`, `d17_global_regime_factor_board.py`
- Delete-and-rebuild after decontamination: `d1_quote_snapshot.py`, `d2_price_window.py`, `d3_fundamentals.py`, `d4_valuation_ratios.py`, `d5_industry_board_concept.py`, `d6_fund_flow.py`, `d8_market_heat.py`, `d9_news_digest.py`, `d13_commodity_special.py`, `d14_index_benchmark.py`, `d15_convertible_linkage.py`
- Delete-only this cycle: `d11_sentiment_digest.py`
- Modify: `src/finance_data_collector/dimensions/__init__.py`

### Provider / runtime truth chain
- Modify: `src/finance_data_collector/providers/registry.py`
- Modify: `src/finance_data_collector/providers/governance.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/providers/jin10.py`
- Modify: `src/finance_data_collector/providers/global_regime.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `src/finance_data_collector/runtime/handoff.py`
- Modify: `src/finance_data_collector/runtime/shared_snapshot.py`
- Modify: `src/finance_data_collector/runtime/rule_packet.py`
- Modify: `src/finance_data_collector/runtime/readers.py`
- Modify: `src/finance_data_collector/cli.py`

### Models / contract surfaces
- Modify: `src/finance_data_collector/models/artifact_index.py`
- Modify: `src/finance_data_collector/models/shared_snapshot.py`
- Modify: `src/finance_data_collector/models/rule_packet.py`
- Modify: `src/finance_data_collector/models/common.py` (only if freshness helpers truly belong there)

### Test ownership map

Test files are disposable in this rebuild. If design and contract truth have changed substantially, tests should be rewritten boldly rather than preserved for continuity theater.

Delete grouped legacy files:
  - `tests/dimensions/test_d1_d4_structured_family.py`
  - `tests/dimensions/test_d5_d8_context_family.py`
  - `tests/dimensions/test_d9_d11_digest_family.py`
  - `tests/dimensions/test_d12_d15_metadata_family.py`
- One-dimension-one-file suites:
  - `tests/dimensions/test_d1_quote_snapshot.py`
  - `tests/dimensions/test_d2_price_window.py`
  - `tests/dimensions/test_d3_fundamentals.py`
  - `tests/dimensions/test_d4_valuation_ratios.py`
  - `tests/dimensions/test_d5_industry_board_concept.py`
  - `tests/dimensions/test_d6_fund_flow.py`
  - `tests/dimensions/test_d7_market_structure.py`
  - `tests/dimensions/test_d8_market_heat.py`
  - `tests/dimensions/test_d9_news_digest.py`
  - `tests/dimensions/test_d10_research_digest.py`
  - `tests/dimensions/test_d12_event_rule_metadata.py`
  - `tests/dimensions/test_d13_commodity_special.py`
  - `tests/dimensions/test_d14_index_benchmark.py`
  - `tests/dimensions/test_d15_convertible_linkage.py`
  - `tests/dimensions/test_d16_external_context.py`
  - `tests/dimensions/test_d17_global_regime_factor_board.py`
- Runtime/provider/model/e2e/cli suites to modify as listed below per task.

## Global execution discipline for every task

**Required frozen reading before touching code:**
- `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
- `docs/finance-data-collector-final-freeze-V3.md`
- the task-relevant rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md`, `docs/audit/2026-04-24-v3-deletion-matrix.md`, and `docs/audit/2026-04-24-v3-acceptance-checklist.md`

**Binding implementation rules for every task:**
- Treat V3 as the only default truth. Current code/tests are presumed wrong when they disagree with V3.
- Frozen routes are binding. Do **not** silently swap to neighboring route families, convenience wrappers, Tencent/Eastmoney substitutes, or heuristic-only local fallbacks.
- If a frozen route/field cannot be implemented, stop and produce an explicit evidence packet in audit/review artifacts. Do not improvise a “close enough” replacement in code.
- Use frozen field names and nesting exactly. A green suite that blesses drifted field names or drifted artifact shape does **not** count as success.
- Prove route truth, schema truth, freshness, and honest partial/missing behavior in tests. Do not treat payload plausibility or approximate shape as acceptance.
- Partial is acceptable only when expressed honestly. “Partial but acceptable” is not the same as “rebuild complete”.
- Delete polluted runtime/consumer compatibility when the task says delete-and-rebuild. Do not preserve legacy truth through helper backfills or compatibility reads unless the task explicitly requires it and the spec allows it.
- **Current-cycle market lock is binding:** runtime data-fetch implementation and acceptance in this cycle are scoped to **A-share only**. HK / US / commodity lanes may keep explicit local placeholders and governance shells, but must not be treated as current-cycle live-fetch acceptance targets unless the task text explicitly says otherwise.

---

### Task 1: Create the Phase 0 audit pack and fixed review template

**Files:**
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md` (only if cross-link needed)

**Required reading / binding context:**
- Spec sections 5, 6, 10, 11, 12
- V3 rows for all 17 dimensions
- The audit pack is not a template dump. It is the controller artifact that later tasks must rely on without guessing hidden spec constraints.

**This task must make explicit:**
- per-dimension route-proof slots,
- per-dimension freshness gates,
- per-dimension schema/field acceptance hooks,
- evidence-packet slots for any frozen requirement that later proves non-implementable.

- [ ] **Step 1: Write the failing documentation skeleton**
- [ ] **Step 2: Verify the template is still incomplete**

Run: `rg -n "TODO|TEMPLATE|freshness gate|route proof" docs/audit/2026-04-24-v3-*.md`

Expected: template markers exist.

- [ ] **Step 3: Fill the acceptance checklist first**
- [ ] **Step 4: Fill the Phase 0 summary template with all 17 dimensions**
- [ ] **Step 4A: For each dimension, define field-family acceptance gates instead of only dimension labels**
- [ ] **Step 4B: For each dimension, record anti-fake checks (placeholder / pseudo-live / fabricated route / undeclared local-derived)**
- [ ] **Step 5: Re-run the grep check**

Run: `rg -n "TODO|TEMPLATE" docs/audit/2026-04-24-v3-*.md`

Expected: no TODO/TEMPLATE markers remain.

- [ ] **Step 6: Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md
git commit -m "docs: add V3 rebuild audit pack"
```

### Task 2: Execute Phase 0 audit for retained-and-rebuild dimensions

**Files:**
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Read during execution: `docs/finance-data-collector-final-freeze-V3.md`
- Read during execution: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Read during execution: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Read during execution: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Read during execution: `src/finance_data_collector/dimensions/d16_external_context.py`
- Read during execution: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Read during execution: `src/finance_data_collector/runtime/live_fetch.py`
- Read during execution: `src/finance_data_collector/runtime/orchestrator.py`

**Required reading / binding context:**
- D7 / D10 / D12 / D16 / D17 rows and field matrices in V3
- The relevant retained-dimension responsibilities and acceptance criteria in spec sections 4.1, 7, 9, 11, 12

**Audit output must capture, per retained dimension:**
- exact frozen route family and approved fallback chain,
- exact frozen field families that must survive rebuild,
- which current helpers/tests are safe to retain and which are polluted,
- what later implementation must prove to count as route-correct / schema-correct / fresh / honest.

- [ ] **Step 1: Fill D7/D10/D12/D16/D17 retained-assets sections with code evidence**
- [ ] **Step 2: Record route proofs and freshness requirements for the retain group**
- [ ] **Step 3: Record field-family truth obligations for each retained dimension from V3 frozen schema**
- [ ] **Step 4: Mark polluted helpers/tests for deletion**
- [ ] **Step 5: Sanity-check coverage of all five retained dimensions**

Run: `rg -n "## D7|## D10|## D12|## D16|## D17" docs/audit/2026-04-24-v3-phase0-audit-summary.md`

Expected: one completed section per retained dimension.

- [ ] **Step 5: Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md
git commit -m "docs: audit retain-group dimensions for V3 rebuild"
```

### Task 3: Execute Phase 0 audit for delete-and-rebuild dimensions and D11 removal scope

**Files:**
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Read during execution: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Read during execution: `src/finance_data_collector/dimensions/d2_price_window.py`
- Read during execution: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Read during execution: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Read during execution: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Read during execution: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Read during execution: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Read during execution: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Read during execution: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Read during execution: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Read during execution: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Read during execution: `src/finance_data_collector/runtime/orchestrator.py`

**Required reading / binding context:**
- delete-and-rebuild rules in spec sections 4.2, 6, 8, 9, 10, 11
- D1/D2/D3/D4/D5/D6/D8/D9/D13/D14/D15 rows in V3 and the artifact contract docs

**This audit is not complete unless it records, per delete-group dimension:**
- the exact polluted surfaces to delete,
- the exact frozen route/field obligations the rebuild must later obey,
- the exact legacy runtime/consumer branches that must die with the old implementation,
- any present schema drift or route drift already visible before rebuild starts.

- [ ] **Step 1: Mark D1-D6/D8/D9/D13/D14/D15 for delete-and-rebuild and capture the exact polluted surfaces**
- [ ] **Step 2: Capture D11 deletion-only scope explicitly**
- [ ] **Step 3: Record D13’s current inline-scaffold gap**
- [ ] **Step 4: For each rebuild dimension, extract the V3 field-family obligations that future tasks must satisfy**
- [ ] **Step 5: Sanity-check D11 references before deletion starts**

Run: `rg -n "D11|build_d11|d11_" src/finance_data_collector tests`

Expected: a concrete inventory of D11 deletion targets captured in the audit docs.

- [ ] **Step 5: Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md
git commit -m "docs: audit rebuild-group and D11 deletion scope"
```

### Task 4: Delete D11 from the codebase and runtime vocabulary

**Files:**
- Delete: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/providers/registry.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `src/finance_data_collector/cli.py`
- Delete: `tests/dimensions/test_d9_d11_digest_family.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/cli/test_cli_smoke.py`
- Modify: `tests/e2e/test_representative_targets.py`

**Required reading / binding context:**
- spec sections 4.3, 6.1-6.3, 10, 11, 12
- the D11 entries in the audit pack

**Passing deletion here means:**
- D11 is gone from runnable code, route registry, runtime vocabulary, CLI messaging, and tests,
- there is no residual compatibility branch that still treats D11 as a live or latent dimension,
- later tasks do not need to guess whether D11 is still in scope.

- [ ] **Step 1: Write failing tests that prove D11 is still present**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL because the repository still exposes D11.

- [ ] **Step 3: Delete the D11 builder and remove all runtime wiring**
- [ ] **Step 4: Re-run the D11 grep inventory**

Run: `rg -n "D11|build_d11|d11_" src/finance_data_collector tests`

Expected: no functional D11 references remain.

- [ ] **Step 5: Re-run targeted tests**
- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/providers/registry.py src/finance_data_collector/runtime/explain.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py
git rm src/finance_data_collector/dimensions/d11_sentiment_digest.py tests/dimensions/test_d9_d11_digest_family.py
git commit -m "refactor: remove D11 from the V3 rebuild cycle"
```

### Task 5: Replace grouped dimension-family tests with one-dimension-one-file ownership suites

This task should be executed aggressively. Because the rebuild changes design truth, schema truth, route truth, and acceptance truth, preserving old tests is usually a liability rather than an asset.

**Files:**
- Delete: `tests/dimensions/test_d1_d4_structured_family.py`
- Delete: `tests/dimensions/test_d5_d8_context_family.py`
- Delete: `tests/dimensions/test_d12_d15_metadata_family.py`
- Create: all one-dimension files listed in the ownership map above

**Required reading / binding context:**
- spec section 9.2-9.3 and 11.7-11.10
- the acceptance checklist rows for the dimensions whose suites are being split

**These new suites are not mere file moves. They must be shaped so later tasks can assert:**
- exact frozen schema/field names,
- route/source truth,
- anti-fake behavior,
- honest partial/missing/not-applicable semantics,
- removal of legacy surfaces that should no longer pass.

- [ ] **Step 1: Write failing empty test modules with one explicit truth assertion per dimension**
- [ ] **Step 2: Run dimension-only collection**

Run: `pytest tests/dimensions -q`

Expected: FAIL because the new suites are incomplete and grouped family files still encode legacy assumptions.

- [ ] **Step 3: Delete the grouped family suites**
- [ ] **Step 3A: Rewrite any surviving dimension test file whose semantics were shaped by the old contract instead of trying to patch it in place**
- [ ] **Step 4: Make the new files collect cleanly**
- [ ] **Step 5: Re-run collection**

Run: `pytest tests/dimensions -q`

Expected: clean collection with failures only from unfinished implementation, not from file-structure ambiguity.

- [ ] **Step 6: Commit**

```bash
git add tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/dimensions/test_d7_market_structure.py tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py
git rm tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py
git commit -m "test: split dimension suites by V3 ownership"
```

### Task 6: Execute Phase-1 decontamination for the delete-and-rebuild group

**Files:**
- Modify/Delete: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d2_price_window.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify/Delete: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`

**Required reading / binding context:**
- spec sections 6, 8, 9.1-9.3, 10, 11
- the delete-group entries in the deletion matrix and route-proof matrix

**Decontamination is not complete unless it also removes:**
- wrong future route defaults in shared registry/governance surfaces,
- legacy consumer truth branches in runtime/rule-packet/orchestrator that would keep old schema alive,
- compatibility helpers that make later rebuilds look green without actually obeying frozen V3.

- [ ] **Step 1: Write failing tests that assert old delete-and-rebuild surfaces must be gone before rebuild starts**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py -v`

Expected: FAIL because old D1-D6/D8/D9/D13/D14/D15 runtime paths still participate.

- [ ] **Step 3: Remove or neuter every old builder/helper/runtime branch for D1-D6/D8/D9/D13/D14/D15**
- [ ] **Step 4: Prove the old surfaces are gone before any per-dimension rebuild begins**

Run: `rg -n "build_d1|build_d2|build_d3|build_d4|build_d5|build_d6|build_d8|build_d9|build_d13|build_d14|build_d15|legacy|compat" src/finance_data_collector/runtime src/finance_data_collector/dimensions`

Expected: no surviving old implementation branches for the delete-and-rebuild group except deliberate stubs created for rebuild entry points.

- [ ] **Step 5: Re-run targeted tests**
- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/dimensions/d6_fund_flow.py src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/dimensions/d13_commodity_special.py src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/dimensions/d15_convertible_linkage.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-phase0-audit-summary.md
git commit -m "refactor: decontaminate delete-and-rebuild dimensions"
```

### Task 7: Rebuild D16 external context

**Required V3 reading before coding:** Read the D16-related sections, artifact/sidecar rules, runtime contract rules, and the D16 field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.17 (D16 row in 17-dimension table), 6.1 special notes for digest-first dimensions, D16 sidecar rule, 3.3 unified handoff contract, and the spec rule that D16 must rebuild around real Jin10 plus approved search-backed evidence chains.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → impact on D16 fields/sidecar semantics → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** digest main body; sidecar entries; `coverage_status`; entry-level/source-level `uncertainty_flags`; macro/geopolitical/policy/time-context sections; search-backed evidence entries and their source attribution / provenance fields.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d16_external_context.py`
- Modify: `src/finance_data_collector/providers/jin10.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d16_external_context.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`

**Required reading / binding context:**
- D16 sections in V3 and the rebuild spec
- frozen expectations for Jin10-backed route plus the explicit search-backed evidence leg
- D16 acceptance rows in the audit pack

**Implementation must explicitly prove:**
- route truth for the Jin10 path,
- whether the search-backed evidence chain is implemented or blocked with evidence,
- truthful `affected_markets` and event metadata (no hard-coded fake universals),
- frozen entry fields such as `date`, coverage/freshness semantics, and honest partial behavior.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact legacy surfaces / retained assumptions that must not survive.

Do not restate D16 from memory or from current retained code/tests. If V3 and current code/tests disagree, make the tests enforce V3 and treat current code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D16 route truth, section coverage, and freshness**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because current D16 handling does not yet satisfy all V3 rebuild gates.

- [ ] **Step 3: Rebuild D16 fetch and builder logic**
- [ ] **Step 3A: Implement the frozen search-backed evidence route explicitly in provider/live_fetch ownership instead of leaving it as an implied helper path**
- [ ] **Step 3B: Prove every required V3 contract field is either populated, honestly partial, or evidence-backed missing**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D16 external context"
```

### Task 8: Rebuild D17 global regime factor board

**Required V3 reading before coding:** Read the D17-related sections, list-item identity rules, ownership/schema-boundary rules, and the D17 field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.18 (D17 row in 17-dimension table), D17 minimal identity rule, 3.3 unified handoff contract, and D17 field matrix rows for `equity_indices[]`, `index_futures[]`, `volatility[]`, `fx[]`, `rates[]`, `commodities[]`, `etf_flows[]`, and `relative_value_factors[]`.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected board section/list family → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** `equity_indices[]`; `index_futures[]`; `volatility[]`; `fx[]`; `rates[]`; `commodities[]`; `etf_flows[]`; `relative_value_factors[]`; minimal identity fields (`canonical_id` / `symbol` / `display_name`); region/target-market/category/metric fields; price-like/latest-value families.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Modify: `src/finance_data_collector/providers/global_regime.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/rule_packet.py`
- Modify: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Modify: `tests/runtime/test_live_fetch_d17.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/models/test_rule_packet.py`
- Modify: `tests/e2e/test_external_truth_validation.py`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`

**Required reading / binding context:**
- D17 sections in V3, the rebuild spec, and the route-proof matrix
- the frozen block families (indices, futures, vol, FX, rates, commodities, ETF flows, relative-value legs)

**Implementation must explicitly prove:**
- block coverage and unresolved-items honesty,
- provider-direct vs local-derived disclosure,
- real/fresh regime inputs rather than representative approximations,
- no silent fallback that preserves shape while hiding route/source drift.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact legacy surfaces / retained assumptions that must not survive.

Do not restate D17 from memory or from current retained code/tests. If V3 and current code/tests disagree, make the tests enforce V3 and treat current code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D17 block coverage, unresolved-items, freshness, and local-derived disclosure**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on current truth/freshness/coverage drift.

- [ ] **Step 3: Rebuild D17 provider aggregation and builder semantics**
- [ ] **Step 3A: Enforce V3 field-family coverage for each frozen board leg instead of only top-level artifact existence**
- [ ] **Step 3B: Record D17 route-proof evidence for volatility / FX / rates / relative-value legs in the audit matrix**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/global_regime.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/rule_packet.py tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D17 factor board"
```

### Task 9: Rebuild D12 event rule metadata

**Required V3 reading before coding:** Read the D12-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`, especially event/rule metadata ownership and provider-direct vs local-derived boundaries. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.12 (D12 row in 17-dimension table), 3.4 unified field-governance discipline, D12 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected metadata/rule fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** dividends/splits; earnings/report calendars; exchange/trading rules; contract/specification metadata; rollover/delivery-rule metadata.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `tests/dimensions/test_d12_event_rule_metadata.py`
- Modify: `tests/runtime/test_live_fetch_d4_d12.py`
- Modify: `tests/runtime/test_orchestrator.py`

**Required reading / binding context:**
- D12 sections in V3 and the rebuild spec
- the metadata/rule-family obligations in the artifact contract and acceptance checklist

**Implementation must explicitly prove:**
- which rule/metadata families are in scope and which are blocked with evidence,
- that missing families are surfaced honestly as partial/unavailable rather than silently dropped,
- that tests do not bless “partial but acceptable” as the same thing as “rebuild complete”.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact legacy surfaces / retained assumptions that must not survive.

Do not restate D12 from memory or from current retained code/tests. If V3 and current code/tests disagree, make the tests enforce V3 and treat current code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D12 metadata truth**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d12_event_rule_metadata.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py -v`

Expected: FAIL because D12 still carries legacy drift.

- [ ] **Step 3: Rebuild D12 as rule/metadata-only**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/explain.py tests/dimensions/test_d12_event_rule_metadata.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py
git commit -m "feat: rebuild D12 metadata"
```

### Task 10: Rebuild D7 market structure

**Required V3 reading before coding:** Read the D7-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`, including market-structure ownership and applicability semantics. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.7 (D7 row in 17-dimension table), 3.4 unified field-governance discipline, D7 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected structure fields / applicability semantics → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** northbound/southbound; margin financing / securities lending; dragon-tiger / seat signals; shareholder increase/decrease; pledge / structural-participation fields.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d7_market_structure.py`
- Modify: `tests/runtime/test_live_fetch_d7.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required reading / binding context:**
- D7 sections in V3 and the rebuild spec
- the D7 route-proof matrix rows, including HK-target applicability and southbound responsibility

**Implementation must explicitly prove:**
- HK targets are not globally marked `not_applicable` when frozen D7 still requires the southbound leg,
- `seat_or_structure_meta` (or equivalent frozen field family) is backed by the correct structural metadata route rather than by dragon-tiger seat stats masquerading as structure truth,
- route truth, freshness, and honest degradation are enforced by tests.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact legacy surfaces / retained assumptions that must not survive.

Do not restate D7 from memory or from current retained code/tests. If V3 and current code/tests disagree, make the tests enforce V3 and treat current code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D7 route truth, freshness, and honest degradation**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on current mixed old/new semantics.

- [ ] **Step 3: Rebuild D7 with real-source payloads only**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D7 market structure"
```

### Task 11: Rebuild D10 research digest

**Required V3 reading before coding:** Read the D10-related sections, digest-main/sidecar rules, and D10 field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.10 (D10 row in 17-dimension table), 6.1 special notes for digest-first dimensions, 3.3 unified handoff contract, D10 field matrix rows, and the frozen search-backed research / analyst / rating / forecast evidence-chain requirement.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected digest/sidecar fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** digest main body; report/forecast/rating sidecar index; institution/title/rating/target-price fields; forecast revision / earnings-estimate families; search-backed evidence rows and provenance/source-chain fields.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d10_research_digest.py`
- Modify: `tests/runtime/test_live_fetch_d10.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/e2e/test_external_truth_validation.py`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`

**Required reading / binding context:**
- D10 sections in V3 and the rebuild spec
- frozen research/report/rating/revision route families from the route-proof matrix

**Implementation must explicitly prove:**
- the frozen `stock_research_report_em` leg plus the required report-list/rating-action family or an evidence-backed exception,
- heuristics are only local-derived enrichment and never a substitute for route truth,
- tests fail if route proof is missing even when the payload looks plausible.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact legacy surfaces / retained assumptions that must not survive.

Do not restate D10 from memory or from current retained code/tests. If V3 and current code/tests disagree, make the tests enforce V3 and treat current code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D10 route truth, freshness, and honest degradation**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on current mixed old/new semantics.

- [ ] **Step 3: Rebuild D10 with frozen research/forecast/rating sources only**
- [ ] **Step 3A: Implement and validate the frozen search-backed research route explicitly instead of leaving route ownership implied**
- [ ] **Step 3B: Prove digest-main + sidecar schema responsibilities exactly match V3 instead of collapsing into a vague markdown output**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D10 research digest"
```

### Task 12: Rebuild D1 quote snapshot

**Required V3 reading before coding:** Read the D1-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.1 (D1 row in 17-dimension table), 3.4 unified field-governance discipline, D1 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected quote snapshot fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** latest price; change/change-rate; volume/turnover; trading status; quote snapshot identity and timestamp fields.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d1_quote_snapshot.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D1 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D1 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not paraphrase the whole dimension from memory. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D1 route truth, freshness, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d1_quote_snapshot.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D1 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D1 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d1_quote_snapshot.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D1 quote snapshot"
```

### Task 13: Rebuild D2 price window

**Required V3 reading before coding:** Read the D2-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.2 (D2 row in 17-dimension table), 3.4 unified field-governance discipline, D2 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected price-window fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** daily/weekly/monthly bars; minute/intraday windows; price-window timestamps; OHLCV and turnover families where frozen.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d2_price_window.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d2_price_window.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D2-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D2 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain and approved fallback semantics,
- the exact required field names and nesting,
- the exact provenance / freshness / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D2 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D2 route truth, freshness, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d2_price_window.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D2 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D2 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d2_price_window.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D2 price window"
```

### Task 14: Rebuild D3 fundamentals

**Required V3 reading before coding:** Read the D3-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.3 (D3 row in 17-dimension table), 3.4 unified field-governance discipline, D3 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected issuer/fundamental fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** issuer profile;主营/industry/profile families; reporting meta; company/basic identity; fundamental background fields.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d3_fundamentals.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D3 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D3 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D3 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D3 route truth, freshness, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d3_fundamentals.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D3 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D3 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d3_fundamentals.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D3 fundamentals"
```

### Task 15: Rebuild D4 valuation ratios

**Required V3 reading before coding:** Read the D4-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.4 (D4 row in 17-dimension table), 3.4 unified field-governance discipline, D4 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected ratio/valuation fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** valuation ratios; profitability ratios; growth ratios; cash-flow / quality ratio families.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d4_valuation_ratios.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D4 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D4 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D4 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D4 route truth, freshness, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d4_valuation_ratios.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D4 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D4 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d4_valuation_ratios.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D4 valuation ratios"
```

### Task 16: Rebuild D5 industry / board / concept

**Required V3 reading before coding:** Read the D5-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.5 (D5 row in 17-dimension table), 3.4 unified field-governance discipline, D5 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected industry/board/concept fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** industry membership; board membership; concept/theme membership; peer/reference comparison hooks.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d5_industry_board_concept.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D5 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D5 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D5 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D5 route truth, freshness, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d5_industry_board_concept.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D5 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D5 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d5_industry_board_concept.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D5 industry board concept"
```

### Task 17: Rebuild D6 fund flow

**Required V3 reading before coding:** Read the D6-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.6 (D6 row in 17-dimension table), 3.4 unified field-governance discipline, D6 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected flow fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** main-force flow; large-order flow; board-level flow; structure/preference flow fields.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d6_fund_flow.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D6 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D6 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D6 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D6 route truth, freshness, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D6 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D6 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d6_fund_flow.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D6 fund flow"
```

### Task 18: Rebuild D8 market heat

**Required V3 reading before coding:** Read the D8-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`, especially heat/breadth ownership boundaries. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.8 (D8 row in 17-dimension table), breadth/heat boundary notes, 3.4 unified field-governance discipline, D8 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected heat/breadth fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** heat/ranking fields; limit-up/down / streak families; market breadth families; sentiment indicator families.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d8_market_heat.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D8 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D8 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D8 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D8 route/source truth and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d8_market_heat.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D8 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D8 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d8_market_heat.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D8 market heat"
```

### Task 19: Rebuild D9 news digest

**Required V3 reading before coding:** Read the D9-related sections, digest-main/sidecar rules, and D9 field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.9 (D9 row in 17-dimension table), 6.1 special notes for digest-first dimensions, 3.3 unified handoff contract, D9 field matrix rows, and the frozen search-backed / news-search evidence-chain requirement.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected digest/sidecar fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** digest main body; news/announcement/event sidecar index; event-summary families; back-link / traceability fields; search-backed evidence rows; provenance/source-chain fields.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d9_news_digest.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/e2e/test_external_truth_validation.py`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`

**Required V3 reading before coding:**
- Read the D9 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D9 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D9 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D9 route/source truth and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D9 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D9 from the decontaminated baseline**
- [ ] **Step 3A: Implement and validate the frozen search-backed news route explicitly instead of leaving route ownership implied**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D9 news digest"
```

### Task 20: Rebuild D13 commodity-special

**Required V3 reading before coding:** Read the D13-related sections, applicability rules, contract-boundary notes, and D13 field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**Practical D13 status note:** In the current repository, D13 should be treated as practically absent during decontamination. The intent is to keep it absent until this task rebuilds it, not to force a literal deletion step where no meaningful implementation surface exists.

**V3 section refs:** 6.13 (D13 row in 17-dimension table), D13 contract-boundary notes, D13 `not_applicable + applicability_context` notes, 3.3 unified handoff contract.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected applicability/contract fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** `not_applicable`; `applicability_context`; preserved outer-contract slot; no fake commodity payload for current A-share phase-1 scope.

**Files:**
- Modify/Create: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify: `src/finance_data_collector/dimensions/__init__.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `tests/dimensions/test_d13_commodity_special.py`
- Modify: `tests/models/test_dimension_artifact_contracts.py`
- Modify: `tests/models/test_artifact_index.py`
- Modify: `tests/runtime/test_orchestrator.py`

**Required V3 reading before coding:**
- Read the D13 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D13 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen applicability / boundary semantics,
- the exact required field names and nesting,
- the exact honest `not_applicable` / `applicability_context` expectations for current scope,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D13 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D13 builder ownership, boundary truth, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d13_commodity_special.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py tests/runtime/test_orchestrator.py -v`

Expected: FAIL because D13 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D13 as a first-class builder with honest `not_applicable + applicability_context` semantics for current scope**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d13_commodity_special.py src/finance_data_collector/dimensions/__init__.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/explain.py tests/dimensions/test_d13_commodity_special.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py tests/runtime/test_orchestrator.py
git commit -m "feat: rebuild D13 commodity special"
```

### Task 21: Rebuild D14 index benchmark

**Required V3 reading before coding:** Read the D14-related sections and field matrix in `docs/finance-data-collector-final-freeze-V3.md`, especially benchmark/regime boundary rules. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.14 (D14 row in 17-dimension table), breadth ownership boundary note, 3.4 unified field-governance discipline, D14 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected benchmark/regime fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** internal benchmark/index fields; style/regime observation fields; no leakage of D8 breadth raw ownership into D14.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d14_index_benchmark.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D14 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D14 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact applicability / freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D14 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D14 route truth, applicability, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d14_index_benchmark.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D14 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D14 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d14_index_benchmark.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D14 index benchmark"
```

### Task 22: Rebuild D15 convertible linkage

**Required V3 reading before coding:** Read the D15-related sections, applicability rules, and D15 field matrix in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 6.15 (D15 row in 17-dimension table), D15 conditional/applicability notes, 3.4 unified field-governance discipline, D15 field matrix rows.

**Deviation evidence shape:** frozen route/function-chain → attempted implementation path → reproducible blocker evidence → affected conditional/linkage fields → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** applicability gate; stock-bond mapping; premium/linkage fields; convertible snapshot families; `not_applicable` honesty when mapping absent.

**Files:**
- Modify: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d15_convertible_linkage.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

**Required V3 reading before coding:**
- Read the D15 sections / field matrix in `docs/finance-data-collector-final-freeze-V3.md`.
- Read the D15 rows in `docs/audit/2026-04-24-v3-route-proof-matrix.md` and `docs/audit/2026-04-24-v3-acceptance-checklist.md`.

**Before writing production code, first extract from V3 into the failing tests and task notes:**
- the exact frozen route / function chain,
- the exact required field names and nesting,
- the exact applicability / freshness / provenance / honest-partial expectations,
- the exact old surfaces that must disappear from consumer/runtime truth.

Do not restate D15 from memory or from current code. If V3 and current code/tests disagree, make the tests enforce V3 and treat code/tests as wrong unless an evidence packet explicitly approves deviation.

- [ ] **Step 1: Write failing tests for D15 applicability, route truth, and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D15 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D15 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d15_convertible_linkage.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D15 convertible linkage"
```

### Task 23: Realign shared provider registry and governance truth

**Required V3 reading before coding:** Read the cross-dimension route/governance/ownership rules and relevant dimension field matrices in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 3.3 unified handoff contract, 3.4 unified field-governance discipline, Layer 0 identity/routing rules, Layer 1 dimension rules, cross-dimension ownership notes in relevant field matrices.

**Deviation evidence shape:** frozen route/library/function-chain rule → attempted implementation path → reproducible blocker evidence → affected dimensions/runtime ownership → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** route registry truth; governance ownership metadata; deviation recording; runtime-state derivation inputs.

**Files:**
- Modify: `src/finance_data_collector/providers/registry.py`
- Modify: `src/finance_data_collector/providers/governance.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/providers/test_governance.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-acceptance-checklist.md`

**Required reading / binding context:**
- the provider/governance sections of the rebuild spec
- the full route-proof matrix and acceptance checklist after Tasks 1-22 have populated them

**This task must make shared truth obey the already-frozen per-dimension facts:**
- shared registry/governance cannot invent future defaults that contradict V3 or the rebuild audit,
- provider attempts / route disclosure / runtime-state derivation must surface actual execution truth,
- tests must fail if shared truth keeps legacy semantics alive after per-dimension rebuilds have corrected them.

- [ ] **Step 1: Write failing tests for shared route ownership, attempt evidence, and runtime-state derivation**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: FAIL because the shared registry/governance layer still reflects pre-rebuild semantics.

- [ ] **Step 3: Rebuild registry/governance truth logic**
- [ ] **Step 3A: Prove every retained route/library/function-chain matches V3 frozen implementation truth or has an explicit evidence-backed exception**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/providers/registry.py src/finance_data_collector/providers/governance.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/live_fetch.py tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md
git commit -m "feat: realign provider registry and governance truth"
```

### Task 24: Rebuild the runtime consumer chain, handoff truth, and CLI messaging

**Required V3 reading before coding:** Read the artifact/handoff/runtime contract sections and relevant dimension contract notes in `docs/finance-data-collector-final-freeze-V3.md`. Implementation must follow the frozen library/route/function-chain, artifact ownership, and field semantics. If any required path is unreachable or unreasonable, capture evidence, report it in audit/review artifacts, and propose the exact replacement path instead of improvising.

**V3 section refs:** 3.3 unified handoff contract, Layer 0 identity/routing rules, Layer 1 dimension rules, relevant artifact/contract notes for D9/D10/D13/D16/D17.

**Deviation evidence shape:** frozen runtime/contract rule → attempted implementation path → reproducible blocker evidence → affected runtime artifact / handoff surface → proposed replacement path → reviewer-facing recommendation.

**Field-family checklist:** artifact index; shared snapshot; rule packet; handoff packet; reader/explain/CLI-facing contract fields; provenance/freshness surfacing.

**Files:**
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/handoff.py`
- Modify: `src/finance_data_collector/runtime/shared_snapshot.py`
- Modify: `src/finance_data_collector/runtime/rule_packet.py`
- Modify: `src/finance_data_collector/runtime/readers.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `src/finance_data_collector/cli.py`
- Modify: `src/finance_data_collector/models/shared_snapshot.py`
- Modify: `src/finance_data_collector/models/rule_packet.py`
- Modify: `src/finance_data_collector/models/artifact_index.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/runtime/test_explain.py`
- Modify: `tests/models/test_shared_snapshot.py`
- Modify: `tests/models/test_rule_packet.py`
- Modify: `tests/models/test_artifact_index.py`
- Modify: `tests/cli/test_cli_smoke.py`

**Required reading / binding context:**
- the runtime/consumer sections of the rebuild spec
- the completed acceptance checklist and route-proof matrix
- the per-dimension truths established by Tasks 7-23

**This task must not reintroduce legacy truth through consumers:**
- runtime/handoff/CLI/model surfaces must expose the rebuilt V3 semantics rather than old compatibility names or old consumer expectations,
- provenance / freshness / honest-partial state must remain visible through downstream handoff surfaces,
- tests must fail if legacy consumer fields silently backfill over rebuilt truth.

- [ ] **Step 1: Write failing tests for runtime provenance, freshness surfacing, and handoff truth**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py -v`

Expected: FAIL because the consumer chain still reflects legacy semantics.

- [ ] **Step 3: Rebuild runtime/handoff/CLI surfaces**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/handoff.py src/finance_data_collector/runtime/shared_snapshot.py src/finance_data_collector/runtime/rule_packet.py src/finance_data_collector/runtime/readers.py src/finance_data_collector/runtime/explain.py src/finance_data_collector/cli.py src/finance_data_collector/models/shared_snapshot.py src/finance_data_collector/models/rule_packet.py src/finance_data_collector/models/artifact_index.py tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py
git commit -m "feat: align runtime consumer chain with V3 rebuild truth"
```

### Task 25: Run full acceptance, refresh the audit pack, and freeze the rebuild

**Files:**
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md` (only if a post-implementation cross-reference is needed)

**Required reading / binding context:**
- the rebuild spec success conditions and hard acceptance criteria
- the fully populated audit pack after all implementation tasks

**Final acceptance must prove repository truth, not just green tests:**
- every retained/rebuilt dimension is route-correct, real, fresh, correct, and honest for its claimed scope,
- every exception or partial case is backed by explicit audit evidence,
- no fake-complete / pseudo-live / representative-fixture path survives in production surfaces,
- the audit pack states final facts rather than stale plan-era assumptions.

- [ ] **Step 1: Run the focused non-network suite**

Run: `pytest tests/dimensions tests/runtime tests/providers tests/models tests/cli -v`

Expected: PASS.

- [ ] **Step 2: Run the external-truth acceptance suite**

Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py -v`

Expected: PASS, with failures only if real route/freshness/correctness gates are violated.

- [ ] **Step 3: Update the audit pack with final facts**
- [ ] **Step 4: Run one final grep for forbidden fake-complete patterns**
- [ ] **Step 4A: Re-check every dimension against its field-family acceptance gates, not just final artifact existence**

Run: `rg -n "placeholder|representative_fixture|demo_fixture|fake payload|pseudo-live" src/finance_data_collector tests`

Expected: no remaining production-path hits; any historical/comment-only hits must be justified.

- [ ] **Step 5: Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md
git commit -m "docs: freeze V3 rebuild acceptance results"
```

---

## Final verification checkpoint

Before handing this plan to execution:

- D11 must be explicitly marked delete-only in the audit pack and absent from runtime truth.
- Phase-1 decontamination must complete before any delete-and-rebuild dimension is implemented.
- The acceptance checklist must define freshness concretely per dimension family.
- The route-proof matrix must document every frozen route and any allowed exception approval.
- The route-proof matrix must also document frozen library/module/function-chain truth where V3 specifies them, so workers cannot swap in web scraping or guessed alternatives.
- Every dimension task must carry explicit field-family acceptance gates derived from V3, so no worker can satisfy the task with broad shape-only output.
- Every dimension must have a dedicated ownership test file.
- Every delete-and-rebuild dimension must prove its old surface was removed before the new builder is accepted.
- No task may proceed by inventing data to satisfy shape or demo expectations.

## Ready-for-execution statement

Plan complete and saved to `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`. Ready to execute.