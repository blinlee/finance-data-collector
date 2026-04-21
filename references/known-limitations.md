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

## 2. Latest-run selectors are convenience views, not historical pins

Current runtime identity semantics:

- every `run` gets a fresh per-execution `run_id`
- raw target selectors and `target_scope_id` selectors resolve to the latest run for that scope
- if you need a historical run, pass the explicit `run_id`

Implications:

- `status 600519` is a latest run view, not a promise about older executions
- packet presence or absence follows the latest run unless you pin a historical `run_id`
- legacy historical run directories can still be read directly, but they are not the default selector path once a latest-run pointer exists

## 3. The shared registry is cross-run state, not a per-run artifact copy

The runtime writes and updates `shared/shared_canonical_identity_registry.json`.

Current behavior:

- every run returns `shared_registry_ref = shared/shared_canonical_identity_registry.json`
- `shared_snapshot` references the registry; it does not replace it
- the registry merges / updates canonical identity entries across runs instead of writing a separate per-run copy

Implications:

- do not describe `shared_canonical_identity_registry` as if it lives only under one `run_id`
- do not assume deleting or missing `shared_snapshot` breaks dimension lookup; dimension lookup is driven by the run-local `artifact_index`

## 4. D13 is visible as a persisted scope-limit artifact

`D13` (`commodity_special`) stays in the dimension matrix as `runtime_state = not_applicable`.

Current behavior:

- `run` returns `artifact_count = 17`, including D13
- `status` shows a real `ref` / `path` for `dimensions/D13_commodity_special.json`
- `locate` / `read` / `explain` resolve the persisted D13 artifact directly
- surfaced wording should keep the real closure reason visible: commodity-special semantics are outside the current frozen v2 A/H runtime scope

This is intentional for P1.

## 5. Gated routes are not auto-enabled

The clearest current gated route is:

- `jin10_etf_flows`
  - role: `gated`
  - activation policy: `gated_before_enablement`

Implications:

- do not promote it into the default run path
- D6 can mention it as withheld fallback context for ETF flow coverage
- D17 can surface it in `provider_governance` / `unresolved_items` / `block_coverage`
- its presence in metadata is not permission to auto-activate it

## 6. Partial routes stay visibly partial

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

## 7. Default-degraded routes are not happy-path upgrades

Current `default_degraded` providers include:

- `tradingeconomics_public_page`
- `stock_sdk_evidence`

Implications:

- they are approved only for degraded / enhancement / QA-style usage
- they are not equivalent to the default-enabled mainline providers
- do not claim they silently rescue a mainline miss

## 8. Target-specific applicability limits matter

Representative limits by target family:

- **HK equity**
  - `D7` market structure: `not_applicable`
  - `D15` convertible linkage: `not_applicable`
  - `D6` fund flow currently surfaces `gated_before_enablement`
  - `D9/D10/D11` still surface `not_attempted_yet`; `D12` is now provider-backed for the A-share runtime path
  - `D16/D17` currently surface honest `partial + real_fetch`
- **CN index**
  - `D3`, `D6`, `D7`, `D10`, `D15`: `not_applicable`
  - the unrecovered market / valuation route family surfaces `not_attempted_yet` rather than being flattened into `source_gap` success
  - `D16/D17` currently surface honest `partial + real_fetch`
- **CN ETF**
  - `D15`: `not_applicable`
  - unrecovered ETF-facing routes surface `not_attempted_yet`
  - `D16/D17` currently surface honest `partial + real_fetch`
- **A-share equity**
  - the restored core path (`D1/D2/D3/D4/D5/D8/D10/D11/D14`) now surfaces provider-backed runtime truth; `D11` is derived from retained AKShare / Eastmoney research entries into topic-first sentiment payloads
  - `D9` still surfaces `not_attempted_yet`; `D12` is now provider-backed for the A-share runtime path
  - `D13` persists as `not_applicable`; keep operator wording on the frozen v2 A/H runtime scope limit rather than a generic target-class mismatch
  - `D15` uses a split contract: mapped CN A-share names may surface `source_gap` or `available`; unmapped CN A-share names surface `not_applicable`
  - when `D15` is `not_applicable` because mapping is unavailable, keep operator wording on the mapping limitation rather than a generic target-class mismatch
  - `D16` / `D17` currently surface honest `partial + real_fetch`, and D17 retains explicit `block_coverage` for the frozen floor

## 9. Digest surfaces are intentionally compact

For digest-first dimensions (`D9`, `D10`, `D11`, `D16`):

- raw report bodies / long excerpts are intentionally not dumped into the CLI preview
- the indexed artifact is the sidecar JSON, not the Markdown digest
- use `metadata.digest_ref` to open the prose digest when needed

## 10. CLI is intentionally thin

The CLI returns control-plane JSON only.

It does **not**:

- stream full dimension payloads to stdout
- replace direct artifact reads from disk
- collapse every status into a single success/failure bit

Use `status` + `locate` + `read` + `explain` together.

## 11. Provider-governance semantics are first-class in D17

D17 intentionally retains:

- eight required data blocks
- provider-governance metadata
- unresolved items for partial / gated coverage
- explicit `block_coverage` for the frozen floor
- locally derived relative-value factors through `local_derived`

Do not rewrite D17 into a generic macro summary that hides governance semantics.
