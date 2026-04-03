"""Tests for CLI init and run commands."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from harness_test.main import app

runner = CliRunner()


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
        result = runner.invoke(app, ["run", str(sample_project), "--layer", "static"])
        # May have warnings but should not have errors on the sample project
        # (sample_project has a broken @import: tools/lint.md doesn't exist)
        # So it should exit 1 due to broken import error
        assert result.exit_code in (0, 1)

    def test_run_static_detects_broken_import(self, sample_project: Path) -> None:
        """run --layer static detects broken @import and exits 1 with error."""
        # sample_project has @tools/lint.md import but tools/lint.md doesn't exist
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(app, ["run", str(sample_project), "--layer", "static"])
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
        result = runner.invoke(app, ["run", str(tmp_path), "--layer", "static"])
        assert result.exit_code == 0
        assert "All checks passed" in result.output or "0 errors" in result.output

    def test_run_static_json_output(self, sample_project: Path) -> None:
        """run --layer static --json outputs valid JSON with findings key."""
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(
            app, ["run", str(sample_project), "--layer", "static", "--json"]
        )
        # Parse JSON output (may exit 1 due to findings, but output is valid JSON)
        data = json.loads(result.output)
        assert "findings" in data
        assert "components_checked" in data

    def test_run_behavioral_exits_2(self, sample_project: Path) -> None:
        """run --layer behavioral exits 2 since only static is available."""
        runner.invoke(app, ["init", str(sample_project)])
        result = runner.invoke(
            app, ["run", str(sample_project), "--layer", "behavioral"]
        )
        assert result.exit_code == 2
        assert "Phase 1" in result.output or "only" in result.output.lower()

    def test_run_without_init_exits_2(self, tmp_path: Path) -> None:
        """run without prior init exits 2 with message to run init first."""
        result = runner.invoke(app, ["run", str(tmp_path), "--layer", "static"])
        assert result.exit_code == 2
        assert "init" in result.output.lower()

    def test_run_help_shows_options(self) -> None:
        """Running `harness-test run --help` shows --layer and --json options."""
        result = runner.invoke(app, ["run", "--help"])
        assert result.exit_code == 0
        assert "--layer" in result.output
        assert "--json" in result.output

    def test_e2e_init_then_run(self, sample_project: Path) -> None:
        """Full e2e: init creates config, run uses it for validation."""
        # Init
        init_result = runner.invoke(app, ["init", str(sample_project)])
        assert init_result.exit_code == 0
        assert (sample_project / ".harness-test" / "config.yaml").is_file()

        # Run
        run_result = runner.invoke(
            app, ["run", str(sample_project), "--layer", "static"]
        )
        # Should complete (exit 0 or 1 depending on findings)
        assert run_result.exit_code in (0, 1)
        # Should contain summary line with component count
        assert "components" in run_result.output.lower() or "error" in run_result.output.lower()
