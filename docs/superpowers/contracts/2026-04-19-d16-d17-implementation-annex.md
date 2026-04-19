# D16 / D17 Implementation Annex

- Date: 2026-04-19
- Project: `finance-data-collector`
- Scope: A/H P1 frozen implementation baseline for D16 and D17
- Status: Binding planning annex

## 1. Purpose

This annex carries forward the detailed D16/D17 implementation semantics from the v2 trilogy into an active planning document.

The main spec intentionally preserves D16/D17 as baseline reserves. This annex defines what those reserves mean in implementation terms.

## 2. D16 semantic role

D16 is the digest-first layer for:

- macro shocks,
- geopolitical or policy impact,
- calendar/release context,
- explanatory narrative that affects A/H interpretation from outside the target market.

D16 is **not**:

- the same thing as D9 news,
- a substitute for D17 factor-board structure,
- an unstructured essay detached from evidence refs.

## 3. D16 runtime baseline

### 3.1 Artifact shape

D16 standard runtime form remains:

- a main markdown digest, and
- a standard sidecar index produced as part of normal runtime output.

### 3.2 Main digest expectations

The digest should summarize:

- what happened,
- why it matters,
- which markets/channels are affected,
- whether the event is ongoing, scheduled, or already absorbed.

### 3.3 Sidecar expectations

The sidecar must preserve structured explainability slices, including where derivable:

- `impact_channels`
- `affected_markets`
- digest back-link semantics (`md_anchor` or equivalent)
- urgency/risk-bias style derived fields
- uncertainty flags
- source visibility
- explicit coverage state

If a derived field is not yet stable, preserve the slot and classify uncertainty instead of deleting the concept.

## 4. D16 source-family baseline

Phase-1 D16 should preserve the source-family direction already frozen in v2:

- macro flash / fast updates,
- macro release detail,
- macro calendar / holiday context,
- longer explanatory narrative sources where useful.

Exact adapter implementation may evolve, but the source-family composition must continue to support both structured sidecar output and digest narrative.

## 5. D17 semantic role

D17 is the structured global regime / factor board for cross-market context.

It exists to support:

- risk-on / risk-off interpretation,
- cross-asset linkage reading,
- regime/background context beyond the target market,
- factor-aware synthesis downstream.

D17 is **not** a duplicate of D14. D14 is market-internal benchmark/breadth; D17 is cross-market regime context.

## 6. D17 frozen baseline shape

### 6.1 Required blocks

D17 must retain these eight core blocks:

1. `equity_indices`
2. `index_futures`
3. `volatility`
4. `fx`
5. `rates`
6. `commodities`
7. `etf_flows`
8. `relative_value_factors`

A retained `derived_metrics` reserve is also expected at the board level.

### 6.2 Equity-indices rule

Entries in `equity_indices` must preserve:

- minimum identity slice,
- explicit `target_market` semantics,
- bridge-index handling inside D17 rather than splitting into a different board.

`target_market` interpretation:

- `global` for general world/regional indices,
- `cn` / `hk` / `us` for bridge-index semantics.

### 6.3 Price-like derived window reserve

Where the v2 baseline expects price-like derived windows, D17 should preserve a compatible concept reserve for:

- latest value,
- 5d change,
- 20d change,
- 60d change,
- MA20-relative position,
- MA60-relative position.

Exact field naming may be implementation-refined if semantic equivalence is maintained.

## 7. D17 provider-stack freeze

D17 phase 1 is explicitly multi-source.

The frozen primary composition is:

- `yfinance`
- FRED
- `akshare`
- Jin10 DataCenter ETF
- local derived layer

Interpretation:

- `yfinance` anchors global equities, `VIX`, and some candidate futures/commodity paths,
- FRED anchors rates and broad-dollar proxy semantics,
- `akshare` provides the strongest Python reinforcement for global index spot, DXY spot, futures, and some commodity history,
- Jin10 DataCenter ETF anchors ETF flow data,
- local derived layer is the official home for relative-value factors.

This is a planning freeze, not a promise that every provider path is equally stable.

## 8. Relative-value local-derived rule

The following factors are first-class local-derived responsibilities in phase 1:

- `gold_silver_ratio`
- `10Y-2Y`
- `Brent-WTI`

The runtime must not treat these as optional extras to be skipped just because raw upstream ratio providers are inconvenient.

## 9. Unresolved item policy

The following unresolved items remain active and must preserve explicit treatment during implementation.

### 9.1 Exact DXY history

- Current status: unresolved/partial
- Rule: do not pretend proxy history is exact DXY history
- Default handling: `default_partial`

### 9.2 VIX backup depth

- Current status: backup remains weaker than the primary Yahoo-family path
- Rule: do not market backup coverage as fully hardened
- Default handling: `default_partial`

### 9.3 Jin10 ETF governance gate

- Current status: technically viable but governance-sensitive public-web API family
- Rule: phase-1 code may support it, but formal enablement must remain governance-gated
- Default handling: `gated_before_enablement`

### 9.4 WTI / NatGas history stability

- Current status: uneven by route/provider
- Rule: history stability must be represented honestly rather than flattened into “supported”
- Default handling: `default_partial` or `default_degraded` depending on the route

## 10. Support assets that remain semantically valid

The exact filenames may change, but implementation planning should preserve the semantics represented by assets like:

- shared identity registry support,
- provider priority matrix,
- provider health tracking,
- unresolved-item checklist.

These assets are not required to dominate the earliest CLI happy path, but they remain valid P1 planning inputs and should not be forgotten.

## 11. Test obligations

Implementation must include tests that prove at least:

- D16 emits both digest and sidecar surfaces,
- D16 sidecar retains impact/explainability slices,
- D17 retains all required blocks,
- `target_market` bridge semantics survive serialization,
- relative-value factors come from the local-derived layer,
- unresolved-item default handling is reflected in explain/state behavior.
