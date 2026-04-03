"""Rich table rendering for test reports.

Provides functions to render per-component result tables, summary panels,
and coverage calculations. Follows the same Rich Table pattern established
by ``render_validation_table()`` in ``cli.py`` (Phase 1).
"""

from rich.console import Console
from rich.table import Table

from harness_test.models.results import RunResult


# Status display mapping: status -> (label, style)
_STATUS_DISPLAY = {
    "pass": ("[green]PASS[/green]",),
    "fail": ("[red]FAIL[/red]",),
    "error": ("[yellow]ERROR[/yellow]",),
    "timeout": ("[yellow]TIMEOUT[/yellow]",),
}


def render_report_tables(run_result: RunResult, console: Console) -> None:
    """Render Rich tables grouped by component (harness field).

    Each component gets its own table with columns: Test, Status, Assertions,
    Tokens, Cost. Failed tests show expanded assertion detail rows (D-20, D-21).
    """
    if not run_result.results:
        return

    # Group results by harness field (one table per component, D-20)
    by_harness: dict[str, list] = {}
    for result in run_result.results:
        by_harness.setdefault(result.harness, []).append(result)

    for harness_name, results in by_harness.items():
        table = Table(title=harness_name)
        table.add_column("Test", style="cyan")
        table.add_column("Status", width=8)
        table.add_column("Assertions", width=12)
        table.add_column("Tokens", width=12)
        table.add_column("Cost", width=10)

        for result in results:
            # Status display
            status_display = _STATUS_DISPLAY.get(
                result.status, (f"[dim]{result.status.upper()}[/dim]",)
            )[0]

            # Assertions: passed/total
            total_assertions = len(result.assertion_results)
            passed_assertions = sum(
                1 for ar in result.assertion_results if ar.passed
            )
            assertions_display = (
                f"{passed_assertions}/{total_assertions}"
                if total_assertions > 0
                else "-"
            )

            # Tokens: input + output
            total_tokens = result.usage.input_tokens + result.usage.output_tokens
            tokens_display = f"{total_tokens:,}"

            # Cost
            cost_display = f"${result.cost:.4f}"

            table.add_row(
                result.name,
                status_display,
                assertions_display,
                tokens_display,
                cost_display,
            )

            # D-21: Expanded assertion detail rows for failed tests
            if result.status == "fail":
                for ar in result.assertion_results:
                    if not ar.passed:
                        detail = (
                            f"  {ar.type}: expected={ar.expected}, "
                            f"actual={ar.actual}"
                        )
                        table.add_row(
                            "",
                            "",
                            f"[dim]{detail}[/dim]",
                            "",
                            "",
                        )

        console.print(table)
        console.print()


def render_report_summary(
    run_result: RunResult,
    tested_components: int,
    total_components: int,
    console: Console,
) -> None:
    """Render summary panel with totals (D-22).

    Shows total tests, pass/fail counts, token usage, cost, duration,
    and component coverage.
    """
    s = run_result.summary
    console.print(
        f"Total: {s.total} tests "
        f"({s.passed} passed, {s.failed} failed, "
        f"{s.errors} errors, {s.timeouts} timeouts)"
    )
    console.print(f"Tokens: {s.total_tokens:,} (input + output)")
    console.print(f"Cost: ${s.total_cost:.4f} USD")
    console.print(f"Duration: {s.total_duration:.1f}s")
    console.print(
        f"Coverage: {tested_components}/{total_components} components tested"
    )


def calculate_coverage(
    run_result: RunResult, total_components: int
) -> tuple[int, int]:
    """Calculate test coverage as (tested_count, total_count).

    Counts distinct ``harness`` values from run results as the number
    of components that have been tested.
    """
    tested = len({r.harness for r in run_result.results})
    return (tested, total_components)
