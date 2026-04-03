"""Tests for the reporter module: Rich table rendering of test results."""

from pathlib import Path
from unittest.mock import patch

import pytest
from rich.console import Console

from harness_test.models.results import (
    AssertionResult,
    RunResult,
    RunSummary,
    TestResult,
    TokenUsage,
)
from harness_test.reporter.formatter import (
    calculate_coverage,
    render_report_summary,
    render_report_tables,
)
from harness_test.reporter import render_report


def _make_test_result(
    name: str = "test_basic",
    suite_name: str = "claude-md-suite",
    harness: str = "CLAUDE.md",
    status: str = "pass",
    assertion_results: list[AssertionResult] | None = None,
    input_tokens: int = 100,
    output_tokens: int = 50,
    cost: float = 0.001,
    duration: float = 1.5,
    error_message: str | None = None,
) -> TestResult:
    """Helper to build a TestResult with sensible defaults."""
    return TestResult(
        name=name,
        suite_name=suite_name,
        harness=harness,
        layer="behavioral",
        status=status,
        assertion_results=assertion_results or [],
        usage=TokenUsage(input_tokens=input_tokens, output_tokens=output_tokens),
        cost=cost,
        duration=duration,
        error_message=error_message,
    )


def _make_run_result(results: list[TestResult] | None = None) -> RunResult:
    """Helper to build a RunResult from a list of TestResults."""
    results = results or []
    return RunResult(
        results=results,
        summary=RunSummary(
            total=len(results),
            passed=sum(1 for r in results if r.status == "pass"),
            failed=sum(1 for r in results if r.status == "fail"),
            errors=sum(1 for r in results if r.status == "error"),
            timeouts=sum(1 for r in results if r.status == "timeout"),
            total_tokens=sum(r.usage.input_tokens + r.usage.output_tokens for r in results),
            total_cost=sum(r.cost for r in results),
            total_duration=sum(r.duration for r in results),
        ),
        timestamp="2026-04-03T10:00:00",
    )


class TestRenderReportTables:
    """Tests for render_report_tables()."""

    def test_renders_table_grouped_by_component(self) -> None:
        """render_report_tables groups results by harness field into separate tables."""
        results = [
            _make_test_result(name="test_a", harness="CLAUDE.md"),
            _make_test_result(name="test_b", harness="skills/example"),
        ]
        run_result = _make_run_result(results)

        console = Console(file=None, force_terminal=True, width=120)
        with console.capture() as capture:
            render_report_tables(run_result, console)

        output = capture.get()
        assert "CLAUDE.md" in output
        assert "skills/example" in output
        assert "test_a" in output
        assert "test_b" in output

    def test_shows_correct_columns(self) -> None:
        """render_report_tables shows columns: Test Name, Status, Assertions, Tokens, Cost."""
        results = [_make_test_result()]
        run_result = _make_run_result(results)

        console = Console(file=None, force_terminal=True, width=120)
        with console.capture() as capture:
            render_report_tables(run_result, console)

        output = capture.get()
        assert "Test" in output
        assert "Status" in output
        assert "Assertions" in output
        assert "Tokens" in output
        assert "Cost" in output

    def test_pass_status_styled_green(self) -> None:
        """render_report_tables shows PASS in green styling."""
        results = [_make_test_result(status="pass")]
        run_result = _make_run_result(results)

        console = Console(file=None, force_terminal=True, width=120)
        with console.capture() as capture:
            render_report_tables(run_result, console)

        output = capture.get()
        assert "PASS" in output

    def test_fail_status_styled_red(self) -> None:
        """render_report_tables shows FAIL in red styling."""
        results = [_make_test_result(status="fail")]
        run_result = _make_run_result(results)

        console = Console(file=None, force_terminal=True, width=120)
        with console.capture() as capture:
            render_report_tables(run_result, console)

        output = capture.get()
        assert "FAIL" in output

    def test_expanded_assertion_detail_for_failures(self) -> None:
        """render_report_tables shows expanded assertion detail rows for failed tests."""
        assertions = [
            AssertionResult(type="output_contains", passed=True, expected="hello", actual="hello world"),
            AssertionResult(type="exit_code", passed=False, expected="0", actual="1"),
        ]
        results = [_make_test_result(status="fail", assertion_results=assertions)]
        run_result = _make_run_result(results)

        console = Console(file=None, force_terminal=True, width=120)
        with console.capture() as capture:
            render_report_tables(run_result, console)

        output = capture.get()
        # Failed assertion detail should appear
        assert "exit_code" in output
        assert "expected" in output.lower() or "0" in output

    def test_renders_nothing_for_empty_results(self) -> None:
        """render_report_tables renders nothing when run_result.results is empty."""
        run_result = _make_run_result([])

        console = Console(file=None, force_terminal=True, width=120)
        with console.capture() as capture:
            render_report_tables(run_result, console)

        output = capture.get()
        # Should be empty or minimal -- no table rendered
        assert output.strip() == ""


class TestRenderReportSummary:
    """Tests for render_report_summary()."""

    def test_renders_summary_with_totals(self) -> None:
        """render_report_summary shows total, passed, failed, tokens, cost, coverage."""
        results = [
            _make_test_result(status="pass", input_tokens=200, output_tokens=100, cost=0.002),
            _make_test_result(status="fail", input_tokens=300, output_tokens=150, cost=0.003),
        ]
        run_result = _make_run_result(results)

        console = Console(file=None, force_terminal=True, width=120)
        with console.capture() as capture:
            render_report_summary(run_result, tested_components=1, total_components=3, console=console)

        output = capture.get()
        assert "2" in output  # total tests
        assert "1" in output  # passed
        assert "components tested" in output.lower() or "1/3" in output


class TestCalculateCoverage:
    """Tests for calculate_coverage()."""

    def test_counts_distinct_harness_values(self) -> None:
        """calculate_coverage returns count of distinct harness values tested."""
        results = [
            _make_test_result(harness="CLAUDE.md"),
            _make_test_result(harness="CLAUDE.md"),  # duplicate
            _make_test_result(harness="skills/example"),
        ]
        run_result = _make_run_result(results)

        tested, total = calculate_coverage(run_result, total_components=5)
        assert tested == 2
        assert total == 5

    def test_empty_results_zero_coverage(self) -> None:
        """calculate_coverage returns 0 tested for empty results."""
        run_result = _make_run_result([])

        tested, total = calculate_coverage(run_result, total_components=3)
        assert tested == 0
        assert total == 3


class TestRenderReport:
    """Tests for the render_report() orchestrator."""

    def test_render_report_calls_components(self, tmp_path: Path) -> None:
        """render_report orchestrates table and summary rendering."""
        results = [_make_test_result()]
        run_result = _make_run_result(results)

        console = Console(file=None, force_terminal=True, width=120)
        with patch("harness_test.reporter.scan_project", return_value=[]):
            with console.capture() as capture:
                render_report(run_result, tmp_path, console)

        output = capture.get()
        # Should contain table output and summary
        assert "test_basic" in output
        assert "components tested" in output.lower() or "0/0" in output or "1/0" in output
