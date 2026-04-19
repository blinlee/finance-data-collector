# Shared Runtime Objects Contract

- Date: 2026-04-19
- Project: `finance-data-collector`
- Scope: A/H P1 runtime shared objects and downstream boundary discipline
- Status: Binding for implementation planning and review

## 1. Purpose

This contract freezes the runtime objects that sit between target resolution, dimension builders, CLI orchestration, and downstream packetized consumption.

It does **not** attempt to preserve every v2 field verbatim. It preserves the boundary semantics that implementation must not violate.

## 2. Precedence and relation to the main spec

This document refines:

- `docs/superpowers/specs/2026-04-19-finance-data-collector-ah-p1-design.md`

It inherits from the v2 trilogy, especially:

- `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`

If this document conflicts with the main spec, the main spec wins.
If a plan is silent on runtime-object detail, this contract remains binding.

## 3. Object set

P1 runtime must preserve the following shared/runtime objects:

- `shared_canonical_identity_registry`
- `request`
- `artifact_index`
- `shared_snapshot`
- `rule_packet` (on-demand downstream handoff shape)

Exact filenames may evolve, but the objects and their semantics may not disappear.

## 4. Shared canonical identity registry

### 4.1 Role

`shared_canonical_identity_registry` is the run-external shared truth source for normalized target identity.

It owns:

- canonical target identity,
- provider-symbol indirection,
- stable cross-dimension join keys,
- capability hints relevant to routing.

### 4.2 Boundary discipline

- It is **not** a per-run scratch file.
- Writing responsibility belongs to identity-building / adapter-onboarding flows.
- Dimension builders, packet builders, CLI readers, and downstream children are default readers.
- Provider symbol mappings must not be re-scattered into dimension artifacts as ad hoc primary keys.

### 4.3 Minimum required fields

At minimum each record must preserve:

- `canonical_id`
- `symbol`
- `display_name`
- `asset_type`
- `market`
- `provider_symbols`
- `primary_source`
- `updated_at`

Optional or expandable fields may include exchange, fallback sources, and capability flags, but the minimum identity kernel above is mandatory.

### 4.4 Usage rule

Other runtime artifacts should usually retain only the minimum identity slice:

- `canonical_id`
- `symbol`
- `display_name`

Internal join and routing must remain anchored on `canonical_id`, not on ticker text.

## 5. Request object

### 5.1 Role

`request` is the fail-fast input definition for a run.

It declares:

- what target was requested,
- what time window or run scope applies,
- what optional runtime hints were supplied.

### 5.2 Boundary discipline

- Input handles such as ticker / alias may appear here.
- Before meaningful artifact construction, the runtime must resolve those handles into canonical identity.
- `request` must not depend on silent top-level default filling that materially changes runtime semantics.
- If a required top-level input is missing, the system should fail early rather than auto-invent intent.

### 5.3 Minimum required fields

At minimum the request must preserve:

- a schema/version marker,
- a requested target handle payload,
- run window / as-of scope when relevant,
- selected runtime scope hints when relevant.

## 6. Artifact index

### 6.1 Role

`artifact_index` is the discovery/orchestration index around runtime outputs.

It is responsible for:

- declaring which artifacts were produced,
- enabling `locate` and `read`,
- exposing coverage and inclusion semantics,
- supporting packet planning without becoming the artifact payload itself.

### 6.2 Boundary discipline

- It is **not** the child's default direct analysis input.
- It is more than a file list.
- It must preserve enough metadata for locating, coverage explanation, and downstream inclusion awareness.

### 6.3 Minimum required top-level fields

At minimum it must preserve:

- `run_id`
- `generated_at`
- `request_ref`
- `shared_snapshot_ref`
- `artifacts[]`

### 6.4 Minimum required fields for each artifact entry

Each entry must preserve at least:

- `artifact_id`
- `dimension_id`
- `title`
- `format`
- `path`
- `execution_role`
- `coverage_status`
- `included_in_shared_snapshot`
- `sources` (if applicable)
- `as_of` (if applicable)

If an artifact is packet-consumable, packet inclusion should be representable explicitly rather than implied by path conventions.

## 7. Shared snapshot

### 7.1 Role

`shared_snapshot` is the shared analysis view assembled from run outputs.

It exists so downstream packet builders and orchestration layers can consume high-value, cross-dimension context without scanning the entire artifact tree.

### 7.2 Boundary discipline

- It must not collapse into a path-only empty manifest.
- It must not become a warehouse dump.
- It should prefer summaries, compact cross-dimension facts, and references.
- It may expose dimension references, but must not implicitly authorize arbitrary directory scanning.

### 7.3 Minimum required fields

At minimum it must preserve:

- `run_id`
- `request_ref`
- `generated_at`
- a `metadata` object containing `target_context`
- a `coverage` object
- dimension/reference visibility sufficient for downstream packet assembly

Large news bodies, full research reports, and bulky raw JSON blocks belong in dimension artifacts, not in the snapshot body.

## 8. Rule packet

### 8.1 Role

`rule_packet` is the direct downstream handoff shape when a consumer requests packetized output.

In earliest P1 acceptance, it is on-demand rather than always-generated.

### 8.2 Boundary discipline

- Downstream children should read packet first, then snapshot as needed.
- Packet construction may read `shared_snapshot` plus selected dimension artifacts.
- Packet refs to raw artifacts must remain explicit and allowlisted.
- `input_refs.artifacts` semantics must never degrade into “the whole dimensions directory”.

### 8.3 Minimum required fields

At minimum it must preserve:

- downstream consumer/master identity,
- requested target compatibility handle,
- time-range or run-scope references,
- request ref,
- shared snapshot ref,
- allowlisted artifact refs,
- uncertainty and missing-data flags,
- a compact handoff payload sufficient for downstream consumption.

Internal packet routing should still be anchored on canonical identity carried via snapshot target context or equivalent target identity slice.

## 9. Child read boundary

The runtime must preserve the following downstream read rules:

1. `artifact_index` is discovery/orchestration metadata, not the child's main analysis payload.
2. `shared_snapshot` is a shared analysis view, not a free-browse replacement for `dimensions/*`.
3. `rule_packet` is the direct handoff shape when packetization is used.
4. Raw artifact access by a child must be explicit and allowlisted.
5. No downstream task may assume permission to recursively inspect all dimension artifacts by default.

## 10. Runtime order constraint

The shared-object chain must support the following stage order:

1. capture `request`
2. resolve canonical identity via shared registry semantics
3. build dimension artifacts
4. write/update `artifact_index`
5. assemble `shared_snapshot`
6. optionally cut `rule_packet`
7. support CLI `status` / `locate` / `read` / `explain`

This order is a planning and implementation invariant.

## 11. Test obligations

Implementation must include tests that prove at least:

- `request` fails early when critical top-level inputs are missing,
- canonical identity is used for internal joins,
- `artifact_index` contains coverage/source/inclusion semantics,
- `shared_snapshot` is non-empty in semantic content while remaining compact,
- packet allowlists do not broaden into unrestricted directory access.
