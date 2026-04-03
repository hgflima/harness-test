"""CLI command definitions for harness-test."""

from pathlib import Path

import typer
from rich.console import Console

console = Console()


def init(
    project_dir: Path = typer.Argument(Path("."), help="Project root directory"),
    json: bool = typer.Option(False, "--json", help="Output in JSON format"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Show detailed output"),
) -> None:
    """Initialize harness-test for a project.

    Scans the project directory for Claude Code harness components and creates
    a .harness-test/config.yaml configuration file.
    """
    # TODO: Plan 02 fills in the actual init implementation
    console.print("[placeholder] init not yet implemented")


def run(
    layer: str = typer.Option(
        "static", "--layer", "-l", help="Test layer to run (static, behavioral, statistical)"
    ),
    json: bool = typer.Option(False, "--json", help="Output in JSON format"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Show detailed output"),
) -> None:
    """Run validation or tests against harness components.

    By default runs static validation (zero token cost). Use --layer to select
    a different testing layer.
    """
    # TODO: Plan 03 fills in the actual run implementation
    console.print("[placeholder] run not yet implemented")
