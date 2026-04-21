## Final Spec Closure Report

### Verdict
- FAIL

### Inputs Reviewed
- Design doc: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/superpowers/specs/2026-04-20-ah-runtime-truth-remediation-design.md`
- Plan doc: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/docs/superpowers/plans/2026-04-20-ah-runtime-truth-remediation.md`
- Codebase state: `/home/ubuntu/.openclaw/.workspace/project/finance-data-collector/.worktrees/ah-runtime-truth-remediation` on branch `feat/ah-runtime-truth-remediation`, plus audit sample runs executed via `python -m finance_data_collector.cli run 600519 --out tmp_review_artifacts --packet` and `python -m finance_data_collector.cli run 00700.HK --out tmp_review_artifacts2 --packet`

### Requirement Coverage Matrix
| ID | Requirement / Planned Capability | Status (Implemented / Partial / Missing / Cannot Verify) | Evidence (files, functions, tests) | Notes |
|----|----------------------------------|-----------------------------------------------------------|------------------------------------|-------|
| R1 | Remove representative / demo payloads from the default A/H runtime path | Implemented | `src/finance_data_collector/runtime/orchestrator.py` (`_representative_*` helpers now return empty structures), `src/finance_data_collector/providers/ah_public.py` placeholder scrubbing, `tests/e2e/test_representative_targets.py` literal-rejection assertions | This part of Phase 0 is real: fake literals are no longer being injected as successful runtime bodies. |
| R2 | Restore Phase-1 core A/H spine (D1/D2/D3/D4/D5/D8/D14) to real provider-backed, externally checkable runtime output | Missing | `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records`; `src/finance_data_collector/dimensions/d1_quote_snapshot.py`, `d2_price_window.py`, `d3_fundamentals.py`, `d4_valuation_ratios.py`, `d5_industry_board_concept.py`, `d8_market_heat.py`, `d14_index_benchmark.py`; audit run `tmp_review_artifacts/.../shared_snapshot.json` shows D1/D2/D3/D4/D5/D8/D14 all `source_gap` | Builders only normalize optional caller-supplied payloads; the orchestrator does not execute real fetch adapters for these dimensions. |
| R3 | Restore Phase-2 market-structure dimensions (D6/D7/D12) and correct D15 applicability semantics | Partial | `src/finance_data_collector/dimensions/d15_convertible_linkage.py`; `tests/runtime/test_orchestrator.py::test_run_collection_keeps_unknown_cn_a_convertible_mapping_as_not_applicable`; `tmp_review_artifacts2/.../shared_snapshot.json` shows HK D6=`gated_before_enablement`, D7=`not_applicable`, D15=`not_applicable` | D15 applicability is materially corrected, but D6/D7/D12 were not restored to real execution-backed runtime behavior. |
| R4 | Restore Phase-3 information/context dimensions (D9/D10/D11/D16/D17) with real inputs; keep frozen D17 8-block floor | Partial | `src/finance_data_collector/dimensions/d9_news_digest.py`, `d10_research_digest.py`, `d11_sentiment_digest.py`, `d16_external_context.py`, `d17_global_regime_factor_board.py`; `src/finance_data_collector/providers/jin10.py`; `src/finance_data_collector/providers/global_regime.py`; audit runs show D9/D10/D11/D16/D17 all `source_gap`; D17 payload preserves the 8 core blocks | The D17 shape/floor is preserved, but the runtime still does not execute real upstream collection for these dimensions. |
| R5 | Derive `coverage_status` / `runtime_state` / provider evidence from execution facts rather than route metadata or body shape | Partial | `src/finance_data_collector/providers/governance.py`, `src/finance_data_collector/runtime/orchestrator.py::_dimension_execution_truth`; `src/finance_data_collector/providers/ah_public.py` and `src/finance_data_collector/providers/jin10.py` contain cleaners/route builders but no real fetch execution helpers; audit run marks `akshare` / `fred` / `local_derived` as attempted | Dataset inflation is improved, but provider-attempt truth is still synthesized from route plans plus empty builders rather than real executed adapter calls. |
| R6 | Shared snapshot dataset truth must be dimension-derived and no more optimistic than dimension truth | Implemented | `src/finance_data_collector/runtime/orchestrator.py::_build_shared_snapshot`; `src/finance_data_collector/runtime/shared_snapshot.py::dataset_coverage_from_dimensions`; audit run `shared_snapshot.json` shows all three datasets = `source_gap` while underlying dimensions are also `source_gap` / `not_applicable` | This part of the handoff truth correction is in place. |
| R7 | D13 must resolve to an explicit persisted A/H scope-truth artifact, not an ambiguous deferred scaffold | Implemented | `src/finance_data_collector/runtime/orchestrator.py::_build_d13_artifact`; audit run `dimensions/D13_commodity_special.json`; `tests/cli/test_cli_smoke.py::test_cli_status_surfaces_matrix_and_persisted_d13_artifact` | This closeout requirement is genuinely satisfied: D13 is persisted with `delivery_class = conditional_must_implement` and `runtime_state = not_applicable`. |
| R8 | `artifact_index`, `shared_snapshot`, and `rule_packet` must all be consistent and `rule_packet` must stop being a shell | Missing | `src/finance_data_collector/runtime/rule_packet.py::build_rule_packet_truth`; `src/finance_data_collector/runtime/orchestrator.py::_build_rule_packet`; audit packet `tmp_review_artifacts/.../rule_packets/default.packet.json` has empty `sub_analyses` and empty `key_metrics` | `artifact_index` / `shared_snapshot` are closer to truthful, but `rule_packet` remains an almost-empty wrapper over dimension states and flags. |
| R9 | Install freshness-aware external-truth validation guardrails in code/tests/docs | Missing | `tests/e2e/test_external_truth_validation.py` is absent; `README.md`, `SKILL.md`, `references/quickstart.md`, and `tests/e2e/test_representative_targets.py` normalize source-gapped runs instead of externally verified current-data runs | The highest-priority acceptance area in spec §8 / §9.7 / §10 is not implemented. |
| R10 | Replace the fake-success baseline so CI rejects non-restored runtime behavior rather than blessing it | Missing | `tests/e2e/test_representative_targets.py` asserts most default-enabled dimensions should be `source_gap`; `README.md` and `references/quickstart.md` document that same degraded state as the expected representative baseline | The anti-cheating objective is not met if the shipped acceptance suite defines “all major dimensions source_gap” as success. |
| R11 | Final verification sweep / operator instructions must match the shipped CLI/runtime | Missing | Plan Task 8 still uses `python -m finance_data_collector.cli run ... --root-dir ...`; actual CLI help exposes `--out`, not `--root-dir`; `pytest -q` in this environment reported `No tests collected` while direct file invocation was needed | Final verification instructions were not brought into alignment with the integrated CLI/test reality. |
| R12 | Manual external-reality spot-check evidence for one A-share and one HK representative run | Cannot Verify | No persisted external-validation evidence or post-remediation verification artifact found in the repo | The design makes this release-blocking, but the current codebase does not contain auditable evidence that it happened. |

### Functional Bug Findings
- [Default runtime never restores live/provider-backed A/H data for the intended mainline dimensions]
  - Severity: Critical
  - Location: `src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records`; `src/finance_data_collector/dimensions/d1_quote_snapshot.py`, `d2_price_window.py`, `d3_fundamentals.py`, `d4_valuation_ratios.py`, `d5_industry_board_concept.py`, `d8_market_heat.py`, `d14_index_benchmark.py`, `d9_news_digest.py`, `d10_research_digest.py`, `d11_sentiment_digest.py`, `d16_external_context.py`, `d17_global_regime_factor_board.py`
  - Why this breaks expected behavior: the default run path passes empty / `None` payloads into builders that only normalize caller-supplied data, so representative CN/HK runs produce mostly empty `source_gap` artifacts rather than real, externally checkable market/runtime truth.
  - What must be fixed: add real executable provider adapters and wire the orchestrator to call them for the Phase 1/2/3 dimensions required by the spec/plan, preserving honest failure states only when real execution truly fails or is gated/not applicable.

- [Provider-attempt / runtime-mode metadata is synthesized instead of coming from real execution]
  - Severity: Critical
  - Location: `src/finance_data_collector/runtime/orchestrator.py::_dimension_execution_truth`; `src/finance_data_collector/providers/governance.py`; `src/finance_data_collector/providers/registry.py`; `src/finance_data_collector/providers/ah_public.py`; `src/finance_data_collector/providers/jin10.py`
  - Why this breaks expected behavior: the runtime reports `runtime_mode = real_fetch` and attempted providers such as `akshare`, `fred`, and `local_derived` even though the integrated path contains route metadata/cleaners but no corresponding executed fetch adapter calls. That violates the spec’s “execution-derived truth” rule.
  - What must be fixed: make provider attempts originate from concrete adapter execution results (success / insufficiency / runtime failure / gated) rather than inferred route plans; if nothing executed, do not surface it as attempted real-fetch truth.

- [`rule_packet` remains an unintegrated shell]
  - Severity: Important
  - Location: `src/finance_data_collector/runtime/rule_packet.py`; `src/finance_data_collector/runtime/orchestrator.py::_build_rule_packet`; generated packet `tmp_review_artifacts/runs/.../rule_packets/default.packet.json`
  - Why this breaks expected behavior: downstream consumers receive a packet with empty `sub_analyses` and `key_metrics`, so the packet is still not a meaningful contract-faithful handoff artifact.
  - What must be fixed: populate packet content from real runtime outputs / contract-defined downstream surfaces instead of emitting a thin wrapper around dimension-state flags.

### Functional Security Findings
- [Execution provenance / integrity violation through synthetic provider-attempt truth]
  - Severity: Important
  - Location: `src/finance_data_collector/runtime/orchestrator.py::_dimension_execution_truth`; `src/finance_data_collector/providers/governance.py`
  - Protection or safety expectation being violated: runtime provenance is supposed to prove what actually executed. Reporting providers as attempted without real execution breaks downstream integrity guarantees and makes audit/reviewer trust unsafe.
  - What must be fixed: bind `attempted_providers`, `provider_attempts`, and `runtime_mode` to concrete execution events and adapter outputs only.

- [Freshness / external-reality integrity guardrails are absent]
  - Severity: Critical
  - Location: missing `tests/e2e/test_external_truth_validation.py`; `README.md`; `references/quickstart.md`; default artifact shapes such as `tmp_review_artifacts/.../dimensions/D1_quote_snapshot.json`
  - Protection or safety expectation being violated: the remediation spec requires reviewers to be able to judge symbol correctness, time-window semantics, and freshness against current external reality. The current system provides no enforced harness for that release-blocking validation.
  - What must be fixed: implement the external-truth/freshness validation harness, add reviewer-visible timing/freshness semantics where needed, and stop treating internally self-consistent but externally unverified output as acceptable completion.

### Critical Issues
- [Core A/H runtime truth restoration is not complete]
  - Spec / plan reference: Design §5.2, §7 Phase 1 / Phase 2 / Phase 3, §9.1, §10; Plan Tasks 3, 4, 5
  - Why this is missing / inconsistent: representative runs still land almost entirely in `source_gap` / `not_applicable` rather than live, provider-backed runtime truth. The codebase removed fake literals but did not restore the real collector runtime the remediation was supposed to deliver.
  - What must be done to close it: implement real adapter execution for the in-scope A/H dimensions and prove representative A-share/HK outputs contain externally checkable values.

- [Truth is still not genuinely execution-derived]
  - Spec / plan reference: Design §5.3, §6.2, §9.2; Plan Task 2
  - Why this is missing / inconsistent: provider attempts and `real_fetch` labeling are inferred from route plans plus empty builders, not from actual executed provider calls.
  - What must be done to close it: move truth derivation onto concrete fetch execution evidence and stop synthesizing attempted-provider success/failure from planned routes alone.

- [Freshness / external-reality validation remains unimplemented]
  - Spec / plan reference: Design §8, §9.7, §10; Plan Task 7 and Task 8 Step 3
  - Why this is missing / inconsistent: there is no `tests/e2e/test_external_truth_validation.py`, no persisted external spot-check evidence, and the shipped docs/tests normalize degraded source-gap runs rather than current externally verifiable truth.
  - What must be done to close it: add the validation harness, expose reviewable freshness semantics, run representative A-share/HK checks against live external sources, and record the evidence.

### Important Issues
- [`rule_packet` is still shell-like and not contract-faithful]
  - Spec / plan reference: Design §5.4, §6.5, §9.4; Plan Task 6
  - Why this is missing / inconsistent: the packet is still basically dimension-state plumbing with empty `sub_analyses` and empty `key_metrics`, which the design explicitly called out as unacceptable shell behavior.
  - What must be done to close it: integrate packet content with real downstream-consumer intent and contract-authoritative fields, not just state flags.

- [Final verification guidance is not aligned with the integrated repo state]
  - Spec / plan reference: Plan Task 7 Step 5, Task 8 Steps 1-2
  - Why this is missing / inconsistent: the plan still uses `--root-dir` while the CLI exposes `--out`, and the generic `pytest -q` path in this environment did not actually collect tests. That makes the claimed final verification sweep non-auditable as written.
  - What must be done to close it: update the repository’s final verification instructions to the actual CLI/test entrypoints and demonstrate a reproducible passing verification sweep.

### Minor Issues
- [The shipped acceptance docs (`README.md`, `SKILL.md`, `references/quickstart.md`) now document the degraded source-gap baseline as the operator-facing “representative” expectation, which makes the remediation look intentionally complete when it is not.]

### Closeout Statement
- Critical / Important spec gaps remain; do not declare completion.
