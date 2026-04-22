# Runtime Smoke Issue Ledger

> Purpose: keep a running, issue-style record of bugs found during real runtime smoke checks.
> Scope: CLI behavior, runtime orchestration, artifact contract, provider robustness, output integrity.
> Maintenance rule: append new issues; update status/notes when fixed or re-verified.

## Metadata

- Project: `finance-data-collector`
- Ledger type: rolling issue log
- Created: `2026-04-21`
- Last updated: `2026-04-21` (extended after artifact content audit; residual follow-ups for 009/010/011 backfilled)
- Current owner: runtime / CLI / provider integration

## How to Maintain

When a new bug is found during real runs, append a new issue entry using this shape:

```md
## FDC-ISSUE-XXX — Short title
- Status: open | investigating | fixed | wontfix
- Severity: high | medium | low
- First seen: YYYY-MM-DD
- Surface: cli | runtime | provider | artifact | docs
- Repro:
  - `command here`
- Expected:
  - ...
- Actual:
  - ...
- Evidence:
  - key output / error / artifact ref
- Suspected area:
  - file.py / subsystem
- Notes:
  - optional follow-up
```

---

## FDC-ISSUE-001 — `fdc run` stdout is polluted and not clean machine-readable JSON
- Status: open
- Severity: high
- First seen: 2026-04-21
- Surface: cli
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
- Expected:
  - stdout should be a clean JSON payload if the CLI command claims JSON-style machine-readable output.
- Actual:
  - stdout is polluted by provider/runtime noise before the final JSON payload, including:
    - yfinance rate-limit warnings
    - tqdm / progress bar output
- Evidence:
  - observed output included multiple `YFRateLimitError('Too Many Requests...')` lines and progress bar frames before the final JSON object.
- Suspected area:
  - CLI output discipline
  - provider logging / warning routing
  - progress bar suppression in runtime path
- Notes:
  - This can break any caller that parses stdout as JSON.
  - stderr/stdout separation is likely not enforced consistently.

## FDC-ISSUE-002 — D17 is overly fragile against yfinance rate limiting
- Status: open
- Severity: high
- First seen: 2026-04-21
- Surface: provider
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - then inspect D17 / status output
- Expected:
  - D17 should degrade gracefully when Yahoo-family data is rate limited, without noisy repeated warnings and without making runtime reliability depend heavily on yfinance availability.
- Actual:
  - repeated `YFRateLimitError('Too Many Requests...')` warnings were emitted.
  - D17 completed as `partial` / `real_fetch`, with provider attempt showing `yfinance=runtime_failed`.
- Evidence:
  - `fdc explain 600519 D17 --out /tmp/fdc-smoke-a`
  - provider attempts showed:
    - `yfinance`: `runtime_failed`
    - `fred`: `available`
    - `akshare`: `available`
    - `jin10_etf_flows`: `available`
- Suspected area:
  - `src/finance_data_collector/runtime/live_fetch.py`
  - D17 provider stack / rate-limit handling / fast-fail logic
- Notes:
  - The run still succeeded overall, but D17 robustness is weak.
  - Later follow-up should decide whether rate-limit errors should fast-fail once instead of going through generic retry behavior.

## FDC-ISSUE-003 — `coverage_summary.datasets` appears inconsistent with dimension-level states
- Status: open
- Severity: medium
- First seen: 2026-04-21
- Surface: artifact
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - `fdc status 600519 --out /tmp/fdc-smoke-a`
- Expected:
  - dataset-level summary should be logically consistent with the dimension matrix and shared snapshot coverage.
- Actual:
  - status output reported:
    - `coverage_summary.datasets.financial_data = source_gap`
    - `coverage_summary.datasets.market_data = partial`
    - `coverage_summary.datasets.news_or_sentiment = source_gap`
  - but the dimension matrix simultaneously showed multiple dimensions as `available`:
    - `D1`, `D2`, `D3`, `D4`, `D5`, `D8`, `D14`, `D16`
  - and several news/research-style dimensions were `not_attempted_yet`, not clearly `source_gap`.
- Evidence:
  - `fdc status 600519 --out /tmp/fdc-smoke-a`
  - `shared_snapshot.json` inspection showed no obvious `coverage_summary` object at the file root, while status output still reported one.
- Suspected area:
  - coverage aggregation / summary projection logic
  - status payload builder vs shared snapshot schema alignment
- Notes:
  - This looks like a summary-layer bug rather than a raw provider-fetch bug.
  - Needs schema/path tracing from runtime artifacts to CLI status formatter.

## FDC-ISSUE-004 — Local dev entry path is easy to trip without editable install
- Status: open
- Severity: low
- First seen: 2026-04-21
- Surface: docs
- Repro:
  - from repo root, run:
  - `python -m finance_data_collector.cli --help`
- Expected:
  - local dev startup path should be obvious and documented clearly enough that the expected invocation works in a fresh environment.
- Actual:
  - before editable install, invocation failed with `ModuleNotFoundError`.
  - after `python -m pip install -e '.[dev]'`, both:
    - `python -m finance_data_collector.cli --help`
    - `fdc --help`
    worked.
- Evidence:
  - behavior reproduced during smoke validation on 2026-04-21.
- Suspected area:
  - environment bootstrap / dev onboarding clarity
  - README / quickstart expectations
- Notes:
  - This is lower priority than runtime correctness.
  - It may be a docs/onboarding gap rather than a product bug.

---

## Not filed as bug yet

### Ambiguous target normalization for `000300`
- Observation:
  - `resolve 000300` raised ambiguity between:
    - `equity:SZ000300`
    - `index:SH000300`
- Current judgment:
  - not a bug for now; behavior appears intentional and correct.

### Runtime latency / slow run duration
- Observation:
  - real runtime latency can be high.
- Current judgment:
  - intentionally deferred from this ledger pass per latest instruction.
  - investigate separately as a performance topic, not filed here yet.

## FDC-ISSUE-005 — D4 `dividend_yield` appears mis-mapped or semantically mislabeled
- Status: open
- Severity: high
- First seen: 2026-04-21
- Surface: artifact
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D4_valuation_ratios.json`
- Expected:
  - `dividend_yield` should represent a plausible dividend yield percentage for the issuer.
- Actual:
  - D4 produced:
    - `dividend_yield = 32.53`
    - `pe_ttm = 21.48`
    - `pb = 7.23`
  - `pe_ttm` / `pb` look plausible, but `dividend_yield = 32.53` is not credible as a yield for this name and likely reflects a different Eastmoney field semantic.
- Evidence:
  - artifact value observed directly in `D4_valuation_ratios.json`
  - source mapping in `runtime/live_fetch.py` currently assigns:
    - `dividend_yield = _to_float(eastmoney_data.get("f173"))`
- Suspected area:
  - Eastmoney field mapping / field semantic labeling for `f173`
  - `src/finance_data_collector/runtime/live_fetch.py`
- Notes:
  - Market cap / PB / PE remained internally plausible, so the likely issue is field-specific rather than full D4 corruption.

## FDC-ISSUE-006 — D17 global equity index block contains at least one materially wrong mapped value
- Status: open
- Severity: high
- First seen: 2026-04-21
- Surface: provider
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D17_global_regime_factor_board.json`
- Expected:
  - global spot index values should be internally coherent against closely related futures proxies.
- Actual:
  - D17 emitted:
    - `S&P 500 = 8949.4`
    - `E-mini S&P 500 = 7159.49`
  - the gap is about `25%`, which is far beyond normal spot/futures basis behavior for the same benchmark family and strongly suggests wrong row selection or wrong field/value mapping in the global spot block.
- Evidence:
  - direct artifact comparison from the same run:
    - `equity_indices["S&P 500"].price_like.latest_value = 8949.4`
    - `index_futures["E-mini S&P 500"].last = 7159.49`
  - same D17 file also showed other values needing semantic scrutiny (for example commodity labeling / units), but the S&P 500 mismatch alone is sufficient to file as a concrete bug.
- Suspected area:
  - `_fetch_akshare_bundle()` global spot row selection
  - `spot_entry("标普", ...)` token match logic over `ak.index_global_spot_em()`
  - `src/finance_data_collector/runtime/live_fetch.py`
- Notes:
  - `CSI 300 = 4768.0` matched D14 benchmark output, so the issue is not that all D17 entries are broken; it appears selective / mapping-specific.

## FDC-ISSUE-007 — Runtime artifact schemas have drifted materially from the original v2 contract
- Status: open
- Severity: high
- First seen: 2026-04-21
- Surface: artifact
- Repro:
  - compare current runtime outputs under `runs/<run_id>/dimensions/*.json`, `shared_snapshot.json`, `request.json` against:
    - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
    - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
    - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`
- Expected:
  - runtime outputs should either conform to the frozen v2 contract or the repo should explicitly replace the old contract with a new canonical one.
- Actual:
  - multiple dimension artifacts omit original top-level envelope fields like:
    - `schema_version`
    - `run_id`
    - `artifact_id`
    - `dimension_id`
    - `title`
  - several dimensions use block names that no longer match the original v2 contract.
  - digest sidecars are inconsistent: D16 sidecar is closer to contract, while D9/D10/D11 move core identity fields into `metadata` instead of top level.
  - coverage enum vocabulary drifted from `full / partial / missing / not_applicable` to `available / not_attempted_yet / source_gap / not_applicable`.
- Evidence:
  - see audit: `docs/audit/2026-04-21-runtime-output-vs-v2-contract-audit.md`
- Suspected area:
  - runtime artifact producer layer
  - shared-runtime v1 migration without explicit contract replacement
- Notes:
  - This is not a single-file bug; it is a contract governance issue.

## FDC-ISSUE-008 — Multiple v2-applicable A-share dimensions are still deferred in real runtime
- Status: open
- Severity: high
- First seen: 2026-04-21
- Surface: runtime
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect dimension coverages in `shared_snapshot.json` and individual dimension files
- Expected:
  - phase-1 applicable CN A-share dimensions should be materially implemented, not only present as empty shells.
- Actual:
  - the following dimensions were still `not_attempted_yet` / `deferred_runtime` in a real A-share run:
    - `D6`
    - `D7`
    - `D9`
    - `D10`
    - `D11`
    - `D12`
- Evidence:
  - see audit: `docs/audit/2026-04-21-runtime-output-vs-v2-contract-audit.md`
  - corresponding artifacts exist but are empty / deferred shells.
- Suspected area:
  - runtime scope enforcement vs original phase-1 ambition
  - provider route implementation backlog
- Notes:
  - This is distinct from schema drift: even if schemas were fixed, these dimensions still are not materially delivered in runtime.

---

## Per-dimension runtime issues (canonical, one dimension per entry)

## FDC-ISSUE-009 — D3 fundamentals is too thin vs intended A-share baseline
- Status: fixed
- Severity: medium
- First seen: 2026-04-21
- Surface: artifact
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D3_fundamentals.json`
- Expected:
  - D3 should cover the original intended fundamentals baseline for A-share, including company/profile + basic financial highlights + statement highlights.
- Actual:
  - current D3 only exposes a thin issuer basics slice:
    - `industry`
    - `listing_board`
    - `inception_date`
  - current artifact does not materially deliver the originally intended content depth.
- Missing / weak areas:
  - `company_profile` / richer issuer profile
  - `financial_highlights`
  - `statement_highlights`
  - business summary / website / core financial summary style fields
- Evidence:
  - `dimensions/D3_fundamentals.json`
  - original expectations documented in:
    - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
    - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md` section `8.3`
- Suspected area:
  - `src/finance_data_collector/dimensions/d3_fundamentals.py`
  - current A-share fundamentals extraction only using lightweight basics from quote/profile route
- Notes:
  - D3 is not empty, but it is materially under-delivered relative to intended A-share fundamentals coverage.
  - Resolution update (2026-04-21): fixed for A-share equity. Runtime now enriches D3 with real A-share company/profile + financial abstract data and emits `company_profile`, `financial_highlights`, and `statement_highlights` while preserving `issuer_basics` compatibility.
  - Residual follow-up (non-blocking):
    - HK / ETF D3 semantics were not expanded in this fix.
    - `financial_highlights` currently uses a pragmatic `annual-report first / latest-report fallback` summary path rather than a heavier cross-statement derived layer.

## FDC-ISSUE-010 — D4 valuation ratios has a semantic bug and incomplete valuation coverage
- Status: fixed
- Severity: high
- First seen: 2026-04-21
- Surface: artifact
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D4_valuation_ratios.json`
- Expected:
  - D4 should expose trustworthy valuation fields aligned to the intended phase-1 set and field semantics should match field names.
- Actual:
  - current D4 exposes plausible `pe_ttm` / `pb` / market-cap-style values,
  - but `dividend_yield = 32.53` is almost certainly a semantic mismatch rather than a true yield percentage.
  - current D4 is also thinner than intended.
- Missing / weak areas:
  - `ps_ttm`
  - valuation history block / time series
  - clearer `derived_metrics` for optional valuation fields
- Evidence:
  - `dimensions/D4_valuation_ratios.json`
  - code maps `dividend_yield <- eastmoney f173` in `src/finance_data_collector/runtime/live_fetch.py`
  - `32.53 / 1412.01 ≈ 2.30%`, suggesting the source value may represent dividend amount semantics rather than yield percentage semantics
- Suspected area:
  - `src/finance_data_collector/runtime/live_fetch.py`
  - Eastmoney field semantic mapping for `f173`
- Notes:
  - This issue supersedes the narrow “weird number” interpretation: the deeper problem is field semantic labeling.
  - Resolution update (2026-04-21): fixed for A-share equity. Removed the incorrect `dividend_yield <- f173` mapping, wired `akshare.stock_value_em` into the D4 runtime path, restored `ps_ttm`, and added a valuation `history` block.
  - Residual follow-up (non-blocking):
    - D4 still uses the current structured-first runtime shape rather than fully reverting to the older v2 `current/history` contract tree; broader contract alignment remains under `FDC-ISSUE-007`.
    - HK / fund valuation coverage was not materially expanded in this fix.
    - `history` is currently emitted as a full series; artifact-size/windowing policy can be revisited later if needed.

## FDC-ISSUE-011 — D6 fund flow is still a runtime stub and does not deliver actual fund-flow data
- Status: fixed
- Severity: high
- First seen: 2026-04-21
- Surface: runtime
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D6_fund_flow.json`
- Expected:
  - D6 should surface usable fund-flow information for A-share analysis.
- Actual:
  - current D6 is emitted as an empty/deferred artifact.
  - runtime does not pass real fund-flow payloads into `build_d6(...)`.
- Missing / weak areas:
  - security-level flow / main net inflow style fields
  - board / sector flow
  - market-level flow context
- Evidence:
  - `dimensions/D6_fund_flow.json` is empty / deferred in the audited run
  - `src/finance_data_collector/dimensions/d6_fund_flow.py` is a `PublicDimensionAdapterStub`
  - `src/finance_data_collector/runtime/orchestrator.py` calls `build_d6(...)` without real payload arguments
- Suspected area:
  - runtime integration backlog rather than proven upstream impossibility
- Notes:
  - This is not yet a “provider cannot supply it” conclusion; it is a “runtime never wired real fetch into D6” conclusion.
  - Resolution update (2026-04-21): fixed for A-share. Runtime now fetches and passes real D6 payloads into `build_d6(...)`, restoring execution-backed `security_flow` and `market_flow` instead of emitting an empty/deferred shell.
  - Residual follow-up (non-blocking):
    - `board_flow` is now wired as best-effort, but the Eastmoney board/sector route still shows runtime instability and can degrade to `source_gap` on some runs.
    - The core closure criterion for 011 was recovery of real execution-backed D6 payloads; board-level hardening remains a follow-up hardening item rather than a blocker for closing 011.

## FDC-ISSUE-012 — D7 A-share market structure still needs fresh current-worktree proof before closure
- Status: partial
- Severity: high
- First seen: 2026-04-21
- Surface: runtime
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D7_market_structure.json`
- Expected:
  - D7 should deliver the core A-share structure layer needed for real market-structure analysis.
- Actual:
  - historical audited runs were empty / deferred, and the latest accepted current-worktree evidence only re-confirms part of the v2 contract.
- Missing / weak areas:
  - `northbound` and `margin` still lack fresh accepted evidence from the latest explicit `PYTHONPATH=src` validation
- Evidence:
  - current-worktree import proof:
    - `finance_data_collector.runtime.live_fetch.__file__ = /home/ubuntu/.openclaw/.workspace/project/finance-data-collector.worktrees/600519-v2-issue-fix/src/finance_data_collector/runtime/live_fetch.py`
  - latest accepted explicit `PYTHONPATH=src` split validation (2026-04-22 13:03-13:08 GMT+8):
    - `dragon_tiger`: honest zero-activity block plus `seat_or_structure_meta`, `provider_observed_at=2026-04-22T05:03:19.223182+00:00`
    - `shareholder_changes`: real populated list
    - `pledge`: fast zero block via `mx_data_empty_current_pledge_query`, `provider_observed_at=2026-04-22T05:03:20.218963+00:00`
    - `northbound`: `timeout 60s env -u MX_APIKEY PYTHONPATH=src ... _fetch_a_share_northbound(ctx)` and `timeout 120s ...` both exceeded the command window, so no fresh accepted evidence was recorded in this round
    - `margin`: `timeout 60s env -u MX_APIKEY PYTHONPATH=src ... _fetch_a_share_margin(ctx)` and `timeout 120s ...` both exceeded the command window, so no fresh accepted evidence was recorded in this round
  - original six-block intent documented in `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md` section `8.7`
- Suspected area:
  - `northbound` and `margin` routes still need fresh current-worktree proof; closure still lacks a latest completed unrestricted full run artifact
- Notes:
  - D7 is one of the most important “missing A-share flavor” gaps from a user-analysis perspective.
  - Resolution update (2026-04-22): only explicit `PYTHONPATH=src` current-worktree evidence is accepted. This round newly confirms `dragon_tiger / shareholder_changes / pledge / seat_or_structure_meta`, but does not freshly confirm `northbound` or `margin`, so 012 stays `partial`.
  - `stock_gpzy_pledge_ratio_detail_em()` is not part of the default D7 validation path, and pledge now has regression coverage for both `MX` query failure fallback and `stock_gpzy_individual_pledge_ratio_detail_em(symbol)` connection-error fallback.
  - Residual blocker:
    - fresh accepted `northbound` and `margin` evidence is still missing in the latest round
    - closure still lacks a latest completed unrestricted full `run_collection(...)` artifact from the current worktree path

## FDC-ISSUE-013 — D8 market heat does not yet deliver the intended sentiment/heat layer
- Status: fixed
- Severity: medium
- First seen: 2026-04-21
- Surface: artifact
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D8_market_heat.json`
- Expected:
  - D8 should capture market heat / breadth semantics closer to the original A-share design intent.
- Actual:
  - current D8 mainly exposes:
    - `turnover`
    - `turnover_ratio`
    - `volume`
  - which makes it closer to a turnover/volume proxy than a true sentiment/heat layer.
- Missing / weak areas:
  - `heat_rank`
  - `market_breadth`
  - `limit_up_count`
  - `limit_down_count`
  - `advancers`
  - `decliners`
  - meaningful derived heat metrics (`heat_score` / `theme_heat` / `discussion_heat`)
- Evidence:
  - `dimensions/D8_market_heat.json`
  - original D8 intent documented in:
    - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
    - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md` section `8.8`
  - current implementation in `src/finance_data_collector/dimensions/d8_market_heat.py` only validates a very small set of heat/breadth fields and current runtime feed only populated turnover-like fields
- Suspected area:
  - D8 runtime source payload is too thin for the intended sentiment semantics
- Notes:
  - D8 is not empty, but it currently overstates what “market heat” means in A-share user language.
  - Resolution update (2026-04-21): fixed for A-share. Runtime now passes real heat/breadth payloads into `build_d8(...)`, including `heat_rank`, a derived `heat_score`, `breadth_snapshot` (`advancers`, `decliners`, `advance_decline_ratio`, `limit_up_count`, `limit_down_count`), `theme_heat`, and a usable `discussion_heat` proxy.
  - Residual follow-up (non-blocking):
    - `discussion_heat` currently uses a heat-detail discussion proxy (new-follower ratio style signal) rather than a direct social-discussion volume source.
    - breadth / limit-up/down currently mixes public real-time snapshot style sources with recent limit-pool style routes, so off-session timing may show slight freshness drift.

## FDC-ISSUE-014 — D9 news/events digest is scaffolded but not connected to real runtime news/event sources
- Status: fixed
- Severity: high
- First seen: 2026-04-21
- Surface: runtime
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D9_news_events.md` and `dimensions/D9_news_events_index.json`
- Expected:
  - D9 should return usable target-linked news / announcement / event items for an A-share run.
- Actual:
  - current D9 is produced from representative empty entries, resulting in an empty digest / sidecar.
- Missing / weak areas:
  - real `entries[]`
  - `event_id`
  - `date`
  - `event_type`
  - `title`
  - `source`
  - `md_anchor`
  - usable importance metadata
- Evidence:
  - `src/finance_data_collector/runtime/orchestrator.py` passes `entries=_representative_d9_entries(target_context)`
  - `_representative_d9_entries(...)` returns `[]`
  - audited D9 sidecar has `entries=[]` and `not_attempted_yet`
- Suspected area:
  - D9 source integration has not been wired into runtime yet
- Notes:
  - This is a runtime integration gap, not yet a proved “source impossible” result.
  - Resolution update (2026-04-21): fixed for A-share. Runtime now injects real D9 entries into the digest / sidecar via `eastmoney_notice` and `eastmoney_search`, and `run_collection('600519')` produces `available + real_fetch` with real `entries[]` and populated sidecar `sources`.
  - Residual follow-up (non-blocking):
    - This round only restored A-share D9; HK / other market D9 routes remain outside the current fix scope.
    - D9 currently relies on Eastmoney notice + target news search and does not yet include a broader multi-source news graph or more advanced importance-ranking logic.
    - Unrelated D17 / yfinance rate-limit noise can still appear during full runtime runs, but it does not block D9 closure.

## FDC-ISSUE-015 — D10 research/rating digest is scaffolded but not connected to real runtime research sources
- Status: fixed
- Severity: high
- First seen: 2026-04-21
- Surface: runtime
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D10_research_digest.md` and `dimensions/D10_research_index.json`
- Expected:
  - D10 should return usable research / rating / forecast items for an A-share run.
- Actual:
  - current D10 is produced from representative empty entries and emits an empty digest / sidecar.
- Missing / weak areas:
  - real `entries[]`
  - `report_id`
  - `date`
  - `institution`
  - `rating`
  - `rating_action`
  - `title`
  - `source`
  - `md_anchor`
- Evidence:
  - `src/finance_data_collector/runtime/orchestrator.py` passes `_representative_d10_entries(target_context)`
  - `_representative_d10_entries(...)` returns `[]`
  - audited D10 sidecar has `entries=[]` and `not_attempted_yet`
- Suspected area:
  - D10 source integration has not been wired into runtime yet
- Notes:
  - The digest scaffold is present, but there is no real runtime evidence layer yet.
  - Resolution update (2026-04-21): fixed for A-share. Runtime now restores D10 with real research entries fetched from AKShare / Eastmoney 个股研报, and `run_collection('600519')` produces `available + real_fetch` with populated digest / sidecar evidence.
  - Residual follow-up (non-blocking):
    - `rating_action` is currently best-effort heuristic extraction and remains `null` when the report text/title does not expose an explicit action phrase.
    - D10 sidecar still uses the shared digest schema field `entry_id`; semantically this now carries the report-id role for D10 rather than a separate `report_id` top-level key.
    - Unrelated D17 / yfinance rate-limit noise can still appear during full runtime runs, but it does not block D10 closure.

## FDC-ISSUE-016 — D11 sentiment digest skeleton exists, but the real topic-first sentiment pipeline is not wired into runtime
- Status: fixed
- Severity: high
- First seen: 2026-04-21
- Surface: runtime
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D11_sentiment_digest.md` and `dimensions/D11_sentiment_scores.json`
- Expected:
  - D11 should deliver a topic-first sentiment layer with usable source coverage and topic outputs.
- Actual:
  - runtime calls `build_d11(...)` without real source breakdown, topics, representative items, or linked D9 events.
  - result is an empty sentiment scaffold rather than a true sentiment layer.
- Missing / weak areas:
  - `source_breakdown`
  - `top_topics`
  - `representative_items`
  - `coverage_window`
  - `linked_d9_event_ids`
  - meaningful derived sentiment metrics
- Evidence:
  - `src/finance_data_collector/runtime/orchestrator.py` calls `build_d11(...)` with no real topic/source payloads
  - audited D11 sidecar is empty / `not_attempted_yet`
  - original D11 design in v2 explicitly expects topic-first sentiment rather than an empty placeholder
- Suspected area:
  - self-built crawler / topic extraction / digest pipeline not yet integrated into runtime
- Notes:
  - D11 is not failing because a single API is weak; it is absent because the intended multi-step pipeline has not been connected.
  - Resolution update (2026-04-21): fixed for A-share. Runtime now derives a real topic-first D11 payload from A-share research entries, wiring in `source_breakdown`, `top_topics`, representative entries, `coverage_window`, `linked_d9_event_ids`, and usable derived sentiment metrics, with real-fetch execution truth bound to the runtime path.
  - Residual follow-up (non-blocking):
    - `linked_d9_event_ids` is now wired structurally, but remains an honest empty list with `d9_event_linkage_unavailable` when upstream D9 event linkage is unavailable.
    - The current real D11 path is an AKShare / Eastmoney research-sentiment proxy layer, not yet the fuller self-built crawler + social-enhanced end-state originally envisioned.

## FDC-ISSUE-017 — D12 event/rule metadata is still a runtime stub and does not deliver the intended rule/event layer
- Status: fixed
- Severity: medium
- First seen: 2026-04-21
- Surface: runtime
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D12_event_rule_metadata.json`
- Expected:
  - D12 should at least start delivering the directly evidenced sub-capabilities frozen for phase 1.
- Actual:
  - resolved for the A-share runtime path.
  - runtime now passes provider-backed `actions` + `earnings_calendar` payloads into `build_d12(...)`, while also surfacing stock `trading_rules` and preserving the frozen futures-only blocks as null placeholders for equity targets.
- Delivered in fix:
  - `actions`
  - `earnings_calendar`
  - `trading_rules`
  - `contract_specs` / `rolling_schedule` / `delivery_rules` now persist as explicit null blocks for stock targets instead of collapsing into an opaque stub
- Evidence:
  - `src/finance_data_collector/runtime/live_fetch.py` now fetches A-share D12 runtime payloads from real AKShare routes
  - `src/finance_data_collector/runtime/orchestrator.py` now wires that payload into `build_d12(...)` with `real_fetch` execution truth
  - `src/finance_data_collector/dimensions/d12_event_rule_metadata.py` now emits the six-block frozen shape instead of `event_metadata/rule_metadata/futures_rule_metadata`
  - `dimensions/D12_event_rule_metadata.json` now surfaces provider-backed A-share content in runtime validation runs
- Root cause:
  - D12 builder shape had drifted from the frozen contract, and orchestrator never attached any runtime fetch payload to it, so the artifact stayed structurally present but operationally empty.
- Notes:
  - this fix intentionally closes the minimum frozen A-share baseline first; futures-side `contract_specs / rolling / delivery` still need a real route family before they can move beyond null placeholders.
  - Resolution update (2026-04-21): fixed for A-share. Runtime now restores provider-backed `actions`, `earnings_calendar`, and stock `trading_rules`, and the artifact / shared snapshot / packet truth all surface D12 as `available + real_fetch`.
  - Residual follow-up (non-blocking):
    - This round only closes the A-share path; futures-oriented `contract_specs / rolling_schedule / delivery_rules` still remain null blocks for equity targets rather than fully implemented futures routes.
    - The repo still keeps its broader structured-first outer envelope conventions, which means D12 now matches the frozen six-block data intent inside the existing contract shell rather than triggering a repo-wide contract realignment.
    - Unrelated D17 external-source rate-limit noise can still appear during full runs, but it does not block D12 artifact truth or packet handoff integrity.

## FDC-ISSUE-018 — D17 global regime/factor board is partially real but still incomplete and contains materially wrong values
- Status: fixed
- Severity: high
- First seen: 2026-04-21
- Surface: provider
- Repro:
  - `fdc run 600519 --out /tmp/fdc-smoke-a --packet --packet-master-id technical_analyst`
  - inspect `dimensions/D17_global_regime_factor_board.json`
- Expected:
  - D17 should provide a trustworthy global regime board with complete core blocks and coherent cross-asset values.
- Actual:
  - resolved to a trustworthy, provider-backed runtime baseline.
  - S&P 500 selection now uses exact code/name matching instead of fuzzy row matching, volatility has a real FRED fallback when Yahoo is unavailable, and the core `equity_indices.price_like` block now carries populated multi-window / moving-average deltas for the main supported indices.
- Missing / weak areas:
  - `equity_indices.price_like.change_5d`
  - `equity_indices.price_like.change_20d`
  - `equity_indices.price_like.change_60d`
  - `equity_indices.price_like.vs_ma20_pct`
  - `equity_indices.price_like.vs_ma60_pct`
  - usable VIX / backup-volatility depth
- Evidence:
  - `dimensions/D17_global_regime_factor_board.json`
  - `src/finance_data_collector/runtime/live_fetch.py` uses `spot_entry("标普", ...)` over `ak.index_global_spot_em()` for S&P 500 selection
  - provider attempts also show yfinance fragility in the same run
- Suspected area:
  - D17 source-row mapping logic
  - D17 field-completeness backlog
  - yfinance fallback robustness
- Notes:
  - D17 is not a shell; it is a partially real but not yet trustworthy dimension.
  - Resolution update (2026-04-21): fixed to a credible runtime baseline. The D17 path now uses exact source-row mapping for S&P 500, provider-aware merge logic across `yfinance -> FRED -> AKShare`, FRED-backed VIX fallback, and populated `price_like` deltas / MA-relative fields for the main supported global indices.
  - Residual follow-up (non-blocking):
    - `CSI 300` and `Hang Seng` still rely on AKShare spot latest when Yahoo history is unavailable, so they do not yet have the same depth of 5d/20d/60d/MA history-backed fields as the FRED-backed US/Japan indices.
    - `KOSPI` is currently omitted rather than filled with a questionable source row; this is an intentional "宁缺勿错" choice until a trustworthy source path is added.
    - `volatility` is materially usable now, but the backup depth can still be partial when only the primary VIX line is available.
