# finance-data-collector

Artifact-centered A/H P1 finance data collector baseline.

This repository ships a thin Typer CLI over a local artifact runtime. It normalizes a small supported target set, restores the default A/H core path onto real public providers, writes the 17-dimension run envelope to disk, and exposes compact control-plane commands for inspection and drill-down.

Each `run` creates a fresh per-execution `run_id`. The stable target handle is `target_scope_id`, and target-based `status` / `locate` / `read` / `explain` calls resolve to the latest run for that scope unless you pass an explicit historical `run_id`.

## Current scope

Supported runtime target families:

- CN A-share equities
- HK equities
- CN indexes
- CN ETFs

Current CLI command families:

- `resolve`
- `run`
- `status`
- `locate`
- `read`
- `explain`

Important honesty notes:

- D13 persists as a real `not_applicable` artifact with surfaced `delivery_class = conditional_must_implement`
- representative runs currently return `artifact_count = 17`, including the persisted D13 artifact
- A/H default runs now restore real-fetch coverage for the core equity path (`D1`, `D2`, `D3`, `D4`, `D5`, `D8`, `D14`), while `D16` / `D17` surface honest `partial + real_fetch` instead of contradictory `available + source_gap`
- digest-first dimensions (`D9`, `D10`, `D11`, `D16`) persist Markdown + JSON sidecar pairs
- non-restored routes surface `not_attempted_yet`, `gated_before_enablement`, or `not_applicable` honestly instead of being silently promoted
- `shared/shared_canonical_identity_registry.json` is a shared cross-run registry, not a per-run duplicate
- dimension drill-down is artifact-index-first; `shared_snapshot` is a compact overview, not the source of truth for locators

## Install locally

### Minimal install

```bash
python -m pip install -e .
```

### Dev / test install

```bash
python -m pip install -e '.[dev]'
```

This installs the `fdc` console command.
If your shell still says `fdc: command not found`, activate the same Python environment or prepend that interpreter's bin directory to `PATH`.

## Verify the CLI

```bash
fdc --help
```

You should see the six command families listed above.

## Basic usage

### Resolve a target

```bash
fdc resolve 600519
fdc resolve 00700.HK
fdc resolve CSI300
fdc resolve 510300
```

Use `resolve` when the input form may be ambiguous. Bare codes such as `000300` are intentionally rejected if they could mean more than one target family.

### Run the representative collection flow

```bash
fdc run 600519 --out artifacts
```

Typical response fields:

- `run_id`
- `target_scope_id`
- `request_ref`
- `artifact_index_ref`
- `shared_registry_ref`
- `shared_snapshot_ref`
- `packet_ref`
- `artifact_count`
- `artifact_refs`

### Execution identity and latest-run behavior

- `run_id` is unique per execution. Re-running `fdc run 600519 --out artifacts` yields a different `run_id` each time.
- `target_scope_id` is stable for the normalized target, for example `scope_cn_equity_600519`.
- `status 600519`, `status scope_cn_equity_600519`, and the equivalent `locate` / `read` / `explain` forms resolve to the latest run for that target scope.
- If you need historical inspection, pass the explicit `run_id` instead of the raw target.


Representative A/H acceptance today:

- `fdc status 600519` should show `real_fetch + available` for `D1/D2/D3/D4/D5/D8/D14`, with `D16/D17 = partial + real_fetch`
- `fdc status 00700.HK` should show the same core real-fetch path, keep `D16/D17 = partial + real_fetch`, and preserve `D6 = gated_before_enablement` with `D7/D15 = not_applicable`
- generated rule packets now backfill `key_metrics` and `sub_analyses` from real runtime outputs

### Check run status

```bash
fdc status 600519 --out artifacts
```

Use `status` to inspect:

- `coverage_summary`
- `dimension_matrix`
- per-dimension `delivery_class`
- per-dimension `runtime_state`
- indexed artifact ids for the run

When you call `status` with a raw target or `target_scope_id`, it returns the latest run for that target. Use an explicit `run_id` to pin a historical execution.

### Drill into one artifact

```bash
fdc locate 600519 D1 --out artifacts
fdc read 600519 D1 --out artifacts
fdc explain 600519 D1 --out artifacts
```

Use:

- `locate` for the concrete file path/ref
- `read` for a compact preview surface
- `explain` for the artifact role or honesty-state reason

### Generate an optional rule packet

```bash
fdc run 600519 --out artifacts --packet --packet-master-id technical_analyst
fdc read <run_id> rule_packet:technical_analyst --out artifacts
```

If more than one packet exists for a run, use `rule_packet:<master_id>` instead of the generic `rule_packet` selector.

## Artifact layout

A representative run writes under the chosen `--out` root:

```text
artifacts/
├── shared/
│   └── shared_canonical_identity_registry.json
└── runs/<run_id>/
    ├── request.json
    ├── artifact_index.json
    ├── shared_snapshot.json
    ├── dimensions/
    │   ├── D1_quote_snapshot.json
    │   ├── D13_commodity_special.json
    │   ├── D9_news_events.md
    │   ├── D9_news_events_index.json
    │   └── ...
    └── rule_packets/
        └── <master_id>.json
```

Notes:

- `artifact_index.json` is the lookup truth for indexed runtime artifacts and dimension locators
- `shared_snapshot.json` is a compact cross-dimension summary; it references the shared registry but is not required for dimension lookup
- `shared/shared_canonical_identity_registry.json` is shared across runs and updated as new targets are normalized
- digest-first dimensions are indexed by sidecar JSON, not by the Markdown digest
- D13 persists as `dimensions/D13_commodity_special.json`; it stays visible in `dimension_matrix` with `delivery_class = conditional_must_implement` and `runtime_state = not_applicable`

## Local verification

Run the full test suite:

```bash
python -m pytest -q
```

Focused runtime acceptance gate (recommended for the restored A/H spine):

```bash
python -m pytest -q tests/runtime/test_orchestrator.py tests/e2e/test_representative_targets.py tests/e2e/test_external_truth_validation.py
```

Useful focused smoke checks:

```bash
python -m pytest -q tests/cli/test_cli_smoke.py
fdc --help
```

## More operator guidance

- `SKILL.md` — agent-facing usage contract
- `references/quickstart.md` — target-family workflows
- `references/artifact-interpretation.md` — how to read structured-first vs digest-first outputs
- `references/known-limitations.md` — gated / partial / degraded routes and other honesty limits
