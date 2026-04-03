"""Integration tests for validate_all() orchestrator."""

from pathlib import Path

from harness_test.models.component import (
    ClaudeMdComponent,
    HookComponent,
    SkillComponent,
    SubagentComponent,
)
from harness_test.validator import validate_all
from harness_test.validator.rules import get_all_rules


class TestGetAllRules:
    """Tests for the rule registry."""

    def test_returns_all_registered_rules(self) -> None:
        """get_all_rules() returns all 5 registered validator instances."""
        rules = get_all_rules()
        assert len(rules) == 5
        rule_ids = {r.rule_id for r in rules}
        assert "claude-md-structure" in rule_ids
        assert "skill-frontmatter" in rule_ids
        assert "hook-validity" in rule_ids
        assert "subagent-config" in rule_ids
        assert "cross-references" in rule_ids


class TestValidateAll:
    """Tests for the validate_all() orchestrator."""

    def test_runs_all_rules_and_returns_result(self) -> None:
        """validate_all() runs all rules against all components."""
        components = [
            ClaudeMdComponent(
                path=Path("/fake/CLAUDE.md"),
                sections=["Style"],
                rules=["Use type hints", "Use type hints"],  # duplicate -> warning
            ),
            SkillComponent(
                path=Path("/fake/.claude/skills/test/SKILL.md"),
                name="test",
                description="Valid skill",
                frontmatter={"name": "test", "description": "Valid skill"},
            ),
        ]
        result = validate_all(components, Path("/fake"))
        assert result.components_checked == 2
        # Should have at least the duplicate rules warning
        assert result.warning_count >= 1

    def test_sets_components_checked(self) -> None:
        """validate_all() sets components_checked to correct count."""
        components = [
            ClaudeMdComponent(path=Path("/fake/CLAUDE.md"), sections=["A"], rules=["B"]),
            SkillComponent(
                path=Path("/fake/.claude/skills/x/SKILL.md"),
                name="x",
                description="X",
                frontmatter={"name": "x", "description": "X"},
            ),
            HookComponent(
                path=Path("/fake/.claude/settings.json"),
                event_type="PreToolUse",
                handler_type="command",
                command="echo test",
            ),
        ]
        result = validate_all(components, Path("/fake"))
        assert result.components_checked == 3

    def test_sets_timestamp(self) -> None:
        """validate_all() sets a non-empty timestamp."""
        components = [
            ClaudeMdComponent(path=Path("/fake/CLAUDE.md"), sections=["A"], rules=["B"]),
        ]
        result = validate_all(components, Path("/fake"))
        assert result.timestamp != ""
        assert len(result.timestamp) > 10  # ISO format is 20+ chars

    def test_empty_components_returns_clean_result(self) -> None:
        """validate_all() with no components returns zero findings."""
        result = validate_all([], Path("/fake"))
        assert result.components_checked == 0
        assert len(result.findings) == 0

    def test_subagent_missing_name_detected(self) -> None:
        """validate_all() detects subagent with missing name."""
        components = [
            SubagentComponent(
                path=Path("/fake/.claude/agents/broken.md"),
                name="",
                description="some agent",
            ),
        ]
        result = validate_all(components, Path("/fake"))
        assert result.error_count >= 1
