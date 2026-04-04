"""Tests for run_rules_filtered helper (04-01 Task 2)."""

from pathlib import Path

from harness_test.models.component import (
    ClaudeMdComponent,
    HookComponent,
    SkillComponent,
)
from harness_test.validator import run_rules_filtered, validate_all


def test_empty_components_returns_empty(tmp_path: Path) -> None:
    """No components → no findings."""
    result = run_rules_filtered(
        components=[],
        rule_id_filter=frozenset({"broken-import"}),
        component_type_filter=frozenset({"claude_md"}),
        project_root=tmp_path,
    )
    assert result == []


def test_filters_out_wrong_component_type(tmp_path: Path) -> None:
    """Components whose type is not in component_type_filter are skipped entirely."""
    hook_path = tmp_path / "settings.json"
    hook_path.write_text('{"hooks": {}}')
    comp = HookComponent(
        path=hook_path,
        event_type="PreToolUse",
        handler_type="command",
        command="true",
    )
    # Filter asks for claude_md only; our hook component must be skipped
    result = run_rules_filtered(
        components=[comp],
        rule_id_filter=frozenset({"broken-import"}),
        component_type_filter=frozenset({"claude_md"}),
        project_root=tmp_path,
    )
    assert result == []


def test_returns_only_findings_matching_rule_id_filter(tmp_path: Path) -> None:
    """A skill missing description triggers skill-missing-description; filter keeps it."""
    skill_path = tmp_path / ".claude" / "skills" / "empty" / "SKILL.md"
    skill_path.parent.mkdir(parents=True)
    skill_path.write_text("---\nname: empty\n---\n")
    comp = SkillComponent(
        path=skill_path,
        name="empty",
        description="",  # triggers skill-missing-description
        frontmatter={"name": "empty"},
    )
    result = run_rules_filtered(
        components=[comp],
        rule_id_filter=frozenset({"skill-missing-description"}),
        component_type_filter=frozenset({"skill"}),
        project_root=tmp_path,
    )
    assert len(result) == 1
    assert result[0].rule_id == "skill-missing-description"


def test_excludes_findings_not_in_rule_id_filter(tmp_path: Path) -> None:
    """Same component, different filter — the finding must NOT be returned."""
    skill_path = tmp_path / ".claude" / "skills" / "empty" / "SKILL.md"
    skill_path.parent.mkdir(parents=True)
    skill_path.write_text("---\nname: empty\n---\n")
    comp = SkillComponent(
        path=skill_path,
        name="empty",
        description="",  # triggers skill-missing-description
        frontmatter={"name": "empty"},
    )
    # Filter is unrelated — finding should be filtered out
    result = run_rules_filtered(
        components=[comp],
        rule_id_filter=frozenset({"broken-import"}),
        component_type_filter=frozenset({"skill"}),
        project_root=tmp_path,
    )
    assert result == []


def test_validate_all_signature_unchanged(tmp_path: Path) -> None:
    """Regression: validate_all still returns ValidationResult with known fields."""
    result = validate_all(components=[], project_root=tmp_path)
    assert hasattr(result, "findings")
    assert hasattr(result, "components_checked")
    assert hasattr(result, "timestamp")
    assert result.components_checked == 0
    assert result.findings == []


def test_validate_all_behavior_unchanged(tmp_path: Path) -> None:
    """Regression: validate_all produces the same findings as before.

    A CLAUDE.md with an unresolvable import must yield a broken-import finding,
    exactly the behavior validate_all had before run_rules_filtered was added.
    """
    claude_md_path = tmp_path / "CLAUDE.md"
    claude_md_path.write_text("@missing-file.md\n")
    comp = ClaudeMdComponent(
        path=claude_md_path,
        sections=["Rules"],
        rules=["use type hints"],
        imports=["missing-file.md"],
    )
    result = validate_all(components=[comp], project_root=tmp_path)
    broken_imports = [f for f in result.findings if f.rule_id == "broken-import"]
    assert len(broken_imports) == 1
    assert result.components_checked == 1
