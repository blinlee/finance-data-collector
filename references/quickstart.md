# Quickstart

## 1. Install locally

```bash
python -m pip install -e '.[dev]'
```

This installs the `fdc` console command and the test tooling used in this repo.
If `fdc` is not on `PATH` afterward, activate the same Python environment or prepend that interpreter's bin directory before running the examples below.

## 2. Confirm the six command families

```bash
fdc --help
```

Expected commands:

- `resolve`
- `run`
- `status`
- `locate`
- `read`
- `explain`

## 3. Common workflow

### Resolve first when input shape may be ambiguous

```bash
fdc resolve 600519
fdc resolve 00700.HK
fdc resolve CSI300
fdc resolve 510300
```

Use `resolve` before `run` when the input could be ambiguous. Example: `000300` is intentionally rejected as ambiguous instead of being guessed.

### Run a collection

By default, runtime output lands under `data/artifacts/` in the project root, so you normally do not need to pass `--out`.

```bash
fdc run 600519
```

What you get back:

- `run_id`
- `request_ref`
- `artifact_index_ref`
- `shared_snapshot_ref`
- `artifact_refs`
- `artifact_count` (currently `17`, including the persisted D13 `not_applicable` artifact)

### Inspect the run envelope

```bash
fdc status 600519
```

Use `status` to inspect:

- per-dimension `runtime_state`
- `coverage_summary`
- `dimension_matrix`
- which artifacts are currently indexed

### Drill down on one artifact

```bash
fdc locate 600519 D1
fdc read 600519 D1
fdc explain 600519 D1
```

Use:

- `locate` to get the concrete file path/ref
- `read` to get a compact preview
- `explain` to understand what the artifact means or why it is in its current state

## 4. Target-family playbooks

## A-share equity (`600519`, `SH600519`)

```bash
fdc run 600519
fdc status 600519
fdc read 600519 D9
fdc explain 600519 D13
```

Representative expectations:

- `D1/D2/D3/D4/D5/D8/D10/D11/D14` now default to provider-backed runtime surfaces for A-share equity; `D11` is derived from retained AKShare / Eastmoney research entries into a topic-first sentiment digest
- `D16/D17` now default to `partial + real_fetch`; status/read/explain agree on the same partial truth instead of claiming `available + source_gap`
- `D7` now restores provider-backed A-share market-structure payloads; `D6/D9` still stay honest until their own provider-backed route is actually restored, and `D12` carries provider-backed A-share actions / earnings calendar / trading rules payloads
- `D13` persists as a `not_applicable` artifact with a real ref/path, because commodity-special semantics are outside the current frozen v2 A/H runtime scope
- `D15` follows a split contract: mapped CN A-share names can surface `source_gap` or `available`, while unmapped CN A-share names (including `600519` in the current fixture set) surface `not_applicable` because convertible bond mapping is unavailable

## HK equity (`00700`, `700.HK`, `00700.HK`)

```bash
fdc run 00700.HK
fdc status 00700.HK
fdc explain 00700.HK D6
```

Representative expectations:

- `D1/D2/D3/D4/D5/D8/D14` now default to `available + real_fetch` for the HK representative path as well
- `D16/D17` stay `partial + real_fetch` for the HK path as well
- `D6` still surfaces `gated_before_enablement` and is not mislabeled as a successful fetch
- `D10` currently surfaces `not_attempted_yet`
- `D7` and `D15` are `not_applicable`
- `D13` persists as `not_applicable` because commodity-special semantics are outside the current frozen v2 A/H runtime scope

## CN index (`SH000300`, `CSI300`)

```bash
fdc run CSI300
fdc status CSI300
fdc explain CSI300 D3
```

Representative expectations:

- `D3`, `D6`, `D7`, `D10`, and `D15` are `not_applicable`
- unrecovered market data / valuation routes now surface `not_attempted_yet` rather than pretending `source_gap` is a successful baseline
- `D16` and `D17` still provide real-fetch external context / global regime coverage, but they currently surface as honest `partial` rather than pretending the frozen floor is complete
- `D13` persists as `not_applicable` because commodity-special semantics are outside the current frozen v2 A/H runtime scope

## CN ETF (`510300`, `SH510300`)

```bash
fdc run 510300
fdc status 510300
fdc explain 510300 D7
```

Representative expectations:

- unrecovered ETF routes now surface `not_attempted_yet` rather than being counted as `source_gap` success
- `D15` is `not_applicable`
- `D16` and `D17` still provide real-fetch external context / global regime coverage, but they currently surface as honest `partial` rather than pretending the frozen floor is complete
- `D13` persists as `not_applicable` because commodity-special semantics are outside the current frozen v2 A/H runtime scope
- ETF flow fallback context can mention a governance-gated route without auto-enabling it

## 5. Rule packet generation

Generate an optional rule packet only when you need a downstream consumer handoff.

```bash
fdc run 600519 --packet --packet-master-id technical_analyst
fdc read 600519 rule_packet:technical_analyst --out artifacts
```

Notes:

- generic `rule_packet` lookup becomes ambiguous if multiple packet ids exist for the same run
- use `rule_packet:<master_id>` for explicit drill-down

## 6. Focused verification gate

Use the same interpreter that installed the repo so the acceptance command does not depend on a separate shell shim:

```bash
python -m pytest -q tests/runtime/test_orchestrator.py tests/e2e/test_representative_targets.py tests/e2e/test_external_truth_validation.py
```

This gate should collect the runtime + representative + external-truth checks together, not return `No tests collected`.

## 7. Where files land

A typical run writes under:

```text
data/
└── artifacts/
    ├── shared/
    │   └── shared_canonical_identity_registry.json
    └── runs/<run_id>/
        ├── request.json
        ├── artifact_index.json
        ├── shared_snapshot.json
        ├── dimensions/
        │   ├── D1_quote_snapshot.json
        │   ├── D9_news_events.md
        │   ├── D9_news_events_index.json
        │   └── ...
        └── rule_packets/
            └── <master_id>.json
```

Remember: digest-first dimensions create both Markdown and JSON sidecar artifacts, but the indexed runtime artifact is the sidecar JSON.
