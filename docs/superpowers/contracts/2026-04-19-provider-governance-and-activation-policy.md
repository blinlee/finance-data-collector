# Provider Governance and Activation Policy

- Date: 2026-04-19
- Project: `finance-data-collector`
- Scope: provider roles, activation states, unresolved-item handling for A/H P1
- Status: Binding planning/governance contract

## 1. Purpose

This document prevents provider selection and fallback behavior from drifting into ad hoc developer judgment during implementation.

It freezes:

- provider-role vocabulary,
- activation-policy vocabulary,
- how unresolved items should be surfaced,
- what kinds of provider risk must remain visible.

## 2. Provider role vocabulary

Each provider or provider family used in P1 should be classified into one of the following roles.

### 2.1 `primary`

The preferred route for a capability in normal phase-1 operation.

### 2.2 `backup`

A fallback path that may substitute when the primary route is unavailable or weaker for a given market/sub-block.

### 2.3 `enhancement`

A route that adds QA, snapshot, or explanatory value, but is not the main production-grade history/market-data path.

### 2.4 `research_only`

A route worth preserving for exploration or evidence, but not part of the default trusted phase-1 path.

### 2.5 `gated`

A route that may be technically viable, but requires governance approval before formal enablement.

## 3. Activation-policy vocabulary

Each unresolved or sensitive capability should also preserve an activation policy.

### 3.1 `default_enabled`

May be used in the formal phase-1 mainline without additional governance ceremony.

### 3.2 `default_partial`

May be used, but must be surfaced as partial/non-fully-hardened rather than presented as stable full coverage.

### 3.3 `default_degraded`

May be used only in a reduced role such as snapshot/QA/enhancement, not as the full history/market-data backbone.

### 3.4 `gated_before_enablement`

Technically possible, but must remain governance-gated until explicit review/approval conditions are satisfied.

## 4. Provider metadata that must remain visible

For each provider path used in runtime planning, implementation should preserve visibility into at least:

- provider family name,
- role (`primary` / `backup` / `enhancement` / `research_only` / `gated`),
- officialness/provenance class,
- major risk tags,
- coverage scope,
- relevant activation policy where the route is unresolved or sensitive.

## 5. Frozen provider/governance interpretations for P1

| Capability / route | Default role | Activation policy | Governance note |
|---|---|---|---|
| A/H public-first main routes already validated in prior research | `primary` | `default_enabled` | mainline assumption of P1 |
| `yfinance` for D17 global equities / VIX | `primary` | `default_enabled` for primary path, but with visible risk | unofficial Yahoo-family risk must remain visible |
| FRED rates / proxy routes | `primary` | `default_enabled` | official and low-risk for rates/proxy usage |
| `akshare` D17 reinforcement routes | `primary` or `backup` depending on sub-block | `default_enabled` with visible public-api risk | strongest Python reinforcement for several D17 legs |
| Jin10 DataCenter ETF flows | `gated` | `gated_before_enablement` | technical support may exist, but governance review is still required |
| TradingEconomics public-page commodity scrape | `enhancement` | `default_degraded` | snapshot/QA/enhancement only |
| `FinanceDataReader` backup/research D17 routes | `research_only` or `backup` | `default_partial` | provenance mixed; do not upgrade casually |
| `efinance` cross-market fallback routes | `backup` | `default_partial` | non-commercial/operational risk remains visible |
| `stock-sdk` / non-Python evidence routes | `enhancement` or `research_only` | `default_degraded` | preserve as evidence/support, not main Python baseline |

## 6. Unresolved-item policy table

| Unresolved item | Default policy | Required runtime honesty |
|---|---|---|
| exact `DXY` history | `default_partial` | distinguish exact DXY from proxy |
| `VIX` backup hardening | `default_partial` | do not market as fully robust backup |
| Jin10 ETF formal enablement | `gated_before_enablement` | explain governance gate, not just technical capability |
| WTI / NatGas history stability | `default_partial` or `default_degraded` | do not flatten instability into generic support |
| Commodity page-scrape-only routes | `default_degraded` | explain reduced role |

## 7. Primary-first implementation sequencing

P1 implementation must follow a primary-first sequencing rule.

Interpretation:

- for each dimension/capability, the current wave should first implement and validate the `primary` route that defines the phase-1 mainline,
- `backup` routes are fallback assets, not same-wave parity deliverables by default,
- `enhancement` and `research_only` routes may be preserved as evidence/support inputs, but are not part of the required first-pass delivery surface unless a task explicitly promotes them,
- `gated` routes may retain code hooks or governance-visible placeholders, but must not be treated as default-enabled implementation targets.

This rule is especially important for source-heavy dimensions: the existence of a provider matrix does **not** mean the current implementation wave should build every listed route to equal maturity.

## 8. Fallback discipline

A fallback is allowed only when the runtime can explain:

- what route was used,
- why the primary route was not used,
- what limitation the fallback introduces,
- whether the fallback role is backup or merely degraded/enhancement.

Fallback must never silently redefine the product's main design intent.

## 9. Review obligations

Plan review and code review should reject implementations that:

- silently upgrade `research_only` or `enhancement` routes into mainline behavior,
- hide governance gates behind generic “supported” language,
- collapse `default_partial` into full support claims,
- replace explicit provider-role language with vague prose.

## 10. Test obligations

Implementation must include tests or verification checks that prove at least:

- provider role and activation-policy metadata remain available where expected,
- fallback explanations preserve route/limitation semantics,
- gated routes do not behave as default-enabled without explicit approval logic,
- unresolved-item states surface honestly in `status` / `explain` behavior.
