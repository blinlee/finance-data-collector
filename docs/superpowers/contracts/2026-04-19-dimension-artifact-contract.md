# Dimension Artifact Contract

- Date: 2026-04-19
- Project: `finance-data-collector`
- Scope: A/H P1 canonical dimension artifacts, sidecars, and state semantics
- Status: Binding for implementation planning and review

## 1. Purpose

This contract defines the minimum artifact semantics that must survive from design into code.

The goal is not to force every artifact into one bloated schema. The goal is to ensure artifacts remain:

- traceable,
- locatable,
- explainable,
- auditable,
- consumable by CLI and downstream packetization.

## 2. Relation to the main spec

This contract refines the artifact rules in:

- `docs/superpowers/specs/2026-04-19-finance-data-collector-ah-p1-design.md`

It also carries forward selected frozen semantics from:

- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`

## 3. Artifact families

P1 preserves two primary artifact families.

### 3.1 Structured-first family

Applies to:

- D1
- D2
- D3
- D4
- D5
- D6
- D7
- D8
- D12
- D14
- D15
- D17

### 3.2 Digest-first + sidecar family

Applies to:

- D9
- D10
- D11
- D16

The human-readable digest is the first reading surface.
The sidecar is the structured lookup and explainability surface.

## 4. Common artifact obligations

Every canonical artifact, regardless of family, must preserve enough structure for:

- target/run/dimension traceability,
- explicit runtime state,
- source visibility where meaningful,
- uncertainty / missing-cause retention where meaningful,
- stable CLI locate/read behavior.

## 5. Common metadata reserve

### 5.1 Required reserve for structured-first artifacts

Every structured-first artifact must preserve at minimum:

- stable artifact identity or ref,
- target identity slice,
- run identity or equivalent run reference,
- dimension identity,
- generated-at or as-of semantics,
- `coverage_status`,
- source visibility where meaningful,
- uncertainty or missing-cause flags where meaningful.

### 5.2 Required reserve for digest-first sidecars

Every digest-first sidecar must preserve at minimum:

- stable artifact identity or ref,
- target/run/dimension traceability,
- `coverage_status`,
- source visibility where meaningful,
- a back-link into the human-readable digest (for example `md_anchor` or equivalent),
- a retained `derived_metrics` block,
- uncertainty or state-cause fields needed by `locate` / `read` / `explain`.

## 6. Runtime state semantics

### 6.1 Core states

Artifacts and CLI/read/explain paths must consistently distinguish:

- `available`
- `not_applicable`
- `source_gap`
- `runtime_failed`
- `requirement_gap`

### 6.2 Discipline

- `not_applicable` means the target/dimension semantics do not apply.
- `source_gap` means the runtime path exists but the primary free/public route could not supply the data adequately.
- `runtime_failed` means the runtime attempted work and failed operationally.
- `requirement_gap` is reserved for cases where contract-level behavior is not yet sufficiently frozen to implement responsibly.

These states must not be blurred into an ambiguous “partial success” label.

## 7. Defaults discipline

### 7.1 Block-vs-leaf rule

If a block is part of the frozen artifact shape, the block should usually remain present even when specific leaves are unavailable.

Preferred discipline:

- keep required structural blocks,
- allow leaf-level null/empty defaults where contract allows,
- record uncertainty or missing cause explicitly instead of removing the block entirely.

### 7.2 Derived metrics reserve

`derived_metrics` is a reserved block.

Even when no concrete leaf values are yet available, the block itself should remain present so later consumers do not have to infer whether the concept exists.

### 7.3 No fake defaults

The runtime must not fill business-significant values with invented defaults just to make artifacts look complete.

## 8. Canonical artifact roster for P1

| Dimension | Canonical artifact name | Family | Notes |
|---|---|---|---|
| D1 | `D1_quote_snapshot.json` | structured-first | quote/snapshot baseline |
| D2 | `D2_price_window.json` | structured-first | recent bars + derived windows |
| D3 | `D3_fundamentals.json` | structured-first | issuer or product basics depending on target class |
| D4 | `D4_valuation_ratios.json` | structured-first | direct source ratios preferred |
| D5 | `D5_industry_board_concept.json` | structured-first | industry/board/concept/peer context |
| D6 | `D6_fund_flow.json` | structured-first | flow semantics by applicable market/product |
| D7 | `D7_market_structure.json` | structured-first | market-structure style blocks |
| D8 | `D8_market_heat.json` | structured-first | heat/breadth plus derived metrics |
| D9 | digest markdown + sidecar | digest-first | news/events digest with structured sidecar |
| D10 | digest markdown + sidecar | digest-first | research/rating digest with structured sidecar |
| D11 | digest markdown + sidecar | digest-first | sentiment digest with structured sidecar |
| D12 | `D12_event_rule_metadata.json` | structured-first | event/rule metadata |
| D13 | `D13_commodity_special.json` | deferred_runtime in P1 | contract slot preserved |
| D14 | `D14_index_benchmark.json` | structured-first | market-internal benchmark/breadth |
| D15 | `D15_convertible_bond_linkage.json` | structured-first | conditional semantics are critical |
| D16 | digest markdown + sidecar | digest-first | external macro/policy context |
| D17 | `D17_global_regime_factor_board.json` | structured-first | eight-block global regime board |

## 9. Family-specific rules

### 9.1 Structured-first rules

Structured-first artifacts should preserve a stable top-level envelope with:

- metadata reserve,
- primary data blocks,
- uncertainty/missing-cause support when relevant.

The exact field tree may vary by dimension, but the artifact must not degrade into an untyped blob with no coverage or source semantics.

### 9.2 Digest-first rules

Digest-first dimensions are dual-surface outputs:

- the digest explains the story,
- the sidecar preserves structured anchors and explainability slices.

The sidecar is not optional decoration.
It is a runtime artifact with contract significance.

## 10. D15 special rule

D15 must follow this order:

1. judge applicability,
2. if applicable, judge coverage and runtime outcome.

Interpretation:

- no convertible mapping => `not_applicable`
- mapping exists but data was not obtained => not `not_applicable`; classify as `source_gap` or relevant missing state
- phase not yet frozen or implementation not yet built => not `not_applicable`

## 11. D17 special rule

D17 must preserve the following top-level blocks:

- `equity_indices`
- `index_futures`
- `volatility`
- `fx`
- `rates`
- `commodities`
- `etf_flows`
- `relative_value_factors`
- `derived_metrics`

If a block is not yet fully populated, the runtime should preserve the block and classify the missingness honestly instead of silently removing the block.

## 12. CLI coupling obligations

Artifacts must remain compatible with:

- `locate` returning stable refs/paths,
- `read` returning concise slices without semantic loss,
- `explain` describing state, gap, fallback, and uncertainty based on retained artifact fields.

## 13. Test obligations

Implementation must include tests that prove at least:

- every artifact family preserves traceability and state semantics,
- digest-first sidecars retain back-link semantics,
- `derived_metrics` reserve is preserved,
- D15 does not blur applicability and coverage,
- D17 retains its mandatory block structure.
