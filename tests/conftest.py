"""Shared test fixtures for harness-test."""

from pathlib import Path

import pytest


@pytest.fixture
def sample_project(tmp_path: Path) -> Path:
    """Create a minimal harness project directory structure for testing."""
    # CLAUDE.md at project root
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text(
        "# Project Rules\n\n"
        "## Code Style\n\n"
        "- Always use type hints\n"
        "- Follow PEP 8\n\n"
        "@tools/lint.md\n"
    )

    # .claude directory structure
    claude_dir = tmp_path / ".claude"
    claude_dir.mkdir()

    # settings.json with a sample hook
    settings = claude_dir / "settings.json"
    settings.write_text(
        '{\n'
        '  "hooks": {\n'
        '    "PreToolUse": [\n'
        '      {\n'
        '        "matcher": "Bash",\n'
        '        "hooks": [\n'
        '          {\n'
        '            "type": "command",\n'
        '            "command": "echo pre-tool-check"\n'
        '          }\n'
        '        ]\n'
        '      }\n'
        '    ]\n'
        '  }\n'
        '}\n'
    )

    # Skills directory
    skills_dir = claude_dir / "skills" / "example"
    skills_dir.mkdir(parents=True)
    skill_md = skills_dir / "SKILL.md"
    skill_md.write_text(
        "---\n"
        "name: example-skill\n"
        "description: An example skill for testing\n"
        "---\n\n"
        "# Example Skill\n\n"
        "This skill demonstrates the format.\n"
    )

    # Agents directory
    agents_dir = claude_dir / "agents"
    agents_dir.mkdir()
    reviewer = agents_dir / "reviewer.md"
    reviewer.write_text(
        "---\n"
        "name: reviewer\n"
        "description: Code review agent\n"
        "model: claude-sonnet-4-6\n"
        "tools:\n"
        "  - Read\n"
        "  - Grep\n"
        "---\n\n"
        "You are a code reviewer. Review code for quality and correctness.\n"
    )

    return tmp_path


@pytest.fixture
def empty_project(tmp_path: Path) -> Path:
    """Create an empty project directory for testing."""
    return tmp_path
