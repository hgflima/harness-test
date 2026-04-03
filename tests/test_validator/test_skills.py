"""Tests for SkillsValidator."""

from pathlib import Path

from harness_test.models.component import SkillComponent
from harness_test.models.validation import Severity
from harness_test.validator.skills import SkillsValidator


class TestSkillsValidator:
    """Tests for skill frontmatter validation."""

    def setup_method(self) -> None:
        self.validator = SkillsValidator()
        self.project_root = Path("/fake/project")

    def test_detects_missing_description(self) -> None:
        """Skill with no description produces a WARNING."""
        component = SkillComponent(
            path=Path("/fake/project/.claude/skills/lint/SKILL.md"),
            name="lint",
            description="",
            frontmatter={"name": "lint"},
        )
        findings = self.validator.check(component, [], self.project_root)
        desc_findings = [f for f in findings if f.rule_id == "skill-missing-description"]
        assert len(desc_findings) == 1
        assert desc_findings[0].severity == Severity.WARNING

    def test_detects_invalid_effort_value(self) -> None:
        """Skill with invalid effort value produces an ERROR."""
        component = SkillComponent(
            path=Path("/fake/project/.claude/skills/lint/SKILL.md"),
            name="lint",
            description="A linter skill",
            frontmatter={"name": "lint", "description": "A linter skill", "effort": "extreme"},
        )
        findings = self.validator.check(component, [], self.project_root)
        effort_findings = [f for f in findings if f.rule_id == "skill-invalid-effort"]
        assert len(effort_findings) == 1
        assert effort_findings[0].severity == Severity.ERROR

    def test_no_findings_for_valid_skill(self) -> None:
        """Valid skill with name and description produces no findings."""
        component = SkillComponent(
            path=Path("/fake/project/.claude/skills/lint/SKILL.md"),
            name="lint",
            description="A linter skill",
            frontmatter={"name": "lint", "description": "A linter skill"},
        )
        findings = self.validator.check(component, [], self.project_root)
        assert len(findings) == 0

    def test_parse_error_produces_error_finding(self) -> None:
        """Skill with parse_error produces an ERROR finding."""
        component = SkillComponent(
            path=Path("/fake/project/.claude/skills/broken/SKILL.md"),
            parse_error="Invalid YAML frontmatter",
        )
        findings = self.validator.check(component, [], self.project_root)
        assert len(findings) >= 1
        assert findings[0].severity == Severity.ERROR
        assert "Invalid YAML frontmatter" in findings[0].message
