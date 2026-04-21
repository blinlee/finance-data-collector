# A/H Runtime Truth Remediation Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove representative/demo default runtime behavior from the A/H pipeline and restore a live, externally verifiable, freshness-aware collector runtime aligned with the frozen v2 documents.

**Architecture:** Preserve the existing schema/builder/handoff skeleton where valid, but replace fake default execution paths with real provider-backed or honest-empty execution truth. Implementation proceeds in layers: kill fake defaults first, restore core A/H truth-producing dimensions, repair handoff truth and contract drift, then lock the system down with anti-cheating and external-reality validation tests.

**Tech Stack:** Python 3, pytest, existing `finance_data_collector` runtime/models/providers layers, public market-data adapters (`akshare` and existing/public-source integrations), existing CLI/e2e/model/runtime test suites.

---

## File Structure / Responsibility Map

### Runtime orchestration and truth aggregation
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
  - Remove representative/default artifact injection from the default path
  - Route only real execution truth or honest-empty states into artifacts
  - Align dimension truth, dataset truth, and handoff truth
- Modify: `src/finance_data_collector/runtime/explain.py`
  - Keep explain/read semantics aligned with new truth states if needed
- Modify: `src/finance_data_collector/runtime/readers.py`
  - Ensure runtime readers tolerate the removal of fake placeholder bodies if needed

### Provider planning and execution
- Modify: `src/finance_data_collector/providers/registry.py`
  - Remove default demo-fixture routing from A/H mainline runtime
  - Encode real primary/fallback route selection for in-scope phases
- Modify: `src/finance_data_collector/providers/ah_public.py`
  - Replace governance-only helpers with real fetch helpers / execution functions where phase scope requires
- Modify: `src/finance_data_collector/providers/jin10.py`
  - Implement/repair real D16-facing execution paths as required by phase scope
- Modify: `src/finance_data_collector/providers/global_regime.py`
  - Preserve and extend real D17 normalization/derived logic while removing representative dependence
- Modify: `src/finance_data_collector/providers/governance.py`
  - Keep runtime-state derivation honest after route changes

### Dimension builders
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
- Modify: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Modify: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/dimensions/d16_external_context.py`
- Modify: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
  - Remove representative/sample fallback assumptions from default runtime behavior
  - Keep shape/contract logic while consuming real or honest-partial inputs only

### Handoff and contract models
- Modify: `src/finance_data_collector/models/shared_snapshot.py`
  - Align dataset truth semantics and contract-facing freshness/status fields
- Modify: `src/finance_data_collector/models/rule_packet.py`
  - Remove shell/integration drift and converge to frozen contract semantics
- Modify: `src/finance_data_collector/models/artifact_index.py`
  - Keep locator role strict and avoid truth inflation

### Tests and audit-guard rails
- Modify: `tests/runtime/test_orchestrator.py`
  - Replace representative-default expectations with honest-runtime expectations
- Modify: `tests/providers/test_runtime_routes.py`
  - Assert demo fixtures are not the default mainline route for A/H runtime
- Modify: `tests/providers/test_governance.py`
  - Assert state derivation matches real execution facts
- Modify: `tests/models/test_shared_snapshot.py`
  - Assert dataset truth is derived from dimension truth and freshness semantics
- Modify: `tests/models/test_rule_packet.py`
  - Assert packet contract alignment and non-shell behavior
- Modify: `tests/dimensions/test_d1_d4_structured_family.py`
- Modify: `tests/dimensions/test_d5_d8_context_family.py`
- Modify: `tests/dimensions/test_d9_d11_digest_family.py`
- Modify: `tests/dimensions/test_d12_d15_metadata_family.py`
- Modify: `tests/dimensions/test_d16_external_context.py`
- Modify: `tests/dimensions/test_d17_global_regime_factor_board.py`
  - Replace representative fixtures as success baseline with real-or-honest-partial expectations
- Modify: `tests/e2e/test_representative_targets.py`
  - Add anti-cheating and freshness-aware acceptance slices for A-share and Hong Kong targets
- Modify: `tests/cli/test_cli_smoke.py`
  - Keep CLI surface stable while ensuring output semantics no longer rely on demo bodies
- Create: `tests/e2e/test_external_truth_validation.py`
  - Add externally verifiable/freshness-aware acceptance harness hooks for representative targets

### Docs updated during execution
- Modify: `docs/audits/2026-04-20-full-runtime-truth-audit.md`
  - Only if implementation needs explicit post-fix addendum references
- Modify: `README.md`
- Modify: `SKILL.md`
- Modify: `references/quickstart.md`
  - Update runtime truth/freshness expectations if behavior changes materially for operators

---

### Task 1: Remove fake default runtime paths

**Files:**
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/providers/registry.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/providers/test_runtime_routes.py`

- [ ] **Step 1: Write failing tests for “no representative body in default A/H runtime”**

Add/adjust tests that assert default A/H runs do not emit representative/sample/demo payloads for D1-D17.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py -v`

Expected: FAIL because current runtime still allows representative/demo mainline defaults.

- [ ] **Step 3: Remove representative payload injection from orchestrator default path**

Implement the minimal orchestrator changes so default runtime returns real execution output or honest-empty/error states only.

- [ ] **Step 4: Remove demo-fixture default routing from provider registry**

Update registry/route helpers so A/H mainline runtime no longer treats demo fixture routes as default success path.

- [ ] **Step 5: Re-run targeted tests**

Run: `pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/providers/registry.py src/finance_data_collector/providers/ah_public.py tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py
git commit -m "fix: remove fake default runtime paths"
```

### Task 2: Make truth derivation execution-faithful

**Files:**
- Modify: `src/finance_data_collector/providers/governance.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `tests/providers/test_governance.py`
- Modify: `tests/runtime/test_orchestrator.py`

- [ ] **Step 1: Write failing tests for fake-body/fake-truth contradictions**

Cover cases like:
- body present but `not_attempted_yet`
- dataset truth more optimistic than dimension truth
- provider route existing without real execution not counting as success

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: FAIL on current contradictory truth behavior.

- [ ] **Step 3: Update truth derivation logic**

Implement minimal logic so dimension/runtime state is derived from execution facts, not representative body presence or route metadata alone.

- [ ] **Step 4: Re-run targeted tests**

Run: `pytest tests/providers/test_governance.py tests/runtime/test_orchestrator.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/providers/governance.py src/finance_data_collector/runtime/orchestrator.py tests/providers/test_governance.py tests/runtime/test_orchestrator.py
git commit -m "fix: derive runtime truth from execution facts"
```

### Task 3: Restore Phase-1 core A/H dimensions (D1 D2 D3 D4 D5 D8 D14)

**Files:**
- Modify: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Modify: `src/finance_data_collector/dimensions/d2_price_window.py`
- Modify: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Modify: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Modify: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Modify: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Modify: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `tests/dimensions/test_d1_d4_structured_family.py`
- Modify: `tests/dimensions/test_d5_d8_context_family.py`
- Modify: `tests/e2e/test_representative_targets.py`

- [ ] **Step 1: Write failing dimension/e2e tests for real-or-honest-empty phase-1 behavior**

Tests must reject representative literals as success output and require real values or honest partial/empty states.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL because current dimensions still lean on representative/sample behavior.

- [ ] **Step 3: Implement real fetch-backed or honest-empty behavior for D1/D2/D3/D4**

Use existing public-source pathways and remove representative success bodies.

- [ ] **Step 4: Implement real fetch-backed or honest-empty behavior for D5/D8/D14**

Preserve schema shape, but source values from real execution or explicit honest states only.

- [ ] **Step 5: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/providers/ah_public.py tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py
git commit -m "feat: restore phase-1 ah runtime truth dimensions"
```

### Task 4: Restore Phase-2 market-structure dimensions (D6 D7 D12 D15)

**Files:**
- Modify: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Modify: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Modify: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Modify: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Modify: `src/finance_data_collector/providers/ah_public.py`
- Modify: `tests/dimensions/test_d12_d15_metadata_family.py`
- Modify: `tests/dimensions/test_d5_d8_context_family.py`
- Modify: `tests/e2e/test_representative_targets.py`

- [ ] **Step 1: Write failing tests for D6/D7/D12 real execution semantics and D15 applicability rules**

Include explicit cases for:
- mapped A-share
- unmapped A-share
- Hong Kong non-applicable target

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL under current placeholder/applicability behavior.

- [ ] **Step 3: Implement D15 applicability correction first**

Make unmapped A-share and Hong Kong non-applicable states contract-correct before adding more fetch behavior.

- [ ] **Step 4: Implement D6/D7/D12 real-or-honest-empty execution behavior**

Preserve schema and v2 semantics, but remove governance-only placeholder success paths.

- [ ] **Step 5: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/dimensions/d6_fund_flow.py src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/dimensions/d15_convertible_linkage.py src/finance_data_collector/providers/ah_public.py tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d5_d8_context_family.py tests/e2e/test_representative_targets.py
git commit -m "feat: restore phase-2 ah structure dimensions"
```

### Task 5: Restore Phase-3 information/context dimensions (D9 D10 D11 D16 D17)

**Files:**
- Modify: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Modify: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Modify: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Modify: `src/finance_data_collector/dimensions/d16_external_context.py`
- Modify: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Modify: `src/finance_data_collector/providers/jin10.py`
- Modify: `src/finance_data_collector/providers/global_regime.py`
- Modify: `tests/dimensions/test_d9_d11_digest_family.py`
- Modify: `tests/dimensions/test_d16_external_context.py`
- Modify: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Modify: `tests/e2e/test_representative_targets.py`

- [ ] **Step 1: Write failing tests that reject representative content as success for D9-D11/D16/D17**

Include an explicit D17 assertion that the remediation target still covers the frozen 8-block floor, even when some blocks are honest partials.

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL because current digest/context outputs still rely on representative defaults.

- [ ] **Step 3: Implement real-source or honest-partial D9/D10/D11 behavior**

Keep digest shape, but require real input items or explicit honest-empty/partial state.

- [ ] **Step 4: Implement real-source or honest-partial D16/D17 behavior**

Use Jin10/global-regime provider paths plus existing normalization/derived logic; keep the frozen D17 8-block baseline explicit.

- [ ] **Step 5: Re-run targeted tests**

Run: `pytest tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/e2e/test_representative_targets.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/dimensions/d11_sentiment_digest.py src/finance_data_collector/dimensions/d16_external_context.py src/finance_data_collector/dimensions/d17_global_regime_factor_board.py src/finance_data_collector/providers/jin10.py src/finance_data_collector/providers/global_regime.py tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/e2e/test_representative_targets.py
git commit -m "feat: restore phase-3 context dimensions"
```

### Task 6: Repair shared snapshot, rule packet, artifact contract drift, and D13 A/H scope truth handling

**Files:**
- Modify: `src/finance_data_collector/models/shared_snapshot.py`
- Modify: `src/finance_data_collector/models/rule_packet.py`
- Modify: `src/finance_data_collector/models/artifact_index.py`
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/dimensions/base.py`
- Modify: `tests/models/test_shared_snapshot.py`
- Modify: `tests/models/test_rule_packet.py`
- Modify: `tests/models/test_artifact_index.py`
- Modify: `tests/models/test_dimension_artifact_contracts.py`
- Modify: `tests/e2e/test_representative_targets.py`

- [ ] **Step 1: Write failing tests for contract-faithful handoff truth and D13 scope handling**

Cover:
- dataset truth derived from dimensions
- packet no longer being a shell
- snapshot/packet/index consistency
- frozen-contract convergence rather than permanent shim drift
- D13 for A/H scope resolving to an explicit frozen-contract-consistent state instead of remaining an ambiguous deferred scaffold

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py -v`

Expected: FAIL on current drift/shell behavior.

- [ ] **Step 3: Implement shared snapshot truth aggregation repair**

Align dataset truth and freshness-facing semantics with dimension execution truth.

- [ ] **Step 4: Implement rule packet, artifact index, and D13 A/H truth alignment**

Converge runtime-facing semantics back toward the frozen execution contract; keep any compatibility shim transitional only. Ensure D13 is explicitly represented for A/H scope as `not_applicable` or other frozen-contract-consistent handling rather than surviving as ambiguous deferred scaffold truth.

- [ ] **Step 5: Re-run targeted tests**

Run: `pytest tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/models/shared_snapshot.py src/finance_data_collector/models/rule_packet.py src/finance_data_collector/models/artifact_index.py src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/dimensions/base.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py
git commit -m "fix: align runtime handoff artifacts with truth contract"
```

### Task 7: Install freshness-aware external-reality validation guardrails

**Files:**
- Create: `tests/e2e/test_external_truth_validation.py`
- Modify: `tests/e2e/test_representative_targets.py`
- Modify: `tests/cli/test_cli_smoke.py`
- Modify: `README.md`
- Modify: `SKILL.md`
- Modify: `references/quickstart.md`

- [ ] **Step 1: Write failing external-reality/freshness acceptance tests**

Define tests/helpers that assert representative A-share and Hong Kong runs expose enough information for reviewers to externally validate:
- correct symbol/topic
- correct time-window semantics
- freshness visibility
- non-stale/non-sample current values

- [ ] **Step 2: Run targeted tests to verify failure**

Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py tests/cli/test_cli_smoke.py -v`

Expected: FAIL because current runtime/documentation do not yet enforce this standard.

- [ ] **Step 3: Implement the minimal runtime/test support for external truth validation evidence**

Add only what is necessary for generated artifacts/tests/operators to verify correctness + freshness against the outside world.

- [ ] **Step 4: Update operator docs to reflect the new acceptance standard**

Document that green internal tests are insufficient without external-reality verification evidence.

- [ ] **Step 5: Re-run targeted tests**

Run: `pytest tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py tests/cli/test_cli_smoke.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add tests/e2e/test_external_truth_validation.py tests/e2e/test_representative_targets.py tests/cli/test_cli_smoke.py README.md SKILL.md references/quickstart.md
git commit -m "test: add external truth and freshness acceptance guardrails"
```

### Task 8: Run final verification sweep

**Files:**
- Modify: `docs/audits/2026-04-20-full-runtime-truth-audit.md` (only if adding a post-remediation note is useful)

- [ ] **Step 1: Run focused suite for all touched areas**

Run:
```bash
pytest tests/runtime/test_orchestrator.py tests/providers/test_runtime_routes.py tests/providers/test_governance.py tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d12_d15_metadata_family.py tests/dimensions/test_d16_external_context.py tests/dimensions/test_d17_global_regime_factor_board.py tests/models/test_shared_snapshot.py tests/models/test_rule_packet.py tests/models/test_artifact_index.py tests/models/test_dimension_artifact_contracts.py tests/e2e/test_representative_targets.py tests/e2e/test_external_truth_validation.py tests/cli/test_cli_smoke.py -v
```

Expected: PASS.

- [ ] **Step 2: Run representative CLI/e2e acceptance for one A-share and one Hong Kong target**

Run the concrete repo entrypoint and capture evidence needed for external verification review:

```bash
python -m finance_data_collector.cli run 600519 --root-dir tmp/acceptance-a-share
python -m finance_data_collector.cli run 00700.HK --root-dir tmp/acceptance-hk
```

If the repository’s accepted representative-target harness differs by then, update this step in the implementation branch before claiming final verification.

- [ ] **Step 3: Perform manual external-reality spot check**

For the generated representative outputs, check current external sources and record whether:
- values are real
- values are fresh enough for their declared semantics
- any delta is explainable

- [ ] **Step 4: If useful, add a short post-remediation audit note**

Only append factual verification notes; do not rewrite the original audit narrative.

- [ ] **Step 5: Commit**

```bash
git add docs/audits/2026-04-20-full-runtime-truth-audit.md
git commit -m "docs: record runtime truth remediation verification"
```

(If no audit addendum is needed, skip the commit and record verification evidence elsewhere during implementation.)

---

## Implementation notes for the executor

- Follow TDD strictly: write/adjust failing tests before each implementation slice.
- Do not reopen v2 design semantics. If code disagrees with frozen v2 docs, fix code.
- Prefer honest empty/partial/error states over fake-looking success bodies.
- Keep representative/demo fixtures isolated for non-default development scenarios only if absolutely necessary; they must not leak back into default runtime.
- Any compatibility shim added to preserve contract migration must be treated as temporary and documented as such.
- D17 may be partial in block truth, but the remediation target still preserves the frozen 8-block phase-1 floor.
- External-reality verification is release-blocking, not optional.

---

## Suggested execution order

1. Task 1
2. Task 2
3. Task 3
4. Task 4
5. Task 5
6. Task 6
7. Task 7
8. Task 8
