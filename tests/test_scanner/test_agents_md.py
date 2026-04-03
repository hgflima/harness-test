"""Tests for AgentsMdScanner."""

from pathlib import Path

import pytest

from harness_test.scanner.agents_md import AgentsMdScanner
from harness_test.models.component import AgentsMdComponent, ExecutorType


@pytest.fixture
def scanner() -> AgentsMdScanner:
    return AgentsMdScanner()


class TestAgentsMdDiscovery:
    """Tests for AGENTS.md discovery."""

    def test_discovers_agents_md(self, scanner: AgentsMdScanner, tmp_path: Path) -> None:
        """AgentsMdScanner.scan() discovers ./AGENTS.md."""
        agents_md = tmp_path / "AGENTS.md"
        agents_md.write_text("# Agents\n\n## Coding Standards\n\nFollow PEP 8.\n\n## Testing\n\nWrite tests.\n")

        results = scanner.scan(tmp_path)
        assert len(results) == 1
        assert isinstance(results[0], AgentsMdComponent)

    def test_returns_empty_when_no_agents_md(self, scanner: AgentsMdScanner, empty_project: Path) -> None:
        """AgentsMdScanner.scan() returns empty list when AGENTS.md does not exist."""
        results = scanner.scan(empty_project)
        assert results == []


class TestAgentsMdParsing:
    """Tests for AGENTS.md content extraction."""

    def test_extracts_sections(self, scanner: AgentsMdScanner, tmp_path: Path) -> None:
        """AgentsMdScanner.scan() extracts sections from AGENTS.md."""
        agents_md = tmp_path / "AGENTS.md"
        agents_md.write_text("# Agents\n\n## Coding Standards\n\nFollow PEP 8.\n\n## Testing\n\nWrite tests.\n")

        results = scanner.scan(tmp_path)
        component = results[0]
        assert "Agents" in component.sections
        assert "Coding Standards" in component.sections
        assert "Testing" in component.sections

    def test_component_is_cli_executor(self, scanner: AgentsMdScanner, tmp_path: Path) -> None:
        """AgentsMdComponent has executor set to CLI."""
        agents_md = tmp_path / "AGENTS.md"
        agents_md.write_text("# Agents\n")

        results = scanner.scan(tmp_path)
        assert results[0].executor == ExecutorType.CLI
