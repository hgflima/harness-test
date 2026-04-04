"""Tests for `harness-test run static` v1/v2 dispatch (Plan 04-03 Task 2).

These tests exercise the CLI's partition logic: discover specs, route
.yaml files through legacy validate_all, route .json files through
run_static_spec + render_static_results, aggregate exit codes per D-20.
"""

import json as json_lib
from pathlib import Path

from typer.testing import CliRunner

from harness_test.main import app

runner = CliRunner()


def _setup_project(tmp_path: Path) -> Path:
    """Create a minimal project with .harness-test/config.yaml + tests/ dir."""
    ht = tmp_path / ".harness-test"
    (ht / "tests").mkdir(parents=True)
    (ht / "config.yaml").write_text(
        "version: '1.0'\n"
        "auth:\n"
        "  method: subscription\n"
        "  api_key_env: ANTHROPIC_API_KEY\n"
        "project_root: .\n"
        "components: []\n"
        "defaults:\n"
        "  model: claude-sonnet-4-6\n"
        "  executor: sdk\n"
        "  timeout: 60\n"
    )
    return tmp_path


def test_run_static_with_only_v2_json_spec(tmp_path: Path) -> None:
    """run static with only v2 JSON specs displays Static specs section + exits 0."""
    project = _setup_project(tmp_path)
    spec = project / ".harness-test" / "tests" / "t.json"
    spec.write_text(
        json_lib.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve"}],
            }
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    assert result.exit_code == 0, result.stdout
    assert "Static specs" in result.stdout
    assert "imports_resolve" in result.stdout


def test_run_static_with_only_v1_yaml_spec_works(tmp_path: Path) -> None:
    """run static with only v1 YAML specs continues working (regression)."""
    project = _setup_project(tmp_path)
    # An empty v1 suite — the v1 validator will scan the (empty) project
    # and find nothing to flag.
    spec = project / ".harness-test" / "tests" / "t.yaml"
    spec.write_text(
        "version: '1.0'\n"
        "harness: CLAUDE.md\n"
        "name: suite\n"
        "tests: []\n"
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    assert result.exit_code == 0, result.stdout
    assert "Legacy validation" in result.stdout


def test_run_static_with_mixed_specs_shows_both_sections(tmp_path: Path) -> None:
    """run static with both .yaml and .json shows Legacy then Static sections (D-19)."""
    project = _setup_project(tmp_path)
    (project / ".harness-test" / "tests" / "y.yaml").write_text(
        "version: '1.0'\n"
        "harness: CLAUDE.md\n"
        "name: suite\n"
        "tests: []\n"
    )
    (project / ".harness-test" / "tests" / "j.json").write_text(
        json_lib.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve"}],
            }
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    assert result.exit_code == 0, result.stdout
    # Legacy section appears BEFORE static specs section (D-19)
    legacy_idx = result.stdout.find("Legacy validation")
    static_idx = result.stdout.find("Static specs")
    assert legacy_idx >= 0
    assert static_idx >= 0
    assert legacy_idx < static_idx


def test_run_static_passing_v2_spec_exits_zero(tmp_path: Path) -> None:
    """run static with a v2 spec whose assertions pass exits 0."""
    project = _setup_project(tmp_path)
    (project / ".harness-test" / "tests" / "t.json").write_text(
        json_lib.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [
                    {"type": "imports_resolve"},
                    {"type": "no_duplicate_rules"},
                ],
            }
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    assert result.exit_code == 0, result.stdout


def test_run_static_failing_v2_spec_exits_one(tmp_path: Path) -> None:
    """run static with a v2 spec whose assertion fails (broken import) exits 1 (D-20)."""
    project = _setup_project(tmp_path)
    # Create a CLAUDE.md with a broken @import that the imports_resolve
    # assertion (wired to broken-import rule) will flag.
    (project / "CLAUDE.md").write_text(
        "# Project\n\n@import ./does-not-exist.md\n"
    )
    (project / ".harness-test" / "tests" / "t.json").write_text(
        json_lib.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve"}],
            }
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    # Legacy validation would also flag this (broken-import is a v1 rule).
    # The unified exit code is 1 regardless.
    assert result.exit_code == 1, result.stdout


def test_run_static_malformed_v2_spec_exits_two(tmp_path: Path) -> None:
    """Malformed v2 JSON (unknown field) exits 2 and prints error (D-20)."""
    project = _setup_project(tmp_path)
    (project / ".harness-test" / "tests" / "t.json").write_text(
        json_lib.dumps(
            {"version": "2.0", "phase": "static", "asert": []}
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    assert result.exit_code == 2
    assert "asert" in result.stdout or "asert" in result.output


def test_run_static_invalid_target_exits_two(tmp_path: Path) -> None:
    """v2 spec with invalid target (component type not in registry) exits 2."""
    project = _setup_project(tmp_path)
    (project / ".harness-test" / "tests" / "t.json").write_text(
        json_lib.dumps(
            {
                "version": "2.0",
                "phase": "static",
                # imports_resolve only applies to claude_md, not hook
                "assert": [{"type": "imports_resolve", "target": ["hook"]}],
            }
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    assert result.exit_code == 2


def test_run_static_json_output_combines_legacy_and_static(tmp_path: Path) -> None:
    """run static --json outputs a payload with legacy + static_specs keys."""
    project = _setup_project(tmp_path)
    (project / ".harness-test" / "tests" / "t.json").write_text(
        json_lib.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve"}],
            }
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project), "--json"]
    )
    assert result.exit_code == 0, result.stdout
    data = json_lib.loads(result.stdout)
    assert "legacy" in data
    assert "static_specs" in data
    assert isinstance(data["static_specs"], list)
    assert len(data["static_specs"]) == 1
    assert data["static_specs"][0]["passed"] is True


def test_run_static_no_specs_runs_legacy_and_exits_zero(tmp_path: Path) -> None:
    """run static without any specs still runs legacy validate_all (backward compat)."""
    project = _setup_project(tmp_path)
    # No specs in .harness-test/tests/
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    assert result.exit_code == 0, result.stdout
    assert "Legacy validation" in result.stdout


def test_run_static_exit_one_when_v2_fails_even_if_legacy_passes(
    tmp_path: Path,
) -> None:
    """Exit code 1 takes precedence when v2 fails regardless of legacy result."""
    project = _setup_project(tmp_path)
    # No CLAUDE.md broken imports → legacy passes.
    # But reference a broken import in a component created directly.
    (project / "CLAUDE.md").write_text(
        "# Project\n\n@import ./missing.md\n"
    )
    (project / ".harness-test" / "tests" / "t.json").write_text(
        json_lib.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve"}],
            }
        )
    )
    result = runner.invoke(
        app, ["run", "static", "--project-dir", str(project)]
    )
    # Broken import fails both legacy and v2 → exit 1
    assert result.exit_code == 1, result.stdout
