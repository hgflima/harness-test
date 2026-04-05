"""Tests for resolve_component() + agents_md/memory refusal + unknown-file error."""

from pathlib import Path
from unittest.mock import patch

import pytest

from harness_test.models.component import (
    AgentsMdComponent,
    ClaudeMdComponent,
    MemoryComponent,
    SkillComponent,
)
from harness_test.wizard.resolver import (
    WizardRefused,
    WizardUnknownFile,
    resolve_component,
)


@patch("harness_test.wizard.resolver.scan_project")
def test_resolves_skill_component(mock_scan, tmp_path: Path) -> None:
    skill_path = tmp_path / "skills" / "foo" / "SKILL.md"
    skill_path.parent.mkdir(parents=True)
    skill_path.write_text("---\nname: foo\n---\n")
    mock_scan.return_value = [
        SkillComponent(path=skill_path, name="foo", description="", frontmatter={}),
    ]
    result = resolve_component(target=skill_path, project_root=tmp_path)
    assert result.component_type == "skill"
    assert result.path == skill_path


@patch("harness_test.wizard.resolver.scan_project")
def test_resolves_claude_md(mock_scan, tmp_path: Path) -> None:
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("# CLAUDE.md")
    mock_scan.return_value = [ClaudeMdComponent(path=claude_md)]
    result = resolve_component(target=claude_md, project_root=tmp_path)
    assert result.component_type == "claude_md"


@patch("harness_test.wizard.resolver.scan_project")
def test_resolves_relative_path_via_resolve(mock_scan, tmp_path: Path) -> None:
    # Pitfall 4: relative path vs absolute path matching
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("# CLAUDE.md")
    mock_scan.return_value = [ClaudeMdComponent(path=claude_md)]
    # Pass as absolute (resolved) — both sides .resolve() to same value
    result = resolve_component(target=claude_md.resolve(), project_root=tmp_path)
    assert result.path == claude_md


@patch("harness_test.wizard.resolver.scan_project")
def test_refuses_agents_md(mock_scan, tmp_path: Path) -> None:
    agents_md = tmp_path / "AGENTS.md"
    agents_md.write_text("# AGENTS.md")
    mock_scan.return_value = [AgentsMdComponent(path=agents_md)]
    with pytest.raises(WizardRefused) as exc_info:
        resolve_component(target=agents_md, project_root=tmp_path)
    assert exc_info.value.component_type == "agents_md"
    assert exc_info.value.exit_code == 2
    assert "No static assertions currently apply to agents_md components" in str(exc_info.value)
    assert "Pass a CLAUDE.md, SKILL.md, hook script, or subagent file" in str(exc_info.value)


@patch("harness_test.wizard.resolver.scan_project")
def test_refuses_memory(mock_scan, tmp_path: Path) -> None:
    memory_dir = tmp_path / ".claude" / "projects" / "p" / "memory"
    memory_dir.mkdir(parents=True)
    mock_scan.return_value = [MemoryComponent(path=memory_dir, memory_files=[])]
    with pytest.raises(WizardRefused) as exc_info:
        resolve_component(target=memory_dir, project_root=tmp_path)
    assert exc_info.value.component_type == "memory"
    assert exc_info.value.exit_code == 2


@patch("harness_test.wizard.resolver.scan_project")
def test_unknown_file_raises_with_expected_message(mock_scan, tmp_path: Path) -> None:
    unknown = tmp_path / "docs" / "notes.md"
    unknown.parent.mkdir(parents=True)
    unknown.write_text("notes")
    mock_scan.return_value = []  # nothing matches
    with pytest.raises(WizardUnknownFile) as exc_info:
        resolve_component(target=unknown, project_root=tmp_path)
    assert exc_info.value.exit_code == 2
    assert f"File {unknown} is not a recognized harness component" in str(exc_info.value)
    assert (
        "Expected: CLAUDE.md, SKILL.md, hook script from settings.json, or .claude/agents/*.md"
        in str(exc_info.value)
    )
