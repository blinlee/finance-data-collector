# Runtime Output vs Initial V2 Trilogy Audit

- Date: 2026-04-21
- Target run: `run_cn_equity_600519_20260421T090630470299Z_1bdf089b`
- Scope:
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `docs/2026-04-18-d16-d17-supplement-design-v2.md`
  - legacy schema freeze for cross-check: `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`
- Goal:
  - compare current runtime artifacts against the original v2 design intent
  - verify whether current output contains the intended dimensions and intended field blocks
  - identify what is correct, what is drifted, and what is still missing / deferred

---

## Executive Summary

Current runtime output is **not empty and not fake overall**. The run produced a full artifact tree and several core A-share layers are backed by real data.

However, against the **initial v2 trilogy**, the current state shows three classes of gap:

1. **Implementation coverage gap**
   - For CN A-share, several v2-applicable dimensions are still `not_attempted_yet` / `deferred_runtime`.
   - Specifically: `D6`, `D7`, `D9`, `D10`, `D11`, `D12` are not materially implemented in this run.

2. **Contract drift / schema drift**
   - Several current artifacts no longer follow the original v2 field skeletons and top-level envelope rules.
   - Many dimension JSON files omit top-level `schema_version / run_id / artifact_id / dimension_id / title` and move identity/meta under `metadata` instead.
   - Coverage enums also drifted from the original `full / partial / missing / not_applicable` vocabulary into `available / not_attempted_yet / source_gap / not_applicable`.

3. **Real-data correctness bugs inside implemented dimensions**
   - `D4.dividend_yield = 32.53` is highly suspect and likely mis-mapped.
   - `D17` contains at least one materially wrong global spot mapping (`S&P 500 = 8949.4` vs `ES = 7159.49` in the same run, gap about 25%).
   - `shared_snapshot.coverage.datasets` is inconsistent with dimension-level reality.

Bottom line:

> The system currently produces **partly real, partly deferred, partly drifted** output.
> It is **not yet conformant** with the original v2 trilogy as frozen, even though a subset of dimensions already work with real data.

---

## Audit Method

The audit used three lenses:

1. **Spec lens**
   - Compare current output to the original v2 trilogy’s intended dimensions, block names, envelope rules, and sidecar rules.

2. **Artifact lens**
   - Inspect the real output files from the `600519` run.
   - Verify whether the expected files exist, whether the expected blocks exist, and whether values are internally coherent.

3. **Code lens**
   - Trace suspicious values back to mapping logic when needed.

---

## 1. What the initial v2 trilogy wanted

### 1.1 Dimension matrix intent for CN A-share

From the original v2 PRD / contract:

- Expected applicable or must-implement dimensions for CN A-share in phase 1:
  - `D1`, `D2`, `D3`, `D4`, `D5`, `D6`, `D7`, `D8`, `D9`, `D10`, `D11`, `D12`, `D14`, `D16`, `D17`
- Conditional:
  - `D15` (only if convertible mapping exists)
- Not applicable:
  - `D13` for normal A-share equity context

### 1.2 Contract intent for structured dimensions

The original v2 contract did **not** only freeze file names. It also froze the **minimum block shape**.

Examples:

- `D1`: `quote / orderbook-lite / trading_status`
- `D2`: `recent_bars / intraday_window / derived_price_metrics`
- `D3`: `issuer_profile / core_financials / reporting_meta`
- `D4`: `valuation / profitability / growth / cashflow_quality`
- `D6`: `security_flow / sector_flow / major_order_flow`
- `D7`: `northbound / margin / dragon_tiger / shareholder_changes / pledge / seat_or_structure_meta`
- `D12`: `actions / earnings_calendar / contract_specs / rolling_schedule / delivery_rules / trading_rules / derived_metrics`
- `D14`: `primary_benchmarks / breadth_metrics / constituent_snapshot / derived_metrics`
- `D17`: `equity_indices / index_futures / volatility / fx / rates / commodities / etf_flows / relative_value_factors / derived_metrics`

### 1.3 Contract intent for top-level JSON envelopes

The original v2 contract expected dimension JSON artifacts to carry top-level fields like:

- `schema_version`
- `run_id`
- `artifact_id`
- `dimension_id`
- `title`
- `generated_at`
- `target` / `target_context`
- `time_range`
- `coverage_status`
- `sources`
- `summary.*`
- `data`
- `missing_data_flags`
- `uncertainty_flags`

In other words, the original v2 design wanted **self-describing dimension artifacts**, not only payload containers.

---

## 2. What the current run actually produced

### 2.1 Files present

This run produced the full expected artifact tree shape, including:

- `request.json`
- `artifact_index.json`
- `shared_snapshot.json`
- `dimensions/D1..D17` corresponding files
- digest sidecars (`D9/D10/D11/D16`)
- `rule_packets/technical_analyst.json`

So the issue is **not file absence**. The issue is deeper:

- some dimensions are only placeholders / deferred
- some block contracts drifted
- some real values are wrong

### 2.2 Effective implementation coverage in this real run

#### Real / materially populated in this run
- `D1`
- `D2`
- `D3`
- `D4`
- `D5`
- `D8`
- `D14`
- `D16`
- `D17`

#### Present but deferred / not attempted yet
- `D6`
- `D7`
- `D9`
- `D10`
- `D11`
- `D12`

#### Correctly non-applicable / conditional not met
- `D13` → `not_applicable`
- `D15` → `not_applicable` for this target because no convertible mapping

So for the original CN A-share phase-1 ambition, the current real run is roughly:

- **implemented with real data**: 9 dimensions
- **still deferred despite v2 applicability**: 6 dimensions
- **conditionally not applicable**: 1 dimension (`D15`)
- **intentionally not applicable**: 1 dimension (`D13`)

---

## 3. Dimension-by-dimension comparison against original v2 intent

## D1 — Quote Snapshot

### Original v2 intent
Required block coverage:
- `quote`
- `orderbook-lite`
- `trading_status`

### Current run
Actual `data` block:
- `quote_snapshot`
- `trading_session`

### Judgment
- **Real data exists** and quote values are internally coherent.
- But against the original v2 contract, this artifact is **schema-drifted**:
  - `quote` → renamed to `quote_snapshot`
  - `orderbook-lite` is absent
  - `trading_status` is absent (or reduced to an empty `trading_session` container)

### Verdict
- **Semantics partly present, contract not respected**

---

## D2 — Price Window

### Original v2 intent
Required block coverage:
- `recent_bars`
- `intraday_window`
- `derived_price_metrics`

### Current run
Actual `data` block:
- `history_window.bars`
- `recent_window`
- top-level `derived_metrics`

Observed behavior:
- 60-bar history exists
- 5d / 20d returns recompute correctly from the history

### Judgment
- **Real price data is present and internally consistent**
- But contract drift exists:
  - `recent_bars` is not present under the original name
  - `intraday_window` is absent
  - `derived_price_metrics` became top-level `derived_metrics`

### Verdict
- **Data correctness mostly okay, contract block shape drifted**

---

## D3 — Fundamentals

### Original v2 intent
Required block coverage:
- `issuer_profile`
- `core_financials`
- `reporting_meta`

### Current run
Actual `data` block:
- `issuer_basics`
- `product_basics`
- `profile_type`

### Judgment
- Industry / board / inception basics exist.
- But the original v2 block intent is **not met**:
  - no clear `issuer_profile` block
  - no `core_financials`
  - no `reporting_meta`

### Verdict
- **Thin real implementation, but not the originally frozen contract**

---

## D4 — Valuation Ratios

### Original v2 intent
Required block coverage:
- `valuation`
- `profitability`
- `growth`
- `cashflow_quality`

### Current run
Actual `data` block:
- `ratios`

Observed values:
- `pe_ttm = 21.48`
- `pb = 7.23`
- `market_cap ≈ 1.768e12`
- `dividend_yield = 32.53`

### Judgment
- Current output is **far thinner than original v2 intent**.
- The artifact only provides a flat ratio map, not the full intended block family.
- Additionally, `dividend_yield` appears materially suspicious and likely mis-mapped.

### Verdict
- **Real but structurally under-delivered, with at least one likely wrong field**

---

## D5 — Industry / Board / Concept

### Original v2 intent
Required block coverage:
- `industry`
- `boards`
- `concepts`
- `peer_context`

### Current run
Actual `data` block:
- `industry`
- `board`
- `concepts`
- `peers`

### Judgment
- This is one of the closer matches.
- Naming drift exists (`board` vs `boards`, `peers` vs `peer_context`), but semantics are broadly aligned.
- Actual content remains thin (`concepts=[]`, `peers=[]`).

### Verdict
- **Closest to original shape among the structured A-share dimensions, but still lighter than intended**

---

## D6 — Fund Flow

### Original v2 intent
Required block coverage:
- `security_flow`
- `sector_flow`
- `major_order_flow`

### Current run
Actual `data` block:
- `flow_snapshot`
- `participant_breakdown`
- `period_flows`

Current state:
- `coverage_status = not_attempted_yet`
- `runtime_mode = deferred_runtime`
- all blocks empty

### Judgment
- This dimension is **not implemented in real runtime** for this run.
- It also **does not even expose the originally intended block names**.

### Verdict
- **Missing in practice, drifted in schema**

---

## D7 — Market Structure

### Original v2 intent
Required block coverage:
- `northbound`
- `margin`
- `dragon_tiger`
- `shareholder_changes`
- `pledge`
- `seat_or_structure_meta`

### Current run
Actual `data` block:
- `auction_snapshot`
- `microstructure_signals`
- `order_book`

Current state:
- `coverage_status = not_attempted_yet`
- `runtime_mode = deferred_runtime`
- all blocks empty

### Judgment
- This is a **major deviation** from the original v2 design.
- The current shape is not just unimplemented; it reflects a different concept altogether.
- The original CN A-share market-structure ambition is currently absent.

### Verdict
- **Strong contract drift + practical non-implementation**

---

## D8 — Market Heat

### Original v2 intent
Required block coverage:
- `heat_rank`
- `market_breadth`
- `derived_metrics`

### Current run
Actual `data` block:
- `heat_snapshot`
- `breadth_snapshot`
- `sentiment_proxies`

Observed values:
- turnover / volume / turnover_ratio align with D1

### Judgment
- There is real data, but this artifact is currently more like a small snapshot projection from D1 than the fuller v2 market-heat concept.
- `heat_rank` is absent
- breadth exists only as an empty shell

### Verdict
- **Real but underpowered vs original v2 intent**

---

## D9 — News / Events

### Original v2 intent
- Markdown digest + JSON sidecar with event index
- sidecar entries should minimally include:
  - `event_id`, `date`, `event_type`, `title`, `source`, `md_anchor`, optional importance

### Current run
- Markdown file exists but says no retained items
- sidecar exists but:
  - `coverage_status = not_attempted_yet`
  - `entries = []`
  - top-level contract fields are not where the original v2 schema expected them

### Judgment
- This is **placeholder/deferred**, not a real delivered D9.

### Verdict
- **Applicable in v2, but effectively not implemented in this run**

---

## D10 — Research Digest

### Original v2 intent
- Markdown digest + JSON sidecar with:
  - `report_id`, `date`, `institution`, `rating`, `rating_action`, `title`, `source`, `md_anchor`

### Current run
- Markdown exists but no retained items
- sidecar exists but empty and deferred

### Judgment
- D10 is **not implemented in practice** for this run.

### Verdict
- **Applicable in v2, still deferred**

---

## D11 — Sentiment Digest

### Original v2 intent
- topic-first digest
- sidecar must expose:
  - `coverage_status`
  - `coverage_window`
  - `source_breakdown`
  - `top_topics`
  - `linked_d9_event_ids`
  - `derived_metrics`
  - `uncertainty_flags`

### Current run
- Markdown skeleton is present and actually matches the original section intent well
- sidecar exists but is fully deferred / empty

### Judgment
- The **presentation skeleton exists**, but the actual sentiment layer does not.

### Verdict
- **Shape partially aligned, data layer absent**

---

## D12 — Event / Rule Metadata

### Original v2 intent
Required block coverage:
- `actions`
- `earnings_calendar`
- `contract_specs`
- `rolling_schedule`
- `delivery_rules`
- `trading_rules`
- `derived_metrics`

### Current run
Actual `data` block:
- `event_metadata`
- `futures_rule_metadata`
- `rule_metadata`

Current state:
- deferred / not attempted

### Judgment
- The current structure is not the original one, and the data is not present.

### Verdict
- **Contract drift + no real implementation in this run**

---

## D14 — Index Benchmark

### Original v2 intent
Required block coverage:
- `primary_benchmarks`
- `breadth_metrics`
- `constituent_snapshot`
- `derived_metrics`

### Current run
Actual `data` block:
- `benchmark_snapshot`
- `breadth_snapshot`
- `relative_strength`
- top-level `derived_metrics`

Observed behavior:
- benchmark quote and relative-strength math are internally coherent

### Judgment
- D14 is one of the stronger current implementations.
- But it still drifted from the original contract block naming.
- `breadth_snapshot` is empty; `constituent_snapshot` is absent.

### Verdict
- **Semantically useful and mostly real, but not full v2 block coverage**

---

## D15 — Convertible Bond Linkage

### Original v2 intent
Required block coverage:
- `mapping`
- `convertible_snapshot`
- `premium_metrics`
- `linkage_summary`
- and strict applicability discipline

### Current run
Actual `data` block:
- `convertible_mapping`
- `linkage_snapshot`
- `arbitrage_context`

Current state:
- `not_applicable` for this target because no mapping exists

### Judgment
- Applicability handling appears conceptually aligned.
- But the data block names still drift from the original contract.

### Verdict
- **Applicability logic acceptable; block naming drift remains**

---

## D16 — External Macro / Geopolitical Context

### Original v2 intent
- Main artifact must be Markdown with fixed sections:
  - `本轮外部冲击总览`
  - `宏观发布与 jiedu`
  - `政策 / 地缘 / 风险事件`
  - `holiday / 时间上下文`
  - `长文解释与背景补证`
- sidecar should be standard in runtime with event index

### Current run
Main Markdown:
- contains the first three clearly
- captures Jin10 macro/event content
- appears digest-first as intended

Sidecar:
- `D16_external_macro_events_index.json` exists
- contains entries with:
  - `event_id`
  - `event_time`
  - `region`
  - `category`
  - `title`
  - `source`
  - `impact_channels`
  - `affected_markets`
  - `md_anchor`
  - `derived_metrics.global_risk_bias`
  - `derived_metrics.urgency_score`

### Judgment
- D16 is **the closest to the original v2 design intent**.
- This is the strongest evidence that the project can hit the intended digest-first architecture when the layer is actually implemented.

### Verdict
- **Mostly aligned and materially implemented**

---

## D17 — Global Regime / Factor Board

### Original v2 intent
Required blocks:
- `equity_indices`
- `index_futures`
- `volatility`
- `fx`
- `rates`
- `commodities`
- `etf_flows`
- `relative_value_factors`
- `derived_metrics`

Additional v2 requirement:
- `equity_indices.price_like` should carry:
  - `latest_value`
  - `change_5d`
  - `change_20d`
  - `change_60d`
  - `vs_ma20_pct`
  - `vs_ma60_pct`

### Current run
Actual `data` block includes:
- `equity_indices`
- `index_futures`
- `volatility`
- `fx`
- `rates`
- `commodities`
- `etf_flows`
- `relative_value_factors`
- `unresolved_items`

Observed problems:
1. `equity_indices.price_like` only contains `latest_value` and timestamp, not the full frozen v2 price-like window.
2. `volatility.vix` and `vix_backup` are empty shells.
3. At least one real-value mapping is materially wrong:
   - `S&P 500 = 8949.4`
   - `E-mini S&P 500 = 7159.49`
   - gap ≈ 25%, which strongly suggests wrong row selection or wrong mapping.

### Judgment
- D17 is **structurally closer to the intended v2 scope than many other dimensions**, because the block family is present.
- But it still fails both on:
  - **field completeness**
  - **value correctness**

### Verdict
- **Ambitious structure is there, but not yet trustworthy enough to claim v2 delivery**

---

## 4. Envelope / schema drift findings

## 4.1 Structured dimension JSON envelope drift

The original v2 contract expected structured dimensions to expose top-level fields such as:
- `schema_version`
- `run_id`
- `artifact_id`
- `dimension_id`
- `title`

But current examples like:
- `D1_quote_snapshot.json`
- `D17_global_regime_factor_board.json`

**do not expose these fields at top level**.
Instead they expose a newer top-level shape such as:
- `attempted_providers`
- `coverage_status`
- `data`
- `derived_metrics`
- `metadata`
- `provider_attempts`
- `runtime_mode`
- `runtime_state`

So the current producer has moved to a **different artifact envelope** than the original v2 one.

### Verdict
- **Clear schema drift**

---

## 4.2 D9 / D10 / D11 sidecar drift

The original v2 sidecar contract expected top-level identity fields like:
- `schema_version`
- `run_id`
- `artifact_id`
- `dimension_id`

Current `D9 / D10 / D11` sidecars instead place these inside `metadata`, not at top level.

`D16` sidecar is much closer to the intended contract and already carries those top-level fields.

### Verdict
- **Sidecar consistency is uneven across digest families**

---

## 4.3 Coverage enum drift

The original v2 contract vocabulary centered on:
- `full`
- `partial`
- `missing`
- `not_applicable`

Current runtime uses additional or replacement values such as:
- `available`
- `not_attempted_yet`
- `source_gap`
- `not_applicable`

This is not necessarily worse from a runtime-truth perspective, but it **is a break from the original frozen enum contract**.

### Verdict
- **Semantic improvement maybe, but contract drift for sure**

---

## 4.4 `shared_snapshot.json` partial compatibility + drift

### Compatible aspects
Current `shared_snapshot.json` still preserves the main top-level buckets:
- `market_data`
- `financial_data`
- `news_or_sentiment`
- `metadata`
- `data_sources`
- `coverage`

So at a high level, it still resembles the original snapshot model.

### Drift aspects
- `coverage.request_window` is a string (`"2026-04-21"`) rather than the original object shape with `start_date` / `end_date`
- `coverage.dimensions` uses `available / not_attempted_yet` etc. instead of old enum vocabulary
- `coverage.datasets` reports `source_gap` values that do not line up cleanly with dimension reality

### Verdict
- **Top-level snapshot architecture survives, but field semantics drifted and some aggregation logic is wrong**

---

## 4.5 `request.json` drift

The original v2 contract still assumed a request shape closer to legacy `tickers / selected_analysts` compatibility.

Current request is now:
- `schema_version`
- `start_date`
- `end_date`
- `as_of`
- `runtime_hints`
- `target`

This means the request layer has also evolved beyond the original freeze.

### Verdict
- **Current request contract is a newer runtime contract, not the original v2 one**

---

## 5. Real-data correctness audit findings

## 5.1 What looks correct enough

### D1 / D2 / D8 consistency
- D1 quote values match D8 heat snapshot values.
- D2 5d / 20d returns recompute correctly from the stored bars.

### D14 internal math
- `target_return_20d - benchmark_return_20d = vs_benchmark_20d`
- current D14 calculations are internally consistent.

### D16 digest architecture
- D16 main markdown + sidecar structure is materially aligned with the original design.

## 5.2 What is clearly wrong or highly suspect

### D4 `dividend_yield`
- value observed: `32.53`
- likely wrong mapping / wrong semantic assumption for Eastmoney field `f173`

### D17 S&P 500 spot mapping
- same artifact reports:
  - `S&P 500 = 8949.4`
  - `ES = 7159.49`
- this is not a normal spot/futures relationship
- strongly suggests row-selection or mapping bug in the global spot block

### `shared_snapshot.coverage.datasets`
- dimension reality does not match dataset summary labels cleanly
- snapshot summary layer cannot yet be treated as a reliable high-level truth source

---

## 6. Final conclusion

Against the **initial v2 trilogy**, the answer is:

## Are the intended dimensions present?
**Partially.**

- The artifact tree contains all dimension files.
- But only a subset are materially implemented with real data.
- Several v2-applicable A-share dimensions remain deferred.

## Are the intended fields / blocks present?
**Only partially.**

- D16 is the strongest alignment.
- D5 / D14 are partial alignments.
- D1 / D2 / D3 / D4 / D8 / D15 show notable contract drift.
- D6 / D7 / D12 are both under-implemented and structurally drifted.
- D17 has the intended broad scope but not the intended field completeness, and it already contains at least one concrete wrong value.

## Are there missing dimensions / fields?
**Yes.**

### Missing in practical implementation for this run
- `D6`
- `D7`
- `D9`
- `D10`
- `D11`
- `D12`

### Missing or drifted field blocks
- `D1.orderbook-lite`
- `D1.trading_status`
- `D2.intraday_window`
- `D3.core_financials`
- `D3.reporting_meta`
- `D4.profitability`
- `D4.growth`
- `D4.cashflow_quality`
- `D6.security_flow / sector_flow / major_order_flow`
- `D7` original six-block structure
- `D12` original six-block structure
- `D14.constituent_snapshot`
- `D17.equity_indices.price_like` 5d/20d/60d / MA-derived fields

---

## Recommended next actions

1. **Separate two tracks explicitly**
   - Track A: fix real-data correctness bugs (`D4`, `D17`, snapshot aggregation)
   - Track B: decide whether to honor the original v2 contract or officially replace it with the current `shared-runtime-v1` contract

2. **Do not keep both implicit contracts alive**
   - current output shape has already drifted enough that the repo should stop pretending the original v2 freeze still directly matches runtime

3. **Prioritize by risk**
   - first fix wrong values (`D4`, `D17`)
   - then fix snapshot summary truthfulness
   - then decide whether deferred dimensions (`D6`, `D7`, `D9`, `D10`, `D11`, `D12`) are truly in scope for the next phase or should be formally downgraded
