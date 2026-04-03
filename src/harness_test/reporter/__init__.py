"""Reporter module: render structured test reports.

Provides ``render_report()`` orchestrator that combines per-component
result tables, summary panel, and coverage calculation.
"""

from pathlib import Path

from rich.console import Console

from harness_test.models.results import RunResult
from harness_test.reporter.formatter import (
    calculate_coverage,
    render_report_summary,
    render_report_tables,
)
from harness_test.scanner import scan_project

__all__ = [
    "calculate_coverage",
    "render_report",
    "render_report_summary",
    "render_report_tables",
]


def render_report(
    run_result: RunResult, project_dir: Path, console: Console
) -> None:
    """Render a full test report: tables + summary with coverage.

    Scans the project to determine total component count for coverage
    calculation, then renders per-component tables and a summary panel.

    Args:
        run_result: The ``RunResult`` to render.
        project_dir: Project root (used for component scanning).
        console: Rich ``Console`` for output.
    """
    components = scan_project(project_dir)
    tested, total = calculate_coverage(run_result, len(components))
    render_report_tables(run_result, console)
    render_report_summary(run_result, tested, total, console)
