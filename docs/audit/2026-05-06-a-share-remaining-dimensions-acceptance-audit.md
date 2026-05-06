# A-share remaining dimensions acceptance audit

- Audit time: 2026-05-06 15:17 CST
- Auditor stance: acceptance audit against repo evidence, not agent self-report
- Baseline:
  - SPEC: `.omx/plans/test-spec-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - PLAN: `.omx/plans/plan-2026-05-05-a-share-remaining-dimensions-rebuild.md`
  - PRD: `.omx/plans/prd-2026-05-05-a-share-remaining-dimensions-rebuild.md`

## 1. Verdict

**Result: fail**

Current project state does **not** meet acceptance standard.

Main reasons:
1. **T11 is not closed in current repo state.** Fresh rerun of the wave audit now fails on an undeclared touched file: `docs/2026-05-06-ralph-completion-and-stuck-tui-triage.md`.
2. **The PLAN-documented final audit command is not reproducible as written.** Running `scripts/dev-python scripts/plan_artifacts/audit_a_share_wave.py ...` with the PLAN-style relative paths crashes with `ValueError: 'docs/execution-artifacts/.../D3' is not in the subpath of '/home/.../docs/execution-artifacts/...'`.
3. **Per-dimension execution timing evidence is not uniformly, explicitly, and auditor-discoverably recorded.** Bundle anchor files do not expose timing. Timing is only buried in `runtime_profile.json`, often with opaque route names (`<lambda>`), and some failed fetch attempts are missing from the timing record.

## 2. Task matrix (T01~T11)

| Task | Evidence state | Current judgment | Notes |
| --- | --- | --- | --- |
| T01 | 有实物证据完成 | pass with evidence | Baseline files exist under `execution-baseline/`; `tests/runtime/test_a_share_execution_baseline.py` implied by runtime suite passed. |
| T02 | 有实物证据完成 | pass with evidence | Schema files, bundle build/validate scripts, runtime validation tests all exist. |
| T03 / D3 | 有实物证据完成 | pass with evidence | Bundle exists; live artifact shows real issuer/fundamental data for 600519. |
| T04 / D4 | 有实物证据完成 | pass with evidence | Bundle exists; live artifact shows valuation/profitability/growth data. |
| T05 / D5 | 有实物证据完成 | pass with evidence | Bundle exists; live artifact shows industry/board/concept memberships. |
| T06 / D6 | 有实物证据完成 | **partial only** | Real security/major-order data exists, but `sector_flow` is exception-state only. Honest partial semantics preserved. |
| T07 / D8 | 有实物证据完成 | **partial only** | Real breadth data exists, but `heat_rank` remains exception-state only. Honest partial semantics preserved. |
| T08 / D9 | 有实物证据完成 | pass with evidence | Digest markdown + sidecar index both exist; retained event set is real. |
| T09 / D14 | 有实物证据完成 | pass with evidence | Narrow benchmark/regime surface evidenced; no obvious scope creep found in artifact. |
| T10 / D15 | 有实物证据完成 | pass with evidence | Live success target `600061`, live no-mapping targets `600519`/`000651`, controlled branches covered in tests. |
| T11 | 有实物证据，但当前不成立 | **fail** | Final audit artifacts exist, but fresh rerun now fails; acceptance stop gate not actually cleared. |

**Summary:** T01~T10 mostly have concrete artifacts. Core acceptance break is **T11 current state fail**, not “artifact missing everywhere”.

## 3. Dimension audit: data correctness / freshness / execution-timing evidence

| Dimension | Real data evidence | Freshness evidence | Timing evidence | Audit judgment |
| --- | --- | --- | --- | --- |
| D3 | `runtime-runs/.../run_cn_equity_600519_20260506T051953434169Z_e4b7da7c/dimensions/D3_fundamentals.json` shows issuer profile + 2026Q1 fundamentals | `D3/freshness.json` = `filing-period`, observed `2026-03-31` | Only in run `runtime_profile.json`; not surfaced in bundle; route names are `<lambda>` | Data/freshness evidence sufficient; timing evidence weak |
| D4 | `.../D4_valuation_ratios.json` shows valuation/profitability/growth blocks with numeric values | `D4/freshness.json` = `filing-period` | Only in shared multi-dimension `runtime_profile.json`; route names are `<lambda>` | Data/freshness evidence sufficient; timing evidence weak |
| D5 | `.../D5_industry_board_concept.json` shows industry/board/concept memberships | `D5/freshness.json` = `trading-day` | Only in shared multi-dimension `runtime_profile.json`; route names are `<lambda>` | Data/freshness evidence sufficient; timing evidence weak |
| D6 | `.../D6_fund_flow.json` has real `security_flow` and `major_order_flow`, but `sector_flow` empty | `D6/freshness.json` explicitly downgrades to `partial` | Shared `runtime_profile.json` has timings, but **does not record the failed `sector_flow` fetch** that artifact `provider_attempts` reports | Partial surface is honest; timing/auditability insufficient |
| D8 | `.../D8_market_heat.json` has real breadth data; `heat_rank` missing | `D8/freshness.json` explicitly downgrades to `partial` | Timing exists only in run profiles; **failed hot-rank/search attempts are not fully reflected in timing events** | Partial surface is honest; timing/auditability insufficient |
| D9 | `.../D9_news_events.md` + `.../D9_news_events_index.json` contain 12 retained real items | `D9/freshness.json` = `same-session news search` / `digest-window` semantics preserved | Dedicated `runtime_profile.json` exists, but only one opaque `<lambda>` event and no bundle-level timing reference | Digest/data evidence sufficient; timing evidence weak |
| D14 | `.../D14_index_benchmark.json` shows broad/style benchmarks + regime observation | `D14/freshness.json` = `same_session_internal_market_snapshot` | Dedicated `runtime_profile.json` has explicit routes, but bundle still lacks direct timing anchor | Data/freshness evidence sufficient; timing evidence still not bundle-auditable |
| D15 | `.../run_cn_equity_600061.../D15_convertible_bond_linkage.json` proves mapping-present; `600519` and `000651` prove no-mapping `not_applicable` | `D15/freshness.json` = `same_session_mapping_and_convertible_snapshot` | Dedicated `runtime_profile.json` exists for each live branch, but route names are `<lambda>` and not bundle-anchored | State-matrix evidence is materially present; timing evidence weak |

### Timing finding (special focus item)

This is a **clear acceptance gap**.

Observed facts:
- Per-dimension bundle anchors are only `trace.json`, `field-block-trace.json`, `live-verification.json`, `freshness.json`, `acceptance-checklist.json`, plus exceptions.
- None of those anchor files records fetch duration / verification duration / live script execution duration.
- Timing is only discoverable by manually chasing `runtime-runs/.../runtime_profile.json`.
- For D4/D5/D6/D9/D15, timing events use opaque route names like `<lambda>`, which prevents reviewer-auditable route-level timing against frozen route truth.
- For D6 and D8, artifact `provider_attempts` records failed fetches, but the corresponding `runtime_profile.json` event list does not fully capture those failed attempts.

**Conclusion:** there is no unified, explicit, bundle-level, per-dimension execution-time record that meets “clear / auditable / reviewer-discoverable” standard.

### Auditor rerun: direct per-dimension wall-clock timings on 000858

To remove ambiguity, I reran each selected dimension individually with live execution against **000858 (五粮液)** using:

```bash
scripts/fdc run 000858 --out /tmp/fdc-timing-000858-<DIM> --dimension <DIM>
```

Measured metric below is **end-to-end wall-clock command time**, not the partial provider-event sum from `runtime_profile.json`.

| Dimension | Wall-clock ms | Approx | Notes |
| --- | ---: | ---: | --- |
| D1 | 5084.043 | 5.08s | normal |
| D2 | 3492.499 | 3.49s | normal |
| D3 | 4493.309 | 4.49s | normal |
| D4 | 4887.390 | 4.89s | normal |
| D5 | 24794.929 | 24.79s | elevated |
| D6 | 16933.482 | 16.93s | elevated |
| D7 | 504003.591 | 504.00s | **severely abnormal** |
| D8 | 40537.484 | 40.54s | elevated |
| D9 | 5149.486 | 5.15s | normal |
| D10 | 2525.221 | 2.53s | normal |
| D12 | 5757.197 | 5.76s | normal |
| D14 | 21530.426 | 21.53s | elevated |
| D15 | 4912.237 | 4.91s | normal |
| D16 | 7715.248 | 7.72s | normal |
| D17 | 16833.182 | 16.83s | elevated |

Interpretation:
- These timings are materially more useful for acceptance than the buried provider-event sums because they reflect what an operator actually experiences when invoking each dimension directly.
- The table above is the canonical record for this audit pass: **all listed dimensions now have explicit wall-clock evidence**.
- For dimensions other than D7/D8, this audit section records timing only and does not attempt further route diagnosis.

#### D7 route-level slow-path diagnosis

D7 is the clear outlier:
- direct wall-clock rerun: **504003.591 ms**
- matching `runtime_profile.json` provider-event sum: **525380 ms**

Route breakdown from the rerun profile:

| Route | Provider | Elapsed ms |
| --- | --- | ---: |
| `_fetch_a_share_dragon_tiger` | akshare | 927 |
| `_fetch_a_share_margin` | akshare | 4313 |
| `_fetch_a_share_shareholder_changes` | akshare | 4818 |
| `_fetch_a_share_pledge` | akshare | 13880 |
| `_fetch_a_share_northbound` | akshare | **501442** |

Diagnosis:
- **D7 is not broadly slow across all blocks.** The delay is overwhelmingly concentrated in `_fetch_a_share_northbound`.
- `_fetch_a_share_northbound` is implemented as a long serial multi-source fallback chain rather than a single bounded call.
- The function first probes mx-data ratio/share-anchor paths, then top-holder anchor data, then quote support, then several public northbound routes (`stock_hsgt_individual_em`, `stock_hsgt_stock_statistics_em`, `stock_hsgt_hold_stock_em`) with looping across market windows / ranking windows.
- Under live degradation or weak early-hit conditions, this design can keep walking fallback branches instead of short-circuiting to a bounded partial result.

One layer deeper (targeted sub-route rerun):
- A direct isolated call to `_fetch_a_share_northbound(000858)` completed in **18018.767 ms** and returned a usable payload.
- This is dramatically lower than the **501442 ms** observed inside the full D7 profile.
- Therefore, the extreme 8-minute tail is **not a stable intrinsic cost of the northbound function itself**; it appears to be a context-sensitive live-path outlier that only surfaced in the integrated D7 run.
- The most likely interpretation is that one of the internal live fallback branches or upstream remote routes degraded badly during the integrated run, while the later isolated rerun hit an earlier successful branch.

Audit implication:
- The D7 latency issue is a **route-design problem centered on northbound fallback breadth plus unstable live-path sensitivity**, not a uniform runtime slowness across dragon-tiger / margin / shareholder-change / pledge surfaces.
- This should be treated as a focused remediation target on `_fetch_a_share_northbound`, with per-branch timeout / short-circuit / partial-return policy review and branch-level timing instrumentation added inside the function itself.

#### D8 route-level slow-path diagnosis

D8 is materially slower than light dimensions, but unlike D7 it does **not** show a single catastrophic route.

Observed timings:
- direct wall-clock rerun: **40537.484 ms**
- matching `runtime_profile.json` provider-event sum: **38321 ms**

Route breakdown from the rerun profile:

| Route | Provider | Elapsed ms |
| --- | --- | ---: |
| `_fetch_d8_target_heat_rank` | akshare | 5936 |
| `_fetch_d8_board_heat_rank` | mx-data | 11564 |
| `_fetch_d8_market_breadth_core` | eastmoney_direct | 2661 |
| `_fetch_d8_market_breadth_supplement` | akshare | **18160** |

Diagnosis:
- D8 cost is dominated by **two medium-heavy blocks**, not one runaway branch:
  - `_fetch_d8_market_breadth_supplement` (18160 ms)
  - `_fetch_d8_board_heat_rank` (11564 ms)
- `_fetch_d8_market_breadth_supplement` is structurally heavy because it composes several breadth-support feeds in one route (`stock_zt_pool_em`, `stock_zt_pool_dtgc_em`, `stock_rank_cxg_ths`, `stock_rank_cxd_ths`).
- `_fetch_d8_board_heat_rank` is not a single direct hit either; it first depends on D5 membership-derived board candidates, then queries mx-data with multiple board-heat formulations.
- `_fetch_d8_market_breadth_core` is comparatively light, so the issue is not the whole D8 surface but the supplement + board-heat subpaths.

One layer deeper (targeted sub-route rerun):
- A direct isolated call to `_board_heat_snapshot(000858)` took **10932.033 ms**.
- A direct isolated call to `_limit_pool_snapshot()` took **19793.565 ms**.
- These isolated measurements closely match the integrated D8 route timings (`11564 ms` and `18160 ms` respectively), which means the D8 slowness is **structural and reproducible**, not just a one-off integrated-run anomaly.
- In other words, D8 is slow because its two heaviest subpaths are genuinely expensive even when called alone.

Audit implication:
- D8 is a **composite-weight problem**, not a single-route collapse like D7.
- Any latency remediation should start with `_fetch_d8_market_breadth_supplement` and `_fetch_d8_board_heat_rank` rather than the breadth-core route, and the current evidence supports treating both as true high-cost steady-state paths.

## 4. Runtime / state / audit consistency check

### 4.1 Fresh rerun of T11 fails

Fresh rerun using absolute paths:

```bash
scripts/dev-python scripts/plan_artifacts/audit_a_share_wave.py \
  --root "$ROOT/docs/execution-artifacts/a-share-remaining-dimensions-rebuild" \
  --baseline "$ROOT/docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/runtime-boundary-baseline.json" \
  --pre-wave-snapshot "$ROOT/docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/pre-wave-file-snapshot.json" \
  --git-baseline "$ROOT/docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/git-baseline.json" \
  --manifest "$ROOT/docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json" \
  --task-ledger-root "$ROOT/docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/task-ledger" \
  --final-audit-root "$ROOT/docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit"
```

Observed result:
- `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-summary.json`
- `overall_result = fail`
- `undeclared_touched_files = ["docs/2026-05-06-ralph-completion-and-stuck-tui-triage.md"]`
- `ownership_failures = ["docs/2026-05-06-ralph-completion-and-stuck-tui-triage.md"]`

So current repo state has **not** cleared the T11 stop gate.

### 4.2 PLAN command path is broken as written

Running the PLAN-style relative-path audit command fails with:

```text
ValueError: 'docs/execution-artifacts/a-share-remaining-dimensions-rebuild/D3' is not in the subpath of '/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/execution-artifacts/a-share-remaining-dimensions-rebuild'
```

That means the documented verification path is not reproducible as written.

### 4.3 Test suite is green, but does not close acceptance

Executed read-only verification:

```bash
scripts/test \
  tests/runtime/test_a_share_dimension_bundle_validation.py \
  tests/runtime/test_a_share_wave_final_audit.py \
  tests/dimensions/test_d3_fundamentals.py \
  tests/dimensions/test_d4_valuation_ratios.py \
  tests/dimensions/test_d5_industry_board_concept.py \
  tests/dimensions/test_d6_fund_flow.py \
  tests/dimensions/test_d8_market_heat.py \
  tests/dimensions/test_d9_news_digest.py \
  tests/dimensions/test_d14_index_benchmark.py \
  tests/dimensions/test_d15_convertible_linkage.py
```

Observed result:
- `32 passed`

This is good evidence for task-local behavior, but it does **not** override the fresh T11 audit failure.

## 5. Blockers / risks / gaps

### 🔴 Blocker 1 — Final acceptance audit currently fails
- Location: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-summary.json`
- Reason: fresh rerun reports undeclared touched file / ownership failure.
- Impact: T11 stop gate is not cleared; wave cannot be accepted.
- Suggestion: reconcile the touched-file ledger with current repo state, or remove/explain the extra touched file and rerun T11.

### 🔴 Blocker 2 — No explicit, per-dimension, reviewer-discoverable timing record
- Location: all dimension bundles under `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/{D3,D4,D5,D6,D8,D9,D14,D15}`
- Reason: bundle anchors do not record execution timing; timing is buried in run profiles and is incomplete/opaque for several dimensions.
- Impact: special acceptance concern item C is not satisfied in a clean, auditable way.
- Suggestion: add a per-dimension timing artifact or enrich `live-verification.json` with run id, route names, elapsed ms, and failure timings.

### 🔴 Blocker 3 — Final audit command in PLAN is not reproducible as written
- Location: PLAN T11 verification command vs `scripts/plan_artifacts/audit_a_share_wave.py`
- Reason: relative-path invocation crashes.
- Impact: acceptance workflow is brittle; independent reviewers cannot reliably reproduce the audit from the documented command.
- Suggestion: fix script path handling or update the documented command to pass `--project-root` / absolute paths.

### 🟡 Risk 1 — D6 remains partial on `sector_flow`
- Evidence: `D6/field-block-trace.json`, `runtime-runs/.../D6_fund_flow.json`
- Note: honest partial semantics are preserved, but this is not full live closure.

### 🟡 Risk 2 — D8 remains partial on `heat_rank`
- Evidence: `D8/field-block-trace.json`, `runtime-runs/.../D8_market_heat.json`
- Note: honest partial semantics are preserved, but this is not full live closure.

## 6. Key evidence paths

- Bundle manifest: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/bundle-manifest.json`
- Fresh final audit summary: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-summary.json`
- Fresh final audit report: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/final-audit/final-audit-report.md`
- T01 baseline root: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/execution-baseline/`
- T02 schema/scripts:
  - `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/schema/`
  - `scripts/plan_artifacts/build_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/validate_a_share_dimension_bundle.py`
  - `scripts/plan_artifacts/audit_a_share_wave.py`
- D3 sample: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs/runs/run_cn_equity_600519_20260506T051953434169Z_e4b7da7c/dimensions/D3_fundamentals.json`
- D4/D5/D6 shared run: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs/runs/run_cn_equity_600519_20260506T051628027035Z_2a60a6ce/`
- D8 dedicated partial run: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs/runs/run_cn_equity_600519_20260506T052056109252Z_0a430166/`
- D9 digest pair:
  - `.../run_cn_equity_600519_20260506T051750424798Z_3e7fa2b5/dimensions/D9_news_events.md`
  - `.../run_cn_equity_600519_20260506T051750424798Z_3e7fa2b5/dimensions/D9_news_events_index.json`
- D14 sample: `docs/execution-artifacts/a-share-remaining-dimensions-rebuild/runtime-runs/runs/run_cn_equity_600519_20260506T051532343463Z_9ab8159c/dimensions/D14_index_benchmark.json`
- D15 live branches:
  - success: `.../run_cn_equity_600061_20260506T051532141854Z_9a690cae/dimensions/D15_convertible_bond_linkage.json`
  - no mapping: `.../run_cn_equity_600519_20260506T051532577504Z_9820b726/dimensions/D15_convertible_bond_linkage.json`
  - no mapping: `.../run_cn_equity_000651_20260506T051608582734Z_c8a52610/dimensions/D15_convertible_bond_linkage.json`

## 7. Recommendation

**Do not accept yet.**

Minimum closure before acceptance:
1. Reconcile current touched-file ledger and rerun T11 to clean `overall_result = pass` in current repo state.
2. Make the T11 audit command reproducible exactly as documented.
3. Add explicit per-dimension timing evidence that records fetch / verification / failure timings in a reviewer-discoverable way.

After those three are fixed, rerun T11 from scratch and re-audit D6/D8 partial branches for whether the release wants to accept those exceptions or keep them as known gaps.
