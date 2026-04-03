"""CLI command definitions for harness-test."""

import json as json_lib
import time
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from harness_test.config import detect_auth, load_config, write_config
from harness_test.models.validation import ValidationResult
from harness_test.scanner import scan_project
from harness_test.validator import validate_all

console = Console()


def render_validation_table(result: ValidationResult, console: Console) -> None:
    """Render validation findings as Rich tables grouped by component (D-10).

    Each component gets its own table. Within each table, findings are sorted
    by severity: error first, then warning, then info. Suggestions are shown
    in dim style below the message.
    """
    if not result.findings:
        console.print("[green]All checks passed.[/green]")
        console.print(result.summary_line())
        return

    # Group findings by component path
    by_component: dict[str, list] = {}
    for finding in result.findings:
        key = str(finding.component_path)
        by_component.setdefault(key, []).append(finding)

    # Sort severity: error=0, warning=1, info=2
    severity_order = {"error": 0, "warning": 1, "info": 2}
    severity_style = {"error": "red bold", "warning": "yellow", "info": "blue"}

    for component_path, findings in by_component.items():
        table = Table(title=component_path, show_header=True)
        table.add_column("Severity", width=8)
        table.add_column("Rule", width=24)
        table.add_column("Message")

        # D-10: sort by severity within component
        findings.sort(key=lambda f: severity_order.get(str(f.severity), 3))

        for f in findings:
            sev = Text(str(f.severity).upper(), style=severity_style.get(str(f.severity), ""))
            message = str(f.message)
            if f.suggestion:
                message += f"\n[dim]{f.suggestion}[/dim]"
            table.add_row(sev, f.rule_id, message)

        console.print(table)
        console.print()

    # D-12: summary line
    console.print(result.summary_line())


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
    project_dir: Path = typer.Argument(Path("."), help="Project root directory"),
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
    try:
        # Resolve project directory
        project_dir = project_dir.resolve()

        # Only static layer available in Phase 1
        if layer != "static":
            console.print(
                f"[red]Only --layer static is available in Phase 1. "
                f"'{layer}' is not yet implemented.[/red]"
            )
            raise SystemExit(2)

        # Load config to verify init has been run
        try:
            load_config(project_dir)
        except FileNotFoundError:
            console.print(
                "[red]No .harness-test/config.yaml found. "
                "Run 'harness-test init' first.[/red]"
            )
            raise SystemExit(2)

        # Re-scan project for fresh components
        start_time = time.monotonic()
        components = scan_project(project_dir)

        # Run validation
        result = validate_all(components, project_dir)
        elapsed = time.monotonic() - start_time

        # Output results
        if json:
            print(result.model_dump_json(indent=2))
        else:
            render_validation_table(result, console)

        if verbose:
            console.print(f"\n[dim]Validation completed in {elapsed:.2f}s[/dim]")
            console.print(f"[dim]Components checked: {result.components_checked}[/dim]")

        # D-11: exit codes
        if result.has_errors:
            raise SystemExit(1)

    except SystemExit:
        raise
    except Exception as e:
        console.print(f"[red]Runtime error: {e}[/red]")
        raise SystemExit(2) from e
