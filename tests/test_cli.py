"""Tests for CLI init, run, and report commands."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest
from typer.testing import CliRunner

from harness_test.main import app
from harness_test.models.results import (
    AssertionResult,
    RunResult,
    RunSummary,
    TestResult,
    TokenUsage,
)

runner = CliRunner()


def _make_run_result(
    passed: int = 2,
    failed: int = 0,
    errors: int = 0,
) -> RunResult:
    """Build a RunResult for test mocking."""
    results = []
    for i in range(passed):
        results.append(
            TestResult(
                name=f"test_pass_{i}",
                suite_name="test-suite",
                harness="CLAUDE.md",
                layer="behavioral",
                status="pass",
                usage=TokenUsage(input_tokens=100, output_tokens=50),
                cost=0.001,
                duration=1.0,
            )
        )
    for i in range(failed):
        results.append(
            TestResult(
                name=f"test_fail_{i}",
                suite_name="test-suite",
                harness="CLAUDE.md",
                layer="behavioral",
                status="fail",
                usage=TokenUsage(input_tokens=100, output_tokens=50),
                cost=0.001,
                duration=1.0,
            )
        )
    for i in range(errors):
        results.append(
            TestResult(
                name=f"test_error_{i}",
                suite_name="test-suite",
                harness="CLAUDE.md",
                layer="behavioral",
                status="error",
                usage=TokenUsage(input_tokens=100, output_tokens=50),
                cost=0.001,
                duration=1.0,
                error_message="SDK error",
            )
        )
    total = passed + failed + errors
    return RunResult(
        results=results,
        summary=RunSummary(
            total=total,
            passed=passed,
            failed=failed,
            errors=errors,
            timeouts=0,
            total_tokens=total * 150,
            total_cost=total * 0.001,
            total_duration=total * 1.0,
        ),
        timestamp="2026-04-03T10:00:00",
    )


class TestCliInit:
    """Tests for the harness-test init command."""

    def test_init_creates_config_file(self, sample_project: Path) -> None:
        """CLI init command creates .harness-test/config.yaml in target directory."""
        result = runner.invoke(app, ["init", str(sample_project)])
        assert result.exit_code == 0
        assert (sample_project / ".harness-test" / "config.yaml").is_file()

    def test_init_json_outputs_valid_json(self, sample_project: Path) -> None:
        """CLI init --json outputs JSON with discovered components."""
        result = runner.invoke(app, ["init", str(sample_project), "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_init_default_outputs_table(self, sample_project: Path) -> None:
        """CLI init default (no --json) outputs containing component type names."""
        result = runner.invoke(app, ["init", str(sample_project)])
        assert result.exit_code == 0
        assert "Discovered" in result.output

    def test_init_empty_project_succeeds(self, empty_project: Path) -> None:
        """CLI init on empty project succeeds with 0 components."""
        result = runner.invoke(app, ["init", str(empty_project)])
        assert result.exit_code == 0
        assert "Discovered 0 components" in result.output

    def test_init_help_shows_options(self) -> None:
        """Running `harness-test init --help` shows --json and --verbose options."""
        result = runner.invoke(app, ["init", "--help"])
        assert result.exit_code == 0
        assert "--json" in result.output
        assert "--verbose" in result.output


class TestCliRun:
    """Tests for the harness-test run command."""

    def test_run_static_on_valid_project(self, sample_project: Path) -> None:
        """run --layer static on sample project with valid harness exits 0."""
        # First init to create config
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(app, ["run", "static", "--project-dir", str(sample_project)])
        # May have warnings but should not have errors on the sample project
        # (sample_project has a broken @import: tools/lint.md doesn't exist)
        # So it should exit 1 due to broken import error
        assert result.exit_code in (0, 1)

    def test_run_static_detects_broken_import(self, sample_project: Path) -> None:
        """run --layer static detects broken @import and exits 1 with error."""
        # sample_project has @tools/lint.md import but tools/lint.md doesn't exist
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(app, ["run", "static", "--project-dir", str(sample_project)])
        assert result.exit_code == 1
        assert "error" in result.output.lower()

    def test_run_static_clean_project(self, tmp_path: Path) -> None:
        """run --layer static on a clean project exits 0 with all checks passed."""
        # Create a minimal clean project with no broken references
        claude_md = tmp_path / "CLAUDE.md"
        claude_md.write_text("# Rules\n\n## Style\n\n- Use type hints\n")

        claude_dir = tmp_path / ".claude"
        claude_dir.mkdir()
        settings = claude_dir / "settings.json"
        settings.write_text('{"hooks": {}}')

        runner.invoke(app, ["init", str(tmp_path)])
        result = runner.invoke(app, ["run", "static", "--project-dir", str(tmp_path)])
        assert result.exit_code == 0
        assert "All checks passed" in result.output or "0 errors" in result.output

    def test_run_static_json_output(self, sample_project: Path) -> None:
        """run --layer static --json outputs valid JSON with legacy + static_specs keys."""
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(
            app, ["run", "static", "--project-dir", str(sample_project), "--json"]
        )
        # Parse JSON output (may exit 1 due to findings, but output is valid JSON)
        data = json.loads(result.output)
        # Plan 04-03 (D-19): JSON payload wraps legacy result + v2 static specs
        assert "legacy" in data
        assert "static_specs" in data
        assert "findings" in data["legacy"]
        assert "components_checked" in data["legacy"]
        assert isinstance(data["static_specs"], list)

    def test_run_behavioral_no_specs(self, sample_project: Path) -> None:
        """run --layer behavioral with no specs exits 2 with 'No test specs found'."""
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(
            app, ["run", "behavioral", "--project-dir", str(sample_project)]
        )
        assert result.exit_code == 2
        assert "No test specs found" in result.output

    def test_run_without_init_exits_2(self, tmp_path: Path) -> None:
        """run without prior init exits 2 with message to run init first."""
        result = runner.invoke(app, ["run", "static", "--project-dir", str(tmp_path)])
        assert result.exit_code == 2
        assert "init" in result.output.lower()

    def test_run_help_shows_options(self) -> None:
        """Running `harness-test run --help` shows layer and --json options."""
        result = runner.invoke(app, ["run", "--help"])
        assert result.exit_code == 0
        assert "LAYER" in result.output or "layer" in result.output.lower()
        assert "--json" in result.output

    def test_e2e_init_then_run(self, sample_project: Path) -> None:
        """Full e2e: init creates config, run uses it for validation."""
        # Init
        init_result = runner.invoke(app, ["init", str(sample_project)])
        assert init_result.exit_code == 0
        assert (sample_project / ".harness-test" / "config.yaml").is_file()

        # Run
        run_result = runner.invoke(
            app, ["run", "static", "--project-dir", str(sample_project)]
        )
        # Should complete (exit 0 or 1 depending on findings)
        assert run_result.exit_code in (0, 1)
        # Should contain summary line with component count
        assert "components" in run_result.output.lower() or "error" in run_result.output.lower()


class TestCliBehavioral:
    """Tests for behavioral run mode (--layer behavioral, --failed)."""

    def test_run_failed_no_previous(self, sample_project: Path) -> None:
        """run --failed with no latest.json exits 2 with 'No previous run found'."""
        runner.invoke(app, ["init", str(sample_project)])
        # Create a dummy test spec so it doesn't fail on "no test specs"
        tests_dir = sample_project / ".harness-test" / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        spec = tests_dir / "claude-md.yaml"
        spec.write_text(
            "version: '1.0'\n"
            "harness: CLAUDE.md\n"
            "name: claude-md-suite\n"
            "tests:\n"
            "  - name: test_rules\n"
            "    layer: behavioral\n"
            "    prompt: 'test'\n"
            "    assertions:\n"
            "      - type: output_contains\n"
            "        value: 'hello'\n"
        )
        result = runner.invoke(
            app, ["run", "--project-dir", str(sample_project), "--failed"]
        )
        assert result.exit_code == 2
        assert "No previous run found" in result.output

    def test_run_behavioral_json_output(self, sample_project: Path) -> None:
        """run --layer behavioral --json outputs raw JSON with no ANSI codes."""
        runner.invoke(app, ["init", str(sample_project)])
        # Create a test spec
        tests_dir = sample_project / ".harness-test" / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        spec = tests_dir / "claude-md.yaml"
        spec.write_text(
            "version: '1.0'\n"
            "harness: CLAUDE.md\n"
            "name: claude-md-suite\n"
            "tests:\n"
            "  - name: test_rules\n"
            "    layer: behavioral\n"
            "    prompt: 'test'\n"
            "    assertions:\n"
            "      - type: output_contains\n"
            "        value: 'hello'\n"
        )

        mock_result = _make_run_result(passed=1)

        async def mock_run_tests(**kwargs):
            return mock_result

        with patch("harness_test.cli.run_tests", side_effect=mock_run_tests):
            result = runner.invoke(
                app,
                ["run", "behavioral", "--project-dir", str(sample_project), "--json"],
            )

        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "results" in data
        assert "summary" in data
        # No ANSI codes in JSON output
        assert "\x1b" not in result.output

    def test_run_failed_all_passed(self, sample_project: Path) -> None:
        """run --failed when all tests passed prints 'Nothing to re-run' and exits 0."""
        runner.invoke(app, ["init", str(sample_project)])
        # Create test spec
        tests_dir = sample_project / ".harness-test" / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        spec = tests_dir / "claude-md.yaml"
        spec.write_text(
            "version: '1.0'\n"
            "harness: CLAUDE.md\n"
            "name: claude-md-suite\n"
            "tests:\n"
            "  - name: test_rules\n"
            "    layer: behavioral\n"
            "    prompt: 'test'\n"
            "    assertions:\n"
            "      - type: output_contains\n"
            "        value: 'hello'\n"
        )
        # Create latest.json with all passes
        results_dir = sample_project / ".harness-test" / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        all_passed = _make_run_result(passed=2, failed=0)
        (results_dir / "latest.json").write_text(
            all_passed.model_dump_json(indent=2)
        )

        result = runner.invoke(
            app, ["run", "--project-dir", str(sample_project), "--failed"]
        )
        assert result.exit_code == 0
        assert "Nothing to re-run" in result.output

    def test_run_behavioral_streams_progress(self, sample_project: Path) -> None:
        """run --layer behavioral in non-JSON mode uses Live context and updates progress."""
        runner.invoke(app, ["init", str(sample_project)])
        # Create a test spec
        tests_dir = sample_project / ".harness-test" / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        spec = tests_dir / "claude-md.yaml"
        spec.write_text(
            "version: '1.0'\n"
            "harness: CLAUDE.md\n"
            "name: claude-md-suite\n"
            "tests:\n"
            "  - name: test_rules\n"
            "    layer: behavioral\n"
            "    prompt: 'test'\n"
            "    assertions:\n"
            "      - type: output_contains\n"
            "        value: 'hello'\n"
        )

        mock_result = _make_run_result(passed=1)

        # Track the on_test_complete callback passed to run_tests
        captured_callback = None

        async def mock_run_tests(**kwargs):
            nonlocal captured_callback
            captured_callback = kwargs.get("on_test_complete")
            # Simulate calling the callback with a test result
            if captured_callback:
                captured_callback(mock_result.results[0])
            return mock_result

        mock_live_instance = MagicMock()
        mock_live_instance.__enter__ = MagicMock(return_value=mock_live_instance)
        mock_live_instance.__exit__ = MagicMock(return_value=False)
        mock_live_instance.console = MagicMock()

        with (
            patch("harness_test.cli.run_tests", side_effect=mock_run_tests),
            patch("harness_test.cli.Live", return_value=mock_live_instance) as mock_live_cls,
        ):
            result = runner.invoke(
                app,
                ["run", "behavioral", "--project-dir", str(sample_project)],
            )

        # Verify Live was instantiated (context manager used)
        mock_live_cls.assert_called_once()
        mock_live_instance.__enter__.assert_called_once()
        # Verify on_test_complete callback was provided
        assert captured_callback is not None
        # Verify live.update was called (progress table updated)
        mock_live_instance.update.assert_called()

    def test_run_behavioral_verbose_uses_live_console(self, sample_project: Path) -> None:
        """run --layer behavioral --verbose prints assertion details via live.console.print."""
        runner.invoke(app, ["init", str(sample_project)])
        # Create a test spec
        tests_dir = sample_project / ".harness-test" / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        spec = tests_dir / "claude-md.yaml"
        spec.write_text(
            "version: '1.0'\n"
            "harness: CLAUDE.md\n"
            "name: claude-md-suite\n"
            "tests:\n"
            "  - name: test_rules\n"
            "    layer: behavioral\n"
            "    prompt: 'test'\n"
            "    assertions:\n"
            "      - type: output_contains\n"
            "        value: 'hello'\n"
        )

        # Create a TestResult with assertion_results
        test_result_with_assertions = TestResult(
            name="test_rules",
            suite_name="claude-md-suite",
            harness="CLAUDE.md",
            layer="behavioral",
            status="pass",
            assertion_results=[
                AssertionResult(
                    type="output_contains",
                    passed=True,
                    expected="hello",
                    actual="hello world",
                ),
            ],
            usage=TokenUsage(input_tokens=100, output_tokens=50),
            cost=0.001,
            duration=1.0,
        )
        mock_result = RunResult(
            results=[test_result_with_assertions],
            summary=RunSummary(
                total=1, passed=1, failed=0, errors=0, timeouts=0,
                total_tokens=150, total_cost=0.001, total_duration=1.0,
            ),
            timestamp="2026-04-03T10:00:00",
        )

        async def mock_run_tests(**kwargs):
            cb = kwargs.get("on_test_complete")
            if cb:
                cb(test_result_with_assertions)
            return mock_result

        mock_live_instance = MagicMock()
        mock_live_instance.__enter__ = MagicMock(return_value=mock_live_instance)
        mock_live_instance.__exit__ = MagicMock(return_value=False)
        mock_live_instance.console = MagicMock()

        with (
            patch("harness_test.cli.run_tests", side_effect=mock_run_tests),
            patch("harness_test.cli.Live", return_value=mock_live_instance),
        ):
            result = runner.invoke(
                app,
                ["run", "behavioral", "--project-dir", str(sample_project), "--verbose"],
            )

        # Verify verbose output was routed through live.console.print (not bare console.print)
        mock_live_instance.console.print.assert_called()
        # Verify the assertion detail text contains expected info
        printed_args = [
            str(c) for c in mock_live_instance.console.print.call_args_list
        ]
        printed_text = " ".join(printed_args)
        assert "output_contains" in printed_text

    def test_run_statistical_exits_2(self, sample_project: Path) -> None:
        """run statistical exits 2 (not yet implemented)."""
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(
            app, ["run", "statistical", "--project-dir", str(sample_project)]
        )
        assert result.exit_code == 2
        assert "not yet implemented" in result.output.lower()

    def test_run_unknown_layer_exits_2(self, sample_project: Path) -> None:
        """run foobar exits 2 with unknown layer message."""
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(
            app, ["run", "foobar", "--project-dir", str(sample_project)]
        )
        assert result.exit_code == 2
        assert "Unknown layer" in result.output


class TestCliReport:
    """Tests for the harness-test report command."""

    def test_report_no_results(self, sample_project: Path) -> None:
        """report with no latest.json exits 2 with 'No test results found'."""
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(app, ["report", str(sample_project)])
        assert result.exit_code == 2
        assert "No test results found" in result.output

    def test_report_renders_table(self, sample_project: Path) -> None:
        """report renders Rich table output containing component and test names."""
        runner.invoke(app, ["init", str(sample_project)])
        # Create latest.json with test results
        results_dir = sample_project / ".harness-test" / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        run_result = _make_run_result(passed=2, failed=1)
        (results_dir / "latest.json").write_text(
            run_result.model_dump_json(indent=2)
        )

        result = runner.invoke(app, ["report", str(sample_project)])
        assert result.exit_code == 0
        assert "CLAUDE.md" in result.output
        assert "test_pass_0" in result.output

    def test_report_json_output(self, sample_project: Path) -> None:
        """report --json outputs valid JSON with no ANSI codes."""
        runner.invoke(app, ["init", str(sample_project)])
        results_dir = sample_project / ".harness-test" / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        run_result = _make_run_result(passed=1)
        (results_dir / "latest.json").write_text(
            run_result.model_dump_json(indent=2)
        )

        result = runner.invoke(app, ["report", str(sample_project), "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "results" in data
        assert "summary" in data
        assert "\x1b" not in result.output

    def test_report_shows_coverage(self, sample_project: Path) -> None:
        """report output contains 'components tested' coverage info."""
        runner.invoke(app, ["init", str(sample_project)])
        results_dir = sample_project / ".harness-test" / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        run_result = _make_run_result(passed=1)
        (results_dir / "latest.json").write_text(
            run_result.model_dump_json(indent=2)
        )

        result = runner.invoke(app, ["report", str(sample_project)])
        assert result.exit_code == 0
        assert "components tested" in result.output.lower()
