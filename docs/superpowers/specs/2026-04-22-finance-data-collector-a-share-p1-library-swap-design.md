# Finance Data Collector A-Share Phase-1 V2 Library-Swap Design Spec

- Status: Draft for review
- Date: 2026-04-22
- Project: `finance-data-collector`
- Downstream consumer: `invest-analysis`
- Scope type: A-share-only phase-1, v2-aligned library/provider replacement
- Language: English is the execution source of truth

## 0. Purpose and Background

This workstream starts **after one full development round already happened**.

That first round proved the project can produce artifacts and runtime flows, but it also exposed the main problem this spec is trying to correct:

- libraries and provider chains were used inconsistently;
- several dimensions were implemented against the wrong technical stack or against drifted local habits instead of the frozen v2 standard;
- some runtime paths looked structurally complete while still failing the standard of real, correct, fresh, network-verifiable data.

So the purpose of this spec is not to invent a new product from zero.
It is to **pull the A-share phase-1 implementation back onto the approved standard** by doing four things:

1. explicitly correcting wrong library/provider usage;
2. clearly separating **full rebuild** dimensions from **retain-and-patch** dimensions so implementation cannot drift again;
3. freezing per-dimension minimum data, landing shape, and honesty rules;
4. enforcing one universal acceptance baseline: the data must be **real, correct, fresh, network-validated, and never padded with placeholders**.

Read this document as a **correction-and-freeze spec for the next A-share phase-1 build cycle**, not as a fresh greenfield product pitch.

---

## 1. Document Role

This spec defines the approved implementation target for the **A-share phase-1** runtime refresh.

Its job is deliberately narrow:

1. keep the existing outer runtime/CLI/artifact behavior broadly stable;
2. replace or repair per-dimension provider chains so they match the frozen v2 trilogy;
3. freeze what each A-share dimension must actually collect, how it should land, how honesty states work, and how acceptance is judged.

This spec is **not**:

- a new substrate redesign;
- a new product architecture for `request` / `artifact_index` / `shared_snapshot` / `rule_packet`;
- a historical drift writeup;
- a generic multi-market redesign.

In plain terms:

> the core task is to **swap libraries and repair dimension truth** while keeping the external runtime shape as stable as possible.

---

## 2. Source-of-Truth Hierarchy

Implementation authority order for this workstream is:

1. `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
2. `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
3. `docs/2026-04-18-d16-d17-supplement-design-v2.md`
4. `docs/2026-04-21-ah-v2-frozen-techstack-reference-links.md`
5. this spec
6. code

Interpretation rules:

- The v2 trilogy remains the semantic and contract authority.
- This spec narrows the implementation target to **A-share phase-1** and freezes how to execute that target.
- Code does not overrule frozen design documents.
- If this spec must deviate from the v2 external contract, the deviation must be written explicitly in an override section instead of being applied silently.

---

## 3. Approved Design Constraints

The following constraints were explicitly approved before spec writing:

### 3.1 Keep the outer shell stable

The approved architecture is:

- keep the outer runtime shell and artifact/CLI family broadly stable;
- rebuild or repair dimension internals with a thin provider-adapter approach;
- preserve retained dimensions where they already contain useful skeletons;
- rewrite the dimensions whose current runtime behavior is too drifted or too weak.

### 3.2 Follow the v2 trilogy per dimension

For every dimension, the spec must explicitly inherit from the v2 trilogy:

- what the dimension is for;
- what minimum data / information it must collect;
- what artifact family it must land into;
- what provider chain it should use.

### 3.3 Semantic and functional correctness matter more than literal field-name cloning

The implementation does **not** need to win by mechanically reproducing every historical leaf name.

It **does** need to win by preserving:

- the intended v2 meaning;
- the intended runtime function;
- the intended downstream usability.

Equivalent local shapes are acceptable when they preserve semantics and function.

### 3.4 No overdesign of runtime substrate objects

This workstream must not drift into redesigning:

- `request.json`
- `artifact_index.json`
- `shared_snapshot.json`
- `rule_packet.json`
- default packet-generation policy
- child-consumption philosophy

Unless a library swap forces an explicit compatibility adjustment, those objects should remain what they already are externally.

### 3.5 No historical drift section in this spec

This spec is a **target-state freezing document**, not a drift archaeology report.

It therefore does not carry a per-dimension “current drift” section.

### 3.6 D6 is a hard core dimension

`D6` is mandatory **Level-1** acceptance in A-share phase-1.

At the artifact-state level, it may honestly return `partial` or `source_gap`.
Operational execution failures may still happen during a run, but in this spec they are treated as runtime diagnostics rather than a separate frozen artifact-state label.
`D6` may **not** be strategically downgraded out of the core delivery target.

---

## 4. Scope and Non-Goals

### 4.1 In scope

This spec covers:

- the **A-share phase-1** runtime path;
- per-dimension provider replacement / repair for `D1` to `D17`;
- artifact landing expectations for those dimensions;
- honest-state semantics;
- dimension-level acceptance criteria.

### 4.2 Out of scope

This spec does **not** cover:

- a new multi-market program;
- deeper redesign of the runtime substrate;
- a new agent product surface;
- final report generation;
- strategy research unrelated to library/provider replacement.

### 4.3 Scope interpretation rule

When trade-offs arise, the correct question is:

> does this change help the A-share phase-1 runtime collect the right data from the right provider family and land it honestly?

If not, it should not become a design axis in this spec.

---

## 5. Compatibility Strategy and Explicit Overrides

### 5.1 Baseline rule: compatibility-first

A-share phase-1 keeps the v2 external contract family as the default baseline:

- `request`
- `artifact_index`
- `shared_snapshot`
- `dimensions/*`
- `rule_packet`
- CLI semantics such as `run / status / locate / read / explain`

### 5.2 What may change

This spec allows local changes only when they are needed to make the runtime truthful and provider-correct, including:

- provider replacement;
- block-level restructuring inside a dimension artifact;
- equivalent field naming when semantics stay intact;
- stronger honesty-state rules;
- clearer minimum signal requirements.

### 5.3 What may not change casually

This spec does **not** authorize casual redesign of:

- runtime object roles;
- file-family vocabulary;
- packet/snapshot/index lifecycle;
- downstream interface philosophy.

### 5.4 Explicit overrides for this spec

This document intentionally applies only these explicit scope/interpretation overrides:

1. **Scope override**: implementation target is narrowed from multi-market v2 to **A-share phase-1**.
2. **Validation override**: semantic and functional correctness take precedence over literal field-name reproduction.
3. **Substrate-discipline override**: no proactive redesign of `request` / `artifact_index` / `shared_snapshot` / `rule_packet` in this workstream.

No other contract deviation is authorized by default.

---

## 6. Delivery Groups, Execution Actions, and Acceptance Tiers

### 6.1 Why this section exists

This section exists to remove implementation ambiguity.
In this workstream, every dimension must be assigned to exactly one execution action:

1. `full_rebuild` — retire/delete the old runtime implementation path and rebuild from the frozen v2 target semantics;
2. `retain_and_patch` — keep the current useful skeleton, audit the required v2 blocks/fields/provider truth, and patch what is missing or wrong;
3. `boundary_only` — keep the dimension slot and its honesty boundary, but do not fake frontline delivery.

Developers must **not** freely switch a dimension from `retain_and_patch` to `full_rebuild` during implementation just because patching feels inconvenient.
If the assigned action proves wrong, that needs an explicit design note.

### 6.2 Full Rebuild Group (`full_rebuild`)

These dimensions must be treated as **delete/retire old implementation and rebuild cleanly**.
The reason is simple: the current implementation is far enough from the frozen target that “patching a little” would create more confusion than value.

Default developer instruction:
- do not trust the old provider path as the starting point;
- rebuild the provider chain and artifact semantics from the frozen target;
- only reuse local code fragments when they clearly serve the new target and do not drag old drift with them.

Dimensions:

- `D1`
- `D2`
- `D3`
- `D4`
- `D5`
- `D6`
- `D8`
- `D9`
- `D11`
- `D14`
- `D15`

### 6.3 Retain-and-Patch Group (`retain_and_patch`)

These dimensions are **already close enough in structure or semantics** that we should not restart them from zero.
For these dimensions, the job is to keep the current skeleton, check whether required blocks/fields/provider usage are still missing or wrong, and then patch them until they match the frozen target.

Default developer instruction:
- keep the current skeleton if it is semantically near target;
- audit required blocks, required fields, section skeletons, provider chains, and honesty states one by one;
- fill missing fields, add missing blocks, and correct wrong provider usage;
- do not turn these dimensions into full rewrites unless the retained skeleton is proven unusable.

Dimensions:

- `D7`
- `D10`
- `D12`
- `D16`
- `D17`

### 6.4 Boundary Group (`boundary_only`)

- `D13`

`D13` remains part of the full dimension vocabulary, but for A-share phase-1 it is a boundary dimension and must not be faked into frontline coverage.

### 6.5 Per-dimension execution action map

| Dimension | Action | Implementation instruction |
|---|---|---|
| `D1` | `full_rebuild` | delete/retire the old quote path and rebuild the snapshot route around the approved provider chain |
| `D2` | `full_rebuild` | delete/retire the old price-window path and rebuild recent bars + intraday semantics cleanly |
| `D3` | `full_rebuild` | delete/retire the old fundamentals path and rebuild issuer/profile/reporting semantics from the approved chain |
| `D4` | `full_rebuild` | delete/retire the old valuation path and rebuild the required valuation/profitability/growth/cashflow blocks |
| `D5` | `full_rebuild` | delete/retire the old positioning path and rebuild industry/board/concept/peer semantics |
| `D6` | `full_rebuild` | delete/retire the old fund-flow path and rebuild security/sector/major-order flow truth |
| `D7` | `retain_and_patch` | keep the existing market-structure skeleton, audit the six required sub-meanings, and patch missing fields/blocks/provider truth |
| `D8` | `full_rebuild` | delete/retire the old heat path and rebuild heat-rank/breadth/derived-metrics truth cleanly |
| `D9` | `full_rebuild` | delete/retire the old news digest path and rebuild digest + event index around real target-facing retrieval |
| `D10` | `retain_and_patch` | keep the existing research-digest skeleton, then patch missing report/rating/forecast fields and sidecar truth |
| `D11` | `full_rebuild` | delete/retire the old sentiment path and rebuild topic-first digest + structured sidecar from real text evidence |
| `D12` | `retain_and_patch` | keep the existing metadata family, audit A-share-relevant blocks, and patch missing metadata fields/contract gaps |
| `D13` | `boundary_only` | keep the vocabulary slot and honest non-frontline treatment only |
| `D14` | `full_rebuild` | delete/retire the old benchmark path and rebuild A-share-internal benchmark/breadth truth |
| `D15` | `full_rebuild` | delete/retire the old linkage path and rebuild applicability-first convertible linkage semantics |
| `D16` | `retain_and_patch` | keep the existing digest/sidecar skeleton, then patch the fixed section skeleton, anchors, and missing external-event fields |
| `D17` | `retain_and_patch` | keep the existing factor-board skeleton, then patch missing required blocks, provider truth, and derived factor coverage |

### 6.6 Acceptance tiers (planning and review order only)

These tiers do **not** mean different quality bars.
All dimensions still share the same global pass/fail baseline: real data, correct data, fresh data, network validation, and no placeholder cheating.

The tiers exist only to make planning and review easier by grouping dimensions by **failure mode and review method**:

- Level 1 = core structured runtime surfaces;
- Level 2 = digest-first dimensions that require both readable Markdown and drill-down evidence;
- Level 3 = dimensions where applicability/semantic cheating is the main risk;
- Level 4 = boundary honesty only.

#### Level 1 — hard core runtime acceptance

- `D1`
- `D2`
- `D3`
- `D4`
- `D5`
- `D6`
- `D8`
- `D14`
- `D17`

These dimensions must have real runtime paths and real artifact truth.

#### Level 2 — digest-first evidence acceptance

- `D9`
- `D10`
- `D11`
- `D16`

These dimensions must produce real digest content plus real drill-down sidecar evidence.

#### Level 3 — semantic-boundary acceptance

- `D7`
- `D12`
- `D15`

These dimensions are especially sensitive to applicability misuse or semantic cheating.

#### Level 4 — boundary honesty acceptance

- `D13`

This dimension must remain explicitly bounded and must not surface fake frontline completion.

---

## 7. General Per-Dimension Writing Discipline

Every dimension in this spec is frozen using exactly these six questions:

1. What problem does the dimension answer?
2. What minimum data / information must it collect?
3. What provider chain should it use?
4. Where must it land?
5. How are honest runtime states judged?
6. How is acceptance proven?

This spec intentionally does **not** add a seventh “current drift” question.

---

## 8. Per-Dimension Freeze

## 8.1 D1 — Quote Snapshot

### Target semantics

`D1` answers the current tradable snapshot question for an A-share target:

- what is the latest usable quote state;
- what is the immediate session/trading status;
- what limited orderbook-lite context is available.

### Minimum required data / information

The artifact must semantically cover:

- `quote`
- `orderbook-lite`
- `trading_status`

Minimum required facts include:

- latest trade or quote reference;
- previous close;
- open / high / low when available;
- change or change-percent semantics;
- turnover/volume-style trading activity;
- bid/ask or equivalent top-of-book-lite representation;
- session state / halt / pre-open / closed semantics;
- source observation time.

### Target provider chain

- **Primary**: `akshare`
- **Fallback**: `adata`
- **Blocker**: neither route yields a usable non-placeholder snapshot

### Artifact landing

- Main file: `D1_quote_snapshot.json`
- Family: structured JSON artifact
- The local shape may vary, but it must semantically preserve the three required blocks above.

### Honest-state rules

- `available`: core quote facts are usable, trading status is explicit, and the snapshot is not a zero-valued placeholder pretending to be real-time truth.
- `partial`: quote truth exists but one of `orderbook-lite` or `trading_status` is materially incomplete.
- `source_gap`: both provider routes fail to produce a usable snapshot.
- `not_applicable`: not valid for normal A-share equity semantics and therefore not expected in the frontline path.

### Acceptance

A passing `D1` implementation must prove:

- the artifact contains real quote truth rather than a fresh timestamp wrapped around zero-values;
- off-session handling is explicit instead of silently fabricating active-session data;
- `status/read/explain` can trace the provider and observation time.

---

## 8.2 D2 — Price Window

### Target semantics

`D2` answers the recent price-window question:

- what has the target done over recent bars;
- what intraday window is currently available;
- what price-derived short-window signals can be computed.

### Minimum required data / information

The artifact must semantically cover:

- `recent_bars`
- `intraday_window`
- `derived_price_metrics`

Minimum required facts include:

- recent daily bars with OHLCV-style fields;
- an intraday or minute-window representation when the provider family supports it;
- recent return-style metrics;
- moving-average or equivalent short-window position metrics where supported.

### Target provider chain

- **Primary**: `akshare`
- **Fallback**: `adata`
- **Blocker**: no usable recent bar sequence from either route

### Artifact landing

- Main file: `D2_price_window.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: recent bar truth is present and intraday semantics are also present.
- `partial`: daily/recent bars are valid but intraday coverage is absent or materially weak.
- `source_gap`: no usable recent bar truth from the approved provider chain.
- `not_applicable`: not expected for the A-share frontline path.

### Acceptance

A passing `D2` implementation must prove:

- recent bars are externally believable and internally self-consistent;
- intraday coverage is either present or honestly reported as incomplete;
- derived metrics are computed from the landed bars rather than from a representative payload.

---

## 8.3 D3 — Fundamentals

### Target semantics

`D3` answers the issuer-basics question for an A-share target:

- who the issuer is;
- what the latest headline financial picture looks like;
- what report period / reporting context the data belongs to.

### Minimum required data / information

The artifact must semantically cover:

- `issuer_profile`
- `core_financials`
- `reporting_meta`

Minimum required facts include:

- company / issuer identity facts;
- listing/basic profile facts;
- latest report-period anchors;
- at least a minimal set of headline financial values;
- explicit reporting-date or reporting-period context.

### Target provider chain

- **Primary**: `akshare`
- **Fallback**: `mx-data` + `adata`
- **Blocker**: neither chain yields an issuer profile plus reporting-aware core financials

### Artifact landing

- Main file: `D3_fundamentals.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: issuer profile, reporting meta, and meaningful headline financial facts are all present.
- `partial`: profile truth exists but financial depth or reporting meta is materially incomplete.
- `source_gap`: the approved chain does not yield a usable issuer/fundamental package.
- `not_applicable`: only for target classes where issuer-style fundamentals are truly not meaningful.

### Acceptance

A passing `D3` implementation must prove:

- the artifact is not just a thin shell with industry and listing date;
- report-period context is explicit;
- downstream consumers can distinguish profile facts from financial facts.

---

## 8.4 D4 — Valuation Ratios

### Target semantics

`D4` answers the valuation/quality question:

- what the current valuation surface looks like;
- what profitability, growth, and cashflow-quality context is available.

### Minimum required data / information

The artifact must semantically cover:

- `valuation`
- `profitability`
- `growth`
- `cashflow_quality`

Minimum required facts include:

- valuation measures such as PE/PB-style signals where supported;
- at least one profitability signal;
- at least one growth or trend signal;
- at least one cashflow-quality or equivalent quality signal when the provider chain supports it.

### Target provider chain

- **Primary**: `akshare`
- **Fallback**: `mx-data` + public interface composite
- **Blocker**: valuation truth is unavailable or too thin to distinguish from a fake shell

### Artifact landing

- Main file: `D4_valuation_ratios.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: valuation truth plus at least one signal from each required semantic block is present.
- `partial`: valuation truth exists, but one or more supporting blocks are materially thin.
- `source_gap`: the provider chain does not produce a believable valuation package.
- `not_applicable`: not expected for normal A-share equity targets.

### Acceptance

A passing `D4` implementation must prove:

- the artifact is more than a PE/PB shell;
- ratio truth is traceable to the approved provider family;
- missing sub-blocks are reported honestly instead of being backfilled with placeholders.

---

## 8.5 D5 — Industry / Board / Concept

### Target semantics

`D5` answers the market-positioning question:

- what industry the target belongs to;
- what board/theme/concept context it sits inside;
- what peer context is relevant.

### Minimum required data / information

The artifact must semantically cover:

- `industry`
- `boards`
- `concepts`
- `peer_context`

Minimum required facts include:

- at least one industry classification;
- at least one board or theme anchor;
- concept membership where the approved route supports it;
- peer or same-board context sufficient for downstream comparative use.

### Target provider chain

- **Primary**: `adata`
- **Fallback**: `akshare` + `mx-xuangu`
- **Blocker**: no usable board/concept positioning package

### Artifact landing

- Main file: `D5_industry_board_concept.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: industry, board/theme, and peer-context semantics are all present, with concept coverage present where supported.
- `partial`: industry/board truth exists but concept or peer context is materially weak.
- `source_gap`: the approved routes do not produce a usable positioning package.
- `not_applicable`: not expected for the A-share frontline path.

### Acceptance

A passing `D5` implementation must prove:

- the artifact does more than return a single industry label;
- concept handling is honest rather than silently omitted;
- peer context is structured enough to support later comparative reasoning.

---

## 8.6 D6 — Fund Flow

### Target semantics

`D6` answers the money-flow question for the target:

- what security-level flow is visible;
- what sector/board flow context surrounds it;
- what major-order or large-order directionality is visible.

### Minimum required data / information

The artifact must semantically cover:

- `security_flow`
- `sector_flow`
- `major_order_flow`

Minimum required facts include:

- at least one security-level flow view;
- at least one sector/board flow context view;
- at least one major-order / large-order / equivalent directional flow view;
- explicit time-window or observation-time context.

### Target provider chain

- **Primary**: `adata`
- **Fallback**: `akshare` + `mx-data`
- **Blocker**: neither chain yields a usable security-flow artifact

### Artifact landing

- Main file: `D6_fund_flow.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: all three semantic blocks are represented with usable facts.
- `partial`: one or two semantic blocks are present, but the full three-block view is not established.
- `source_gap`: both approved chains fail to produce a usable artifact.
- `not_applicable`: not allowed as a strategic downgrade for the A-share phase-1 frontline path.

### Acceptance

A passing `D6` implementation must prove:

- it has a real runtime path;
- it lands structured flow truth rather than an empty shell;
- it distinguishes security flow from sector flow from major-order flow;
- it reports gaps honestly instead of being silently downgraded.

---

## 8.7 D7 — Market Structure

### Target semantics

`D7` answers A-share market-structure questions that are not captured by quote/flow/heat alone.

### Minimum required data / information

The artifact must semantically cover the six sub-meanings frozen by v2:

- `northbound`
- `margin`
- `dragon_tiger`
- `shareholder_changes`
- `pledge`
- `seat_or_structure_meta`

Minimum required facts include structured evidence for the sub-areas that are truly available for the target/date scope.
The blocks must still exist as blocks even when some leaves are legitimately empty.

### Target provider chain

- **Primary**: `akshare` + `adata`
- **Fallback**: `mx-data` + `thsdk`
- **Blocker**: no usable structured market-structure package

### Artifact landing

- Main file: `D7_market_structure.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: the artifact preserves all six sub-meanings as real structured blocks, with usable facts where available.
- `partial`: the artifact keeps the full semantic frame but only some sub-areas have usable facts in the current run.
- `source_gap`: the provider chain cannot establish a usable market-structure package.
- `not_applicable`: only when the target class genuinely lacks A-share market-structure semantics.

### Acceptance

A passing `D7` implementation must prove:

- it is not misusing heat/flow/news fields as “structure” by renaming them;
- the six v2 sub-meanings remain visible;
- empty sub-areas are explicit rather than silently deleted.

---

## 8.8 D8 — Market Heat

### Target semantics

`D8` answers the A-share heat / sentiment-proxy question:

- how hot the target looks inside market attention;
- what breadth context the market currently shows;
- what derived heat signal can be stated honestly.

### Minimum required data / information

The artifact must semantically cover:

- `heat_rank`
- `market_breadth`
- `derived_metrics`

Minimum required facts include:

- target ranking or popularity-style signal;
- market-wide breadth or width indicators;
- a required `derived_metrics` block whose non-null derived heat interpretation, when produced, is explicitly traceable to the landed facts.

### Target provider chain

- **Primary**: `adata`
- **Fallback**: `akshare` + `mx-data`
- **Blocker**: no usable heat/breadth package

### Artifact landing

- Main file: `D8_market_heat.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: target heat and market breadth are both present, the required `derived_metrics` block is present, and any non-null derived interpretation is grounded in those facts.
- `partial`: only one side of the heat/breadth picture is usable, or the required `derived_metrics` block is missing.
- `source_gap`: the approved routes do not yield usable heat semantics.
- `not_applicable`: not expected for the A-share frontline path.

### Acceptance

A passing `D8` implementation must prove:

- it is not just a turnover proxy renamed as “heat”; 
- breadth and target heat are both visible;
- the `derived_metrics` block is mandatory;
- non-null derived heat output is phase-1 optional but must be honest when present.

---

## 8.9 D9 — News / Events Digest

### Target semantics

`D9` answers the target-facing event-flow question:

- what news, announcements, and events matter for the target;
- what a reader or analyst should know first;
- what concrete source items support the digest.

### Minimum required data / information

The main digest plus sidecar must semantically cover:

- target-relevant news;
- announcement/event timeline;
- traceable event entries.

Minimum sidecar facts include:

- `event_id`
- `date`
- `event_type`
- `title`
- `source`
- `md_anchor`
- importance-style derived metric when supported.

### Target provider chain

- **Primary**: `mx-search`
- **Fallback**: `mx-data` + `thsdk`
- **Blocker**: no usable target-facing event stream from the approved chain

### Artifact landing

- Main file: `D9_news_events.md`
- Sidecar: `D9_news_events_index.json`
- Family: digest-first artifact with drill-down index

### Honest-state rules

- `available`: the digest contains real target-facing items and the sidecar can drill down into them.
- `partial`: the digest is real but thin, single-sourced, or incomplete in event typing.
- `source_gap`: the approved chain produces no usable event stream.
- `not_applicable`: not expected for the A-share frontline path.

### Acceptance

A passing `D9` implementation must prove:

- the main Markdown is materially informative rather than a scaffold paragraph;
- the sidecar points back into the digest;
- item presence is driven by real source retrieval, not representative defaults.

---

## 8.10 D10 — Research Digest

### Target semantics

`D10` answers the institution/research question:

- what research reports, ratings, and forecast-style views are visible;
- what the key institutions are saying;
- how those items can be drilled into.

### Minimum required data / information

The main digest plus sidecar must semantically cover:

- report entries;
- rating entries;
- forecast-related entries where supported.

Minimum sidecar facts include:

- `report_id`
- `date`
- `institution`
- `rating`
- `rating_action` when supported
- `title`
- `source`
- `md_anchor`
- importance-style derived metric when supported.

### Target provider chain

- **Primary**: `mx-search` + public research-interface composite
- **Fallback**: `mx-data`
- **Blocker**: no usable research/rating stream from the approved chain

### Artifact landing

- Main file: `D10_research_digest.md`
- Sidecar: `D10_research_index.json`
- Family: digest-first artifact with drill-down index

### Honest-state rules

- `available`: the digest carries real research items and the sidecar contains structured drill-down metadata.
- `partial`: research items exist but depth, coverage, or field completeness is materially weak.
- `source_gap`: the approved chain does not produce a usable research stream.
- `not_applicable`: not expected for normal A-share equity targets.

### Acceptance

A passing `D10` implementation must prove:

- it contains real report/rating evidence rather than a shell digest;
- the sidecar makes institution/date/rating semantics queryable;
- it does not collapse into an opaque paragraph that downstream consumers cannot drill into.

---

## 8.11 D11 — Sentiment Digest

### Target semantics

`D11` answers the topic-first sentiment question:

- what the market is discussing around the target;
- what the bullish and bearish narratives are;
- what the topic mix and source coverage look like.

### Minimum required data / information

The main digest plus sidecar must semantically cover:

- target-linked topics;
- market-wide topics;
- source breakdown;
- bullish narrative;
- bearish narrative;
- representative items;
- links to D9 events when available.

Minimum sidecar facts include:

- `coverage_status`
- `coverage_window`
- `source_breakdown`
- `top_topics`
- `linked_d9_event_ids`
- `derived_metrics`
- `uncertainty_flags`

### Target provider chain

- **Primary**: self-built crawler aggregation
- **Fallback**: `mx-search` + `D9` event linkage
- **Blocker**: no usable text corpus for topic/sentiment extraction

### Artifact landing

- Main file: `D11_sentiment_digest.md`
- Sidecar: `D11_sentiment_scores.json`
- Family: digest-first artifact with topic-first structured sidecar

### Honest-state rules

- `available`: the digest is built from real text evidence and the sidecar preserves source/topic coverage.
- `partial`: topic extraction is real but thin, single-source, or lacks stable target-linked vs market-wide separation.
- `source_gap`: the approved chain yields no usable text corpus.
- `not_applicable`: not expected for the A-share frontline path.

### Acceptance

A passing `D11` implementation must prove:

- it is not merely rephrasing D10 research content as “sentiment”;
- topics emerge from the text corpus itself;
- source coverage and uncertainty are visible.

---

## 8.12 D12 — Event / Rule Metadata

### Target semantics

`D12` answers the structured corporate-event / rule-metadata question for A-share phase-1.

### Minimum required data / information

The artifact must semantically preserve the v2 contract family:

- `actions`
- `earnings_calendar`
- `contract_specs`
- `rolling_schedule`
- `delivery_rules`
- `trading_rules`
- `derived_metrics`

For A-share frontline semantics, stock-relevant blocks such as `actions`, `earnings_calendar`, and `trading_rules` are the required active center.
The futures-oriented blocks may remain explicit null/empty blocks when not meaningful for the current A-share target.

### Target provider chain

- **Primary**: `akshare`
- **Fallback**: `mx-search` + `thsdk`
- **Blocker**: no usable structured event/rule metadata package

### Artifact landing

- Main file: `D12_event_rule_metadata.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: the A-share-relevant metadata blocks are present and the full contract family remains structurally visible.
- `partial`: the semantic frame exists but some A-share-relevant metadata is weak or missing.
- `source_gap`: the provider chain fails to produce usable structured metadata.
- `not_applicable`: not expected for normal A-share equity targets.

### Acceptance

A passing `D12` implementation must prove:

- it is a true metadata artifact rather than a loose field bundle;
- A-share-relevant blocks are really populated;
- futures-only blocks are handled honestly instead of being faked.

---

## 8.13 D13 — Commodity Special

### Target semantics

`D13` remains the commodity-special vocabulary slot.
It is not a frontline A-share phase-1 dimension.

### Minimum required data / information

No new A-share frontline data requirement is imposed by this spec.

### Target provider chain

- Not activated for A-share phase-1 frontline delivery.

### Artifact landing

- Main file family remains `D13_commodity_special.json` in the global vocabulary.
- This spec does not require an A-share frontline builder.

### Honest-state rules

- `not_applicable`: default honest state for the A-share frontline path.
- `available`: must not be claimed by fake shell output.

### Acceptance

A passing A-share phase-1 implementation must prove only that `D13` is bounded honestly and not misrepresented as delivered coverage.

---

## 8.14 D14 — Internal Benchmark / Breadth

### Target semantics

`D14` answers the target-market internal benchmark question:

- what the core A-share benchmark context is;
- what breadth the market is showing;
- how the target sits relative to that internal market context.

### Minimum required data / information

The artifact must semantically cover:

- `primary_benchmarks`
- `breadth_metrics`
- `constituent_snapshot`
- `derived_metrics`

Minimum required facts include:

- at least one primary A-share benchmark set;
- breadth or width indicators;
- constituent or target-relative benchmark context;
- derived internal-market summary signals where supported.

### Target provider chain

- **Primary**: `akshare`
- **Fallback**: `mx-data` + `efinance`
- **Blocker**: no usable A-share internal benchmark package

### Artifact landing

- Main file: `D14_index_benchmark.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: internal benchmark, breadth, and target-relative context are all present.
- `partial`: benchmark truth exists but breadth or constituent/relative context is materially weak.
- `source_gap`: the approved chain does not produce a usable internal benchmark package.
- `not_applicable`: not expected for the A-share frontline path.

### Acceptance

A passing `D14` implementation must prove:

- it stays inside the A-share internal-market scope;
- it does not collapse into D17-style global regime content;
- breadth and benchmark semantics are both visible.

---

## 8.15 D15 — Convertible Bond Linkage

### Target semantics

`D15` answers the convertible-linkage question for stock targets where such mapping semantics exist.

### Minimum required data / information

The artifact must semantically cover:

- `mapping`
- `convertible_snapshot`
- `premium_metrics`
- `linkage_summary`

Minimum required facts include:

- whether a valid mapping exists;
- the linked convertible identity when it exists;
- convertible-side snapshot or pricing context;
- premium / spread / linkage interpretation where supported.

### Target provider chain

- **Primary**: `akshare`
- **Fallback**: `mx-data` + `efinance`
- **Blocker**: mapping exists but no usable convertible-side data can be produced

### Artifact landing

- Main file: `D15_convertible_bond_linkage.json`
- Family: structured JSON artifact

### Honest-state rules

- first judge applicability, then judge coverage;
- `not_applicable`: there is no valid convertible mapping for the target;
- `available`: valid mapping plus usable convertible-side and linkage facts are present;
- `partial`: mapping exists but only part of the linkage picture is available;
- `source_gap`: mapping exists but the provider chain cannot fetch the required downstream truth.

### Acceptance

A passing `D15` implementation must prove:

- `not_applicable` is used only for true business non-applicability;
- mapping existence is explicit;
- source weakness is not hidden behind `not_applicable`.

---

## 8.16 D16 — External Macro / Geopolitical Context

### Target semantics

`D16` answers the external-shock interpretation question:

- what macro, policy, geopolitical, and calendar events are shaping the environment around the A-share target;
- how those events should be summarized for downstream analysis.

`D16` is not D9 target news and not D17 factor-board structure.

### Minimum required data / information

The digest plus sidecar must semantically cover:

- macro releases plus release interpretation (`jiedu`);
- policy / geopolitical / risk events;
- holiday / time-context signals;
- long-form explanation / background evidence.

Minimum sidecar facts include:

- `event_id`
- `event_time`
- `region`
- `category`
- `title`
- `source`
- `impact_channels`
- `affected_markets`
- `md_anchor`
- `derived_metrics.global_risk_bias` when supported
- `derived_metrics.urgency_score` when supported
- `uncertainty_flags`

### Target provider chain

- **Primary**: self-built external macro event aggregation built on frozen Jin10 public-only routes plus multi-source search/media enhancement
- **Fallback**: `mx-search` + web/media retrieval
- **Blocker**: the Jin10/frozen-route family and enhancement routes both fail to produce a usable digest corpus

### Artifact landing

- Main file: `D16_external_macro_geopolitical_context.md`
- Sidecar: `D16_external_macro_events_index.json`
- Family: digest-first with structured event index
- Required Markdown section skeleton (frozen by `docs/2026-04-18-d16-d17-supplement-design-v2.md` section 3.6): `本轮外部冲击总览` / `宏观发布与 jiedu` / `政策 / 地缘 / 风险事件` / `holiday / 时间上下文` / `长文解释与背景补证`

### Honest-state rules

- `available`: the digest contains real external-shock content and the sidecar preserves structured event drill-down.
- `partial`: the digest is real but one of the required semantic slices is materially thin.
- `source_gap`: the approved chain yields no usable external-shock corpus.
- `not_applicable`: not allowed for the normal A-share frontline path.

### Acceptance

A passing `D16` implementation must prove:

- it is not a vague essay detached from source events;
- the required five-section Markdown skeleton remains meaningful rather than being only formally present;
- sidecar entries anchor back into the Markdown body.

---

## 8.17 D17 — Global Regime / Factor Board

### Target semantics

`D17` answers the global regime question around the A-share target.
It must remain a real multi-source factor board, not a generic global-context JSON blob.

### Minimum required data / information

The artifact must semantically cover all eight required v2 factor blocks plus the required `derived_metrics` block:

- `equity_indices`
- `index_futures`
- `volatility`
- `fx`
- `rates`
- `commodities`
- `etf_flows`
- `relative_value_factors`
- `derived_metrics`

Minimum required facts include at least:

- major global equity-index truth;
- major equity-index-futures truth;
- `VIX`;
- `DXY` or an explicitly labeled broad-USD proxy;
- U.S. `2Y` and `10Y` rates;
- `WTI`, `Brent`, `Gold`, and `Silver`;
- `GLD` and `SLV` ETF flows;
- `gold_silver_ratio`, `10Y-2Y`, and `Brent-WTI`.

### Target provider chain

- **Primary**: `yfinance` + FRED + `akshare` + Jin10 DataCenter ETF + local derived layer
- **Fallback**: `FinanceDataReader` + `efinance` + `stock-sdk`
- **Blocker**: the factor board cannot maintain the required semantic block family

### Artifact landing

- Main file: `D17_global_regime_factor_board.json`
- Family: structured JSON artifact

### Honest-state rules

- `available`: all eight factor blocks plus the required `derived_metrics` block are represented, and the board is genuinely usable as a global regime surface.
- `partial`: the board is real but one or more required factor blocks or the `derived_metrics` block remain incomplete, unresolved, or proxy-backed.
- `source_gap`: the approved provider chain cannot sustain a usable factor-board artifact.
- `not_applicable`: not allowed for the normal A-share frontline path.

### Acceptance

A passing `D17` implementation must prove:

- the artifact stays a factor board rather than a loose global summary;
- the eight required factor blocks plus the required `derived_metrics` block remain explicit;
- relative-value factors are derived locally from real landed facts;
- unresolved areas such as DXY-history exactness or backup weakness are reported honestly rather than hidden.

---

## 9. Cross-Dimension Honesty Rules

The following rules apply across all dimensions:

1. A file existing does not imply `available`.
2. A fresh timestamp does not rescue a placeholder payload.
3. `not_applicable` is only for true business non-applicability.
4. `partial` is acceptable when the artifact is real but incomplete.
5. `source_gap` means the target should be supported, but the approved provider chain failed to produce enough truth.
6. Digest dimensions must have both readable digest value and drill-down evidence.
7. Structured dimensions must preserve the required semantic blocks even when some leaves are empty.
8. The frozen artifact-state vocabulary in this spec is `available` / `partial` / `source_gap` / `not_applicable`; runtime execution failures may appear in operational diagnostics, but are not a separate artifact-state label here.

---

## 10. General Acceptance Discipline

### 10.1 Global pass/fail baseline for every dimension

Every dimension, regardless of group or tier, must satisfy the same acceptance baseline:

- the data must be **real**;
- the data must be **correct**;
- the data must be **fresh for the current run**;
- acceptance must include **live network-backed verification** against current provider responses or current public-web/source evidence;
- placeholder, sample, representative, scaffold, or copied-old-run payloads do **not** count.

### 10.2 Provider truth and live network validation

Acceptance must verify that the artifact came from the approved provider family or an explicitly allowed fallback.
That verification must be network-backed during acceptance: the team must check live provider responses or live public evidence rather than trusting local shape alone.

### 10.3 Artifact truth and correctness

Acceptance must verify that the artifact answers the dimension question with correct facts instead of shells, representative payloads, stale copied results, or renamed placeholders.

### 10.4 Freshness discipline

Acceptance must verify freshness, not just structure.
A payload is not acceptable merely because it looks complete.
If the run cannot show current-run time anchoring and live-source evidence, it is not a passing artifact.

### 10.5 Downstream usability

Acceptance must verify that:

- the artifact is locatable;
- `read`/`explain` remain meaningful;
- the artifact is usable by later packet/snapshot/report flows without inventing new substrate semantics.

### 10.6 Anti-cheating rule

The following do **not** count as passing:

- empty scaffold digests;
- zero-valued placeholders presented as live data;
- fake “available” states derived from file presence alone;
- stale payloads presented as fresh current-run truth;
- semantically wrong artifacts with field names that only look similar.

---

## 11. One-Sentence Closure

This A-share phase-1 spec freezes a **compatibility-first, v2-aligned, library-swap design**: keep the outer runtime shape stable, repair or replace per-dimension provider truth, preserve semantic correctness over literal historical shape, and judge success by honest artifacts rather than by shells that merely look complete.
