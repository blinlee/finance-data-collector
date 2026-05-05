# 2026-05-03 A股 live 维度验收审计报告

- Worktree: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/fdc-v3-rebuild-20260426`
- Frozen truth source: `docs/finance-data-collector-final-freeze-V3.md`
- Audit scope: **A-share only**
- Target used for live verification: `600519` / `SH600519`（贵州茅台）
- Dimensions audited: `D1 / D2 / D7 / D10 / D12 / D16 / D17`
- Audit method: **real online fetch, dimension-by-dimension acceptance**
- Audit stance: this report evaluates **real fetched data**, not tests, mocks, fixture payloads, or source-only claims

---

## 1. Audit objective

This audit verifies whether the current worktree can, for the A-share scope frozen in V3, actually fetch real data for the required live-wave dimensions and produce artifacts whose:

1. runtime state is honest;
2. field surfaces materially match the V3 frozen design;
3. data looks real rather than placeholder or fabricated;
4. freshness is acceptable for the market/time context;
5. known gaps are surfaced honestly rather than masked as success.

This is a **live acceptance audit**, not a unit/integration test summary.

---

## 2. Execution method

### 2.1 Runtime path used
The audit used the current runtime orchestration path for each dimension, with `selected_dimensions=[Dx]`, against the real A-share target `600519`.

### 2.2 Market/time context
Audit execution date was **2026-05-03**. For A-share quote/history freshness judgments, the latest expected valid trading session was **2026-04-30**, because the audit ran on a non-trading day / holiday window.

### 2.3 Acceptance dimensions
For each dimension, the audit checked:

- runtime status (`available` / `partial` / etc.)
- elapsed fetch time
- artifact presence
- field presence vs frozen V3 expectation
- evidence of real external data
- freshness / recency
- honesty about gaps / failures / fallback

---

## 3. Executive summary

## Verdict by dimension

| Dimension | Verdict | Summary |
|---|---|---|
| D1 | PASS | Real quote + orderbook + trading status fetched; freshness is acceptable for market-closed context |
| D2 | PASS | Real daily bars + 1-minute intraday window fetched; field shape and recency are strong |
| D7 | WARN | Real structure data exists, but northbound core holding fields are null despite applicability=true |
| D10 | PASS | Real research digest with 12 recent entries; content and markdown evidence are credible |
| D12 | FAIL | Partial only; `trading_rules` block failed and is explicitly missing |
| D16 | WARN | Real macro/geopolitical digest exists, but holiday/time-context remains `source_gap` |
| D17 | WARN | Real cross-asset board exists, but volatility / exact DXY / WTI history remain partial |

## Overall judgment

- The worktree **does fetch real data** for the A-share live-wave; this is not a fake-data or placeholder-only system.
- The strongest live acceptance dimensions in this audit are: **D1 / D2 / D10**.
- **D7** is materially populated but not fully clean against the frozen expectation.
- **D12 / D16 / D17** are **not fully accepted** under the V3 frozen standard because they remain partial or missing important required blocks.

### Field-completeness summary
- **Field-complete or materially field-aligned**: `D1`, `D10`
- **Semantically complete but naming/shape drift exists**: `D2`
- **Structurally present but important frozen fields remain null or partial**: `D7`, `D16`, `D17`
- **Not field-complete**: `D12`

---

## 4. Detailed findings by dimension

## 4.1 D1 — 实时行情 / 快照

### Runtime outcome
- Runtime state: `available`
- Coverage status: `available`
- Elapsed time: **6.28s**
- Artifact: `D1_quote_snapshot.json`

### Real-data evidence observed
The artifact contained real-looking market data rather than placeholders, including:
- `quote.last_price = 1384.79`
- `quote.prev_close = 1401.17`
- `quote.open = 1400.0`
- `quote.high = 1401.17`
- `quote.low = 1380.0`
- `quote.turnover_amount = 7316111748.0`
- `quote.volume_shares = 5275300`
- 5-level bid/ask orderbook
- `trading_status.is_halted = false`
- `trading_status.limit_state = normal`

### Provider / route evidence
Observed provider attempts included:
- `akshare` quote snapshot route attempted but failed on one path
- `eastmoney_public` quote route available
- `tencent_quote` route available
- `akshare` halt registry route available

This is acceptable as an honest multi-provider runtime path; the artifact did not pretend the failed route succeeded.

### Freshness judgment
- `quote.trade_date = 2026-04-30`
- audit date = `2026-05-03`

Given weekend/holiday timing, `2026-04-30` is the correct latest-trading-day freshness and should **not** be considered stale in this audit context.

### Contract / field judgment
D1 materially satisfies the frozen V3 expectations for:
- `quote.*`
- `orderbook_lite.*`
- `trading_status.*`

### Issues noted
- `display_name` remained `SH600519` rather than the human company name.
- Primary quote truth landed via Eastmoney/Tencent rather than a clean AKShare-only path.

### Field completeness vs V3
- `quote.*`: materially complete against the frozen D1 quote surface.
- `orderbook_lite.*`: materially complete.
- `trading_status.*`: **not fully identical to V3**. The live artifact clearly carries `is_halted`, `tradable`, and `limit_state`, but the frozen field `halt_reason` was not observed in the available run because the target was not halted. In addition, the artifact currently exposes extra runtime-facing fields such as `market_status` / `session_phase` that are useful but are not part of the frozen minimum.

### D1 verdict
# PASS

---

## 4.2 D2 — 历史 K 线 / 分时

### Runtime outcome
- Runtime state: `available`
- Coverage status: `available`
- Elapsed time: fast, successful single-run completion
- Artifact: `D2_price_window.json`

### Real-data evidence observed
The artifact contained:

#### `recent_bars`
- frequency = `1d`
- **60 daily bars**
- OHLC / volume / turnover / change_pct values populated
- latest bar date = `2026-04-30`

#### `intraday_window`
- frequency = `1m`
- session date = `2026-04-30`
- minute bars populated through `15:00:00+08:00`
- OHLC + `volume_shares` + `turnover_cny` populated

#### Derived metrics
- `return_20d`
- `return_5d`
- `vs_ma20_pct`
- `vs_ma5_pct`

### Freshness judgment
The latest daily and intraday data align with the most recent valid trading session. For a non-trading audit date, freshness is acceptable.

### Contract / field judgment
D2 materially satisfies the frozen V3 expectations for:
- `recent_bars.frequency`
- `recent_bars.adjustment`
- `recent_bars.bars[]`
- `intraday_window.frequency`
- `intraday_window.session_date`
- `intraday_window.bars[]`
- `intraday_window.coverage_note`

### Field completeness vs V3
- Structural completeness is strong: `recent_bars.frequency`, `recent_bars.adjustment`, `recent_bars.bars[]`, `intraday_window.frequency`, `intraday_window.session_date`, `intraday_window.bars[]`, and `intraday_window.coverage_note` were all observed.
- **Naming drift exists**: V3 freezes `turnover_amount`, while the live artifact exposes `turnover_cny` inside both daily and intraday bars. Semantically the field is there, but it is **not byte-for-byte aligned** with the frozen name.

### D2 verdict
# PASS

---

## 4.3 D7 — 市场结构类

### Runtime outcome
- Runtime state: `available`
- Coverage status: `available`
- Elapsed time: **18.4s**
- Artifact: `D7_market_structure.json`

### Real-data evidence observed
The artifact contains clearly non-placeholder structure data, including:
- `margin` with financing balance / buy / repayment / lending figures
- `pledge` with pledge count and pledged ratio
- `shareholder_changes` history entries
- `top10_shareholders` structure list
- `dragon_tiger` status surface
- `southbound` applicability gate
- `northbound` structure object

Examples:
- `margin.financing_balance = 17972061262.0`
- `pledge.pledge_count = 7`
- `pledge.pledged_ratio = 0.0006`
- `top10_shareholders[0].holder_name = 中国贵州茅台酒厂(集团)有限责任公司`

### Contract / field judgment
Large parts of D7 are populated and look real.

### Main problem
The most important issue is the `northbound` block:
- `applicable = true`
- but core fields are null:
  - `holding_shares = null`
  - `holding_value = null`
  - `holding_pct_total_shares = null`

This means the route is not fake, but the result is not fully complete against the intended D7 freeze semantics.

### Field completeness vs V3
- The expected D7 block structure is present: `northbound`, `southbound`, `margin`, `dragon_tiger`, `shareholder_changes`, `pledge`, `seat_or_structure_meta`.
- `margin` and `pledge` are materially complete enough for live acceptance reading.
- **Frozen-field incompleteness remains in `northbound`**: fields equivalent to the V3 core holdings surface were present as keys but remained null (`holding_shares`, `holding_value`, and related holdings semantics).

### D7 verdict
# WARN

Reason: real structure data exists, but an important frozen block is only partially realized.

---

## 4.4 D10 — 研报 / 机构评级 / 盈利预测

### Runtime outcome
- Runtime state: `available`
- Coverage status: `available`
- Elapsed time: fast single-run completion
- Artifacts:
  - `D10_research_index.json`
  - `D10_research_digest.md`

### Real-data evidence observed
Observed from the live run summary:
- `entry_count = 12`
- coverage window = `2026-04-23 → 2026-04-29`
- recent institutions include:
  - 万联证券
  - 开源证券
  - 山西证券
  - 中邮证券
  - 西南证券
- ratings include:
  - `增持`
  - `买入`

The markdown digest contained real-looking entries with:
- dates
- institution names
- ratings
- EPS forecasts
- forecast revision labels
- PDF evidence refs

### Freshness judgment
For research-digest semantics, a 2026-04-23 to 2026-04-29 coverage window is fresh and credible in this audit context.

### Contract / field judgment
D10 materially satisfies the V3 digest-first requirement for:
- retained entries
- digest markdown
- source breakdown
- top topics
- forecast details / evidence refs

### Field completeness vs V3
- Top-level digest surface is materially aligned with V3: `entries`, `source_breakdown`, `top_topics`, `coverage_window`, and digest markdown were observed.
- Entry-level frozen fields such as title / source / date / institution / rating / rating-action style semantics were all evidenced in the retained live entries.
- No meaningful placeholder behavior was observed.

### D10 verdict
# PASS

---

## 4.5 D12 — 事件与制度元数据

### Runtime outcome
- Runtime state: `partial`
- Coverage status: `partial`
- Elapsed time: **15.68s**
- Artifact: `D12_event_rule_metadata.json`

### Real-data evidence observed
The artifact contains real structured data for:
- `actions`
- `buybacks`
- `earnings_calendar`
- multiple dividend / repurchase records

Examples include:
- 2026-04-17 dividend-related action rows
- multiple repurchase progress / report notices
- earnings disclosure metadata

### Honest failure evidence
The artifact index explicitly records:
- `missing_reasons = ["missing_block:trading_rules"]`

Provider attempts also show a concrete runtime failure:
- `AKShare A-share trading-rules route executed: KeyError ...`

This is honest and useful, but it is still a real acceptance failure.

### Contract / field judgment
Under the V3 frozen truth source, D12 must cover more than actions/calendar alone; `trading_rules` is part of the required frozen contract surface.

That block is currently missing.

### Field completeness vs V3
- The dimension is **not field-complete against V3**.
- Real content was observed for `actions`, `buybacks`, and `earnings_calendar`.
- The decisive frozen-field failure is `trading_rules`, which remained missing because the corresponding route failed at runtime.
- Because `trading_rules` is part of the frozen D12 contract, D12 cannot be accepted as field-complete.

### D12 verdict
# FAIL

Reason: not fake data, but incomplete against the frozen requirement. The missing `trading_rules` block prevents acceptance.

---

## 4.6 D16 — 外部宏观 / 地缘 / 政策冲击

### Runtime outcome
- Runtime state: `partial`
- Entry count: **26**
- Artifacts:
  - `D16_external_macro_events_index.json`
  - `D16_external_macro_geopolitical_context.md`

### Real-data evidence observed
This dimension clearly returned real macro/geopolitical context data rather than placeholder text.
Observed structure includes:
- macro releases
- policy/geopolitical events
- background explainers
- source breakdown
- top topics
- digest markdown with concrete content

Summary evidence:
- `source_breakdown` shows populated `jin10_event`, `jin10_calendar`, and `jin10_xnews`
- markdown body contains concrete recent event lines and explainers

### Main problem
`derived_metrics.section_coverage` explicitly reports:
- `macro_releases = available`
- `policy_or_geopolitical = available`
- `background_explainers = available`
- `holiday_time_context = source_gap`

So the system is honest, but not fully complete.

### Contract / field judgment
D16 is materially alive and useful, but still partial against the frozen expectation because the holiday/time-context section is not fully realized.

### Field completeness vs V3
- The expected top-level digest surfaces were observed: `entries`, `source_breakdown`, `top_topics`, `derived_metrics`, and `uncertainty_flags`.
- `derived_metrics.section_coverage` also carried the expected section axes, but one of them (`holiday_time_context`) remained a `source_gap`.
- So D16 is structurally close, but **not fully complete in realized content** under the frozen requirement.

### D16 verdict
# WARN

Reason: real external-context data exists, but the dimension remains partial.

---

## 4.7 D17 — 全球市场联动 / 全球 regime / factor board

### Runtime outcome
- Runtime state: `partial`
- Artifact: `D17_global_regime_factor_board.json`

### Real-data evidence observed
The artifact contains strong signs of real cross-asset data, including:
- global equity indices
- index futures
- FX (`DXY` + broad USD proxy)
- US 2Y / 10Y rates
- commodities
- ETF flows (`GLD`, `SLV`)
- relative-value factors

Examples observed:
- Nasdaq / Dow / Nikkei / CSI300 / HSI rows
- ETF flow rows for `GLD` and `SLV`
- `us10y_minus_us2y_bps`
- `gold_silver_ratio`

### Honest partial evidence
The dimension itself states unresolved partials, including:
- volatility block partial
- exact DXY history partial
- WTI history stability partial

The runtime message also reports:
- `yfinance` rate-limited failure
- usable fallback through `fred`, `akshare`, `jin10_etf_flows`, `local_derived`
- `volatility remains partial against the frozen D17 floor`

### Contract / field judgment
D17 is real and useful, but the frozen floor is not fully satisfied. The system is honest about this and does not over-claim.

### Field completeness vs V3
- The main top-level board blocks were observed in the live artifact, including equity indices, index futures, FX, rates, ETF flows, relative-value factors, and derived metrics.
- However, V3 completeness is not just about block presence; it also requires the blocks to stand up as real, sufficiently complete data surfaces. Here the volatility / exact DXY-history / WTI-history side still remains partial.
- Therefore D17 is **structurally present but not fully frozen-complete in realized coverage**.

### D17 verdict
# WARN

Reason: strong real board exists, but still partial under the frozen V3 acceptance bar.

---

## 5. Cross-dimension observations

## 5.1 This is not a fake-data system
Across the audited dimensions, the runtime clearly pulled real external data:
- concrete quotes
- real OHLCV bars
- real shareholder / pledge / financing figures
- real research reports with institutions and PDF refs
- real macro events and xnews explainers
- real global market board data and ETF flow rows

This audit did **not** observe a system that merely returns placeholders while pretending success.

## 5.2 Honest partial states are present
A positive property of the current runtime is that it does not flatten every imperfect route into fake `available`.
Observed examples:
- D12 explicitly reports `missing_block:trading_rules`
- D16 explicitly reports `holiday_time_context = source_gap`
- D17 explicitly reports volatility / DXY / WTI partials

This honesty is good governance, but it still means those dimensions are not fully accepted yet.

## 5.3 Freshness generally looks reasonable for the audit timing
For A-share market-bound data, artifacts consistently aligned to the latest real trading session rather than pretending to have newer non-existent data during a market-closed window.

---

## 6. Final acceptance judgment

## Fully accepted in this audit
- **D1**
- **D2**
- **D10**

## Real but not fully accepted
- **D7**
- **D16**
- **D17**

## Not accepted
- **D12**

### Overall audit conclusion
The current worktree can already perform real A-share live fetches for the audited dimensions, and several dimensions are strong.

However, under the final frozen V3 truth source, the audited set is **not yet fully accepted as a complete live-wave closure** because:
1. D12 is still missing a required `trading_rules` block;
2. D16 still has explicit `holiday_time_context` source gaps;
3. D17 still remains partial against its frozen floor;
4. D7 still has incomplete northbound core holdings fields.

---

## 7. Immediate remediation priorities

1. **D12** — restore / stabilize `trading_rules` route so the missing block disappears.
2. **D7** — either populate northbound core holdings fields or honestly narrow the applicable contract if current provider truth cannot support them.
3. **D16** — close the holiday/time-context gap.
4. **D17** — close or re-govern the remaining volatility / exact DXY / WTI-history partials.

---

## 8. Audit note

This report is scoped to:
- A-share target `600519`
- dimensions `D1 / D2 / D7 / D10 / D12 / D16 / D17`
- real online fetch acceptance against the final frozen V3 truth source

It should be treated as a **live functional acceptance report**, not as a substitute for broader multi-market, multi-target, or non-A-share validation.
