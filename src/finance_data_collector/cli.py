from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer

from finance_data_collector.runtime.orchestrator import resolve_target_payload, run_collection
from finance_data_collector.runtime.readers import explain_artifact, locate_artifact, read_artifact, status_for_run

app = typer.Typer(no_args_is_help=True, help="Finance Data Collector CLI.")


def _echo_json(payload: dict[str, Any]) -> None:
    typer.echo(json.dumps(payload, ensure_ascii=False))


@app.command()
def resolve(target: str) -> None:
    """Normalize a supported target into runtime context."""

    _echo_json(resolve_target_payload(target))


@app.command()
def run(
    target: str,
    out: Path = typer.Option(Path("artifacts"), "--out", help="Artifacts root directory."),
    include_packet: bool = typer.Option(False, "--packet", help="Also generate an optional rule packet."),
    packet_master_id: str = typer.Option(
        "default.packet",
        "--packet-master-id",
        help="Master/consumer id used when --packet is enabled.",
    ),
) -> None:
    """Run the skeleton orchestration flow for a target."""

    _echo_json(
        run_collection(
            target,
            root=out,
            include_packet=include_packet,
            packet_master_id=packet_master_id,
        )
    )


@app.command()
def status(
    identifier: str,
    out: Path = typer.Option(Path("artifacts"), "--out", help="Artifacts root directory."),
) -> None:
    """Show compact run state and coverage summary."""

    _echo_json(status_for_run(identifier, root=out))


@app.command()
def locate(
    identifier: str,
    artifact_id: str,
    out: Path = typer.Option(Path("artifacts"), "--out", help="Artifacts root directory."),
) -> None:
    """Locate a concrete local artifact path/ref."""

    _echo_json(locate_artifact(out, identifier, artifact_id))


@app.command()
def read(
    identifier: str,
    artifact_id: str,
    out: Path = typer.Option(Path("artifacts"), "--out", help="Artifacts root directory."),
) -> None:
    """Read a compact artifact preview instead of the full body."""

    _echo_json(read_artifact(out, identifier, artifact_id))


@app.command()
def explain(
    identifier: str,
    artifact_id: str,
    out: Path = typer.Option(Path("artifacts"), "--out", help="Artifacts root directory."),
) -> None:
    """Explain a compact artifact or runtime surface."""

    _echo_json(explain_artifact(out, identifier, artifact_id))
