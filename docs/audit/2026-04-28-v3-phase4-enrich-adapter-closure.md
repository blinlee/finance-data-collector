# v3 Phase 4 enrich / adapter closure

- Date: 2026-04-28
- Scope: remediation sequence Phase 4 (`enrich / adapter` closure only)
- Depends on:
  - `docs/audit/2026-04-28-v3-runtime-remediation-sequence.md`
  - `docs/2026-04-21-ah-v2-frozen-techstack-reference-links.md`
  - `docs/finance-data-collector-final-freeze-V3.md`

## 1. Decision: do **not** split a second fast-path/enrich artifact now

Current closure keeps:

- **D16**: standard-run `D16_external_macro_geopolitical_context.md` + `D16_external_macro_events_index.json`
- **D17**: standard-run `D17_global_regime_factor_board.json`

Reason:

1. V3 already freezes artifact ownership at the standard-run level.
2. Current runtime problem is **execution staging**, not missing artifact types.
3. Splitting extra fast-path/enrich artifacts now would add a second consumer contract before it is necessary, and would increase drift risk across `status/read/explain/packet`.

Therefore this round explicitly adopts:

- **single artifact + enrich governance** for D16
- **single artifact + staged-enrich governance** for D17

Implementation proof:

- D16/D17 now surface `derived_metrics.delivery_governance.artifact_contract`
- that governance is propagated into runtime control-plane surfaces, including `artifact_index`/`status`/`read`/`explain`/`rule_packet`

## 2. Minimal adapter isolation deepening

This round does **not** do a large provider rewrite.

It only deepens the already-separated adapter layer where drift was likely:

- global-regime provider/provenance collection is centralized in `providers/global_regime.py::collect_global_regime_provider_ids`
- runtime D17 provider-stack surfacing now reuses that canonical collector instead of a second copy in `runtime/live_fetch.py`
- provider failure-memory state now has an explicit reset hook for deterministic tests: `runtime/live_fetch.py::reset_runtime_provider_state`

Why this is enough for this round:

- it removes one duplicated provider-specific traversal path
- it reduces future drift between runtime assembly and D17 normalization/governance logic
- it keeps the change below the threshold of a contract-shaping refactor

## 3. Consumer-boundary closure

To keep `cache / enrich / provenance / coverage_status` semantics aligned across consumers, this round locks three rules:

1. `coverage_status` stays the surfaced contract/core status.
2. `path_governance` / `delivery_governance` stay additive governance fields.
3. packet consumers get the same governance context instead of losing it at handoff time.

Concrete closure:

- `rule_packet.json` now carries `dimension_governance`
- packet previews now surface:
  - `dimension_states`
  - `dimension_coverages`
  - `dimension_messages`
  - `dimension_governance`
- deferred/gated dimension `read`/`explain` surfaces now explicitly include `coverage_status`

## 4. What Phase 4 now means

### Implemented

- explicit **no-split** artifact decision for D16/D17
- explicit artifact-contract governance surfaced in runtime artifacts
- packet handoff now preserves per-dimension governance
- D17 provider/provenance collector de-duplicated into provider layer
- test-only runtime provider-state reset hook added for stable adapter/governance verification

### Explicitly not done

- no independent fast-path artifact
- no independent enrich artifact
- no new async artifact model
- no large provider adapter rewrite beyond the minimal drift-prone seam above

## 5. Verification targets for final review

### Tests to inspect

- `tests/runtime/test_live_fetch_d17.py`
- `tests/runtime/test_orchestrator.py`
- `tests/models/test_rule_packet.py`
- `tests/providers/test_governance.py`

### Runtime fields to inspect

- `dimension_matrix.<D16|D17>.coverage_status`
- `dimension_matrix.<D16|D17>.governance.path_governance`
- `dimension_matrix.<D16|D17>.governance.delivery_governance.artifact_contract`
- `rule_packet.dimension_governance.<D16|D17>`
- `D16 sidecar derived_metrics.delivery_governance.artifact_contract`
- `D17 board derived_metrics.delivery_governance.artifact_contract`

### Artifact evidence to inspect

- `dimensions/D16_external_macro_geopolitical_context.md`
- `dimensions/D16_external_macro_events_index.json`
- `dimensions/D17_global_regime_factor_board.json`
- `artifact_index.json`
- `rule_packets/<master>.json`

## 6. Closure statement

Phase 4 is closed in this round as:

> **keep single standard-run artifacts, make enrich/staging explicit in governance, and remove one duplicated provider-governance seam instead of inventing a second artifact contract too early.**
