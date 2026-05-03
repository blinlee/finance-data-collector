# D11 Social Sentiment Digest Frozen Design

- Date: 2026-04-23
- Project: `finance-data-collector`
- Doc type: single-dimension frozen design / spec
- Status: draft for review
- Scope: D11 across multi-market semantics
- Design basis:
  - `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
  - `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
  - `docs/2026-04-17-multi-market-llm-artifact-json-schema-freeze.md`

---

## 1. Role of this document

This document turns D11 from the PRD-level principle of `topic-first + crawler source + LLM digest` into a frozen, implementable, governable design that can later be extracted into a dedicated sub-skill.

It answers four things only:

1. what D11 is,
2. what its hard boundary is,
3. how its workflow should run,
4. what artifacts/schema/skill shape it should settle into.

---

## 2. Formal definition

**D11 is a target-scoped social sentiment digest dimension whose primary corpus is social posts, comments, and discussion-board text, organized in a topic-first manner and synthesized with an LLM in the loop.**

It answers:

- what the market has been discussing around the target in the last `72h rolling`,
- which topics are hottest,
- what the bullish and bearish narratives are,
- which sources dominate the discussion,
- which topics are target-linked vs market-wide,
- and optionally which D9 events can be linked as evidence.

D11 is explicitly a workflow dimension rather than a pure script-only extraction dimension:

`source discovery -> browser-capable crawl -> evidence extraction -> dedup/filter -> LLM topic digest -> artifact rendering`

---

## 3. Hard boundaries

### 3.1 D11 vs D9

D9 owns:
- raw news events,
- announcements,
- flashes,
- original event stream,
- news pages and news-body capture.

D11 owns:
- social posts,
- comments,
- discussion-board content,
- sentiment topics,
- bullish/bearish narratives,
- discussion heat and source coverage,
- target-linked / market-wide topic digest.

D11 must **not** use news article bodies as its primary corpus.

It may keep `linked_d9_event_ids`, but topic generation must not depend on "D9 first, sentiment tags later".

### 3.2 D11 vs D12

D11 is not the rule / metadata layer. It does not model dividends, splits, earnings calendars, trading rules, contract specs, or delivery rules. It only describes market discussion around such objects.

### 3.3 D11 vs D10

D10 is research / analyst digest. D11 must not collapse into a sentiment proxy derived only from research entries. D10 may be auxiliary evidence, but not the main social corpus.

---

## 4. Source family

D11 is defined by a **source family**, not a single provider.

Formal phrasing:

**crawler source family + browser-capable adapters + LLM digest**

### Primary corpus (P0)

A-shares:
- Xueqiu discussions
- Eastmoney Guba
- Tonghuashun discussion boards (if stable)

Hong Kong:
- Xueqiu HK discussions
- Futu discussion/comment pages
- public HK stock community pages

US:
- Stocktwits
- Reddit discussion threads
- public community discussion pages

Commodities / sector targets:
- industry forums
- public discussion boards
- comment-thread style pages

### Enhancement corpus (P1)

- comment sections under news pages
- replies under posts
- thread replies
- high-information public comment floors

Important rule:

**comments may enter D11; news bodies may not.**

---

## 5. Frozen workflow

```text
Target normalization
  -> Source discovery
  -> Crawl strategy selection
  -> Raw page fetch
  -> Social evidence extraction
  -> Dedup / cleaning / filtering
  -> Coverage stats build
  -> LLM topic digest
  -> Markdown rendering
  -> JSON sidecar rendering
```

### Stage 0 — Target normalization
Input:
- `canonical_id`
- `symbol`
- `display_name`
- `market`
- aliases

Output:
- `d11_target_context`

### Stage 1 — Source discovery
Goal: find discussion pages, thread pages, and comment-entry pages rather than news entry points.

Methods:
- stable URL templates,
- search-assisted discovery,
- site query / in-site search fallback.

Output:
- `candidate_social_urls[]`

### Stage 2 — Crawl strategy selection
Formal execution modes:
- `simple_http`
- `headless_browser`
- `scrapling_fetch`
- `scrapling_stealth`

**Scrapling is a first-class D11 crawling substrate, not a patch.**

### Stage 3 — Raw page fetch
This stage fetches pages and preserves fetch metadata without making topic/sentiment judgments.

### Stage 4 — Social evidence extraction
The formal extraction unit is social discussion evidence, not article body.

Minimal evidence shape:
- `evidence_id`
- `source`
- `url`
- `content_type`
- `author_handle`
- `published_at`
- `content_text`
- `thread_id`
- `parent_post_id`
- `engagement_hint`
- `target_match_signals`
- `quality_flags`

### Stage 5 — Dedup / cleaning / filtering
Must remove:
- empty/too-short text,
- spam/water posts,
- off-target content,
- ads,
- high-duplication reposts,
- severely broken captures,
- obvious bot noise.

Output:
- `effective_evidence_pool[]`
- `source_breakdown_stats`

`effective_item_count` means the count after extraction, quality filtering, relevance filtering, and dedup.

### Stage 6 — LLM topic digest
This is the core stage and **LLM is mandatory in the loop**.

LLM input:
- `effective_evidence_pool`
- `d11_target_context`
- `coverage_window`
- `source_breakdown_stats`
- optional linked D9 candidates

LLM output:
- `top_topics[]`
- `topic_scope`
- `stance`
- `mention_count` (script-estimated then LLM-reviewed is allowed)
- bullish narrative
- bearish narrative
- representative items
- uncertainty notes

### Stage 7 — Markdown rendering
Primary file:
- `D11_sentiment_digest.md`

Frozen section skeleton:
1. overall sentiment overview
2. target-linked topics
3. market-wide topics
4. source coverage / source breakdown
5. bullish narrative
6. bearish narrative
7. representative items
8. linked D9 events
9. uncertainty / caveats

### Stage 8 — JSON sidecar rendering
Sidecar:
- `D11_sentiment_scores.json`

Primary frozen fields:
- `coverage_status`
- `coverage_window`
- `source_breakdown[]`
- `top_topics[]`
- `linked_d9_event_ids`
- `derived_metrics`
- `uncertainty_flags`

`topic_scope` must support:
- `target_linked`
- `market_wide`

`stance` must support:
- `bullish`
- `bearish`
- `mixed`
- `neutral_or_mixed`

All score-like leaves under `derived_metrics` remain `derived_optional` in phase 1.

---

## 6. Time window and coverage

Default window:
- `72h rolling`

Coverage status:
- `full`
- `partial`
- `missing`
- `not_applicable`

Guidance:
- `full`: stable primary sources and enough valid corpus
- `partial`: enough to render digest, but source family is incomplete
- `missing`: source exists but capture/corpus is too weak
- `not_applicable`: only for true business non-applicability

---

## 7. Skillification direction

D11 is a strong candidate for a dedicated sub-skill because it is not just a provider adapter or a schema mapping problem. It is a bounded workflow combining:

- social source discovery
- browser-capable crawling
- evidence extraction
- evidence normalization
- topic digest orchestration
- markdown/sidecar rendering

Suggested future skill outputs:
- `D11_sentiment_digest.md`
- `D11_sentiment_scores.json`
- optional debug artifacts such as candidate URLs, evidence pool, and topic sheet

---

## 8. What should not be over-frozen

Do not prematurely freeze:
- a single-source whitelist as the only legal path,
- exact sentiment score formulas,
- exact heat-score formulas,
- a rigid global topic taxonomy,
- target linkage as a pure rule engine,
- the false assumption that D11 can deliver equivalent quality without an LLM.

---

## 9. Final frozen statement

**D11 phase 1 is frozen as a social-sentiment digest dimension whose primary corpus is social posts, comments, and discussion-board text; whose crawling substrate is browser-capable and may include Scrapling; whose core synthesis step requires an LLM in the loop; and whose outputs are a Markdown primary artifact plus a JSON sidecar.**

**Its relationship with D9 is optional event linkage rather than corpus dependency.**
