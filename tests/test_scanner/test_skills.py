"""Tests for SkillsScanner."""

from pathlib import Path

import pytest

from harness_test.scanner.skills import SkillsScanner
from harness_test.models.component import SkillComponent, ExecutorType


@pytest.fixture
def scanner() -> SkillsScanner:
    return SkillsScanner()


class TestSkillsDiscovery:
    """Tests for skill file discovery."""

    def test_discovers_skill_md_files(self, scanner: SkillsScanner, sample_project: Path) -> None:
        """SkillsScanner.scan() discovers .claude/skills/*/SKILL.md."""
        results = scanner.scan(sample_project)
        assert len(results) >= 1
        assert all(isinstance(c, SkillComponent) for c in results)

    def test_returns_empty_for_no_skills_dir(self, scanner: SkillsScanner, empty_project: Path) -> None:
        """SkillsScanner.scan() returns empty list for project with no skills directory."""
        results = scanner.scan(empty_project)
        assert results == []


class TestSkillsParsing:
    """Tests for skill YAML frontmatter parsing."""

    def test_parses_frontmatter_fields(self, scanner: SkillsScanner, sample_project: Path) -> None:
        """SkillsScanner.scan() correctly parses YAML frontmatter fields."""
        results = scanner.scan(sample_project)
        skill = results[0]
        assert isinstance(skill, SkillComponent)
        assert skill.name == "example-skill"
        assert skill.description == "An example skill for testing"

    def test_stores_full_frontmatter_dict(self, scanner: SkillsScanner, sample_project: Path) -> None:
        """SkillsScanner.scan() stores full frontmatter as dict."""
        results = scanner.scan(sample_project)
        skill = results[0]
        assert isinstance(skill, SkillComponent)
        assert "name" in skill.frontmatter
        assert "description" in skill.frontmatter

    def test_detects_supporting_directories(self, scanner: SkillsScanner, tmp_path: Path) -> None:
        """SkillsScanner.scan() detects supporting directories."""
        skill_dir = tmp_path / ".claude" / "skills" / "my-skill"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("---\nname: my-skill\n---\n# Skill\n")
        (skill_dir / "workflows").mkdir()
        (skill_dir / "references").mkdir()

        results = scanner.scan(tmp_path)
        assert len(results) == 1
        assert results[0].has_supporting_files is True

    def test_no_supporting_directories(self, scanner: SkillsScanner, sample_project: Path) -> None:
        """SkillsScanner.scan() sets has_supporting_files=False when none exist."""
        results = scanner.scan(sample_project)
        skill = results[0]
        assert isinstance(skill, SkillComponent)
        assert skill.has_supporting_files is False

    def test_component_is_sdk_executor(self, scanner: SkillsScanner, sample_project: Path) -> None:
        """SkillComponent has executor set to SDK."""
        results = scanner.scan(sample_project)
        for c in results:
            assert c.executor == ExecutorType.SDK

    def test_handles_malformed_yaml_gracefully(self, scanner: SkillsScanner, tmp_path: Path) -> None:
        """SkillsScanner.scan() handles malformed YAML frontmatter (parse_error, no crash)."""
        skill_dir = tmp_path / ".claude" / "skills" / "bad-skill"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("---\nname: [\ninvalid: {unclosed\n---\n# Bad\n")

        results = scanner.scan(tmp_path)
        assert len(results) == 1
        assert results[0].parse_error is not None

    def test_defaults_name_to_directory(self, scanner: SkillsScanner, tmp_path: Path) -> None:
        """SkillsScanner.scan() defaults name to directory name if not in frontmatter."""
        skill_dir = tmp_path / ".claude" / "skills" / "my-cool-skill"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("---\ndescription: A skill\n---\n# Skill\n")

        results = scanner.scan(tmp_path)
        assert len(results) == 1
        assert results[0].name == "my-cool-skill"
