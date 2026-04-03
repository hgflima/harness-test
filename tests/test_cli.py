"""Tests for CLI init command."""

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
