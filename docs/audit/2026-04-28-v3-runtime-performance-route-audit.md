# finance-data-collector v3 runtime performance / route audit

- Date: 2026-04-28
- Scope: implemented dimensions `D1 / D7 / D10 / D12 / D16 / D17`
- Workspace: `.worktrees/fdc-v3-rebuild-20260426`
- Auditor: huangdi
- Contract source of truth: `docs/finance-data-collector-final-freeze-V3.md`

## Executive summary

Current runtime slowness is systemic rather than incidental.

The dominant issues are:
1. heavy public-web / unofficial provider routes placed directly on the synchronous runtime path;
2. route implementations that fan out serially across days, list endpoints, and detail enrich steps;
3. test entrypoints that validate a single dimension by invoking full `fdc run` collection;
4. environment ambiguity where Python imports may resolve to the root tree instead of the active worktree unless the guarded worktree entrypoint is used.

This is not a "just raise timeout" problem. The required fix is architectural: split sync vs cache vs async-enrich paths, remove heavyweight fallbacks from the mainline, and refactor tests to stop using full-collection CLI runs as single-dimension truth checks.

**Important scope constraint:** this audit recommends **execution-model optimization only**. It does **not** recommend deleting any already-frozen field, block, or user-visible capability. Where a route is too slow or unstable for the sync path, the correct remedy is to preserve the field / capability via cached or async-enrich delivery with honest status semantics.

**Evidence discipline constraint:** any future optimization of provider selection, route substitution, or fallback ranking must first回链 `docs/2026-04-21-ah-v2-frozen-techstack-reference-links.md` 这一 central canonical reference doc；若该表未覆盖目标 provider / route，则必须先补 canonical reference 并登记，再开始实现；不得凭记忆或推断直接改路由。

---

## Audit criteria

- [x] Route-level performance
- [x] Provider stability / failure mode
- [x] Sync-path suitability
- [x] Test-entry realism
- [x] Worktree execution correctness
- [x] Comparison against reference AKShare-based repositories
- [x] Preservation of frozen field / feature contract

---

## Critical findings

| ID | Severity | Location | Issue | Recommendation |
|----|----------|----------|-------|----------------|
| C1 | Critical | `tests/e2e/test_external_truth_validation.py`, `src/finance_data_collector/runtime/orchestrator.py::run_collection` | Single-dimension e2e checks are implemented by invoking full CLI collection, so slow or unstable dimensions compound and produce misleading failures/timeouts. | Split route-level truth tests from full-collection smoke tests, and add a formal dimension-scoped execution path. |
| C2 | Critical | `src/finance_data_collector/runtime/live_fetch.py::_fetch_jin10_macro_bundle`, `::fetch_external_runtime_bundle` | D16 sync path performs multi-day serial fan-out, and D16/D17 are coupled into one synchronous external bundle. | Split D16 and D17 execution boundaries before route-by-route trimming; preserve complete fields/capabilities via cache/enrich rather than deletion. |
| C3 | Critical | `src/finance_data_collector/runtime/live_fetch.py::fetch_d1_runtime_payload` | D1 sync quote path uses unstable public calls and a heavyweight full-market spot fallback for a single target quote. | Remove the full-market fallback from the synchronous runtime path; preserve D1 contract via honest degrade / cache / enrich instead of sweeping the market table inline. |
| C4 | Critical | worktree execution environment | Shell-based checks imported the root-tree package rather than the active worktree package unless worktree path priority was forced. | Keep hard guard in local tooling / tests and require guarded entrypoints for perf / smoke / audit runs. |

---

## High priority findings

| ID | Severity | Location | Issue | Recommendation |
|----|----------|----------|-------|----------------|
| H1 | High | `src/finance_data_collector/runtime/live_fetch.py::fetch_a_share_d7_runtime_payload` | D7 synchronously serializes six sub-blocks, including slower and less stable structure / shareholder paths. | Parallelize D7 sub-block fetches only after minimal provider budget/coalescing is in place; migrate heavy blocks off the sync path without dropping their fields. |
| H2 | High | `src/finance_data_collector/runtime/live_fetch.py::_fetch_a_share_research_digest_entries` | D10 research digest fetch is heavy enough to dominate runtime for a dimension that is not strictly quote-critical. | Put D10 on short cache; keep sync path limited to a recent digest snapshot while preserving full D10 capability via deeper on-demand/enrich flow. |
| H3 | High | `src/finance_data_collector/runtime/live_fetch.py::fetch_external_runtime_bundle` | D16 + D17 provider families are always fetched synchronously as one external bundle. | Convert external bundle assembly to distinct fast-path execution boundaries, then layer enrich composition on top. |
| H4 | High | `src/finance_data_collector/runtime/live_fetch.py::_fetch_akshare_bundle`, `_fetch_a_share_structure_meta`, `_fetch_akshare_bid_ask_snapshot` | JSON/connection failures from public routes are frequent enough that they must be treated as normal provider behavior, not rare exceptions. | Add cache, stale fallback, circuit-breaker / provider budgeting, and route-level degraded states. |

---

## Evidence and measured timings

### Important environment note

Initial shell measurements were misleading because Python resolved to the root project package.

All final timings below were taken from the active worktree path with explicit worktree priority and should be reproduced only through guarded project entrypoints.

### Dimension-level timings

| Dimension / bundle | Measured runtime | Notes |
|---|---:|---|
| `fetch_d1_runtime_payload` | `38.91s` | unstable quote path + heavy fallback chain |
| `fetch_a_share_d7_runtime_payload` | `24.20s` | six serial blocks |
| `fetch_a_share_d10_runtime_payload` | `34.61s` | research digest dominates |
| `fetch_a_share_d12_runtime_payload` | `10.39s` | earnings calendar is the main cost |
| `_fetch_jin10_macro_bundle` | `62.22s` | multi-day serial Jin10 fan-out |
| `_fetch_jin10_etf_bundle` | `6.45s` | acceptable alone, expensive when bundled |
| `_fetch_fred_bundle` | `2.65s` | relatively healthy |
| `_fetch_yfinance_bundle` | `0.16s` | failed by rate limit, not by latency |
| `_fetch_akshare_bundle` | `1.38s` in one run, `54.63s` observed elsewhere | unstable; failure mode varies |

### D1 sub-route timings

| Route | Runtime | Result |
|---|---:|---|
| `_resolve_cn_a_snapshot_trade_date` | `1.02s` | ok |
| `_fetch_xq_individual_snapshot` | `0.54s` | `KeyError: 'data'` |
| `_fetch_akshare_bid_ask_snapshot` | `1.40s` | `JSONDecodeError` |
| `_fetch_cn_a_halt_rows` | `0.60s` | ok |
| `_fetch_akshare_spot_snapshot` | `15.52s` | `RemoteDisconnected` |

### D7 sub-route timings

| Route | Runtime | Result |
|---|---:|---|
| `_fetch_a_share_northbound` | `3.07s` | ok |
| `_fetch_a_share_margin` | `11.74s` | ok |
| `_fetch_a_share_dragon_tiger` | `0.26s` | ok |
| `_fetch_a_share_shareholder_changes` | `6.00s` | ok |
| `_fetch_a_share_pledge` | `4.24s` | ok |
| `_fetch_a_share_structure_meta` | `1.88s` | `JSONDecodeError` |

### D10 / D12 sub-route timings

| Route | Runtime | Result |
|---|---:|---|
| `_fetch_a_share_research_digest_entries` | `23.63s` | ok |
| `_fetch_a_share_actions` | `0.55s` | ok |
| `_fetch_a_share_earnings_calendar` | `8.87s` | ok |

### External provider family observations

| Provider family | Runtime / outcome | Interpretation |
|---|---|---|
| `yfinance` | rate-limited in `0.16s` | not slow, but unstable as a required synchronous dependency |
| `fred` | `0.40s ~ 2.65s` | relatively stable and sync-suitable |
| `akshare` global bundle | `JSONDecodeError`, sometimes high runtime | unstable public route family |
| `jin10_public_macro` | `62.22s` | architecturally too heavy for sync mainline |
| `jin10_etf_flows` | `6.45s ~ 8.85s` | tolerable as cached enrich, expensive as mandatory sync dependency |

---

## Reference repository comparison

### 1. `China Stock Analysis`

Observed traits:
- positioned as low-frequency / value-investing analysis;
- explicitly uses retry and same-day cache files;
- uses AKShare primarily for research / screening / financial analysis;
- not designed as a multi-dimension synchronous runtime collector.

Interpretation:
- this repository demonstrates that AKShare works well for research-style and low-frequency workflows;
- it does **not** prove that AKShare should be wired into a synchronous all-dimension runtime path with strict latency expectations.

### 2. `AkShare Stock`

Observed traits:
- adapter layer isolates AKShare function drift;
- short-cache policy is explicitly documented;
- natural-language query flow executes only the requested capability path, not a full multi-dimension collection bundle;
- includes route fallback, but organized per feature rather than as a monolithic collector path.

Interpretation:
- this repository uses AKShare in a lighter, more query-scoped way;
- the key lesson is execution granularity and cache discipline, not that the project is allowed to drop fields/features.

### Comparison conclusion

We are not simply "using AKShare wrong" in the sense of calling the wrong package. The bigger issue is **execution model mismatch**:
- reference repositories use AKShare mostly for low-frequency analysis or query-scoped calls;
- our collector currently uses several heavy / unstable public routes as mandatory synchronous ingredients in a full-dimension runtime path.

The remedy is to change execution semantics while preserving the frozen field/feature contract.

---

## Root-cause analysis by layer

### Layer A — route selection mismatch
Heavy or unstable routes are on the sync path:
- full-market spot fallback for D1;
- public-web style structure and shareholder data;
- multi-period disclosure scans;
- Jin10 macro fan-out and detail enrich;
- D17 all-provider sync aggregation.

### Layer B — fetch-shape inefficiency
Patterns repeatedly observed:
- list endpoint then local filtering;
- multi-day serial loops;
- list + detail enrich fan-out;
- sync execution of data that is naturally cacheable.

### Layer C — orchestrator composition
`fetch_external_runtime_bundle()` and current dimension fetch orchestration make too many slow public families mandatory for a single collection.

### Layer D — test entrypoint inflation
Dimension truth tests go through CLI full collection instead of testing the actual dimension execution surface directly.

### Layer E — environment ambiguity
Worktree vs root-tree import ambiguity can invalidate audit findings and hide/falsify fixes.

### Layer F — contract preservation risk
Without explicit guardrails, runtime optimization can accidentally mutate or shrink the frozen field/feature contract. That must be treated as a governance risk, not an acceptable shortcut.

---

## Recommendations

## Immediate (P0)

1. **D16 / D17 boundary split first**
   - separate fast runtime surfaces before trimming internals;
   - break the shared external failure domain before further optimization.

2. **Keep worktree execution correctness enforced**
   - guarded entrypoints only;
   - print module path at test/audit start;
   - fail fast when import path escapes the active worktree.

3. **Split test layers and add dimension-scoped execution**
   - route-level truth tests;
   - dimension assembly tests;
   - dedicated full-collection smoke tests;
   - formal selected-dimension execution surface.

4. **Define latency / stale / provider budgets and add per-route timing instrumentation**
   - emit route latency and provider outcome in a structured way;
   - make completion measurable after the execution boundary is corrected.

## Short-term (P1)

1. **D1**
   - remove full-market fallback from synchronous path;
   - preserve fields via honest degrade/cache/enrich;
   - cache quote snapshots for `30~60s`.

2. **Minimal provider governance before parallelization**
   - request coalescing;
   - per-provider concurrency cap;
   - short failure memory / breaker.

3. **D16**
   - split into `fast index` vs `enriched context`;
   - remove `jiedu` and `xnews detail` from sync path;
   - introduce provider request budget and capped enrich count;
   - keep standard-run markdown artifact + sidecar contract visible.

4. **D17**
   - keep stable sync backbone;
   - make yfinance/akshare/Jin10 ETF enrich cached/staged at the execution layer;
   - preserve complete D17 mandatory block contract and provider governance visibility through staged delivery.

## Medium-term (P2)

1. **D7**
   - parallelize sub-block fetches after provider-budget skeleton exists;
   - move `shareholder_changes` and `structure_meta` out of mandatory sync path while preserving block semantics.

2. **D10 / D12 cache tiering**
   - D10 short-cached digest snapshot;
   - D12 day-cached earnings calendar.

3. **Artifact honesty / provenance front-loading**
   - `cached`
   - `enrich_pending`
   - `cache_age`
   - `fallback_used`
   - explicit degraded/source-gap semantics

## Later (P3)

1. **Evaluate richer fast-path vs enrich-path artifact split**
2. **Deeper provider adapter isolation**

---

## Dimension-by-dimension target state

| Dimension | Current issue | Desired state |
|---|---|---|
| D1 | unstable quote + heavyweight fallback | single-target fast quote only, cache, honest degrade, full fields preserved |
| D7 | six serial blocks including unstable public routes | parallel blocks, heavy structure data cached or async, block contract preserved |
| D10 | expensive research digest path | short-cached digest snapshot, full research capability preserved via deeper path |
| D12 | multi-period disclosure scan | cached earnings calendar + lighter sync rules/actions |
| D16 | serial Jin10 macro fan-out | fast macro index sync + async enrich, no feature deletion, markdown+sidecar contract preserved |
| D17 | all-provider sync aggregation | sync stable core + staged enrich, mandatory block structure and provider governance visibility preserved |

---

## Suggested delivery sequence

1. split D16 / D17 external execution boundaries;
2. keep guarded execution correctness;
3. add dimension-scoped execution and split e2e / route-level tests;
4. define budgets and add timing profiler;
5. remove D1 heavy sync fallback without shrinking D1 contract;
6. add minimal provider budget + request coalescing;
7. move D16/D17 enrich work off sync path while preserving D16 markdown+sidecar and D17 mandatory block structure;
8. move D7 heavy structure/shareholder blocks to cache/async;
9. short-cache D10 and D12;
10. front-load artifact honesty / provenance states.

---

## Final acceptance hook

Any final closure / acceptance write-up for this optimization track must explicitly report:

1. **Field / feature preservation proof**
   - no frozen field deleted
   - no promised feature silently removed
   - any sync-path removal is shown as execution-path re-tiering rather than capability deletion

2. **Measured runtime improvement vs current baseline**

| Target path | Current baseline |
|---|---:|
| `fetch_d1_runtime_payload` | `38.91s` |
| `fetch_a_share_d7_runtime_payload` | `24.20s` |
| `fetch_a_share_d10_runtime_payload` | `34.61s` |
| `fetch_a_share_d12_runtime_payload` | `10.39s` |
| `_fetch_jin10_macro_bundle` | `62.22s` |
| `_fetch_jin10_etf_bundle` | `6.45s` |
| `_fetch_fred_bundle` | `2.65s` |
| `_fetch_yfinance_bundle` | `0.16s` *(rate-limited; not a stable-success target)* |
| `_fetch_akshare_bundle` | `1.38s ~ 54.63s` |

3. **Stability improvement proof**
   - which `JSONDecodeError` / `RemoteDisconnected` / rate-limit paths were eliminated, reduced, cached, gated, or honestly degraded
   - which routes were moved to sync / cache / enrich layers

4. **Contract honesty proof**
   - `coverage_status` remains contract-compatible
   - cache / enrich / provenance fields do not impersonate coverage state

## Final assessment

**Is this fixable without replacing AKShare?** Yes.

**Is AKShare itself the only problem?** No.

The main failure is the current architecture using:
- unstable public-web style sources,
- heavyweight list/detail fan-out,
- and full synchronous collection semantics
for a path that needs predictable runtime behavior.

The correct remedy is not merely retry/timeout inflation. It is:
- route tiering,
- cache tiering,
- async enrich,
- provider budgeting,
- test-entry decomposition,
- and strict preservation of the frozen field/feature contract.

In short:

> **optimize execution, not output scope.**

No frozen field or user-promised capability should disappear as a side effect of performance work.