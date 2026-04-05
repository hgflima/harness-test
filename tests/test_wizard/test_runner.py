"""Integration tests for generate_spec() orchestrator with mocked SDK."""

import io
from pathlib import Path
from unittest.mock import patch

import pytest
from rich.console import Console

from harness_test.models.component import SkillComponent
from harness_test.wizard.runner import generate_spec


def _console() -> tuple[Console, io.StringIO]:
    buf = io.StringIO()
    c = Console(file=buf, force_terminal=False, width=200)
    return c, buf


def _mk_project(tmp_path: Path) -> tuple[Path, Path, Path]:
    project_root = tmp_path
    docs_root = project_root / "docs"
    docs_root.mkdir()
    (docs_root / "assertions.md").write_text("# assertions\n")
    (docs_root / "schema.json").write_text('{"title": "TestSpecV2"}')
    skill_dir = project_root / "skills" / "foo"
    skill_dir.mkdir(parents=True)
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text("---\nname: foo\ndescription: test\n---\nBody.\n")
    return project_root, docs_root, skill_file


@pytest.mark.asyncio
@patch("harness_test.wizard.runner.call_agent_for_draft")
@patch("harness_test.wizard.resolver.scan_project")
async def test_dry_run_emits_json_to_stdout(
    mock_scan, mock_agent, tmp_path: Path, capsys
) -> None:
    project_root, docs_root, skill_file = _mk_project(tmp_path)
    mock_scan.return_value = [SkillComponent(path=skill_file, name="foo")]
    mock_agent.return_value = (
        '{"summary":"This is a skill.","spec":{"version":"2.0","phase":"static","assert":[{"type":"frontmatter_valid"}]}}',
        {"input_tokens": 100, "output_tokens": 50},
        0.001,
    )
    c, _ = _console()
    exit_code = await generate_spec(
        harness_file=skill_file,
        project_root=project_root,
        dry_run=True,
        force=False,
        output=None,
        docs_root=docs_root,
        console=c,
    )
    assert exit_code == 0
    out = capsys.readouterr().out
    assert '"assert"' in out
    assert '"assert_"' not in out
    assert '"version": "2.0"' in out


@pytest.mark.asyncio
@patch("harness_test.wizard.runner.call_agent_for_draft")
@patch("harness_test.wizard.resolver.scan_project")
@patch("harness_test.wizard.refine.Prompt.ask")
@patch("harness_test.wizard.runner.Confirm.ask")
async def test_write_path_happy(
    mock_confirm, mock_prompt, mock_scan, mock_agent, tmp_path: Path
) -> None:
    project_root, docs_root, skill_file = _mk_project(tmp_path)
    mock_scan.return_value = [SkillComponent(path=skill_file, name="foo")]
    mock_agent.return_value = (
        '{"summary":"This is a skill.","spec":{"version":"2.0","phase":"static","assert":[]}}',
        {"input_tokens": 50, "output_tokens": 20},
        0.0005,
    )
    mock_prompt.return_value = "1"  # accept at refine menu
    mock_confirm.return_value = True  # confirm write
    c, buf = _console()
    exit_code = await generate_spec(
        harness_file=skill_file,
        project_root=project_root,
        dry_run=False,
        force=False,
        output=None,
        docs_root=docs_root,
        console=c,
    )
    assert exit_code == 0
    out_file = project_root / ".harness-test" / "tests" / "skill.json"
    assert out_file.is_file()
    content = out_file.read_text()
    assert '"assert"' in content
    assert '"assert_"' not in content
    assert "Written:" in buf.getvalue()


@pytest.mark.asyncio
@patch("harness_test.wizard.resolver.scan_project")
async def test_refuses_agents_md(mock_scan, tmp_path: Path) -> None:
    from harness_test.models.component import AgentsMdComponent
    from harness_test.wizard.resolver import WizardRefused
    project_root, docs_root, _ = _mk_project(tmp_path)
    agents_md = project_root / "AGENTS.md"
    agents_md.write_text("# agents")
    mock_scan.return_value = [AgentsMdComponent(path=agents_md)]
    c, _ = _console()
    with pytest.raises(WizardRefused):
        await generate_spec(
            harness_file=agents_md,
            project_root=project_root,
            dry_run=True,
            force=False,
            output=None,
            docs_root=docs_root,
            console=c,
        )


@pytest.mark.asyncio
@patch("harness_test.wizard.resolver.scan_project")
async def test_unknown_file_raises(mock_scan, tmp_path: Path) -> None:
    from harness_test.wizard.resolver import WizardUnknownFile
    project_root, docs_root, _ = _mk_project(tmp_path)
    mock_scan.return_value = []
    unknown = project_root / "unknown.md"
    unknown.write_text("x")
    c, _ = _console()
    with pytest.raises(WizardUnknownFile):
        await generate_spec(
            harness_file=unknown,
            project_root=project_root,
            dry_run=True,
            force=False,
            output=None,
            docs_root=docs_root,
            console=c,
        )
