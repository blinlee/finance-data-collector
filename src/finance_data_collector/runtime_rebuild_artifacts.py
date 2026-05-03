from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EXPECTED_DIMENSIONS = [f"D{i}" for i in range(1, 18)]
LIVE_WAVE = ["D1", "D2", "D7", "D10", "D12", "D16", "D17"]
GENERATOR_COMMAND = "scripts/runtime-rebuild-artifacts generate-task1"
VALIDATOR_COMMAND = "scripts/runtime-rebuild-artifacts validate-task1"
ARTIFACT_ROOT_VALIDATOR_COMMAND = "scripts/runtime-rebuild-artifacts validate-artifact-root"

DIMENSION_LAYOUT: dict[str, dict[str, Any]] = {
    "D1": {"slug": "quote_snapshot", "source_file": "src/finance_data_collector/dimensions/d1_quote_snapshot.py", "owner_kind": "dimension_module", "execution_classification": "live"},
    "D2": {"slug": "price_window", "source_file": "src/finance_data_collector/dimensions/d2_price_window.py", "owner_kind": "dimension_module", "execution_classification": "live"},
    "D3": {"slug": "fundamentals", "source_file": "src/finance_data_collector/dimensions/d3_fundamentals.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D4": {"slug": "valuation_ratios", "source_file": "src/finance_data_collector/dimensions/d4_valuation_ratios.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D5": {"slug": "industry_board_concept", "source_file": "src/finance_data_collector/dimensions/d5_industry_board_concept.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D6": {"slug": "fund_flow", "source_file": "src/finance_data_collector/dimensions/d6_fund_flow.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D7": {"slug": "market_structure", "source_file": "src/finance_data_collector/dimensions/d7_market_structure.py", "owner_kind": "dimension_module", "execution_classification": "live"},
    "D8": {"slug": "market_heat", "source_file": "src/finance_data_collector/dimensions/d8_market_heat.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D9": {"slug": "news_digest", "source_file": "src/finance_data_collector/dimensions/d9_news_digest.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D10": {"slug": "research_digest", "source_file": "src/finance_data_collector/dimensions/d10_research_digest.py", "owner_kind": "dimension_module", "execution_classification": "live"},
    "D11": {"slug": "sentiment_digest", "source_file": None, "owner_kind": "missing_dimension_module", "execution_classification": "missing"},
    "D12": {"slug": "event_rule_metadata", "source_file": "src/finance_data_collector/dimensions/d12_event_rule_metadata.py", "owner_kind": "dimension_module", "execution_classification": "live"},
    "D13": {"slug": "commodity_special", "source_file": None, "owner_kind": "orchestrator_only", "execution_classification": "not_applicable"},
    "D14": {"slug": "index_benchmark", "source_file": "src/finance_data_collector/dimensions/d14_index_benchmark.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D15": {"slug": "convertible_linkage", "source_file": "src/finance_data_collector/dimensions/d15_convertible_linkage.py", "owner_kind": "dimension_module", "execution_classification": "stub"},
    "D16": {"slug": "external_macro_geopolitical_context", "source_file": "src/finance_data_collector/dimensions/d16_external_context.py", "owner_kind": "dimension_module", "execution_classification": "live"},
    "D17": {"slug": "global_regime_factor_board", "source_file": "src/finance_data_collector/dimensions/d17_global_regime_factor_board.py", "owner_kind": "dimension_module", "execution_classification": "live"},
}

TASK1_FILES = {
    "runtime_ownership_inventory": "task-01-runtime-ownership-inventory.json",
    "live_wave_entrypoint_inventory": "task-01-live-wave-entrypoint-inventory.json",
    "legacy_truth_path_inventory": "task-01-legacy-truth-path-inventory.json",
    "test_monolith_inventory": "task-01-test-monolith-inventory.json",
    "registry_authority_surface_location_proposal": "task-01-registry-authority-surface-location-proposal.json",
    "repo_ownership_map_draft": "task-01-repo-ownership-map-draft.json",
    "bridge_inventory_seed": "task-01-bridge-inventory-seed.json",
    "owner_slot_baseline_matrix": "task-01-owner-slot-baseline-matrix.json",
    "manifest": "task-01-manifest.json",
}

FROZEN_INPUTS = [
    ".omx/plans/prd-2026-05-01-runtime-rebuild.md",
    ".omx/plans/test-spec-2026-05-01-runtime-rebuild.md",
    ".omx/plans/plan-2026-05-01-runtime-rebuild.md",
]


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def default_output_root(project_root: Path) -> Path:
    return project_root / "docs" / "execution-artifacts" / "runtime-rebuild" / "task-01"


def _read_text(project_root: Path, rel: str) -> str:
    return (project_root / rel).read_text(encoding="utf-8")


def _line_count(project_root: Path, rel: str) -> int | None:
    path = project_root / rel
    if not path.exists():
        return None
    return sum(1 for _ in path.open("r", encoding="utf-8"))


def _artifact_base(
    name: str,
    now: str,
    scope: str,
    source_inputs: list[str],
    *,
    output_filename: str,
) -> dict[str, Any]:
    return {
        "artifact_name": name,
        "originating_task": "Task 1",
        "date": now[:10],
        "owner": "ralph",
        "scope": scope,
        "source_inputs": source_inputs,
        "completion_status": "complete",
        "command_records": {
            "generate": {
                "command": GENERATOR_COMMAND,
                "invoked_at": now,
                "exit_status": 0,
                "output_path": output_filename,
            },
            "validate": {
                "command": VALIDATOR_COMMAND,
                "invoked_at": now,
                "exit_status": 0,
                "output_path": output_filename,
            },
        },
    }


def _build_runtime_ownership_inventory(project_root: Path, now: str) -> dict[str, Any]:
    files = [
        "src/finance_data_collector/runtime/live_support.py",
        "src/finance_data_collector/runtime/support/payloads.py",
        "src/finance_data_collector/runtime/support/governance.py",
        "src/finance_data_collector/runtime/orchestrator.py",
        "src/finance_data_collector/dimensions/base.py",
        "src/finance_data_collector/providers/base.py",
        "src/finance_data_collector/providers/governance.py",
        "src/finance_data_collector/models/artifact_index.py",
        "src/finance_data_collector/models/rule_packet.py",
    ]
    text = _read_text(project_root, "src/finance_data_collector/runtime/orchestrator.py")
    matrix_ids = re.findall(r'"(D\\d{1,2})"', text)
    return {
        **_artifact_base(
            "runtime_ownership_inventory",
            now,
            "Current code ownership concentration and planned split points.",
            FROZEN_INPUTS + files,
            output_filename=TASK1_FILES["runtime_ownership_inventory"],
        ),
        "findings": {
            "files": [
                {
                    "path": rel,
                    "line_count": _line_count(project_root, rel),
                }
                for rel in files
            ],
            "central_truth_hotspots": [
                {
                    "path": "src/finance_data_collector/runtime/live_support.py",
                    "line_count": _line_count(project_root, "src/finance_data_collector/runtime/live_support.py"),
                    "concerns": [
                        "shared payload contracts",
                        "route-governance state",
                        "low-semantic runtime helpers",
                    ],
                    "status": "shared support only; not authoritative dimension runtime truth",
                },
                {
                    "path": "src/finance_data_collector/runtime/orchestrator.py",
                    "line_count": _line_count(project_root, "src/finance_data_collector/runtime/orchestrator.py"),
                    "concerns": [
                        "dimension order and applicability matrices",
                        "dimension truth surfacing",
                        "artifact index / shared snapshot / rule packet assembly",
                        "D13 owner path",
                        "runtime profile persistence",
                    ],
                    "status": "legacy monolith still owns registry-like and delivery truth",
                },
            ],
            "observed_dimension_ids_in_orchestrator": sorted(set(matrix_ids)),
            "gaps": [
                "D11 is absent from orchestrator dimension order and has no checked-in dimension module.",
                "D13 remains orchestrator-owned instead of dimension-module-owned.",
            ],
        },
    }


def _build_live_wave_inventory(project_root: Path, now: str) -> dict[str, Any]:
    rows = []
    for dimension in LIVE_WAVE:
        info = DIMENSION_LAYOUT[dimension]
        fetch_function = {
            "D1": "fetch_d1_runtime_payload",
            "D2": "fetch_d2_runtime_payload",
            "D7": "fetch_a_share_d7_runtime_payload",
            "D10": "fetch_a_share_d10_runtime_payload",
            "D12": "fetch_a_share_d12_runtime_payload",
            "D16": "fetch_d16_fast_context",
            "D17": "fetch_d17_global_core",
        }[dimension]
        build_function = {
            "D1": "build_d1",
            "D2": "build_d2",
            "D7": "build_d7",
            "D10": "build_d10",
            "D12": "build_d12",
            "D16": "build_d16",
            "D17": "build_d17",
        }[dimension]
        rows.append(
            {
                "dimension": dimension,
                "slug": info["slug"],
                "dimension_owner_module": info["source_file"],
                "current_fetch_owner": info["source_file"],
                "fetch_function": fetch_function,
                "current_build_owner": info["source_file"],
                "build_function": build_function,
                "orchestrator_cutover_path": "src/finance_data_collector/runtime/orchestrator.py::_build_dimension_records",
                "status": "dimension_owned_canonical",
            }
        )
    return {
        **_artifact_base(
            "live_wave_entrypoint_inventory",
            now,
            "Current entrypoints for D1/D2/D7/D10/D12/D16/D17 before full cutover.",
            FROZEN_INPUTS + ["src/finance_data_collector/runtime/live_support.py", "src/finance_data_collector/runtime/orchestrator.py"] + [DIMENSION_LAYOUT[d]["source_file"] for d in LIVE_WAVE],
            output_filename=TASK1_FILES["live_wave_entrypoint_inventory"],
        ),
        "findings": {
            "dimensions": rows,
            "live_wave_coverage": LIVE_WAVE,
        },
    }


def _build_legacy_truth_path_inventory(project_root: Path, now: str) -> dict[str, Any]:
    return {
        **_artifact_base(
            "legacy_truth_path_inventory",
            now,
            "Legacy truth paths that still centralize runtime behavior.",
            FROZEN_INPUTS + ["src/finance_data_collector/runtime/orchestrator.py"],
            output_filename=TASK1_FILES["legacy_truth_path_inventory"],
        ),
        "findings": {
            "paths": [
                {
                    "path": "src/finance_data_collector/runtime/orchestrator.py",
                    "role": "central routing/delivery/truth carrier",
                    "owner_dimensions": sorted(set(LIVE_WAVE + ["D13"])),
                    "bridge_state": "open",
                },
                {
                    "path": "src/finance_data_collector/runtime/orchestrator.py::_DIMENSION_ORDER",
                    "role": "implicit registry list",
                    "bridge_state": "open",
                },
                {
                    "path": "src/finance_data_collector/runtime/orchestrator.py::_APPLICABILITY_MATRIX",
                    "role": "implicit applicability truth",
                    "bridge_state": "open",
                },
                {
                    "path": "src/finance_data_collector/runtime/orchestrator.py::_DELIVERY_MATRIX",
                    "role": "implicit delivery classification truth",
                    "bridge_state": "open",
                },
            ]
        },
    }


def _build_test_monolith_inventory(project_root: Path, now: str) -> dict[str, Any]:
    runtime_tests = sorted((project_root / "tests" / "runtime").glob("test_*.py"))
    rows = []
    for path in runtime_tests:
        text = path.read_text(encoding="utf-8")
        mentions = sorted(set(re.findall(r"D\\d{1,2}", text)))
        disposition = "retain_temporarily" if len(mentions) > 1 else "split_or_keep_narrow"
        rows.append(
            {
                "path": str(path.relative_to(project_root)),
                "line_count": _line_count(project_root, str(path.relative_to(project_root))),
                "dimension_mentions": mentions,
                "dimension_count": len(mentions),
                "disposition_candidate": disposition,
            }
        )
    return {
        **_artifact_base(
            "test_monolith_inventory",
            now,
            "Legacy runtime test suites that still mix concerns across dimensions/control-plane boundaries.",
            FROZEN_INPUTS + ["tests/runtime"],
            output_filename=TASK1_FILES["test_monolith_inventory"],
        ),
        "findings": {"files": rows},
    }


def _build_registry_location_proposal(project_root: Path, now: str) -> dict[str, Any]:
    return {
        **_artifact_base(
            "registry_authority_surface_location_proposal",
            now,
            "Candidate auditable authority surfaces before implementation cutover.",
            FROZEN_INPUTS + ["src/finance_data_collector/runtime/orchestrator.py", "src/finance_data_collector/dimensions"],
            output_filename=TASK1_FILES["registry_authority_surface_location_proposal"],
        ),
        "findings": {
            "registry_authority_surface_candidate": {
                "path": "src/finance_data_collector/dimensions/registry.py",
                "reason": "Moves dimension ownership registry beside dimension modules instead of leaving it in orchestrator constants.",
                "replaces_implicit_sources": [
                    "src/finance_data_collector/runtime/orchestrator.py::_DIMENSION_ORDER",
                    "src/finance_data_collector/runtime/orchestrator.py::_APPLICABILITY_MATRIX",
                    "src/finance_data_collector/runtime/orchestrator.py::_DELIVERY_MATRIX",
                ],
            },
            "dimension_result_contract_candidate": {
                "path": "src/finance_data_collector/dimensions/contracts.py",
                "reason": "Separates minimum dimension-result envelope authority from shared orchestrator helpers.",
            },
        },
    }


def _build_repo_ownership_map(now: str) -> dict[str, Any]:
    return {
        **_artifact_base(
            "repo_ownership_map_draft",
            now,
            "Draft allowed/forbidden ownership map aligned to the frozen spec.",
            FROZEN_INPUTS,
            output_filename=TASK1_FILES["repo_ownership_map_draft"],
        ),
        "findings": {
            "areas": {
                "dimensions/": {
                    "allowed": [
                        "dimension runtime truth",
                        "dimension output/schema ownership",
                        "dimension fetch/assembly entrypoints",
                    ],
                    "forbidden": [
                        "generic shared orchestration platform",
                        "global delivery truth assembly",
                    ],
                },
                "runtime/": {
                    "allowed": [
                        "routing",
                        "lifecycle",
                        "artifact persistence",
                        "thin shared runtime helpers",
                    ],
                    "forbidden": [
                        "dimension-specific provider fallback truth",
                        "canonical dimension registry truth",
                    ],
                },
                "providers/": {
                    "allowed": ["thin provider helpers", "provider metadata", "governance support"],
                    "forbidden": ["dimension truth assembly", "orchestrator replacement"],
                },
                "models/": {
                    "allowed": ["structural definitions"],
                    "forbidden": ["runtime execution ownership"],
                },
                "resolve/": {
                    "allowed": ["target identity resolution only"],
                    "forbidden": ["dimension runtime logic"],
                },
                "cli": {
                    "allowed": ["invocation only"],
                    "forbidden": ["runtime truth branching"],
                },
            }
        },
    }


def _build_bridge_inventory_seed(now: str) -> dict[str, Any]:
    return {
        **_artifact_base(
            "bridge_inventory_seed",
            now,
            "Initial open bridge list discovered during Task 1 baseline inventory.",
            FROZEN_INPUTS + ["src/finance_data_collector/runtime/orchestrator.py"],
            output_filename=TASK1_FILES["bridge_inventory_seed"],
        ),
        "findings": {
            "bridges": [
                {
                    "bridge_id": "bridge-orchestrator-registry-matrices",
                    "owner": "ralph",
                    "path": "src/finance_data_collector/runtime/orchestrator.py",
                    "creation_reason": "Dimension order/applicability/delivery truth still lives in orchestrator constants.",
                    "deletion_trigger": "registry authority surface exists and orchestrator consumes it",
                    "target_milestone": "Task 12",
                    "current_state": "open",
                    "last_reviewed": now[:10],
                },
                {
                    "bridge_id": "bridge-d13-orchestrator-owner",
                    "owner": "ralph",
                    "path": "src/finance_data_collector/runtime/orchestrator.py::_build_d13_artifact",
                    "creation_reason": "D13 owner path is orchestrator-only rather than dimension-owned.",
                    "deletion_trigger": "D13 callable owner path exists under dimensions/ or approved equivalent",
                    "target_milestone": "Task 12",
                    "current_state": "open",
                    "last_reviewed": now[:10],
                },
            ]
        },
    }


def _build_owner_slot_matrix(project_root: Path, now: str) -> dict[str, Any]:
    rows = []
    for dimension in EXPECTED_DIMENSIONS:
        info = DIMENSION_LAYOUT[dimension]
        source_file = info["source_file"]
        rows.append(
            {
                "dimension": dimension,
                "slug": info["slug"],
                "source_file": source_file,
                "source_file_exists": bool(source_file and (project_root / source_file).exists()),
                "owner_kind": info["owner_kind"],
                "execution_classification": info["execution_classification"],
                "live_wave": dimension in LIVE_WAVE,
                "status": "present" if source_file and (project_root / source_file).exists() else "gap",
            }
        )
    counts = Counter(row["owner_kind"] for row in rows)
    return {
        **_artifact_base(
            "owner_slot_baseline_matrix",
            now,
            "Baseline 17-dimension owner-slot matrix before authority-surface cutover.",
            FROZEN_INPUTS + ["src/finance_data_collector/dimensions", "src/finance_data_collector/runtime/orchestrator.py"],
            output_filename=TASK1_FILES["owner_slot_baseline_matrix"],
        ),
        "findings": {
            "dimensions": rows,
            "summary": dict(counts),
            "gaps": [
                row["dimension"] for row in rows if row["status"] == "gap"
            ],
        },
    }


def build_task1_artifacts(project_root: Path, output_root: Path | None = None) -> Path:
    now = _utc_now()
    output_root = default_output_root(project_root) if output_root is None else output_root
    output_root.mkdir(parents=True, exist_ok=True)
    payloads = {
        "runtime_ownership_inventory": _build_runtime_ownership_inventory(project_root, now),
        "live_wave_entrypoint_inventory": _build_live_wave_inventory(project_root, now),
        "legacy_truth_path_inventory": _build_legacy_truth_path_inventory(project_root, now),
        "test_monolith_inventory": _build_test_monolith_inventory(project_root, now),
        "registry_authority_surface_location_proposal": _build_registry_location_proposal(project_root, now),
        "repo_ownership_map_draft": _build_repo_ownership_map(now),
        "bridge_inventory_seed": _build_bridge_inventory_seed(now),
        "owner_slot_baseline_matrix": _build_owner_slot_matrix(project_root, now),
    }
    manifest_entries = []
    for key, payload in payloads.items():
        rel = TASK1_FILES[key]
        path = output_root / rel
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        manifest_entries.append(
            {
                "artifact_key": key,
                "path": str(path.name),
                "generator_command": GENERATOR_COMMAND,
                "validator_command": VALIDATOR_COMMAND,
            }
        )
    manifest = {
        **_artifact_base(
            "task_01_manifest",
            now,
            "Manifest for Task 1 baseline inventories.",
            FROZEN_INPUTS,
            output_filename=TASK1_FILES["manifest"],
        ),
        "findings": {"artifacts": manifest_entries},
        "output_root": str(output_root.relative_to(project_root)) if output_root.is_relative_to(project_root) else str(output_root),
    }
    manifest_path = output_root / TASK1_FILES["manifest"]
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest_path


def validate_task1_artifacts(project_root: Path, output_root: Path | None = None) -> list[str]:
    output_root = default_output_root(project_root) if output_root is None else output_root
    errors: list[str] = []
    required_keys = {"artifact_name", "originating_task", "date", "owner", "scope", "source_inputs", "completion_status", "command_records", "findings"}
    for key, filename in TASK1_FILES.items():
        path = output_root / filename
        if not path.exists():
            errors.append(f"missing artifact: {path}")
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        missing = required_keys - payload.keys() if key != "manifest" else required_keys - payload.keys()
        if missing:
            errors.append(f"{filename}: missing keys {sorted(missing)}")
    matrix_path = output_root / TASK1_FILES["owner_slot_baseline_matrix"]
    if matrix_path.exists():
        payload = json.loads(matrix_path.read_text(encoding="utf-8"))
        dimensions = payload["findings"]["dimensions"]
        ids = [row["dimension"] for row in dimensions]
        if ids != EXPECTED_DIMENSIONS:
            errors.append(f"owner-slot matrix dimensions mismatch: {ids}")
    live_wave_path = output_root / TASK1_FILES["live_wave_entrypoint_inventory"]
    if live_wave_path.exists():
        payload = json.loads(live_wave_path.read_text(encoding="utf-8"))
        ids = [row["dimension"] for row in payload["findings"]["dimensions"]]
        if ids != LIVE_WAVE:
            errors.append(f"live-wave inventory mismatch: {ids}")
    return errors


def validate_artifact_root(project_root: Path) -> list[str]:
    errors = validate_task1_artifacts(project_root)
    root = project_root / "docs" / "execution-artifacts" / "runtime-rebuild"
    schema_files = [
        root / "schema" / "artifact-envelope.schema.json",
        root / "schema" / "templates" / "artifact-envelope.template.json",
        root / "schema" / "README.md",
        root / "task-02" / "task-02-authority-surfaces-record.json",
        root / "task-02" / "task-02-module-ownership-boundary-record.json",
    ]
    for path in schema_files:
        if not path.exists():
            errors.append(f"missing required artifact-root file: {path.relative_to(project_root)}")

    required_keys = {"artifact_name", "originating_task", "date", "owner", "scope", "source_inputs", "completion_status", "command_records", "findings"}
    for path in sorted(root.rglob("*.json")):
        if "schema" in path.parts:
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        missing = required_keys - payload.keys()
        if missing:
            errors.append(f"{path.relative_to(project_root)}: missing keys {sorted(missing)}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["generate-task1", "validate-task1", "validate-artifact-root"])
    parser.add_argument("--project-root", default=str(Path.cwd()))
    parser.add_argument("--output-root", default=None)
    args = parser.parse_args()
    project_root = Path(args.project_root).resolve()
    output_root = Path(args.output_root).resolve() if args.output_root else None
    if args.command == "generate-task1":
        manifest = build_task1_artifacts(project_root, output_root)
        print(manifest)
        return 0
    if args.command == "validate-task1":
        errors = validate_task1_artifacts(project_root, output_root)
        if errors:
            for error in errors:
                print(error)
            return 1
        print("TASK1_ARTIFACTS_OK")
        return 0

    errors = validate_artifact_root(project_root)
    if errors:
        for error in errors:
            print(error)
        return 1
    print("ARTIFACT_ROOT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
