"""End-to-end CLI tests for `harness-test generate` command with mocked SDK."""

from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from harness_test.main import app

runner = CliRunner()


def _mk_project(tmp_path: Path) -> tuple[Path, Path]:
    project_root = tmp_path
    docs_root = project_root / "docs"
    docs_root.mkdir()
    (docs_root / "assertions.md").write_text("# assertions\n")
    (docs_root / "schema.json").write_text('{"title":"TestSpecV2"}')
    skill_dir = project_root / "skills" / "foo"
    skill_dir.mkdir(parents=True)
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text("---\nname: foo\ndescription: test\n---\n")
    return project_root, skill_file


def test_generate_help() -> None:
    result = runner.invoke(app, ["generate", "--help"])
    assert result.exit_code == 0
    assert "Generate a v2 JSON test spec" in result.stdout
    assert "--dry-run" in result.stdout
    assert "--output" in result.stdout
    assert "--force" in result.stdout


def test_generate_unknown_file_exits_2(tmp_path: Path) -> None:
    project_root, _ = _mk_project(tmp_path)
    unknown = project_root / "docs" / "notes.md"
    unknown.parent.mkdir(exist_ok=True)
    unknown.write_text("notes")
    with patch("harness_test.wizard.resolver.scan_project", return_value=[]):
        result = runner.invoke(
            app,
            [
                "generate",
                str(unknown),
                "--project-dir",
                str(project_root),
                "--dry-run",
            ],
        )
    assert result.exit_code == 2
    # Rich may wrap at console width — normalize whitespace for robust matching
    normalized = " ".join(result.stdout.split())
    assert "is not a recognized harness component" in normalized


def test_generate_agents_md_refusal_exits_2(tmp_path: Path) -> None:
    from harness_test.models.component import AgentsMdComponent
    project_root, _ = _mk_project(tmp_path)
    agents_md = project_root / "AGENTS.md"
    agents_md.write_text("# AGENTS")
    with patch(
        "harness_test.wizard.resolver.scan_project",
        return_value=[AgentsMdComponent(path=agents_md)],
    ):
        result = runner.invoke(
            app,
            [
                "generate",
                str(agents_md),
                "--project-dir",
                str(project_root),
                "--dry-run",
            ],
        )
    assert result.exit_code == 2
    assert "No static assertions currently apply to agents_md components" in result.stdout


@patch("harness_test.wizard.runner.call_agent_for_draft")
def test_generate_dry_run_prints_json(mock_agent, tmp_path: Path) -> None:
    from harness_test.models.component import SkillComponent
    project_root, skill_file = _mk_project(tmp_path)
    mock_agent.return_value = (
        '{"summary":"This is a skill.","spec":{"version":"2.0","phase":"static","assert":[{"type":"frontmatter_valid"}]}}',
        {"input_tokens": 100, "output_tokens": 50},
        0.001,
    )
    with patch(
        "harness_test.wizard.resolver.scan_project",
        return_value=[SkillComponent(path=skill_file, name="foo")],
    ):
        result = runner.invoke(
            app,
            [
                "generate",
                str(skill_file),
                "--project-dir",
                str(project_root),
                "--dry-run",
            ],
        )
    assert result.exit_code == 0
    assert '"assert"' in result.stdout
    assert '"assert_"' not in result.stdout
    assert '"version": "2.0"' in result.stdout


def test_generate_missing_docs_exits_2(tmp_path: Path) -> None:
    from harness_test.models.component import SkillComponent
    project_root = tmp_path
    # Deliberately DO NOT create docs/
    skill_file = project_root / "SKILL.md"
    skill_file.write_text("---\nname: x\n---\n")
    with patch(
        "harness_test.wizard.resolver.scan_project",
        return_value=[SkillComponent(path=skill_file, name="x")],
    ):
        result = runner.invoke(
            app,
            [
                "generate",
                str(skill_file),
                "--project-dir",
                str(project_root),
                "--dry-run",
            ],
        )
    assert result.exit_code == 2
    assert "assertions.md" in result.stdout or "docs" in result.stdout
