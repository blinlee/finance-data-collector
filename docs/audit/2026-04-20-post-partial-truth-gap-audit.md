## Post Partial-Truth Gap Audit

### Overall Verdict
- PARTIAL

### Inputs Reviewed
- remediation spec:
  - `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/superpowers/specs/2026-04-20-ah-runtime-truth-remediation-design.md`
- v2 docs:
  - `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/2026-04-18-d16-d17-supplement-design-v2.md`
- prior final closure audit:
  - `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/audit/2026-04-20-ah-runtime-truth-remediation-final-spec-closure.md`
- code/runtime evidence:
  - branch / workspace verified at `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/ah-runtime-truth-remediation` on `feat/ah-runtime-truth-remediation`
  - reviewed runtime/truth/handoff code in `src/finance_data_collector/enums.py`, `providers/governance.py`, `runtime/orchestrator.py`, `runtime/rule_packet.py`, `models/rule_packet.py`, `dimensions/d16_external_context.py`, `providers/global_regime.py`, `runtime/live_fetch.py`, `providers/registry.py`
  - reviewed docs/smoke/tests in `tests/runtime/test_orchestrator.py`, `tests/e2e/test_representative_targets.py`, `tests/e2e/test_external_truth_validation.py`, `tests/cli/test_cli_smoke.py`, `README.md`, `SKILL.md`, `references/quickstart.md`, `references/known-limitations.md`, `references/artifact-interpretation.md`
  - validation evidence:
    - equivalent targeted pytest suite executed via `pytest.main([...])` and passed: 39 passed
    - representative CLI runs executed for `600519` and `00700.HK`
    - sampled run ids:
      - `tmp/reviewer-a/runs/run_cn_equity_600519_20260420T154334275713Z_8a956151`
      - `tmp/reviewer-hk/runs/run_hk_equity_00700_20260420T154350760522Z_69cce497`

### Gap Matrix
| ID | Gap / Capability | Status (Resolved / Partial / Unresolved / Cannot Verify) | Evidence | Notes |
|----|------------------|-----------------------------------------------------------|----------|-------|
| G1 | End-to-end honest `CoverageStatus.PARTIAL` for D16/D17 | Resolved | `src/finance_data_collector/enums.py:5-14`; `src/finance_data_collector/providers/governance.py:233-257`; `tests/runtime/test_orchestrator.py:242-255`; sampled `artifact_index/shared_snapshot/rule_packet` all show D16/D17 = `partial/partial` | This round genuinely removed the prior `coverage_status=available` + `runtime_state=source_gap` contradiction for D16/D17. |
| G2 | Handoff trio (`artifact_index` / `shared_snapshot` / `rule_packet`) tells the same truth for D16/D17 | Partial | sampled run `tmp/reviewer-a/...`: `artifact_index.dimensions.D16/D17`, `shared_snapshot.coverage.dimensions.D16/D17`, and `rule_packet.dimension_coverages/dimension_states` all align to `partial`; `tests/e2e/test_representative_targets.py:44-55`; `tests/runtime/test_orchestrator.py:242-255` | Truth-state alignment is now real. But semantic / contract convergence is still incomplete: D16 remains indexed as sidecar JSON, and `rule_packet` still uses a drifted schema. |
| G3 | D16 converges back to v2 digest-first external-context semantics | Partial | v2 requires Jin10 public-only primary chain and Markdown main artifact (`docs/2026-04-18-d16-d17-supplement-design-v2.md:96-145`); current routing is `cnbc_quote + stooq_public` (`src/finance_data_collector/providers/registry.py:179-188`, `src/finance_data_collector/runtime/live_fetch.py:545-865`); D16 control-plane indexes sidecar JSON (`src/finance_data_collector/runtime/orchestrator.py:806-845`, `references/artifact-interpretation.md:64-104`) | D16 now truthfully says `partial + real_fetch`, but it is still not the v2 Jin10-centered digest-first runtime. The live digest is a quote-derived macro snapshot, not the Jin10 flash/calendar/event/holiday/xnews bundle frozen by v2. |
| G4 | D16 sidecar / main artifact contract shape matches frozen v2 intent | Partial | v2 contract/supplement wants D16 main file = `D16_external_macro_geopolitical_context.md`, sidecar = events index with stable event semantics (`docs/2026-04-18-d16-d17-supplement-design-v2.md:132-175`, contract D16 section); current builder normalizes `event_id` into generic `entry_id` and generic digest-entry fields (`src/finance_data_collector/dimensions/d16_external_context.py:37-60`); sampled sidecar entries contain generic keys like `entry_id`, `institution`, `rating_action`, etc. | The repo preserved a generic digest framework, not a D16-frozen sidecar contract. This is a semantic drift, not merely a naming nit. |
| G5 | D17 converges back to frozen 8-block regime-board semantics | Partial | v2 freezes `yfinance + FRED + akshare + Jin10 ETF + local derived` (`docs/2026-04-18-d16-d17-supplement-design-v2.md:220-355`); current routing is `cnbc_quote + stooq_public + tencent_quote + local_derived` (`src/finance_data_collector/providers/registry.py:179-188`, `src/finance_data_collector/runtime/live_fetch.py:545-865`); sampled D17 keeps all 8 blocks but live coverage is still low: `equity_indices=3`, `index_futures=0`, `commodities=0`, `etf_flows=0`, with `block_coverage` showing multiple `source_gap/partial/gated_before_enablement` | The board shape is preserved and the truth is honest, but the provider stack and floor semantics are still not v2-closed. This is convergence, not closure. |
| G6 | `rule_packet` stops being a shell and converges toward contract intent | Partial | previous blocker on empty packet is materially improved: sampled packet has populated `key_metrics` and `sub_analyses`; `src/finance_data_collector/runtime/rule_packet.py:33-154`; tests assert meaningful content in `tests/runtime/test_orchestrator.py:39-49`, `tests/e2e/test_representative_targets.py:61-66`; but model still drifts from contract: `target_handle` / `run_scope_ref`, and no contract-frozen `ticker`, `score`, `max_score`, `preliminary_signal` fields (`src/finance_data_collector/models/rule_packet.py:24-60`, contract `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md:362-380`) | So the packet is no longer empty plumbing, but it is still not fully contract-faithful. |
| G7 | Old fake-success baseline in docs / smoke / representative tests is cleaned up | Resolved | `tests/e2e/test_representative_targets.py:44-55, 78-84`; `tests/cli/test_cli_smoke.py`; `references/quickstart.md:93-169`; `references/known-limitations.md`; `README.md` / `SKILL.md` | The repo no longer blesses `available + source_gap` or mostly-`source_gap` representative runs as success. The new baseline explicitly expects D16/D17 = `partial + real_fetch`. |
| G8 | Freshness / external-reality guardrails close the loop for this remediation | Partial | `tests/e2e/test_external_truth_validation.py` now exists and validates D1/D2 against Tencent + freshness; targeted suite passed. But no equivalent external validation exists for D16/D17, and no persisted manual spot-check artifact was found for their live semantics. | This blocker moved from missing to partial. The guardrail now exists, but it does not yet close D16/D17 semantic truth or provide a durable reviewer artifact for those two dimensions. |

### Blocker Re-check
| Prior Blocker | Current State (Resolved / Partial / Unresolved) | Evidence | Notes |
|---------------|-----------------------------------------------|----------|-------|
| Core A/H runtime truth restoration is not complete | Partial | representative tests and sampled runs now show `D1/D2/D3/D4/D5/D8/D14 = available + real_fetch`; `D16/D17 = partial + real_fetch`; `D6/D7/D9/D10/D11/D12` remain honest deferred/gated states | This is no longer the all-`source_gap` failure state from the prior audit, but it is still not full closure across the frozen A/H scope. |
| Truth is still not genuinely execution-derived | Resolved | active restored paths now come from real fetch execution in `src/finance_data_collector/runtime/live_fetch.py`; D16/D17 provider attempts are built from actual `_attempt(...)` calls, not route metadata alone; sampled runs show real attempted providers only on executed dimensions | The previous fake `real_fetch` / synthetic-attempt problem is materially fixed for the restored runtime path. |
| Freshness / external-reality validation remains unimplemented | Partial | `tests/e2e/test_external_truth_validation.py` now exists and passed; it checks D1/D2 against Tencent and recentness | The missing harness blocker is no longer true, but D16/D17 are still outside that closure loop. |
| `rule_packet` is still shell-like and not contract-faithful | Partial | packet content is now populated, but schema drift remains (`models/rule_packet.py`, sampled packet top-level keys) | This blocker improved substantially but is not closed. |
| Final verification guidance is not aligned with integrated repo state | Partial | docs now use `--out` and point to the focused pytest files (`references/quickstart.md:163-169`); however, in this OpenClaw exec harness the exact shell form `python -m pytest ...` still returned no collection, so verification was executed via equivalent `pytest.main([...])` | Repo guidance is much closer, but exact audit reproducibility remains environment-sensitive. |
| Fake-success baseline in tests/docs blessed degraded runs | Resolved | representative tests/docs now require restored real-fetch truth for core dims and honest `partial + real_fetch` for D16/D17 | This blocker is cleanly closed. |

### What Improved In This Round
- `CoverageStatus.PARTIAL` is now a real surfaced state rather than a missing enum/concept.
- D16/D17 no longer exhibit the prior impossible combination of `coverage_status=available` while `runtime_state=source_gap`.
- `artifact_index`, `shared_snapshot`, and `rule_packet` now agree on D16/D17 truth state for representative A-share and HK runs.
- D16/D17 in sampled representative runs are now backed by actual live-fetch execution paths, not representative/demo bodies.
- `rule_packet` is no longer empty shell plumbing; it now carries meaningful `key_metrics` and `sub_analyses`.
- Docs / smoke / representative tests have been refreshed away from the old degraded baseline, and the targeted suite passes.

### Remaining Critical Gaps
- D16 is still not the v2 Jin10 public-only digest-first runtime. It is a quote-derived macro snapshot riding `cnbc_quote/stooq_public`, while control-plane indexing still treats the JSON sidecar as the primary surfaced artifact.
- D17 is still not converged to the v2 frozen provider stack or frozen floor. The 8-block board exists, but the current live path is still `cnbc/stooq/tencent/local_derived`, and representative output remains materially underfilled.
- `rule_packet` and D16 sidecar remain contract-drifted surfaces. The packet is useful now, but not yet fully v2-faithful; D16 sidecar still uses generic digest-entry semantics instead of a D16-frozen event contract.
- External-truth closure is only partial. The guardrail now exists, but it stops at D1/D2 and does not yet audit D16/D17 live semantics.

### Recommended Next Step
- 打一轮 **v2 semantic closure patch**：先把 D16 重绑回 Jin10 public-only digest-first 主链、把 D17 重绑回 `yfinance + FRED + akshare + Jin10 ETF + local_derived` 冻结骨架，再顺手关掉 `rule_packet` / D16 sidecar contract drift，并补上 D16/D17 的 external-truth acceptance。

### Short Bottom Line
- 这轮已经把 **D16/D17 的 honest partial truth** 真正做出来了，但 **还没有把 D16/D17 的 v2 语义闭环做完**；最准确 verdict 是 **PARTIAL，不是 PASS**。
