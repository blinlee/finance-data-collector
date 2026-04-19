# Finance Data Collector A/H P1 Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first runnable A/H P1 foundation for `finance-data-collector`, including runtime contracts, artifact persistence, CLI command families, digest/structured dimension builders, D16/D17 baselines, and agent-facing skill/reference assets.

**Architecture:** This implementation builds a substrate-first Python package with Pydantic runtime contracts, explicit provider-governance metadata, a thin Typer CLI, and dimension builders organized by semantic family. Shared runtime objects (`request`, registry, artifact index, snapshot, packet) are implemented before dimension logic, then dimension builders are layered on top, and finally CLI/skill surfaces expose the system without turning stdout into the data plane.

**Tech Stack:** Python 3.11, Typer, Pydantic v2, httpx, pytest, pytest-cov, ruff

---

## Normative Inputs / Binding References

The following documents are binding for implementation and review. They are not optional reading.

### Main spec
- `docs/superpowers/specs/2026-04-19-finance-data-collector-ah-p1-design.md`

### Freeze carry-forward and contracts
- `docs/superpowers/contracts/2026-04-19-v2-freeze-carry-forward-matrix.md`
- `docs/superpowers/contracts/2026-04-19-shared-runtime-objects-contract.md`
- `docs/superpowers/contracts/2026-04-19-dimension-artifact-contract.md`
- `docs/superpowers/contracts/2026-04-19-d16-d17-implementation-annex.md`
- `docs/superpowers/contracts/2026-04-19-provider-governance-and-activation-policy.md`

### Historical source material (non-primary, but authoritative background)
- `docs/2026-04-18-multi-market-data-stack-prd-v2.md`
- `docs/2026-04-18-multi-market-execution-artifact-contract-v2.md`
- `docs/2026-04-18-d16-d17-supplement-design-v2.md`

## Precedence

If implementation detail appears in more than one place, precedence is:

1. main spec,
2. contract/annex pack,
3. this implementation plan,
4. ad hoc local interpretation.

If a task below is silent on some detail, implementers must follow the cited contract/annex rather than inventing behavior.

## Implementation sequencing rule

P1 implementation is **primary-first**, not parity-across-all-routes.

Interpretation:

- the current implementation wave should first make the `primary` route runnable and testable for each dimension/capability that is in scope,
- `backup` routes are fallback assets and should not be treated as equal-priority same-wave deliverables unless a task explicitly says so,
- `enhancement` / `research_only` routes may be preserved as evidence/support inputs, but are not part of the required first-pass delivery surface,
- `gated` routes may retain hooks or runtime-visible honesty states, but must not be promoted into default-enabled happy-path behavior during the first pass.

This rule exists to prevent scope spread, especially in D11 / D16 / D17 and other source-heavy dimensions.

## Planned File Structure

### Core package
- Create: `src/finance_data_collector/__init__.py` — package marker
- Create: `src/finance_data_collector/settings.py` — runtime paths, environment defaults, and CLI-independent settings
- Create: `src/finance_data_collector/enums.py` — shared enums for coverage status, provider role, activation policy, target family, market, and artifact family
- Create: `src/finance_data_collector/cli.py` — Typer entrypoint for `resolve`, `run`, `status`, `locate`, `read`, `explain`

### Runtime contracts / models
- Create: `src/finance_data_collector/models/common.py` — shared metadata, identity slice, state/uncertainty helpers
- Create: `src/finance_data_collector/models/identity.py` — shared canonical identity registry model
- Create: `src/finance_data_collector/models/request.py` — request model and validation
- Create: `src/finance_data_collector/models/artifact_index.py` — artifact index model
- Create: `src/finance_data_collector/models/shared_snapshot.py` — shared snapshot model
- Create: `src/finance_data_collector/models/rule_packet.py` — on-demand packet model

### Runtime / orchestration
- Create: `src/finance_data_collector/runtime/paths.py` — run directory layout and path helpers
- Create: `src/finance_data_collector/runtime/storage.py` — artifact write/read helpers and JSON/markdown persistence
- Create: `src/finance_data_collector/runtime/explain.py` — gap/fallback/state explanation helpers
- Create: `src/finance_data_collector/runtime/orchestrator.py` — top-level `request -> resolve -> build -> index -> snapshot -> optional packet`
- Create: `src/finance_data_collector/runtime/readers.py` — lightweight slice readers for CLI

### Resolve / target handling
- Create: `src/finance_data_collector/resolve/normalizer.py` — target normalization and ambiguity handling
- Create: `src/finance_data_collector/resolve/catalog.py` — canonical target catalog bootstrap and lookup helpers

### Provider governance and adapters
- Create: `src/finance_data_collector/providers/base.py` — adapter interfaces and result envelope
- Create: `src/finance_data_collector/providers/governance.py` — provider metadata, activation policy, fallback rules
- Create: `src/finance_data_collector/providers/registry.py` — runtime provider registry
- Create: `src/finance_data_collector/providers/ah_public.py` — A/H public-first adapter helpers
- Create: `src/finance_data_collector/providers/jin10.py` — Jin10-specific helpers for D16 and gated ETF flows
- Create: `src/finance_data_collector/providers/global_regime.py` — D17 provider aggregation helpers

### Dimension builders
- Create: `src/finance_data_collector/dimensions/base.py` — common builder interfaces and artifact helpers
- Create: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Create: `src/finance_data_collector/dimensions/d2_price_window.py`
- Create: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Create: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Create: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Create: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Create: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Create: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Create: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Create: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Create: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Create: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Create: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Create: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Create: `src/finance_data_collector/dimensions/d16_external_context.py`
- Create: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`

### Skill and references
- Create: `SKILL.md` — project skill usage contract
- Create: `references/quickstart.md` — high-level workflows by target class
- Create: `references/artifact-interpretation.md` — how to read structured/digest outputs
- Create: `references/known-limitations.md` — gaps, gated providers, unresolved-item behavior

### Tests
- Create: `tests/test_enums_and_common_models.py`
- Create: `tests/models/test_identity_registry.py`
- Create: `tests/models/test_request.py`
- Create: `tests/models/test_artifact_index.py`
- Create: `tests/models/test_shared_snapshot.py`
- Create: `tests/models/test_rule_packet.py`
- Create: `tests/runtime/test_paths_and_storage.py`
- Create: `tests/runtime/test_explain.py`
- Create: `tests/runtime/test_orchestrator.py`
- Create: `tests/resolve/test_normalizer.py`
- Create: `tests/providers/test_governance.py`
- Create: `tests/dimensions/test_d1_d4_structured_family.py`
- Create: `tests/dimensions/test_d5_d8_context_family.py`
- Create: `tests/dimensions/test_d9_d11_digest_family.py`
- Create: `tests/dimensions/test_d12_d15_metadata_family.py`
- Create: `tests/dimensions/test_d16_external_context.py`
- Create: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Create: `tests/cli/test_cli_smoke.py`
- Create: `tests/e2e/test_representative_targets.py`

### Tooling / packaging
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `.python-version` (optional if local workflow wants pinning)

---

### Task 1: Bootstrap the Python project and tooling baseline

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/finance_data_collector/__init__.py`
- Create: `src/finance_data_collector/settings.py`
- Create: `tests/test_enums_and_common_models.py`

**Governed by:** main spec §4/§5/§17, this plan's file structure

- [ ] **Step 1: Write the failing packaging/tooling smoke test**

```python
# tests/test_enums_and_common_models.py
from finance_data_collector import __all__


def test_package_imports():
    assert isinstance(__all__, list)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_enums_and_common_models.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'finance_data_collector'`

- [ ] **Step 3: Add package skeleton and tooling config**

```toml
# pyproject.toml
[build-system]
requires = ["setuptools>=69", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "finance-data-collector"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["typer>=0.12", "pydantic>=2.7", "httpx>=0.27"]

[project.optional-dependencies]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.4"]

[project.scripts]
fdc = "finance_data_collector.cli:app"

[tool.setuptools]
package-dir = {"" = "src"}

[tool.setuptools.packages.find]
where = ["src"]
```

```python
# src/finance_data_collector/__init__.py
__all__ = ["__version__"]
__version__ = "0.1.0"
```

- [ ] **Step 4: Install the project in editable mode so `src/` imports and `fdc` resolve during local test runs**

Run: `python -m pip install -e .[dev]`
Expected: editable install succeeds and exposes `finance_data_collector` imports plus the `fdc` entrypoint from the repo checkout

- [ ] **Step 5: Add minimal settings module**

```python
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_ROOT = PROJECT_ROOT / "artifacts"
```

- [ ] **Step 6: Run tests to verify baseline passes**

Run: `pytest tests/test_enums_and_common_models.py -q`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml README.md src/finance_data_collector/__init__.py src/finance_data_collector/settings.py tests/test_enums_and_common_models.py
git commit -m "chore: bootstrap finance-data-collector package"
```

### Task 2: Implement shared enums and runtime contract models

**Files:**
- Create: `src/finance_data_collector/enums.py`
- Create: `src/finance_data_collector/models/common.py`
- Create: `src/finance_data_collector/models/identity.py`
- Create: `src/finance_data_collector/models/request.py`
- Create: `src/finance_data_collector/models/artifact_index.py`
- Create: `src/finance_data_collector/models/shared_snapshot.py`
- Create: `src/finance_data_collector/models/rule_packet.py`
- Create: `tests/models/test_identity_registry.py`
- Create: `tests/models/test_request.py`
- Create: `tests/models/test_artifact_index.py`
- Create: `tests/models/test_shared_snapshot.py`
- Create: `tests/models/test_rule_packet.py`

**Governed by:** main spec §9/§10/§13/§15, `2026-04-19-shared-runtime-objects-contract.md`, `2026-04-19-dimension-artifact-contract.md`

- [ ] **Step 1: Write failing tests for request/registry/index/snapshot/packet invariants**

```python
def test_request_requires_explicit_target_handle():
    with pytest.raises(ValidationError):
        Request.model_validate({"start_date": "2026-01-01", "end_date": "2026-01-31"})


def test_artifact_index_requires_coverage_status_per_artifact():
    with pytest.raises(ValidationError):
        ArtifactIndex.model_validate({...})
```

- [ ] **Step 2: Run tests to verify contract models do not exist yet**

Run: `pytest tests/models -q`
Expected: FAIL with import or validation failures

- [ ] **Step 3: Implement enums and common identity/state models**

```python
class CoverageStatus(str, Enum):
    AVAILABLE = "available"
    NOT_APPLICABLE = "not_applicable"
    SOURCE_GAP = "source_gap"
    RUNTIME_FAILED = "runtime_failed"
    REQUIREMENT_GAP = "requirement_gap"
```

```python
class IdentitySlice(BaseModel):
    canonical_id: str
    symbol: str
    display_name: str
```

- [ ] **Step 4: Implement runtime contract models with fail-fast validation**

Required outcomes:
- request rejects missing top-level target handle
- registry records require `canonical_id`, `symbol`, `display_name`, `provider_symbols`
- artifact index requires per-artifact `coverage_status`
- shared snapshot retains `metadata.target_context`
- rule packet exposes explicit allowlisted artifact refs

- [ ] **Step 5: Run model tests**

Run: `pytest tests/models -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/enums.py src/finance_data_collector/models tests/models
git commit -m "feat: add shared runtime contract models"
```

### Task 3: Implement target resolution, provider governance, and runtime path/storage helpers

**Files:**
- Create: `src/finance_data_collector/resolve/normalizer.py`
- Create: `src/finance_data_collector/resolve/catalog.py`
- Create: `src/finance_data_collector/providers/base.py`
- Create: `src/finance_data_collector/providers/governance.py`
- Create: `src/finance_data_collector/providers/registry.py`
- Create: `src/finance_data_collector/runtime/paths.py`
- Create: `src/finance_data_collector/runtime/storage.py`
- Create: `src/finance_data_collector/runtime/explain.py`
- Create: `tests/resolve/test_normalizer.py`
- Create: `tests/providers/test_governance.py`
- Create: `tests/runtime/test_paths_and_storage.py`
- Create: `tests/runtime/test_explain.py`

**Governed by:** main spec §6/§11/§14, `2026-04-19-shared-runtime-objects-contract.md`, `2026-04-19-provider-governance-and-activation-policy.md`

- [ ] **Step 1: Write failing tests for target normalization and provider policy behavior**

```python
def test_normalize_a_share_equity_symbol():
    result = normalize_target("600519")
    assert result.market == "cn"
    assert result.target_family == "equity"


def test_gated_provider_cannot_be_treated_as_default_enabled():
    meta = provider_meta("jin10_etf_flows")
    assert meta.activation_policy == ActivationPolicy.GATED_BEFORE_ENABLEMENT
```

- [ ] **Step 2: Run tests to verify failure**

Run: `pytest tests/resolve tests/providers tests/runtime -q`
Expected: FAIL

- [ ] **Step 3: Implement target normalizer/catalog and provider governance registry**

Required outcomes:
- normalize A-share, Hong Kong equity, index, ETF representative inputs
- surface ambiguity instead of guessing silently
- encode provider role + activation policy + risk tags
- keep fallback/explain semantics machine-readable

- [ ] **Step 4: Implement runtime paths and storage helpers**

Required outcomes:
- deterministic run directory creation
- shared paths for registry and run-local paths for request/index/snapshot/packet/dimensions
- JSON and markdown persistence helpers
- explicit ref/path return objects for CLI locate/read flows

- [ ] **Step 5: Implement state/fallback explanation helpers**

```python
def explain_status(status: CoverageStatus, primary: str | None, fallback: str | None) -> str:
    ...
```

- [ ] **Step 6: Run tests**

Run: `pytest tests/resolve tests/providers tests/runtime -q`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add src/finance_data_collector/resolve src/finance_data_collector/providers src/finance_data_collector/runtime tests/resolve tests/providers tests/runtime
git commit -m "feat: add target resolution and provider governance"
```

### Task 4: Implement orchestration skeleton and CLI command-family surface

**Files:**
- Create: `src/finance_data_collector/runtime/orchestrator.py`
- Create: `src/finance_data_collector/runtime/readers.py`
- Create: `src/finance_data_collector/cli.py`
- Create: `tests/runtime/test_orchestrator.py`
- Create: `tests/cli/test_cli_smoke.py`

**Governed by:** main spec §11/§13/§17, `2026-04-19-shared-runtime-objects-contract.md`

- [ ] **Step 1: Write failing tests for the six command families**

```python
def test_cli_exposes_required_command_families(runner):
    result = runner.invoke(app, ["--help"])
    for name in ["resolve", "run", "status", "locate", "read", "explain"]:
        assert name in result.stdout
```

- [ ] **Step 2: Run CLI/orchestrator tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py -q`
Expected: FAIL

- [ ] **Step 3: Implement orchestration skeleton**

Required outcomes:
- preserve runtime order `request -> resolve -> build -> index -> snapshot -> optional packet`
- return lightweight CLI payloads instead of full artifacts
- separate locate/read/explain helpers from bulk artifact bodies

- [ ] **Step 4: Implement Typer CLI skeleton**

```python
app = typer.Typer(no_args_is_help=True)

@app.command()
def resolve(target: str):
    ...
```

- [ ] **Step 5: Run CLI/orchestrator tests**

Run: `pytest tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/runtime/readers.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py
git commit -m "feat: add orchestration skeleton and cli surface"
```

### Task 5: Implement structured dimension builders for D1-D6

**Files:**
- Create: `src/finance_data_collector/dimensions/base.py`
- Create: `src/finance_data_collector/dimensions/d1_quote_snapshot.py`
- Create: `src/finance_data_collector/dimensions/d2_price_window.py`
- Create: `src/finance_data_collector/dimensions/d3_fundamentals.py`
- Create: `src/finance_data_collector/dimensions/d4_valuation_ratios.py`
- Create: `src/finance_data_collector/dimensions/d5_industry_board_concept.py`
- Create: `src/finance_data_collector/dimensions/d6_fund_flow.py`
- Create: `tests/dimensions/test_d1_d4_structured_family.py`
- Modify: `tests/dimensions/test_d5_d8_context_family.py` (add D5/D6 cases after file exists)

**Governed by:** main spec §7/§10/§14/§17, `2026-04-19-dimension-artifact-contract.md`

- [ ] **Step 1: Write failing tests for structured artifact envelope and representative D1-D6 outputs**

```python
def test_d1_builder_returns_traceable_artifact(fake_target):
    artifact = build_d1(fake_target, ...)
    assert artifact.metadata.dimension_id == "D1"
    assert artifact.coverage_status in CoverageStatus
```

- [ ] **Step 2: Run the structured-family tests to verify failure**

Run: `pytest tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py -q`
Expected: FAIL

- [ ] **Step 3: Implement shared structured-builder helpers in `dimensions/base.py`**

Required outcomes:
- common structured artifact envelope helper
- metadata + state + source retention helper
- uniform path/ref naming helper

- [ ] **Step 4: Implement D1-D6 builders with public-first adapter stubs and explicit state semantics**

Required outcomes:
- D1 snapshot
- D2 recent/history window
- D3 issuer/product basics by target family
- D4 valuation ratios
- D5 industry/board/concept/peer context
- D6 fund flow with explicit gap handling for weaker routes

- [ ] **Step 5: Run D1-D6 tests**

Run: `pytest tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/dimensions/base.py src/finance_data_collector/dimensions/d1_quote_snapshot.py src/finance_data_collector/dimensions/d2_price_window.py src/finance_data_collector/dimensions/d3_fundamentals.py src/finance_data_collector/dimensions/d4_valuation_ratios.py src/finance_data_collector/dimensions/d5_industry_board_concept.py src/finance_data_collector/dimensions/d6_fund_flow.py tests/dimensions/test_d1_d4_structured_family.py tests/dimensions/test_d5_d8_context_family.py
git commit -m "feat: implement D1-D6 structured builders"
```

### Task 6: Implement structured context/metadata builders for D7, D8, D12, D14, and D15

**Files:**
- Create: `src/finance_data_collector/dimensions/d7_market_structure.py`
- Create: `src/finance_data_collector/dimensions/d8_market_heat.py`
- Create: `src/finance_data_collector/dimensions/d12_event_rule_metadata.py`
- Create: `src/finance_data_collector/dimensions/d14_index_benchmark.py`
- Create: `src/finance_data_collector/dimensions/d15_convertible_linkage.py`
- Create: `tests/dimensions/test_d12_d15_metadata_family.py`
- Modify: `tests/dimensions/test_d5_d8_context_family.py`

**Governed by:** main spec §7/§10/§14/§17, `2026-04-19-dimension-artifact-contract.md`

- [ ] **Step 1: Write failing tests for D7/D8/D12/D14/D15 shape and applicability semantics**

```python
def test_d15_without_mapping_is_not_applicable(fake_a_share_equity_without_cbond):
    artifact = build_d15(fake_a_share_equity_without_cbond, ...)
    assert artifact.coverage_status == CoverageStatus.NOT_APPLICABLE
```

- [ ] **Step 2: Run tests to verify failure**

Run: `pytest tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py -q`
Expected: FAIL

- [ ] **Step 3: Implement builders with explicit conditional semantics**

Required outcomes:
- D7 preserves market-structure style blocks for matching targets
- D8 retains `derived_metrics`
- D12 handles event/rule metadata blocks without pretending futures-only data applies to equities
- D14 remains market-internal benchmark/breadth, distinct from D17
- D15 first judges applicability, then coverage

- [ ] **Step 4: Run tests**

Run: `pytest tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/dimensions/d7_market_structure.py src/finance_data_collector/dimensions/d8_market_heat.py src/finance_data_collector/dimensions/d12_event_rule_metadata.py src/finance_data_collector/dimensions/d14_index_benchmark.py src/finance_data_collector/dimensions/d15_convertible_linkage.py tests/dimensions/test_d5_d8_context_family.py tests/dimensions/test_d12_d15_metadata_family.py
git commit -m "feat: implement D7 D8 D12 D14 D15 builders"
```

### Task 7: Implement digest-first builders for D9, D10, D11, and D16

**Files:**
- Create: `src/finance_data_collector/dimensions/d9_news_digest.py`
- Create: `src/finance_data_collector/dimensions/d10_research_digest.py`
- Create: `src/finance_data_collector/dimensions/d11_sentiment_digest.py`
- Create: `src/finance_data_collector/dimensions/d16_external_context.py`
- Create: `tests/dimensions/test_d9_d11_digest_family.py`
- Create: `tests/dimensions/test_d16_external_context.py`

**Governed by:** main spec §7/§10/§14/§17, `2026-04-19-dimension-artifact-contract.md`, `2026-04-19-d16-d17-implementation-annex.md`

- [ ] **Step 1: Write failing tests for digest + sidecar pairing**

```python
def test_d16_outputs_digest_and_sidecar(fake_macro_bundle):
    digest_path, sidecar = build_d16(fake_macro_bundle, ...)
    assert digest_path.suffix == ".md"
    assert sidecar.derived_metrics is not None
    assert sidecar.entries[0].md_anchor
```

- [ ] **Step 2: Run digest-family tests to verify failure**

Run: `pytest tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py -q`
Expected: FAIL

- [ ] **Step 3: Implement shared digest/sidecar helper patterns**

Required outcomes:
- markdown digest writer helper
- sidecar entry helper with anchor semantics
- source/coverage/uncertainty retention
- derived metrics reserve preserved even when leaf values are sparse

- [ ] **Step 4: Implement D9-D11 and D16 builders**

Required outcomes:
- D9 and D10 keep evidence refs rather than dumping full raw payloads to CLI
- D11 remains digest-first with topic/source + LLM digest shape
- D16 preserves impact/explainability slices like `impact_channels` and `affected_markets`

- [ ] **Step 5: Run digest-family tests**

Run: `pytest tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/dimensions/d9_news_digest.py src/finance_data_collector/dimensions/d10_research_digest.py src/finance_data_collector/dimensions/d11_sentiment_digest.py src/finance_data_collector/dimensions/d16_external_context.py tests/dimensions/test_d9_d11_digest_family.py tests/dimensions/test_d16_external_context.py
git commit -m "feat: implement digest-first dimensions including D16"
```

### Task 8: Implement the D17 global regime / factor board

**Files:**
- Create: `src/finance_data_collector/providers/global_regime.py`
- Create: `src/finance_data_collector/dimensions/d17_global_regime_factor_board.py`
- Create: `tests/dimensions/test_d17_global_regime_factor_board.py`
- Modify: `src/finance_data_collector/providers/governance.py`

**Governed by:** main spec §7/§10/§14/§17, `2026-04-19-d16-d17-implementation-annex.md`, `2026-04-19-provider-governance-and-activation-policy.md`

- [ ] **Step 1: Write failing tests for D17 block completeness and unresolved-item handling**

```python
def test_d17_retains_all_required_blocks(fake_global_inputs):
    artifact = build_d17(fake_global_inputs, ...)
    assert set(artifact.data.keys()) >= {
        "equity_indices", "index_futures", "volatility", "fx",
        "rates", "commodities", "etf_flows", "relative_value_factors",
    }
```

```python
def test_d17_flags_exact_dxy_history_as_partial(fake_global_inputs):
    artifact = build_d17(fake_global_inputs, ...)
    assert "exact_dxy_history_partial" in artifact.uncertainty_flags
```

- [ ] **Step 2: Run D17 tests to verify failure**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py -q`
Expected: FAIL

- [ ] **Step 3: Implement provider aggregation and local-derived factor logic**

Required outcomes:
- preserve explicit multi-source composition
- implement local-derived `gold_silver_ratio`, `10Y-2Y`, `Brent-WTI`
- encode `target_market` bridge semantics inside `equity_indices`
- keep unresolved items explicit (`DXY`, `VIX` backup, gated ETF enablement)

- [ ] **Step 4: Run D17 tests**

Run: `pytest tests/dimensions/test_d17_global_regime_factor_board.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/finance_data_collector/providers/global_regime.py src/finance_data_collector/providers/governance.py src/finance_data_collector/dimensions/d17_global_regime_factor_board.py tests/dimensions/test_d17_global_regime_factor_board.py
git commit -m "feat: implement D17 global regime factor board"
```

### Task 9: Integrate the orchestrator with dimension families and representative-target acceptance

**Files:**
- Modify: `src/finance_data_collector/runtime/orchestrator.py`
- Modify: `src/finance_data_collector/cli.py`
- Create: `tests/e2e/test_representative_targets.py`
- Modify: `tests/runtime/test_orchestrator.py`
- Modify: `tests/cli/test_cli_smoke.py`

**Governed by:** main spec §7.5/§13/§14/§17, all freeze-pack contracts

- [ ] **Step 1: Write failing representative-target acceptance tests for all four required target classes and the real CLI chain**

Required acceptance set:
- one A-share equity,
- one Hong Kong equity,
- one Index,
- one ETF.

For each representative target, the tests must exercise the actual command-family path:

- `resolve`
- `run`
- `status`
- `locate`
- `read`

At least one test should also verify `explain` for a non-`available` dimension state.

```python
def test_a_share_equity_cli_mainline(tmp_path, runner):
    assert runner.invoke(app, ["resolve", "600519"]).exit_code == 0
    assert runner.invoke(app, ["run", "600519", "--out", str(tmp_path)]).exit_code == 0
    status = runner.invoke(app, ["status", "600519", "--out", str(tmp_path)])
    assert "D1" in status.stdout
    assert "D13" in status.stdout
```

```python
def test_hk_equity_index_etf_acceptance_matrix(...):
    ...
```

- [ ] **Step 2: Run end-to-end and CLI acceptance tests to verify failure**

Run: `pytest tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -q`
Expected: FAIL

- [ ] **Step 3: Wire the orchestrator and CLI to all implemented builders with explicit delivery-matrix handling**

Required outcomes:
- respect the applicability matrix and delivery matrix for A-share equity, Hong Kong equity, Index, and ETF representative targets,
- produce request/index/snapshot on every mainline run,
- generate packet only when requested,
- keep CLI outputs lightweight and artifact-centered,
- surface D13 explicitly as intentionally deferred in P1 rather than silently omitting it,
- ensure `status` / `locate` / `read` / `explain` can reflect `available`, `not_applicable`, `source_gap`, and deferred-runtime semantics coherently.

- [ ] **Step 4: Assert representative-target matrix outcomes explicitly**

Required outcome checks:
- A-share equity path proves the expected `A` / `C` / `D` coverage behavior,
- Hong Kong equity path proves the expected `A` / `G` / `N` / `D` behavior,
- Index path proves the expected `A` / `G` / `N` / `D` behavior,
- ETF path proves the expected `A` / `G` / `N` / `D` behavior,
- D13 appears in runtime-visible coverage/status/explain output as intentionally deferred for all representative targets.

- [ ] **Step 5: Run orchestrator + CLI + representative-target tests**

Run: `pytest tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/finance_data_collector/runtime/orchestrator.py src/finance_data_collector/cli.py tests/runtime/test_orchestrator.py tests/cli/test_cli_smoke.py tests/e2e/test_representative_targets.py
git commit -m "feat: wire orchestration and representative target coverage"
```

### Task 10: Add agent-facing skill assets, docs, and verification envelope

**Files:**
- Create: `SKILL.md`
- Create: `references/quickstart.md`
- Create: `references/artifact-interpretation.md`
- Create: `references/known-limitations.md`
- Modify: `README.md`
- Modify: `tests/cli/test_cli_smoke.py`

**Governed by:** main spec §4/§12/§17, this plan's normative-input section

- [ ] **Step 1: Write failing tests or smoke assertions for skill/docs presence**

```python
def test_project_skill_assets_exist():
    assert Path("SKILL.md").exists()
    assert Path("references/quickstart.md").exists()
```

- [ ] **Step 2: Run final skill/docs smoke check to verify failure**

Run: `pytest tests/cli/test_cli_smoke.py -q`
Expected: FAIL or missing-file assertion failure

- [ ] **Step 3: Write skill and references**

Required outcomes:
- `SKILL.md` teaches when to use the project, supported target families, command families, and honesty-state interpretation
- `artifact-interpretation.md` explains structured-first vs digest-first outputs
- `known-limitations.md` explicitly documents gated/partial/default-degraded routes
- README shows how to install and run the CLI locally

- [ ] **Step 4: Run full verification suite**

Run: `pytest -q`
Expected: PASS

Run: `fdc --help`
Expected: shows six command families

- [ ] **Step 5: Commit**

```bash
git add SKILL.md references README.md tests/cli/test_cli_smoke.py
git commit -m "docs: add agent-facing skill assets and verification envelope"
```

## Review Anchors

Plan review and later implementation review must explicitly check:

- shared runtime object boundaries are not weakened,
- canonical identity remains the internal join anchor,
- digest-first dimensions keep sidecar back-links and `derived_metrics` reserve,
- D15 applicability is not blurred into missing/gap behavior,
- D16 remains digest+sidecar,
- D17 retains eight blocks and provider-governance semantics,
- CLI remains thin and artifact-centered.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-19-finance-data-collector-ah-p1.md`.
Ready for implementation after plan review approval.
