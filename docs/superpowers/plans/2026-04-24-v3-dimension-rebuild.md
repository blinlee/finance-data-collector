# V3 Dimension Rebuild Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the current `finance-data-collector` repository around the V3 frozen dimension contract, deleting polluted or fake-complete behavior, removing D11 from this cycle, and restoring runtime outputs that are route-correct, real, fresh, and correct.

**Architecture:** Execute the work in five layers: Phase 0 audit, decontamination deletion, retain-group rebuild, delete-and-rebuild group restoration, and final acceptance. Replace grouped contract tests with per-dimension truth-oriented tests so each dimension can be rebuilt under TDD without legacy family files forcing dirty compatibility. Keep the runtime/handoff shell only where it still preserves provenance; otherwise rewrite the consumer chain to match V3 and the new dimension truth model.

**Tech Stack:** Python 3, pytest, existing `finance_data_collector` runtime/provider/model layers, V3 frozen docs, public-source provider integrations already present in the repo (`akshare`, Tencent/Eastmoney public routes, Jin10, FRED, yfinance, existing governance helpers), git.

---

## File Structure / Responsibility Map

### Audit outputs and acceptance governance
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
  - Master Phase 0 output with one fixed section per dimension: retained assets, deletions, route proof, runtime impact, test impact
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
  - Route/source/freshness proof table for every in-scope dimension
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
  - Explicit list of files/functions/tests deleted vs rewritten
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
  - Final acceptance checklist, including a concrete definition of “fresh data” by provider/dimension family

### Dimension modules
- Modify: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Modify: `src/finance_data_collector/dimensions/d2_price_window.py`
- Modify: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Modify: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Modify: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Modify: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Modify: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Modify: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Modify: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Modify: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Delete: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Create: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/dimensions/d16_external_context.py`
- Modify: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Modify: `src/finance_data_collector/dimensions/__init__.py`
  - Export the new D13 builder entry point and remove D11 exposure if any is added during the cycle

### Provider and runtime truth chain
- Modify: `src/finance_data_collector/providers/registry.py`
  - Remove D11 runtime routing and align route ownership to the V3 rebuild
- Modify: `src/finance_data_collector/providers/ah_public.py`
  - Restore real fetch helpers for D1-D10/D12/D14/D15 where V3 requires public-source truth
- Modify: `src/finance_data_collector/providers/jin10.py`
  - Keep D16 route family and any approved D17/D13 Jin10 legs aligned with frozen source rules
- Modify: `src/finance_data_collector/providers/global_regime.py`
  - Preserve explicit D17 provenance and local-derived boundaries
- Modify: `src/finance_data_collector/providers/governance.py`
  - Keep runtime-state derivation faithful to actual attempts, freshness, and evidence
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
  - Rebuild per-dimension fetch payloads, delete D11 wiring, preserve D16/D17 freshness and route evidence
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
  - Remove D11, swap inline D13 scaffold for the dedicated builder, and rewire runtime assembly to the rebuilt dimensions
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `src/finance_data_collector/runtime/handoff.py`
- Modify: `src/finance_data_collector/runtime/shared_snapshot.py`
- Modify: `src/finance_data_collector/runtime/rule_packet.py`
- Modify: `src/finance_data_collector/runtime/readers.py`
- Modify: `src/finance_data_collector/cli.py`

### Model and contract surfaces
- Modify: `src/finance_data_collector/models/artifact_index.py`
- Modify: `src/finance_data_collector/models/shared_snapshot.py`
- Modify: `src/finance_data_collector/models/rule_packet.py`
- Modify: `src/finance_data_collector/models/common.py`
  - Only if a reusable freshness marker or validation helper is required by the acceptance checklist

### Test suite restructuring
- Delete: `tests/dimensions/test_d1_d4_structured_family.py`
- Delete: `tests/dimensions/test_d5_d8_context_family.py`
- Delete: `tests/dimensions/test_d9_d11_digest_family.py`
- Delete: `tests/dimensions/test_d12_d15_metadata_family.py`
- Create: `tests/dimensions/test_d1_quote_snapshot.py`
- Create: `tests/dimensions/test_d2_price_window.py`
- Create: `tests/dimensions/test_d3_fundamentals.py`
- Create: `tests/dimensions/test_d4_valuation_ratios.py`
- Create: `tests/dimensions/test_d5_industry_board_concept.py`
- Create: `tests/dimensions/test_d6_fund_flow.py`
- Create: `tests/dimensions/test_d7_market_structure.py`
- Create: `tests/dimensions/test_d8_market_heat.py`
- Create: `tests/dimensions/test_d9_news_digest.py`
- Create: `tests/dimensions/test_d10_research_digest.py`
- Create: `tests/dimensions/test_d12_event_rule_metadata.py`
- Create: `tests/dimensions/test_d13_commodity_special.py`
- Create: `tests/dimensions/test_d14_index_benchmark.py`
- Create: `tests/dimensions/test_d15_convertible_linkage.py`
- Modify: `tests/dimensions/test_d16_external_context.py`
- Modify: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Create: `tests/runtime/test_live_fetch_d7.py`
- Create: `tests/runtime/test_live_fetch_d10.py`
- Modify: `tests/runtime/test_live_fetch_d4_d12.py`
- Modify: `tests/runtime/test_live_fetch_d17.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/providers/test_governance.py`
- Modify: `tests/models/test_dimension_artifact_contracts.py`
- Modify: `tests/models/test_artifact_index.py`
- Modify: `tests/models/test_shared_snapshot.py`
- Modify: `tests/models/test_rule_packet.py`
- Modify: `tests/e2e/test_external_truth_validation.py`
- Modify: `tests/e2e/test_representative_targets.py`
- Modify: `tests/cli/test_cli_smoke.py`

---

### Task 1: Create the Phase 0 audit pack and fixed review template

**Files:**
- Create: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Create: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Create: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Create: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
  - Only if a cross-link to the new acceptance checklist is needed

- [ ] **Step 1: Write the failing documentation skeleton**

Create empty audit/checklist docs with section headings only and a fixed per-dimension template:
- retained assets
- deletions
- route proof
- runtime impact
- test impact
- freshness gate

- [ ] **Step 2: Verify the template is still incomplete**

Run: `rg -n "TODO|TEMPLATE|freshness gate|route proof" docs/audit/2026-04-24-v3-*.md`

Expected: template markers exist, proving the audit pack still needs to be filled.

- [ ] **Step 3: Fill the acceptance checklist first**

Define how “fresh data” will be evaluated for:
- Jin10-backed digest dimensions,
- quote-based snapshot dimensions,
- D17 global factor blocks,
- not-applicable / unresolved cases.

- [ ] **Step 4: Fill the Phase 0 summary template with all 17 dimensions**

Use one identical section structure for D1-D17 so later audit tasks append facts instead of inventing format.

- [ ] **Step 5: Re-run the grep check**

Run: `rg -n "TODO|TEMPLATE" docs/audit/2026-04-24-v3-*.md`

Expected: no TODO/TEMPLATE markers remain.

- [ ] **Step 6: Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md
git commit -m "docs: add V3 rebuild audit pack"
```

### Task 2: Execute Phase 0 audit for the retain-and-rebuild group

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
- Read during execution: `tests/runtime/test_orchestrator.py`
- Read during execution: `tests/providers/test_runtime_routes.py`

- [ ] **Step 1: Fill D7/D10/D12/D16/D17 retained-assets sections with code evidence**

Record which functions, providers, builders, and tests are actually worth preserving.

- [ ] **Step 2: Record route proofs and freshness requirements for the retain group**

Fill exact route ownership and what counts as fresh data for each dimension.

- [ ] **Step 3: Mark polluted helpers/tests for deletion**

Populate the deletion matrix with any retained-dimension code that cannot survive the rebuild.

- [ ] **Step 4: Sanity-check coverage of all five retained dimensions**

Run: `rg -n "## D7|## D10|## D12|## D16|## D17" docs/audit/2026-04-24-v3-phase0-audit-summary.md`

Expected: one completed section per retained dimension.

- [ ] **Step 5: Commit**

```bash
git add docs/audit/2026-04-24-v3-phase0-audit-summary.md docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-deletion-matrix.md
git commit -m "docs: audit retain-group dimensions for V3 rebuild"
```

### Task 3: Execute Phase 0 audit for the delete-and-rebuild group and D11 removal scope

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
- Read during execution: `tests/dimensions/test_d1_d4_structured_family.py`
- Read during execution: `tests/dimensions/test_d5_d8_context_family.py`
- Read during execution: `tests/dimensions/test_d9_d11_digest_family.py`
- Read during execution: `tests/dimensions/test_d12_d15_metadata_family.py`

- [ ] **Step 1: Mark D1-D6/D8/D9/D14/D15 for rebuild and capture the exact polluted surfaces**

Populate deletion entries for modules, helpers, grouped tests, and runtime call sites.

- [ ] **Step 2: Capture D11 deletion-only scope explicitly**

List every code path, route registration, runtime matrix entry, test, and CLI/help string that still references D11.

- [ ] **Step 3: Record D13’s current inline-scaffold gap**

Document that D13 currently lives as an inline runtime helper rather than a dedicated dimension module and must become a first-class rebuilt builder.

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

Add/adjust assertions so the suite expects:
- no D11 in runtime matrices,
- no D11 route allocation,
- no D11 CLI/quickstart claims,
- no D11 artifact emission.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL because the repository still exposes D11.

- [ ] **Step 3: Delete the D11 builder and remove all runtime wiring**

Remove imports, matrix slots, artifact generation, route registry entries, and any D11-based derived behavior.

- [ ] **Step 4: Re-run the D11 grep inventory**

Run: `rg -n "D11|build_d11|d11_" src/finance_data_collector tests`

Expected: no functional D11 references remain. Documentation references are allowed only in historical docs outside runtime truth.

- [ ] **Step 5: Re-run targeted tests**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/providers/registry.py src/finance_data_collector/runtime/explain.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py
git rm src/finance_data_collector/dimensions/d11_sentiment_digest.py tests/dimensions/test_d9_d11_digest_family.py
git commit -m "refactor: remove D11 from the V3 rebuild cycle"
```

### Task 5: Replace grouped dimension-family tests with per-dimension truth suites

**Files:**
- Delete: `tests/dimensions/test_d1_d4_structured_family.py`
- Delete: `tests/dimensions/test_d5_d8_context_family.py`
- Delete: `tests/dimensions/test_d12_d15_metadata_family.py`
- Create: `tests/dimensions/test_d1_quote_snapshot.py`
- Create: `tests/dimensions/test_d2_price_window.py`
- Create: `tests/dimensions/test_d3_fundamentals.py`
- Create: `tests/dimensions/test_d4_valuation_ratios.py`
- Create: `tests/dimensions/test_d5_industry_board_concept.py`
- Create: `tests/dimensions/test_d6_fund_flow.py`
- Create: `tests/dimensions/test_d7_market_structure.py`
- Create: `tests/dimensions/test_d8_market_heat.py`
- Create: `tests/dimensions/test_d9_news_digest.py`
- Create: `tests/dimensions/test_d10_research_digest.py`
- Create: `tests/dimensions/test_d12_event_rule_metadata.py`
- Create: `tests/dimensions/test_d13_commodity_special.py`
- Create: `tests/dimensions/test_d14_index_benchmark.py`
- Create: `tests/dimensions/test_d15_convertible_linkage.py`

- [ ] **Step 1: Write failing empty test modules with one explicit truth assertion per dimension**

Each new file should begin with a small failing assertion that encodes the dimension’s V3 contract, route truth, or not-applicable rule.

- [ ] **Step 2: Run dimension-only collection**

Run: `pytest tests/dimensions -q`

Expected: FAIL because the new per-dimension suites are incomplete and the grouped family files still encode legacy assumptions.

- [ ] **Step 3: Delete the grouped family suites**

Remove the legacy family files once the new file names exist, so each dimension has a single obvious ownership test file.

- [ ] **Step 4: Make the new files collect cleanly**

Bring each new file to a collecting-but-failing state with targeted assertions for route truth and fresh-data behavior.

- [ ] **Step 5: Re-run collection**

Run: `pytest tests/dimensions -q`

Expected: clean collection with failures only from unfinished implementation, not from file-structure ambiguity.

- [ ] **Step 6: Commit**

```bash
git add tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/dimensions/test_d7_market_structure.py tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py
git rm tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py
git commit -m "test: split dimension suites by V3 ownership"
```

### Task 6: Rebuild D16 against frozen Jin10-first and approved search-backed evidence chains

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

Cover:
- Jin10 route family must be primary,
- approved search-backed evidence must not replace frozen Jin10 semantics,
- section coverage and uncertainty flags must stay honest,
- stale macro evidence must fail the freshness gate.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because current D16 handling does not yet satisfy all V3 rebuild gates.

- [ ] **Step 3: Rebuild D16 fetch and builder logic**

Make the builder consume only frozen Jin10-first inputs plus explicitly approved search-backed evidence, preserve `entries[].event_time`, coverage blocks, uncertainty flags, and digest/source truth.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d16_external_context.py tests/providers/test_runtime_routes.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py docs/audit/2026-04-24-v3-route-proof-matrix.md
git commit -m "feat: rebuild D16 on frozen Jin10 truth"
```

### Task 7: Rebuild D17 around explicit provider legs, local-derived boundaries, and unresolved-item honesty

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

Cover:
- each frozen block is owned by the correct route family,
- `block_coverage.*` reflects truth rather than wishful completeness,
- `unresolved_items.*` are emitted instead of patched with fake values,
- local-derived relative-value factors remain clearly marked as local-derived.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on current truth/freshness/coverage drift.

- [ ] **Step 3: Rebuild D17 provider aggregation and builder semantics**

Make the builder and live fetch preserve route ownership, per-block freshness, unresolved-item transparency, and the V3-derived metrics contract.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/global_regime.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/rule_packet.py tests/dimensions/test_d17_global_regime_factor_board.py tests/runtime/test_live_fetch_d17.py tests/runtime/test_orchestrator.py tests/models/test_rule_packet.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D17 factor board truth chain"
```

### Task 8: Rebuild D12 as a strict rule/metadata layer and replace the inline D13 scaffold with a dedicated builder

**Files:**
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Create: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify: `src/finance_data_collector/dimensions/__init__.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/runtime/explain.py`
- Modify: `tests/dimensions/test_d12_event_rule_metadata.py`
- Create: `tests/dimensions/test_d13_commodity_special.py`
- Modify: `tests/runtime/test_live_fetch_d4_d12.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/models/test_dimension_artifact_contracts.py`
- Modify: `tests/models/test_artifact_index.py`

- [ ] **Step 1: Write failing tests for D12 metadata truth and D13 builder ownership**

Cover:
- D12 only carries rule/metadata fields,
- D13 is now built by a dedicated module,
- current scope returns honest `not_applicable + applicability_context` for D13,
- artifact index/shared snapshot/rule packet still surface D13 cleanly.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py -v`

Expected: FAIL because D13 is still inline and D12 still carries legacy drift.

- [ ] **Step 3: Rebuild D12 and create the D13 module**

Keep D12 strictly metadata/rule-oriented and move D13 out of the runtime inline helper into a first-class builder that emits the V3-minimum contract for current scope. Update `dimensions/__init__.py` in the same task so D13 has an explicit module-level home and no D11 export path can reappear implicitly.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/dimensions/d13_commodity_special.py src/finance_data_collector/dimensions/__init__.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/explain.py tests/dimensions/test_d12_event_rule_metadata.py tests/dimensions/test_d13_commodity_special.py tests/runtime/test_live_fetch_d4_d12.py tests/runtime/test_orchestrator.py tests/models/test_dimension_artifact_contracts.py tests/models/test_artifact_index.py
git commit -m "feat: rebuild D12 and formalize D13 builder"
```

### Task 9: Rebuild D10 and D7 as the remaining retain-group dimensions

**Files:**
- Modify: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Modify: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Create: `tests/dimensions/test_d10_research_digest.py`
- Create: `tests/dimensions/test_d7_market_structure.py`
- Create: `tests/runtime/test_live_fetch_d10.py`
- Create: `tests/runtime/test_live_fetch_d7.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1: Write failing tests for D10 and D7 route truth, freshness, and honest degradation**

Cover:
- D10 must use only frozen research/forecast/rating sources,
- D7 must preserve northbound/margin/dragon-tiger/shareholder/pledge boundaries,
- stale or missing data must degrade honestly instead of using placeholders.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on current mixed old/new semantics.

- [ ] **Step 3: Rebuild D10 and D7 with real-source payloads only**

Restore fetch payloads, derived metrics, and builder logic around the V3-frozen routes and fields.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d10_research_digest.py tests/dimensions/test_d7_market_structure.py tests/runtime/test_live_fetch_d10.py tests/runtime/test_live_fetch_d7.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild retained D10 and D7 dimensions"
```

### Task 10: Rebuild the structured backbone batch (D1-D6)

**Files:**
- Modify: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Modify: `src/finance_data_collector/dimensions/d2_price_window.py`
- Modify: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Modify: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Modify: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Modify: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Create: `tests/dimensions/test_d1_quote_snapshot.py`
- Create: `tests/dimensions/test_d2_price_window.py`
- Create: `tests/dimensions/test_d3_fundamentals.py`
- Create: `tests/dimensions/test_d4_valuation_ratios.py`
- Create: `tests/dimensions/test_d5_industry_board_concept.py`
- Create: `tests/dimensions/test_d6_fund_flow.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1: Write failing per-dimension tests for D1-D6 truth and freshness**

Reject fake-complete values; require route-correct, real, fresh, and semantically correct outputs or honest degradation.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because legacy implementations are still in place.

- [ ] **Step 3: Rebuild D1-D6 with V3-aligned route ownership and field boundaries**

Use only frozen public-source routes, preserving provider-direct vs local-derived semantics.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/dimensions/d6_fund_flow.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d1_quote_snapshot.py tests/dimensions/test_d2_price_window.py tests/dimensions/test_d3_fundamentals.py tests/dimensions/test_d4_valuation_ratios.py tests/dimensions/test_d5_industry_board_concept.py tests/dimensions/test_d6_fund_flow.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D1 to D6 on V3 truth"
```

### Task 11: Rebuild the context/digest batch (D8-D9)

**Files:**
- Modify: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Modify: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Create: `tests/dimensions/test_d8_market_heat.py`
- Create: `tests/dimensions/test_d9_news_digest.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1: Write failing tests for D8 and D9 route/source truth**

Require D8 breadth/heat semantics and D9 digest semantics to match V3 rather than historical convenience fields.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL because D8/D9 still carry legacy assumptions.

- [ ] **Step 3: Rebuild D8 and D9**

Restore D8 breadth ownership and D9 digest/source behavior without D11 bleed-through.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d8_market_heat.py tests/dimensions/test_d9_news_digest.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D8 and D9 context dimensions"
```

### Task 12: Rebuild the conditional/special batch (D13-D15)

**Files:**
- Modify: `src/finance_data_collector/dimensions/d13_commodity_special.py`
- Modify: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `src/finance_data_collector/runtime/live_fetch.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Create: `tests/dimensions/test_d14_index_benchmark.py`
- Create: `tests/dimensions/test_d15_convertible_linkage.py`
- Modify: `tests/dimensions/test_d13_commodity_special.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/e2e/test_external_truth_validation.py`

- [ ] **Step 1: Write failing tests for D13/D14/D15 scope truth and applicability behavior**

Cover:
- D13 must emit honest `not_applicable + applicability_context` for current non-commodity scope,
- D14 must use the frozen benchmark route/fields,
- D15 must distinguish mapped vs unmapped applicability cleanly.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: FAIL on scope/applicability drift.

- [ ] **Step 3: Rebuild D13/D14/D15 to the frozen contract**

Do the minimal current-scope truthful implementation for D13, then restore D14/D15 route truth and applicability semantics.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d13_commodity_special.py src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/dimensions/d15_convertible_linkage.py src/finance_data_collector/providers/ah_public.py src/finance_data_collector/runtime/live_fetch.py src/finance_data_collector/runtime/orchestrator.py tests/dimensions/test_d13_commodity_special.py tests/dimensions/test_d14_index_benchmark.py tests/dimensions/test_d15_convertible_linkage.py tests/runtime/test_orchestrator.py tests/e2e/test_external_truth_validation.py
git commit -m "feat: rebuild D13 to D15 special dimensions"
```

### Task 13: Realign shared provider registry and governance truth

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

Cover:
- rebuilt dimensions use the intended frozen route families,
- attempted vs not-attempted remains honest after D11 deletion and D13 promotion,
- freshness/provenance rules are derived from execution facts rather than stale registry defaults.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: FAIL because the shared registry/governance layer still reflects pre-rebuild semantics.

- [ ] **Step 3: Rebuild registry/governance truth logic**

Update shared route ownership, provider-attempt evidence, runtime-state derivation, and freshness/provenance handling so the rebuilt dimensions inherit the correct global truth rules.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/providers/registry.py src/finance_data_collector/providers/governance.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/live_fetch.py tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py docs/audit/2026-04-24-v3-route-proof-matrix.md docs/audit/2026-04-24-v3-acceptance-checklist.md
git commit -m "feat: realign provider registry and governance truth"
```

### Task 14: Rebuild the runtime consumer chain, handoff truth, and CLI messaging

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

Require:
- no washed-away provenance,
- no optimism beyond actual dimension truth,
- D11 fully absent,
- D13 correctly surfaced,
- CLI/explain output matches the rebuilt semantics.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py -v`

Expected: FAIL because the consumer chain still reflects legacy semantics.

- [ ] **Step 3: Rebuild runtime/handoff/CLI surfaces**

Align dataset truth, packet truth, shared snapshot truth, and CLI wording to the rebuilt dimensions and acceptance checklist.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/handoff.py src/finance_data_collector/runtime/shared_snapshot.py src/finance_data_collector/runtime/rule_packet.py src/finance_data_collector/runtime/readers.py src/finance_data_collector/runtime/explain.py src/finance_data_collector/cli.py src/finance_data_collector/models/shared_snapshot.py src/finance_data_collector/models/rule_packet.py src/finance_data_collector/models/artifact_index.py tests/runtime/test_orchestrator.py tests/runtime/test_explain.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/cli/test_cli_smoke.py
git commit -m "feat: align runtime consumer chain with V3 rebuild truth"
```

### Task 15: Run full acceptance, refresh the audit pack, and freeze the rebuild

**Files:**
- Modify: `docs/audit/2026-04-24-v3-phase0-audit-summary.md`
- Modify: `docs/audit/2026-04-24-v3-route-proof-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-deletion-matrix.md`
- Modify: `docs/audit/2026-04-24-v3-acceptance-checklist.md`
- Modify: `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
  - Only if a post-implementation cross-reference is needed

- [ ] **Step 1: Run the focused non-network suite**

Run: `pytest tests/dimensions tests/runtime tests/providers tests/models tests/cli -v`

Expected: PASS.

- [ ] **Step 2: Run the external-truth acceptance suite**

Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py -v`

Expected: PASS, with failures only if real route/freshness/correctness gates are violated.

- [ ] **Step 3: Update the audit pack with final facts**

Mark each dimension as rebuilt, deleted-only, or retained/rebuilt; close every checklist row with route proof, freshness status, and acceptance result.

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
- The acceptance checklist must define freshness concretely per dimension family.
- The route-proof matrix must document every frozen route and any allowed exception approval.
- Every dimension must have a dedicated ownership test file.
- No task may proceed by inventing data to satisfy shape or demo expectations.

## Ready-for-execution statement

Plan complete and saved to `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`. Ready to execute.