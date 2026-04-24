# V3 Dimension Rebuild Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild `finance-data-collector` around the V3 frozen dimension contract, remove fake-complete / polluted behavior, remove D11 from this cycle, and restore runtime outputs that are route-correct, real, fresh, and honest.

**Architecture:** Execute the work in six layers: Phase 0 audit, D11 removal, Phase 1 decontamination for the delete-and-rebuild group, one-dimension-at-a-time rebuild tasks, shared governance/runtime truth realignment, and final acceptance. All retained/rebuilt dimensions get dedicated ownership tests; all delete-and-rebuild dimensions must first prove their old surfaces are removed before new builders are accepted.

**Tech Stack:** Python 3, pytest, existing `finance_data_collector` runtime/provider/model layers, V3 frozen docs, public-source provider integrations already present in the repo (`akshare`, Tencent/Eastmoney public routes, Jin10, FRED, yfinance, governance helpers), git.

---

## File Structure / Responsibility Map

### Audit outputs and acceptance governance
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`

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
- Delete grouped legacy files:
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

---

### Task 1: Create the Phase 0 audit pack and fixed review template

**Files:**
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md` (only if cross-link needed)

- [ ] **Step 1: Write the failing documentation skeleton**
- [ ] **Step 2: Verify the template is still incomplete**

Run: `rg -n "TODO|TEMPLATE|freshness gate|route proof" docs/audit/2026-04-24-v3-*.md`

Expected: template markers exist.

- [ ] **Step 3: Fill the acceptance checklist first**
- [ ] **Step 4: Fill the Phase 0 summary template with all 17 dimensions**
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

- [ ] **Step 1: Fill D7/D10/D12/D16/D17 retained-assets sections with code evidence**
- [ ] **Step 2: Record route proofs and freshness requirements for the retain group**
- [ ] **Step 3: Mark polluted helpers/tests for deletion**
- [ ] **Step 4: Sanity-check coverage of all five retained dimensions**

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

- [ ] **Step 1: Mark D1-D6/D8/D9/D13/D14/D15 for delete-and-rebuild and capture the exact polluted surfaces**
- [ ] **Step 2: Capture D11 deletion-only scope explicitly**
- [ ] **Step 3: Record D13’s current inline-scaffold gap**
- [ ] **Step 4: Sanity-check D11 references before deletion starts**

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

**Files:**
- Delete: `tests/dimensions/test_d1_d4_structured_family.py`
- Delete: `tests/dimensions/test_d5_d8_context_family.py`
- Delete: `tests/dimensions/test_d12_d15_metadata_family.py`
- Create: all one-dimension files listed in the ownership map above

- [ ] **Step 1: Write failing empty test modules with one explicit truth assertion per dimension**
- [ ] **Step 2: Run dimension-only collection**

Run: `pytest tests/dimensions -q`

Expected: FAIL because the new suites are incomplete and grouped family files still encode legacy assumptions.

- [ ] **Step 3: Delete the grouped family suites**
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

- [ ] **Step 1: Write failing tests for D16 route truth, section coverage, and freshness**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because current D16 handling does not yet satisfy all V3 rebuild gates.

- [ ] **Step 3: Rebuild D16 fetch and builder logic**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D16 external context"
```

### Task 8: Rebuild D17 global regime factor board

**Files:**
- Modify: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Modify: `src/finance_data_collector/providers/global_regime.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/rule_packet.py`
- Modify: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Modify: `tests/runtime/test_live_fetch_d17.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/models/test_rule_packet.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1: Write failing tests for D17 block coverage, unresolved-items, freshness, and local-derived disclosure**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on current truth/freshness/coverage drift.

- [ ] **Step 3: Rebuild D17 provider aggregation and builder semantics**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/global_regime.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/rule_packet.py tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D17 factor board"
```

### Task 9: Rebuild D12 event rule metadata

**Files:**
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `tests/dimensions/test_d12_event_rule_metadata.py`
- Modify: `tests/runtime/test_live_fetch_d4_d12.py`
- Modify: `tests/runtime/test_orchestrator.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d7_market_structure.py`
- Modify: `tests/runtime/test_live_fetch_d7.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d10_research_digest.py`
- Modify: `tests/runtime/test_live_fetch_d10.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1: Write failing tests for D10 route truth, freshness, and honest degradation**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on current mixed old/new semantics.

- [ ] **Step 3: Rebuild D10 with frozen research/forecast/rating sources only**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d10_research_digest.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D10 research digest"
```

### Task 12: Rebuild D1 quote snapshot

**Files:**
- Modify: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d1_quote_snapshot.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d2_price_window.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d2_price_window.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d3_fundamentals.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d4_valuation_ratios.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d5_industry_board_concept.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d6_fund_flow.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d8_market_heat.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d9_news_digest.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1: Write failing tests for D9 route/source truth and old-surface removal**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D9 has been decontaminated and is not yet rebuilt.

- [ ] **Step 3: Rebuild D9 from the decontaminated baseline**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D9 news digest"
```

### Task 20: Rebuild D13 commodity-special

**Files:**
- Modify/Create: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify: `src/finance_data_collector/dimensions/__init__.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `tests/dimensions/test_d13_commodity_special.py`
- Modify: `tests/models/test_dimension_artifact_contracts.py`
- Modify: `tests/models/test_artifact_index.py`
- Modify: `tests/runtime/test_orchestrator.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d14_index_benchmark.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

**Files:**
- Modify: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/dimensions/test_d15_convertible_linkage.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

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

- [ ] **Step 1: Write failing tests for shared route ownership, attempt evidence, and runtime-state derivation**
- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: FAIL because the shared registry/governance layer still reflects pre-rebuild semantics.

- [ ] **Step 3: Rebuild registry/governance truth logic**
- [ ] **Step 4: Re-run targeted tests**
- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/providers/registry.py src/finance_data_collector/providers/governance.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/live_fetch.py tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md
git commit -m "feat: realign provider registry and governance truth"
```

### Task 24: Rebuild the runtime consumer chain, handoff truth, and CLI messaging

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

- [ ] **Step 1: Run the focused non-network suite**

Run: `pytest tests/dimensions tests/runtime tests/providers tests/models tests/cli -v`

Expected: PASS.

- [ ] **Step 2: Run the external-truth acceptance suite**

Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py -v`

Expected: PASS, with failures only if real route/freshness/correctness gates are violated.

- [ ] **Step 3: Update the audit pack with final facts**
- [ ] **Step 4: Run one final grep for forbidden fake-complete patterns**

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
- Every dimension must have a dedicated ownership test file.
- Every delete-and-rebuild dimension must prove its old surface was removed before the new builder is accepted.
- No task may proceed by inventing data to satisfy shape or demo expectations.

## Ready-for-execution statement

Plan complete and saved to `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`. Ready to execute.