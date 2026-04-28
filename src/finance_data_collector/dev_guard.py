from __future__ import annotations

import os
import sys
from importlib import import_module
from pathlib import Path


class ImportGuardError(RuntimeError):
    pass


def ensure_src_on_sys_path(project_root: str | Path) -> Path:
    src = Path(project_root).resolve() / "src"
    src_text = str(src)
    if src_text not in sys.path:
        sys.path.insert(0, src_text)
    return src


def infer_project_root_from_cwd(package_name: str) -> Path | None:
    cwd = Path.cwd().resolve()
    if (cwd / "pyproject.toml").exists() and (cwd / "src" / package_name).exists():
        return cwd
    return None


def _module_file(module_name: str) -> Path:
    module = import_module(module_name)
    module_file = getattr(module, "__file__", None)
    if not module_file:
        raise ImportGuardError(f"IMPORT_GUARD_FAIL: module {module_name} has no __file__")
    return Path(module_file).resolve()


def ensure_package_within_root(package_name: str, expected_project_root: str | Path, *, extra_modules: tuple[str, ...] = ()) -> None:
    project_root = Path(expected_project_root).resolve()
    expected_src = project_root / "src"

    package_file = _module_file(package_name)
    if not package_file.is_relative_to(expected_src):
        raise ImportGuardError(
            f"IMPORT_GUARD_FAIL: {package_name} loaded from {package_file}, expected under {expected_src}"
        )

    for module_name in extra_modules:
        module_file = _module_file(module_name)
        if not module_file.is_relative_to(expected_src):
            raise ImportGuardError(
                f"IMPORT_GUARD_FAIL: {module_name} loaded from {module_file}, expected under {expected_src}"
            )


def ensure_cli_import_guard(package_name: str) -> None:
    expected_root_text = os.environ.get("FDC_PROJECT_ROOT")
    expected_root = Path(expected_root_text).resolve() if expected_root_text else infer_project_root_from_cwd(package_name)
    if expected_root is None:
        return

    cli_file = Path(__file__).with_name("cli.py").resolve()
    expected_src = expected_root / "src"
    if not cli_file.is_relative_to(expected_src):
        raise SystemExit(
            f"IMPORT_GUARD_FAIL: finance_data_collector.cli loaded from {cli_file}, expected under {expected_src}. "
            f"Use the current worktree wrapper scripts or export FDC_PROJECT_ROOT={expected_root}."
        )
