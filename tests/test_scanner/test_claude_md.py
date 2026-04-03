"""Tests for ClaudeMdScanner."""

from pathlib import Path

import pytest

from harness_test.scanner.claude_md import ClaudeMdScanner
from harness_test.models.component import ClaudeMdComponent, ExecutorType


@pytest.fixture
def scanner() -> ClaudeMdScanner:
    return ClaudeMdScanner()


class TestClaudeMdDiscovery:
    """Tests for CLAUDE.md file discovery."""

    def test_discovers_root_claude_md(self, scanner: ClaudeMdScanner, sample_project: Path) -> None:
        """ClaudeMdScanner.scan() discovers ./CLAUDE.md."""
        results = scanner.scan(sample_project)
        paths = [str(c.path) for c in results]
        assert any("CLAUDE.md" in p and ".claude" not in p for p in paths)

    def test_discovers_dot_claude_claude_md(self, scanner: ClaudeMdScanner, tmp_path: Path) -> None:
        """ClaudeMdScanner.scan() discovers ./.claude/CLAUDE.md if it exists."""
        dot_claude = tmp_path / ".claude"
        dot_claude.mkdir()
        claude_md = dot_claude / "CLAUDE.md"
        claude_md.write_text("# Inner Rules\n\n- Rule A\n")

        results = scanner.scan(tmp_path)
        paths = [str(c.path) for c in results]
        assert any(".claude/CLAUDE.md" in p or ".claude\\CLAUDE.md" in p for p in paths)

    def test_returns_empty_for_no_claude_md(self, scanner: ClaudeMdScanner, empty_project: Path) -> None:
        """ClaudeMdScanner.scan() returns empty list for project with no CLAUDE.md."""
        results = scanner.scan(empty_project)
        assert results == []

    def test_discovers_rules_directory(self, scanner: ClaudeMdScanner, tmp_path: Path) -> None:
        """ClaudeMdScanner.scan() discovers .claude/rules/*.md files."""
        rules_dir = tmp_path / ".claude" / "rules"
        rules_dir.mkdir(parents=True)
        rule_file = rules_dir / "lint.md"
        rule_file.write_text("# Lint Rules\n\n- Use ruff\n")

        results = scanner.scan(tmp_path)
        assert any("rules" in str(c.path) for c in results)


class TestClaudeMdParsing:
    """Tests for CLAUDE.md content extraction."""

    def test_extracts_sections_from_headers(self, scanner: ClaudeMdScanner, sample_project: Path) -> None:
        """ClaudeMdScanner.scan() extracts sections (markdown headers)."""
        results = scanner.scan(sample_project)
        # sample_project CLAUDE.md has "# Project Rules" and "## Code Style"
        root_component = next(
            c for c in results
            if "CLAUDE.md" in str(c.path) and ".claude" not in str(c.path)
        )
        assert isinstance(root_component, ClaudeMdComponent)
        assert "Project Rules" in root_component.sections
        assert "Code Style" in root_component.sections

    def test_extracts_import_references(self, scanner: ClaudeMdScanner, sample_project: Path) -> None:
        """ClaudeMdScanner.scan() extracts @path import references."""
        results = scanner.scan(sample_project)
        root_component = next(
            c for c in results
            if "CLAUDE.md" in str(c.path) and ".claude" not in str(c.path)
        )
        assert isinstance(root_component, ClaudeMdComponent)
        assert "tools/lint.md" in root_component.imports

    def test_extracts_rules(self, scanner: ClaudeMdScanner, sample_project: Path) -> None:
        """ClaudeMdScanner.scan() extracts individual rules (bullet items)."""
        results = scanner.scan(sample_project)
        root_component = next(
            c for c in results
            if "CLAUDE.md" in str(c.path) and ".claude" not in str(c.path)
        )
        assert isinstance(root_component, ClaudeMdComponent)
        assert "Always use type hints" in root_component.rules
        assert "Follow PEP 8" in root_component.rules

    def test_component_is_sdk_executor(self, scanner: ClaudeMdScanner, sample_project: Path) -> None:
        """ClaudeMdComponent has executor set to SDK."""
        results = scanner.scan(sample_project)
        for c in results:
            assert isinstance(c, ClaudeMdComponent)
            assert c.executor == ExecutorType.SDK
