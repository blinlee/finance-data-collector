from __future__ import annotations

import ast
import json
from pathlib import Path


RULES_PATH = Path(__file__).with_name("runtime_test_topology_freeze_rules.json")
REQUIRED_CHANGE_CLASSES = {
    "remove_existing_assertions",
    "relocate_existing_assertions",
    "narrow_migration_safety_preservation",
}


def _top_level_test_names(path: Path) -> list[str]:
    module = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return [
        node.name
        for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]


def test_runtime_test_topology_freeze_rules_are_current() -> None:
    payload = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    retained = payload["retained_legacy_runtime_test_files"]

    assert retained
    seen_paths: set[str] = set()

    for entry in retained:
        path = Path(entry["path"])
        assert path.exists()
        assert entry["path"] not in seen_paths
        seen_paths.add(entry["path"])
        assert entry["owner"]
        assert entry["reason"]
        assert entry["deletion_trigger"]
        assert entry["target_removal_milestone"]
        assert REQUIRED_CHANGE_CLASSES.issubset(set(entry["allowed_change_classes"]))

        frozen_names = set(entry["frozen_test_names"])
        actual_names = set(_top_level_test_names(path))
        assert actual_names <= frozen_names, (
            f"{path} gained non-frozen tests: {sorted(actual_names - frozen_names)}"
        )

    assert seen_paths == {
        "tests/runtime/test_orchestrator.py",
        "tests/runtime/test_runtime_remediation.py",
    }
