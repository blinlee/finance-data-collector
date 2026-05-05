from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer

from finance_data_collector.dev_guard import ensure_cli_import_guard

ensure_cli_import_guard("finance_data_collector")

from finance_data_collector.runtime.orchestrator import (  # noqa: E402
    enrich_run,
    explain_artifact,
    locate_artifact,
    read_artifact,
    resolve_target_payload,
    run_collection,
    status_for_run,
)
from finance_data_collector.settings import ARTIFACTS_RELATIVE_ROOT, ARTIFACTS_ROOT  # noqa: E402

app = typer.Typer(no_args_is_help=True, help="Finance Data Collector CLI.")


def _echo_json(payload: dict[str, Any]) -> None:
    typer.echo(json.dumps(payload, ensure_ascii=False))


@app.command()
def resolve(target: str) -> None:
    """Normalize a supported target into runtime context and a stable target scope id."""

    _echo_json(resolve_target_payload(target))


@app.command()
def run(
    target: str,
    out: Path = typer.Option(
        ARTIFACTS_ROOT,
        "--out",
        help=f"Artifacts root directory. Defaults to project-root {ARTIFACTS_RELATIVE_ROOT.as_posix()}.",
    ),
    include_packet: bool = typer.Option(False, "--packet", help="Also generate an optional rule packet."),
    packet_master_id: str = typer.Option(
        "default.packet",
        "--packet-master-id",
        help="Master/consumer id used when --packet is enabled.",
    ),
    dimension: list[str] = typer.Option(
        None,
        "--dimension",
        help="Restrict execution to one or more dimensions. Repeat the option for multiple dimensions.",
    ),
) -> None:
    """Run the representative orchestration flow for a target."""

    if dimension and (include_packet or packet_master_id != "default.packet"):
        raise typer.BadParameter("selected_dimensions runs do not support packet generation")

    _echo_json(
        run_collection(
            target,
            root=out,
            include_packet=include_packet,
            packet_master_id=packet_master_id,
            selected_dimensions=dimension or None,
        )
    )


@app.command()
def enrich(
    identifier: str,
    out: Path = typer.Option(
        ARTIFACTS_ROOT,
        "--out",
        help=f"Artifacts root directory. Defaults to project-root {ARTIFACTS_RELATIVE_ROOT.as_posix()}.",
    ),
    dimension: list[str] = typer.Option(
        None,
        "--dimension",
        help="Restrict staged enrich execution to one or more dimensions. Repeat the option for multiple dimensions.",
    ),
) -> None:
    """Run the staged enrich pass for an existing runtime execution."""

    _echo_json(enrich_run(identifier, root=out, dimensions=dimension or None))


@app.command()
def status(
    identifier: str,
    out: Path = typer.Option(
        ARTIFACTS_ROOT,
        "--out",
        help=f"Artifacts root directory. Defaults to project-root {ARTIFACTS_RELATIVE_ROOT.as_posix()}.",
    ),
) -> None:
    """Show compact run state for the latest target execution or an explicit historical run_id."""

    _echo_json(status_for_run(identifier, root=out))


@app.command()
def locate(
    identifier: str,
    artifact_id: str,
    out: Path = typer.Option(
        ARTIFACTS_ROOT,
        "--out",
        help=f"Artifacts root directory. Defaults to project-root {ARTIFACTS_RELATIVE_ROOT.as_posix()}.",
    ),
) -> None:
    """Locate a concrete local artifact path/ref via artifact-index-backed lookup for the latest target run or an explicit run_id."""

    _echo_json(locate_artifact(out, identifier, artifact_id))


@app.command()
def read(
    identifier: str,
    artifact_id: str,
    out: Path = typer.Option(
        ARTIFACTS_ROOT,
        "--out",
        help=f"Artifacts root directory. Defaults to project-root {ARTIFACTS_RELATIVE_ROOT.as_posix()}.",
    ),
) -> None:
    """Read a compact artifact preview via artifact-index-backed lookup for the latest target run or an explicit run_id."""

    _echo_json(read_artifact(out, identifier, artifact_id))


@app.command()
def explain(
    identifier: str,
    artifact_id: str,
    out: Path = typer.Option(
        ARTIFACTS_ROOT,
        "--out",
        help=f"Artifacts root directory. Defaults to project-root {ARTIFACTS_RELATIVE_ROOT.as_posix()}.",
    ),
) -> None:
    """Explain a compact artifact or runtime surface via artifact-index-backed lookup for the latest target run or an explicit run_id."""

    _echo_json(explain_artifact(out, identifier, artifact_id))


def main() -> None:
    app()


if __name__ == "__main__":
    main()
