"""CLI command definitions for harness-test."""

import json as json_lib
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from harness_test.config import detect_auth, write_config
from harness_test.scanner import scan_project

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
    try:
        # Resolve project directory
        project_dir = project_dir.resolve()

        # Scan for components
        components = scan_project(project_dir)

        # Detect auth method
        auth = detect_auth()

        # Write config
        config_path = write_config(project_dir, components, auth)

        # Output results
        if json:
            output = json_lib.dumps(
                [c.model_dump(mode="json") for c in components],
                indent=2,
                default=str,
            )
            print(output)
        else:
            # Rich table output (D-01)
            if components:
                table = Table(title="Discovered Harness Components")
                table.add_column("Type", style="cyan")
                table.add_column("Path", style="green")
                table.add_column("Executor", style="yellow")
                for c in components:
                    table.add_row(c.component_type, str(c.path), str(c.executor))
                console.print(table)

            # Summary line (D-02: quiet by default, results only)
            sdk_count = sum(1 for c in components if str(c.executor) == "sdk")
            cli_count = sum(1 for c in components if str(c.executor) == "cli")
            console.print(
                f"Discovered {len(components)} components "
                f"({sdk_count} SDK, {cli_count} CLI)"
            )

            if verbose:
                console.print(f"Auth method: {auth.method}")
                console.print(f"Config written to: {config_path}")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise SystemExit(2) from e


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
