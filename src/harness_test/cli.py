"""CLI command definitions for harness-test."""

import asyncio
import json as json_lib
import time
from pathlib import Path

import typer
from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text

from harness_test.config import detect_auth, load_config, write_config
from harness_test.models.results import RunResult, TestResult
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.models.validation import ValidationResult
from harness_test.reporter import render_report
from harness_test.runner import run_tests
from harness_test.runner.collector import load_results
from harness_test.runner_v2 import render_static_results, run_static_spec
from harness_test.runner_v2.executor import StaticRunResult
from harness_test.scanner import scan_project
from harness_test.spec_loader import discover_test_specs, load_all_specs, load_test_spec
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
    layer: str = typer.Argument(
        "static", help="Test layer to run (static, behavioral, statistical)"
    ),
    project_dir: Path = typer.Option(Path("."), "--project-dir", "-d", help="Project root directory"),
    json: bool = typer.Option(False, "--json", help="Output in JSON format"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Show detailed output"),
    failed: bool = typer.Option(False, "--failed", help="Re-run only previously failed tests"),
) -> None:
    """Run validation or tests against harness components.

    By default runs static validation (zero token cost). Specify a layer as
    the first argument (static, behavioral, statistical).
    """
    try:
        # Resolve project directory
        project_dir = project_dir.resolve()

        # --failed implies behavioral layer
        if failed or layer == "behavioral":
            _run_behavioral(project_dir, json, verbose, failed)
            return

        if layer == "statistical":
            console.print("[red]Layer 'statistical' is not yet implemented (v2).[/red]")
            raise SystemExit(2)

        if layer != "static":
            console.print(
                f"[red]Unknown layer: '{layer}'. "
                f"Use static, behavioral, or statistical.[/red]"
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

        # Run v1 legacy validation (unchanged)
        legacy_result = validate_all(components, project_dir)

        # Discover v2 JSON specs + run static executor (Phase 4 — D-18, D-19)
        # Loop individually to keep file paths (Pitfall 4 workaround for
        # load_all_specs not returning paths).
        static_run_results: list[StaticRunResult] = []
        try:
            spec_paths = discover_test_specs(project_dir)
            for path in spec_paths:
                if path.suffix.lower() != ".json":
                    continue
                spec = load_test_spec(path)
                if isinstance(spec, TestSpecV2):
                    static_run_results.append(
                        run_static_spec(spec, path, components, project_dir)
                    )
        except ValueError as e:
            # D-20: spec load / validation errors exit 2
            console.print(f"[red]{e}[/red]")
            raise SystemExit(2) from e

        elapsed = time.monotonic() - start_time

        # Output results
        if json:
            payload = {
                "legacy": legacy_result.model_dump(mode="json"),
                "static_specs": [
                    r.model_dump(mode="json") for r in static_run_results
                ],
            }
            print(json_lib.dumps(payload, indent=2, default=str))
        else:
            # D-19: Legacy section first, then static specs section
            console.print("[bold]Legacy validation[/bold]")
            render_validation_table(legacy_result, console)
            if static_run_results:
                console.print()
                console.print("[bold]Static specs[/bold]")
                render_static_results(
                    static_run_results, console, verbose=verbose,
                )

        if verbose:
            console.print(
                f"\n[dim]Validation completed in {elapsed:.2f}s[/dim]"
            )
            console.print(
                f"[dim]Components checked: "
                f"{legacy_result.components_checked}[/dim]"
            )

        # D-20: exit codes (0 all pass, 1 any failure, 2 already handled)
        any_v2_failed = any(not r.passed for r in static_run_results)
        if legacy_result.has_errors or any_v2_failed:
            raise SystemExit(1)

    except SystemExit:
        raise
    except Exception as e:
        console.print(f"[red]Runtime error: {e}[/red]")
        raise SystemExit(2) from e


def _build_progress_table(
    total: int,
    completed_results: list[TestResult],
    current_test: str | None = None,
) -> Table:
    """Build a Rich Table showing per-test progress during a run."""
    table = Table(title="Test Progress")
    table.add_column("Test", style="cyan")
    table.add_column("Status", width=12)

    for r in completed_results:
        if r.status == "pass":
            status = "[green]PASS[/green]"
        elif r.status == "fail":
            status = "[red]FAIL[/red]"
        elif r.status == "error":
            status = "[yellow]ERROR[/yellow]"
        else:
            status = "[yellow]TIMEOUT[/yellow]"
        table.add_row(f"{r.suite_name}::{r.name}", status)

    if current_test:
        table.add_row(current_test, "[yellow]Running...[/yellow]")

    # Remaining pending slots
    shown = len(completed_results) + (1 if current_test else 0)
    for _ in range(total - shown):
        table.add_row("[dim]...[/dim]", "[dim]Pending[/dim]")

    passed = sum(1 for r in completed_results if r.status == "pass")
    failed_count = sum(1 for r in completed_results if r.status != "pass")
    table.caption = (
        f"Running: {len(completed_results)}/{total} tests "
        f"({passed} passed, {failed_count} failed)"
    )
    return table


def _run_behavioral(
    project_dir: Path,
    json_mode: bool,
    verbose: bool,
    failed_only: bool,
) -> None:
    """Run behavioral tests with streaming progress (D-15 through D-18).

    Loads test specs, optionally filters to previously failed tests,
    executes via Agent SDK runner, and displays streaming progress.
    """
    # Verify init has been run
    try:
        load_config(project_dir)
    except FileNotFoundError:
        console.print(
            "[red]No .harness-test/config.yaml found. "
            "Run 'harness-test init' first.[/red]"
        )
        raise SystemExit(2)

    # Load test specs
    suites = load_all_specs(project_dir)
    if not suites:
        console.print(
            "[red]No test specs found in .harness-test/tests/[/red]"
        )
        raise SystemExit(2)

    # Handle --failed: filter to previously failed tests (D-14)
    test_filter: list[str] | None = None
    if failed_only:
        results_dir = project_dir / ".harness-test" / "results"
        try:
            prev = load_results(results_dir)
        except FileNotFoundError:
            console.print(
                "[red]No previous run found. "
                "Run harness-test run first.[/red]"
            )
            raise SystemExit(2)

        test_filter = [
            f"{r.suite_name}::{r.name}"
            for r in prev.results
            if r.status in ("fail", "error", "timeout")
        ]
        if not test_filter:
            console.print(
                "[green]All tests passed in previous run. "
                "Nothing to re-run.[/green]"
            )
            raise SystemExit(0)

    results_dir = project_dir / ".harness-test" / "results"

    # Count total tests for progress display
    total_tests = sum(
        1
        for suite in suites
        for test in suite.tests
        if test.layer == "behavioral"
        and (test_filter is None or f"{suite.name}::{test.name}" in test_filter)
    )

    if json_mode:
        # D-18: JSON mode -- no Rich Live display
        result = asyncio.run(
            run_tests(
                suites=suites,
                project_dir=project_dir,
                results_dir=results_dir,
                on_test_complete=None,
                test_filter=test_filter,
            )
        )
        print(result.model_dump_json(indent=2))
    else:
        # D-15, D-16: Streaming progress with Rich Live
        completed_results: list[TestResult] = []

        with Live(
            _build_progress_table(total_tests, completed_results),
            console=console,
            refresh_per_second=4,
        ) as live:

            def on_complete(test_result: TestResult) -> None:
                completed_results.append(test_result)
                live.update(
                    _build_progress_table(total_tests, completed_results)
                )
                if verbose:
                    # D-17: Verbose prints assertion detail
                    # Use live.console.print() to avoid display glitches
                    for ar in test_result.assertion_results:
                        status_mark = "+" if ar.passed else "-"
                        live.console.print(
                            f"  [{status_mark}] {ar.type}: "
                            f"expected={ar.expected}, actual={ar.actual}"
                        )

            result = asyncio.run(
                run_tests(
                    suites=suites,
                    project_dir=project_dir,
                    results_dir=results_dir,
                    on_test_complete=on_complete,
                    test_filter=test_filter,
                )
            )

        # Print final summary
        s = result.summary
        console.print()
        if s.failed > 0 or s.errors > 0:
            console.print(
                f"[red]{s.total} tests: {s.passed} passed, "
                f"{s.failed} failed, {s.errors} errors[/red]"
            )
        else:
            console.print(
                f"[green]{s.total} tests: {s.passed} passed[/green]"
            )
        console.print(
            f"[dim]Cost: ${s.total_cost:.4f} | "
            f"Tokens: {s.total_tokens:,} | "
            f"Duration: {s.total_duration:.1f}s[/dim]"
        )

    # Exit code: 0 = all passed, 1 = failures/errors/timeouts
    if result.summary.failed > 0 or result.summary.errors > 0 or result.summary.timeouts > 0:
        raise SystemExit(1)


def report(
    project_dir: Path = typer.Argument(Path("."), help="Project root directory"),
    json: bool = typer.Option(False, "--json", help="Output raw JSON results"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Show detailed output"),
) -> None:
    """Display test results from the most recent run.

    Reads .harness-test/results/latest.json and renders a formatted report.
    Does NOT re-run tests. Use 'harness-test run' to execute tests first.
    """
    try:
        project_dir = project_dir.resolve()
        results_dir = project_dir / ".harness-test" / "results"

        try:
            run_result = load_results(results_dir)
        except FileNotFoundError:
            console.print(
                "[red]No test results found. "
                "Run 'harness-test run' first.[/red]"
            )
            raise SystemExit(2)

        if json:
            # D-23: raw JSON output
            print(run_result.model_dump_json(indent=2))
        else:
            render_report(run_result, project_dir, console)

        if verbose:
            console.print(f"\n[dim]Run timestamp: {run_result.timestamp}[/dim]")

        # D-24: report always exits 0 if rendered successfully
    except SystemExit:
        raise
    except Exception as e:
        console.print(f"[red]Runtime error: {e}[/red]")
        raise SystemExit(2) from e


def schema() -> None:
    """Export the v2 JSON Schema for test specs to stdout.

    Usage: harness-test schema > schema.json

    The emitted schema is suitable for IDE integration (VSCode, JSON
    Schema Store) and for the generate wizard (Phase 6) to use as
    system-prompt context (D-22). No arguments — the schema is the
    whole contract.
    """
    from harness_test.models.test_spec_v2 import TestSpecV2

    schema_dict = TestSpecV2.model_json_schema(mode="validation")
    # CLAUDE.md: JSON output uses print() not console.print()
    print(json_lib.dumps(schema_dict, indent=2))


def generate(
    harness_file: Path = typer.Argument(
        ...,
        help="Path to a harness component file (CLAUDE.md, SKILL.md, hook script, or .claude/agents/*.md)",
    ),
    project_dir: Path = typer.Option(
        Path("."),
        "--project-dir",
        "-d",
        help="Project root directory",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Print proposed JSON to stdout without writing any file",
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Override output path (default: .harness-test/tests/<basename>.json)",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "--yes",
        help="Skip write confirmation and overwrite on collision",
    ),
) -> None:
    """Generate a v2 JSON test spec for a harness component via Claude.

    Scans the target file, calls the Agent SDK with docs/assertions.md +
    docs/schema.json as context, and guides you through a refine loop
    until you accept the draft. Writes to .harness-test/tests/ or stdout
    (with --dry-run).

    Usage: harness-test generate skills/foo/SKILL.md
           harness-test generate CLAUDE.md --dry-run
           harness-test generate .claude/agents/reviewer.md --force
    """
    from harness_test.wizard import (
        WizardDocsMissing,
        WizardRefused,
        WizardUnknownFile,
        generate_spec,
    )

    try:
        project_dir_resolved = project_dir.resolve()
        # Resolve harness_file relative to cwd first, then also try project_dir.
        if harness_file.is_absolute():
            harness_file_resolved = harness_file.resolve()
        else:
            # Try cwd first, then project_dir
            candidate_cwd = (Path.cwd() / harness_file).resolve()
            candidate_proj = (project_dir_resolved / harness_file).resolve()
            if candidate_cwd.exists():
                harness_file_resolved = candidate_cwd
            else:
                harness_file_resolved = candidate_proj

        docs_root = project_dir_resolved / "docs"

        exit_code = asyncio.run(
            generate_spec(
                harness_file=harness_file_resolved,
                project_root=project_dir_resolved,
                dry_run=dry_run,
                force=force,
                output=output,
                docs_root=docs_root,
                console=console,
            )
        )
        raise SystemExit(exit_code)
    except WizardRefused as e:
        console.print(
            f"[red]No static assertions currently apply to "
            f"{e.component_type} components.[/red]"
        )
        console.print("Pass a CLAUDE.md, SKILL.md, hook script, or subagent file.")
        raise SystemExit(2) from None
    except WizardUnknownFile as e:
        console.print(
            f"[red]File {e.path} is not a recognized harness component.[/red]"
        )
        console.print(
            "Expected: CLAUDE.md, SKILL.md, hook script from settings.json, "
            "or .claude/agents/*.md."
        )
        raise SystemExit(2) from None
    except WizardDocsMissing as e:
        console.print(f"[red]docs/{e.missing} not found.[/red]")
        console.print(
            "Run Phase 5 setup to generate the docs, or restore from git."
        )
        raise SystemExit(2) from None
    except KeyboardInterrupt:
        console.print("[red]Aborted.[/red]")
        raise SystemExit(2) from None
