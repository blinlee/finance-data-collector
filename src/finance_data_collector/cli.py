"""Minimal CLI entrypoint placeholder for Task 1."""

import typer

app = typer.Typer(help="Finance Data Collector CLI.")


@app.callback()
def main() -> None:
    """Minimal no-op entrypoint to satisfy the declared console script."""
