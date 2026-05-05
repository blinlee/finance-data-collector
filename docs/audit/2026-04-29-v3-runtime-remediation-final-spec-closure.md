# 2026-04-29 v3 runtime remediation final spec closure audit

- Worktree: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- HEAD: `f72e7a67a9bc037dd41b6fb32cb82e681030c692`
- Closure scope: integrated final audit for `D1 / D7 / D10 / D12 / D16 / D17`
- Verdict: **FAIL**

## Inputs reviewed

Authority / spec inputs reviewed:
1. `docs/audit/2026-04-28-v3-runtime-remediation-sequence.md`
2. `docs/audit/2026-04-28-v3-runtime-performance-route-audit.md`
3. `docs/finance-data-collector-final-freeze-V3.md`
4. `docs/superpowers/specs/2026-04-24-v3-dimension-rebuild-design.md`
5. `docs/superpowers/plans/2026-04-24-v3-dimension-rebuild.md`
6. `docs/audit/2026-04-29-v3-runtime-remediation-authority-acceptance-audit.md`

Recent remediation commits included in judgment:
- D1 `6638cd05ea65b8cfbe0e6e2687083c5d3abb9491`
- D7 `0cb471c89a7721a02408bbc247ec71e8f515ad96`
- D12 `0296f6256398d1c088329ca6c6d20689e7318c88`
- D17 `f3d8f7b1cb3c5fefa133edbfd9de614953a27af3`
- D16 `e3c21981b4e85a2c7c3e85923a08c2b3f67c8328`
- D10 `f72e7a67a9bc037dd41b6fb32cb82e681030c692`

## Evidence executed

### Environment / guard
- `./scripts/doctor` → worktree / venv / import guard passed.

### Focused test evidence
- Targeted remediation suite run via `./scripts/test ...`
- Reproduced blocking failures in:
  - `tests/runtime/test_runtime_remediation.py::test_fetch_a_share_research_digest_entries_trims_sync_dataframe_before_record_conversion`
  - `tests/runtime/test_live_fetch_d4_d12.py::test_fetch_a_share_d7_runtime_payload_handles_known_margin_and_pledge_provider_shape_errors`
  - `tests/runtime/test_orchestrator.py::test_dimension_execution_truth_does_not_treat_route_metadata_as_real_execution`
  - `tests/runtime/test_orchestrator.py::test_shared_snapshot_and_rule_packet_handoffs_keep_d13_and_dimension_truth_explicit`
  - `tests/runtime/test_orchestrator.py::test_run_collection_persists_structured_runtime_profile_events`
  - `tests/runtime/test_orchestrator.py::test_run_collection_failure_only_budget_sample_is_not_marked_optimized`
  - `tests/runtime/test_orchestrator.py::test_run_collection_degraded_budget_sample_stays_evaluable`
  - `tests/providers/test_runtime_routes.py::test_runtime_route_plan_for_default_dimensions_is_mainline_public_truth`
  - `tests/providers/test_governance.py::test_registry_exposes_mainline_public_route_plan_for_default_dimensions`

### Real runtime evidence
- Full run:
  - Command: `./scripts/fdc run 600519 --out /tmp/fdc-audit-final`
  - Run id: `run_cn_equity_600519_20260429T140250587729Z_92ac1815`
- Staged enrich:
  - Command: `./scripts/fdc enrich run_cn_equity_600519_20260429T140250587729Z_92ac1815 --out /tmp/fdc-audit-final --dimension D16 --dimension D17`
- Status / artifact inspection:
  - `./scripts/fdc status run_cn_equity_600519_20260429T140250587729Z_92ac1815 --out /tmp/fdc-audit-final`
  - Read artifacts: `D1_quote_snapshot.json`, `D7_market_structure.json`, `D10_research_index.json`, `D12_event_rule_metadata.json`, `D16_external_macro_geopolitical_context.md`, `D17_global_regime_factor_board.json`, `runtime_profile.json`

## Requirement coverage matrix

| Requirement | Evidence | Status | Judgment |
|---|---|---|---|
| Worktree / guarded execution correctness | `./scripts/doctor` passed | PASS | Guard / import boundary is correct. |
| D1 must preserve frozen route truth and real live success | Full run D1 became `available`, but live artifact uses `eastmoney_public + tencent_quote`; registry mainline routes for D1 are `akshare, eastmoney_public, tencent_quote`; frozen plan forbids Tencent/Eastmoney substitute chains | FAIL | Capability returned, but route correctness drift remains. |
| D7 must preserve full frozen block/field capability, not just shape | Live D7 marked `available`, but `northbound.holding_shares = null`, `holding_value = null`, `holding_change_shares_1d` missing, `holding_change_value_1d` missing, `seat_or_structure_meta.free_float_shares` missing, `restricted_unlock_calendar` missing | FAIL | False-available. Contract-equivalent capability not proven. |
| D10 must preserve frozen digest fields and improve sync path | Live D10 artifact carries `target_price`, `rating_action`, `forecast_revision_direction`; profile shows `566 ms` | PASS (minor gap) | Core contract/live capability restored. One sync-path trimming regression remains in tests. |
| D12 must preserve frozen event/rule metadata fields and improve sync path | Live D12 marked `available`, but `actions[].ex_date` not emitted (`effective_date` used instead), `earnings_calendar.latest_report_date` missing, `actions.applicable_to_current_market` missing, `earnings_calendar.applicable_to_current_market` missing | FAIL | False-available plus contract drift. |
| D16 must keep standard markdown + sidecar contract and real enrich path | Full run D16 `available`; staged enrich executed `jin10_jiedu`; after enrich `enrich_pending=[]` | PASS | D16 now behaves like a valid staged delivery path. |
| D17 must preserve mandatory block structure and complete live/staged capability | After full run + staged enrich, D17 still `partial`; `fx.dxy = {}` and `volatility` remains fallback-partial | FAIL | Mandatory D17 floor still not met. |
| Performance closure must beat remediation budgets with honest measurement | `runtime_profile.json` shows `full_run=150984ms > 120000`, `D1=4212ms > 3000`, `D7=33107ms > 15000`, `D12=92339ms > 8000`; D12 is worse than 10.39s baseline | FAIL | Performance red line not closed. |
| Measurement discipline must not treat degraded/failure as live-success | `_budget_sample_kind()` returns `live_success_observed` if any event is `available`; targeted tests prove degraded/failure D1 cases are misclassified | FAIL | Acceptance evidence can be overstated. |

## Functional bug findings

1. **D17 final board still incomplete after staged enrich.**
   - Real run status after enrich remains `coverage_status = partial`.
   - `D17_global_regime_factor_board.json` still contains `fx.dxy = {}` and `state.missing_reasons = ["volatility remains partial against the frozen D17 floor", "fx remains partial against the frozen D17 floor"]`.
   - This is still below frozen mandatory block floor.

2. **D7 reports `available` on block-shell presence, not on frozen field capability.**
   - Real artifact reports `coverage_status = available`.
   - Frozen northbound fields are not actually there in usable form: `holding_shares` and `holding_value` are null; one-day delta fields are absent; structure metadata still lacks `free_float_shares` and `restricted_unlock_calendar`.
   - The rebuild therefore passes shape, not capability.

3. **D12 reports `available` while still emitting drifted field semantics.**
   - Real artifact uses `effective_date` instead of frozen `ex_date`.
   - `earnings_calendar` emits `last_disclosure_date` / `last_report_period`, but frozen `latest_report_date` is absent.
   - Applicability governance exists only under `trading_rules`; frozen `actions.applicable_to_current_market` and `earnings_calendar.applicable_to_current_market` are absent.

4. **Runtime budget accounting can falsely bless non-live-success samples.**
   - `src/finance_data_collector/runtime/orchestrator.py::_budget_sample_kind()` returns `live_success_observed` whenever any event outcome is `available`.
   - In failing tests, D1 degraded/failure runs still become `live_success_observed` because the halt lookup stayed `available`.
   - This directly violates the remediation sequence rule that only real live-success samples may support optimization claims.

5. **D1 route truth is still not frozen-design compliant.**
   - Frozen design binds D1 quote fields to `akshare stock_bid_ask_em(symbol)` or `stock_zh_a_spot_em()` plus `xq` currency.
   - Current runtime/registry D1 mainline chain is `akshare -> eastmoney_public -> tencent_quote`, and the real run succeeded via Eastmoney/Tencent after AKShare failed.
   - The rebuild improved liveness, but it did so via a substitute route family that the rebuild plan explicitly forbids absent formal deviation approval.

6. **D12 sync path remains a hard latency regression.**
   - Live profile shows `_fetch_a_share_trading_rules_bundle = 79689 ms`.
   - Dimension D12 totals `92339 ms` against an `8000 ms` target and even against the earlier `10.39 s` baseline it is worse, not improved.

## Functional security / integrity findings

No standalone exploit-class security issue was identified in this closure pass.

However, two integrity blockers remain:
1. **Truth integrity:** D7/D12 can be marked `available` even when frozen capability is missing.
2. **Measurement integrity:** budget sampling currently overstates live-success and can mislabel degraded/failure runs as optimization evidence.

## Critical issues

### C1. D17 still fails the frozen mandatory floor after full run + staged enrich
- Evidence: real run `run_cn_equity_600519_20260429T140250587729Z_92ac1815` stayed `D17=partial` even after enrich.
- Evidence: `fx.dxy` empty; volatility/fx missing reasons still present.
- Why blocking: D17 is one of the six in-scope remediation dimensions; final closure requires it to be fully accepted, not partially recovered.

### C2. D7 and D12 are still false-available against the frozen field contract
- Evidence D7: missing/empty northbound core fields and missing structure metadata fields while `coverage_status=available`.
- Evidence D12: field-name/semantic drift (`effective_date`, `last_disclosure_date`, `last_report_period`) plus missing applicability fields while `coverage_status=available`.
- Why blocking: sequence/design docs require capability proof, not shape proof.

### C3. Runtime performance closure is not achieved
- Evidence from `runtime_profile.json`:
  - full run `150984 ms > 120000 ms`
  - D1 `4212 ms > 3000 ms`
  - D7 `33107 ms > 15000 ms`
  - D12 `92339 ms > 8000 ms`
- Why blocking: remediation red line explicitly requires major stability/speed improvement with live-success evidence.

## Important issues

### I1. D1 route correctness still drifts from the frozen authority
- Evidence: real D1 artifact succeeded via `eastmoney_public` and `tencent_quote`; registry mainline providers for D1 are now `("akshare", "eastmoney_public", "tencent_quote")`.
- Authority conflict: rebuild design / plan state frozen routes are binding and must not silently swap to Tencent/Eastmoney substitutes.
- Why blocking: route correctness is a hard acceptance criterion in the rebuild design.

### I2. Budget-sample classification can misreport degraded/failure runs as live-success
- Evidence: failing tests `test_run_collection_failure_only_budget_sample_is_not_marked_optimized` and `test_run_collection_degraded_budget_sample_stays_evaluable`.
- Code cause: `_budget_sample_kind()` treats any `available` event as `live_success_observed`.
- Why blocking: this corrupts the closure evidence for performance claims.

## Minor issues

### M1. D10 sync-path trimming invariant regressed
- Evidence: failing test `test_fetch_a_share_research_digest_entries_trims_sync_dataframe_before_record_conversion`.
- Impact: performance/detail regression only; current live D10 output still meets the core contract and budget.

### M2. D7 edge-case resilience still drops `margin.trade_date` on known provider-shape errors
- Evidence: failing test `test_fetch_a_share_d7_runtime_payload_handles_known_margin_and_pledge_provider_shape_errors`.
- Impact: edge-case degradation path still incomplete, though this specific live run returned `trade_date`.

### M3. Internal governance/tests are inconsistent about D1 truth
- Evidence: new authority-remediation tests bless Eastmoney/Tencent D1 fallback while older governance/route tests still assert AKShare-only mainline truth.
- Impact: repository currently encodes conflicting acceptance narratives.

## Overall conclusion

**Final verdict: FAIL.**

The remediation run clearly improved parts of the system:
- D1 now returns live quote data instead of collapsing to `source_gap`.
- D10 live contract is materially closer to authority and performs well.
- D16 staged enrich is real and closes its pending path.
- D17 ETF staged enrich is now live.

But the integrated authority/spec closure is still not achieved because:
- D17 remains partial after the full prescribed flow,
- D7 and D12 still overstate availability while missing frozen capability,
- D1 still drifts from frozen route authority,
- and the runtime/performance acceptance evidence itself is not trustworthy yet.

**Closeout statement:** no closeout. Critical and Important blockers remain.