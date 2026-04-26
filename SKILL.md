---
name: finance-data-collector
description: Artifact-centered finance data collection and drill-down CLI for the A/H P1 baseline. Use when you need to normalize supported CN/HK securities targets, run the representative 16-artifact collection flow, inspect run status, or explain why an artifact is available, source-gapped, or not applicable. Supported target families in the current runtime are CN A-share equities, HK equities, CN indexes, and CN ETFs; provider coverage inside those families still includes explicit gated / partial / degraded gaps.
---

# Finance Data Collector

Use this project as a thin control plane over local artifacts. Do not treat CLI stdout as the data plane.

## Read these references when needed

- Read `references/quickstart.md` for command sequences by target family.
- Read `references/artifact-interpretation.md` when you need to interpret structured-first vs digest-first artifacts.
- Read `references/known-limitations.md` before promising coverage or auto-fallback behavior.

## Use this project for

- Normalizing a supported target into canonical runtime context.
- Running the P1 representative artifact build for one target.
- Checking per-dimension runtime state without loading every artifact body.
- Locating the exact local artifact file for downstream use.
- Reading compact previews instead of bulk payloads.
- Explaining honesty states such as `partial`, `source_gap`, and `not_applicable`.

## Supported target families

Current runtime normalization supports:

- **CN A-share equity**: examples `600519`, `SH600519`
- **HK equity**: examples `00700`, `700.HK`, `00700.HK`
- **CN index**: examples `SH000300`, `CSI300`
- **CN ETF**: examples `510300`, `SH510300`

Current limits:

- Bare six-digit inputs can be intentionally ambiguous. Example: `000300` raises an ambiguity instead of guessing between equity and index.
- Commodity / futures / spot handles are not normalized by this P1 CLI even though some enums and dimensions exist.

## Command families

The CLI exposes six command families:

1. `resolve` — normalize one raw target into `normalized_target`, `target_context`, and stable `target_scope_id`
2. `run` — build the run envelope and dimension artifacts under the chosen artifacts root, returning a fresh per-execution `run_id`
3. `status` — return compact run coverage and the per-dimension matrix
4. `locate` — return the concrete artifact file/ref for downstream use
5. `read` — return a preview surface, not the full artifact body
6. `explain` — explain what an artifact is for, or why a dimension is in its current honesty state

## Operational rules

- Prefer `resolve` before `run` when input ambiguity is possible.
- Prefer `status` to inspect the whole run, then `locate` / `read` / `explain` for targeted drill-down.
- Raw targets and `target_scope_id` resolve to the latest run for that scope; use an explicit `run_id` when you need historical inspection.
- Treat `artifact_index` as the indexed lookup truth and `shared_snapshot` as a compact summary, not as a license to skip dimension-level inspection.
- Treat `shared/shared_canonical_identity_registry.json` as shared cross-run state rather than a per-run duplicate.
- For digest-first dimensions, remember that the indexed runtime artifact is the JSON sidecar; the sidecar points at the Markdown digest via `metadata.digest_ref`.

## Honesty-state and delivery interpretation

Read `delivery_class`, `runtime_state`, `coverage_status`, and provider-governance metadata together.

- `available`: the dimension produced a usable runtime artifact.
- `partial`: the dimension produced usable but incomplete coverage; read it as an honest partial, not as a hidden success or a total miss.
- `source_gap`: the primary path did not produce usable coverage. This is an explicit honest miss, not silent success.
- `not_applicable`: the dimension does not apply to the current target semantics in P1. Do not rewrite this into `source_gap`.
- `D13` surfaces `delivery_class = conditional_must_implement` and `runtime_state = not_applicable` in the current runtime.
- `locate` / `read` / `explain` resolve a real `dimensions/D13_commodity_special.json` artifact for D13; this is a persisted scope-truth artifact, not a planned placeholder.
- `runtime_failed` / `requirement_gap`: reserved honesty states in the shared enums. Do not claim they mean success.

Provider activation policies also matter:

- `default_enabled`: approved for the mainline P1 path.
- `default_partial`: visible but not fully hardened; keep its limitations explicit.
- `default_degraded`: enhancement / degraded-only route, not a happy-path upgrade.
- `gated_before_enablement`: technically present but governance-gated; do not auto-activate it.

## Artifact expectations

- A representative `run` returns **16 indexed artifacts**, including the persisted D13 `not_applicable` artifact.
- The shared registry ref is stable across runs, while `run_id` changes on every execution.
- Structured-first dimensions persist JSON artifacts.
- D13 persists as a structured JSON artifact even when it surfaces `runtime_state = not_applicable`.
- Digest-first dimensions persist a Markdown digest plus a JSON sidecar; control-plane commands center on the sidecar.
- `read` intentionally strips bulk bodies and returns only preview keys / counts / refs.

## What to avoid

- Do not claim unsupported target families are runnable just because enums exist.
- Do not claim provider completeness for a supported family when the runtime still marks routes or dimensions as `default_partial`, `default_degraded`, `gated_before_enablement`, `source_gap`, or `not_applicable`.
- Do not claim gated or degraded providers are active in the default path.
- Do not treat D15 `not_applicable` as a data-source miss when linkage semantics are not established.
- Do not assume the Markdown digest is the artifact indexed by `status` / `locate`; for digest-first dimensions the indexed artifact is the sidecar JSON.
- Do not describe D13 as deferred, placeholder-only, or missing from the indexed artifact set in the current runtime.
