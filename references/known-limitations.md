# Known limitations

This file documents the current honesty envelope. Keep it aligned with runtime behavior.

## 1. Supported normalization is intentionally narrow

Current runtime normalization supports only:

- CN A-share equities
- HK equities
- CN indexes
- CN ETFs

Not currently normalized by the P1 CLI:

- commodity futures
- commodity spot targets
- broader multi-market handles outside the catalog rules

Ambiguous bare codes are intentionally rejected instead of guessed. Example: `000300` can mean either an equity or an index.

## 2. D13 is visible but intentionally deferred

`D13` (`commodity_special`) stays in the dimension matrix with `runtime_state = deferred_runtime`.

Current behavior:

- `status` shows `planned_ref` and `planned_path`
- `locate` / `read` / `explain` acknowledge the deferred slot
- no actual D13 artifact file is written

This is intentional for P1.

## 3. Gated routes are not auto-enabled

The clearest current gated route is:

- `jin10_etf_flows`
  - role: `gated`
  - activation policy: `gated_before_enablement`

Implications:

- do not promote it into the default run path
- D6 can mention it as withheld fallback context for ETF flow coverage
- D17 can surface it in `provider_governance` / `unresolved_items`
- its presence in metadata is not permission to auto-activate it

## 4. Partial routes stay visibly partial

Current `default_partial` routes / semantics include:

- `efinance` — backup route, not fully hardened
- `finance_data_reader` — mixed-provenance / research-only evidence route
- D17 unresolved items such as:
  - exact DXY history
  - VIX backup depth
  - optional WTI history stability when flagged in input

Implications:

- do not flatten these into full-support claims
- keep `activation_policy`, `note`, and unresolved-item labels visible
- proxies must stay labeled as proxies

## 5. Default-degraded routes are not happy-path upgrades

Current `default_degraded` providers include:

- `tradingeconomics_public_page`
- `stock_sdk_evidence`

Implications:

- they are approved only for degraded / enhancement / QA-style usage
- they are not equivalent to the default-enabled mainline providers
- do not claim they silently rescue a mainline miss

## 6. Target-specific applicability limits matter

Representative limits by target family:

- **HK equity**
  - `D7` market structure: `not_applicable`
  - `D15` convertible linkage: `not_applicable`
  - `D6` fund flow can surface `source_gap` with weaker-public-route honesty
- **CN index**
  - `D3`, `D6`, `D7`, `D10`, `D15`: `not_applicable`
  - `D4` can surface `source_gap`
- **CN ETF**
  - `D15`: `not_applicable`
  - `D4`, `D7`, `D10` can surface `source_gap`
- **A-share equity**
  - `D15` must remain `not_applicable` until convertible-linkage semantics are actually established for the target; lack of linkage mapping is not the same as a source miss

## 7. Digest surfaces are intentionally compact

For digest-first dimensions (`D9`, `D10`, `D11`, `D16`):

- raw report bodies / long excerpts are intentionally not dumped into the CLI preview
- the indexed artifact is the sidecar JSON, not the Markdown digest
- use `metadata.digest_ref` to open the prose digest when needed

## 8. CLI is intentionally thin

The CLI returns control-plane JSON only.

It does **not**:

- stream full dimension payloads to stdout
- replace direct artifact reads from disk
- collapse every status into a single success/failure bit

Use `status` + `locate` + `read` + `explain` together.

## 9. Provider-governance semantics are first-class in D17

D17 intentionally retains:

- eight required data blocks
- provider-governance metadata
- unresolved items for partial / gated coverage
- locally derived relative-value factors through `local_derived`

Do not rewrite D17 into a generic macro summary that hides governance semantics.
