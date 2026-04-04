"""Rich table renderer for v2 static execution results (D-15, D-16, D-17).

Mirrors the column layout and severity styling conventions from
cli.render_validation_table. Output:

  | Spec      | Assertion          | Target      | Status | Checked | Findings |
  | my-test   | imports_resolve    | -           | PASS   | 3       | 0        |
  | my-test   | frontmatter_valid  | skill       | FAIL   | 2       | 1        |
    claude_md.md:42: <message> (broken-import)

verbose=True adds "Checked: <component_path>" rows under PASS rows.
"""

from rich.console import Console
from rich.table import Table
from rich.text import Text

from harness_test.runner_v2.executor import StaticRunResult


def render_static_results(
    run_results: list[StaticRunResult],
    console: Console,
    verbose: bool = False,
) -> None:
    """Render a list of StaticRunResult as a Rich table with detail rows.

    Args:
        run_results: Per-spec execution results.
        console: Rich Console to print to.
        verbose: If True, list checked components under PASS rows (D-17).
    """
    if not run_results:
        console.print("[dim]No static specs.[/dim]")
        return

    table = Table(title="Static Specs", show_header=True)
    table.add_column("Spec", style="cyan")
    table.add_column("Assertion", style="white")
    table.add_column("Target")
    table.add_column("Status", width=6)
    table.add_column("Checked", justify="right", width=8)
    table.add_column("Findings", justify="right", width=10)

    for run in run_results:
        spec_name = run.spec_file.name
        for ar in run.assertion_results:
            table.add_row(
                spec_name,
                ar.assertion_type,
                _format_target(ar.target),
                _status_text(ar.passed),
                str(ar.components_checked),
                str(len(ar.findings)),
            )

    console.print(table)

    # D-16: render findings beneath FAIL rows (after the table, grouped)
    for run in run_results:
        for ar in run.assertion_results:
            if not ar.passed and ar.findings:
                console.print(
                    f"  [bold red]FAIL[/bold red] "
                    f"[cyan]{run.spec_file.name}[/cyan] -> "
                    f"[white]{ar.assertion_type}[/white]"
                )
                for f in ar.findings:
                    console.print(
                        f"    [dim]{f.component_path}[/dim]: "
                        f"{f.message} [dim]({f.rule_id})[/dim]"
                    )

    # D-17: verbose mode lists checked components under PASS rows
    if verbose:
        for run in run_results:
            for ar in run.assertion_results:
                if ar.passed and ar.components_checked > 0:
                    console.print(
                        f"  [green]PASS[/green] "
                        f"[cyan]{run.spec_file.name}[/cyan] -> "
                        f"[white]{ar.assertion_type}[/white] "
                        f"[dim](checked {ar.components_checked})[/dim]"
                    )


def _format_target(target: list[str] | None) -> str:
    """Format the target field for display.

    None -> 'all' (D-09 semantics: absence means all applicable).
    list -> comma-separated component types.
    """
    if target is None:
        return "all"
    return ",".join(target)


def _status_text(passed: bool) -> Text:
    """Render the Status column with colored PASS/FAIL text."""
    if passed:
        return Text("PASS", style="green bold")
    return Text("FAIL", style="red bold")
