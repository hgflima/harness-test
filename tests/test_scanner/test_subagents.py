"""Tests for SubagentsScanner."""

from pathlib import Path

import pytest

from harness_test.scanner.subagents import SubagentsScanner
from harness_test.models.component import SubagentComponent, ExecutorType


@pytest.fixture
def scanner() -> SubagentsScanner:
    return SubagentsScanner()


class TestSubagentsDiscovery:
    """Tests for subagent file discovery."""

    def test_discovers_agent_md_files(self, scanner: SubagentsScanner, sample_project: Path) -> None:
        """SubagentsScanner.scan() discovers .claude/agents/*.md."""
        results = scanner.scan(sample_project)
        assert len(results) >= 1
        assert all(isinstance(c, SubagentComponent) for c in results)

    def test_returns_empty_for_no_agents_dir(self, scanner: SubagentsScanner, empty_project: Path) -> None:
        """SubagentsScanner.scan() returns empty list for project with no agents directory."""
        results = scanner.scan(empty_project)
        assert results == []


class TestSubagentsParsing:
    """Tests for subagent field extraction."""

    def test_extracts_name(self, scanner: SubagentsScanner, sample_project: Path) -> None:
        """SubagentsScanner.scan() extracts name from subagent frontmatter."""
        results = scanner.scan(sample_project)
        agent = results[0]
        assert agent.name == "reviewer"

    def test_extracts_description(self, scanner: SubagentsScanner, sample_project: Path) -> None:
        """SubagentsScanner.scan() extracts description from subagent frontmatter."""
        results = scanner.scan(sample_project)
        agent = results[0]
        assert agent.description == "Code review agent"

    def test_extracts_model(self, scanner: SubagentsScanner, sample_project: Path) -> None:
        """SubagentsScanner.scan() extracts model from subagent frontmatter."""
        results = scanner.scan(sample_project)
        agent = results[0]
        assert agent.model == "claude-sonnet-4-6"

    def test_extracts_tools_list(self, scanner: SubagentsScanner, sample_project: Path) -> None:
        """SubagentsScanner.scan() extracts tools list from subagent frontmatter."""
        results = scanner.scan(sample_project)
        agent = results[0]
        assert "Read" in agent.tools
        assert "Grep" in agent.tools

    def test_component_is_sdk_executor(self, scanner: SubagentsScanner, sample_project: Path) -> None:
        """SubagentComponent has executor set to SDK."""
        results = scanner.scan(sample_project)
        for c in results:
            assert c.executor == ExecutorType.SDK

    def test_handles_comma_separated_tools(self, scanner: SubagentsScanner, tmp_path: Path) -> None:
        """SubagentsScanner.scan() normalizes comma-separated tools to list."""
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)
        (agents_dir / "helper.md").write_text(
            "---\nname: helper\ndescription: Helper\ntools: Read, Grep, Bash\n---\n# Helper\n"
        )

        results = scanner.scan(tmp_path)
        assert len(results) == 1
        assert results[0].tools == ["Read", "Grep", "Bash"]

    def test_handles_malformed_frontmatter(self, scanner: SubagentsScanner, tmp_path: Path) -> None:
        """SubagentsScanner.scan() handles malformed frontmatter gracefully."""
        agents_dir = tmp_path / ".claude" / "agents"
        agents_dir.mkdir(parents=True)
        (agents_dir / "bad.md").write_text("---\nname: [\ninvalid: {unclosed\n---\n# Bad\n")

        results = scanner.scan(tmp_path)
        assert len(results) == 1
        assert results[0].parse_error is not None
