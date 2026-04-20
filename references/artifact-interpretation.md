# Artifact interpretation

## High-level rule

This project is artifact-centered. The CLI is a control plane for locating, previewing, and explaining artifacts; it is not the bulk artifact payload itself.

## Artifact families in the current runtime

## Shared control-plane artifacts

Every successful `run` writes:

- `request.json` — fail-fast input contract for the run
- `artifact_index.json` — run-local lookup truth used by `status` / `locate` / `read` / `explain`
- `shared_snapshot.json` — compact cross-dimension view for summary-style inspection
- `shared/shared_canonical_identity_registry.json` — cross-run canonical identity registry referenced by each run
- optional `rule_packets/<master_id>.json` — explicit downstream handoff packet

These are navigational surfaces. They are intentionally smaller than the union of all dimension artifacts.

## `artifact_index` vs `shared_snapshot`

Do not treat these two files as interchangeable.

- `artifact_index.json` is the primary runtime navigation contract for indexed artifacts.
- `shared_snapshot.json` is a compact summary surface built from the run state.

Operationally:

- `locate`, `read`, and `explain` resolve indexed dimension artifacts from `artifact_index` first
- `shared_snapshot` can summarize cross-dimension state and point at `identity_registry_ref`, but it is not the lookup source of truth
- a missing or intentionally ignored `shared_snapshot` should not prevent indexed dimension drill-down when `artifact_index` is present

The shared registry is separate again: it lives under `shared/`, accumulates canonical identity updates across runs, and is referenced from `shared_snapshot` rather than copied into each run directory.

## Structured-first dimensions

Structured-first dimensions persist one JSON artifact per dimension.

Current structured-first set:

- `D1`–`D8`
- `D12`
- `D13`
- `D14`
- `D15`
- `D17`

What to expect:

- artifact file is JSON under `dimensions/`
- `read` returns a compact preview such as `data_keys`, `coverage_status`, `missing_reasons`, and `source_providers`
- `read` does **not** dump the full `data` payload
- `locate` points directly at the JSON file

Example mental model:

- `D1` / `D2` / `D3` / `D4` / `D5` / `D6` / `D7` / `D8` / `D12` / `D14` / `D15` are structured state snapshots
- `D13` is also a persisted structured JSON artifact; in representative A/H runs it truthfully surfaces `not_applicable` because commodity-special semantics are outside the current frozen v2 scope, not because the artifact is missing
- `D17` is also structured JSON, but includes explicit `provider_governance` and `unresolved_items` blocks instead of pretending all global inputs are equally hardened

## Digest-first dimensions

Digest-first dimensions keep two artifacts per dimension:

1. a human-readable Markdown digest
2. a JSON sidecar used by the runtime as the indexed artifact

Current digest-first set:

- `D9` news / announcements / events digest
- `D10` research / ratings digest
- `D11` sentiment digest
- `D16` external macro / geopolitical context digest

### Why two files exist

The Markdown file is for reading.
The JSON sidecar is for machine-safe indexing, previewing, back-links, and derived metrics.

The sidecar carries:

- `metadata.ref` — JSON sidecar ref
- `metadata.digest_ref` — Markdown digest ref
- `coverage_status`
- `missing_reasons`
- `uncertainty_flags`
- retained `entries`
- optional `source_breakdown`, `top_topics`, `linked_d9_event_ids`
- top-level `derived_metrics`

### What the CLI surfaces

For digest-first dimensions:

- `status` and `locate` track the **sidecar JSON**, not the Markdown file
- `read` returns a preview from the sidecar, for example `digest_ref`, `entry_count`, `top_topic_count`, and `source_providers`
- if you need the actual prose digest, follow `metadata.digest_ref`
- the sidecar remains discoverable from `artifact_index` even though the Markdown digest is the human-readable surface

### Structured-first vs digest-first in one sentence

- structured-first = one JSON artifact is the primary retained artifact
- digest-first = Markdown is the human surface, JSON sidecar is the indexed runtime surface

## Honesty-state reading guide

Always read these fields together:

- `runtime_state`
- `coverage_status`
- `missing_reasons`
- `uncertainty_flags`
- provider-governance metadata when present

Interpretation:

- `available` — usable artifact exists
- `partial` — usable artifact exists, but the frozen coverage floor is still incomplete
- `source_gap` — route ran but did not yield usable coverage
- `not_applicable` — dimension is intentionally out of scope for this target semantics, but can still persist as a real artifact when the runtime records that scope truth explicitly

Do **not** infer success from path existence alone.
A digest can exist while still honestly reporting `partial`, `source_gap`, or `not_applicable` in its sidecar.

## Persisted scope-limit example: `D13`

`D13` is part of the persisted structured-artifact set in the current runtime.

What that means:

- it appears in `dimension_matrix` with `runtime_state = not_applicable`
- `read` previews `coverage_status = not_applicable`
- `locate` / `read` / `explain` return a real ref/path such as `runs/<run_id>/dimensions/D13_commodity_special.json` and `dimensions/D13_commodity_special.json`
- the JSON artifact is materially written under `dimensions/`; this is a scope-truth artifact, not a planned placeholder
- the message and `missing_reasons` explain that commodity-special semantics are outside the current frozen v2 A/H runtime scope

## Artifact-count interpretation

A representative run returns `artifact_count == 17` because the runtime now materializes indexed artifacts for all 17 dimensions, including the persisted `D13` `not_applicable` artifact.

## Rule packet interpretation

`rule_packet` is optional and downstream-facing.

Read it as:

- an allowlisted handoff surface
- not a replacement for `shared_snapshot`
- not a replacement for `artifact_index`
- potentially ambiguous if more than one packet id exists for the same run

When multiple packets exist, use `rule_packet:<master_id>` instead of plain `rule_packet`.
