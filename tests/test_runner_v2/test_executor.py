"""Behavior tests for run_static_spec and StaticRunResult / StaticAssertionResult.

Covers D-04 (zero findings == PASS), D-09 (target=None -> full registry set),
D-10 (target intersection with registry), D-13/D-14 (result model shapes).
Uses real component instances and the real validator layer — no mocks —
so that any drift between registry rule_ids and emitted Finding.rule_id
surfaces as a red test.
"""

from pathlib import Path

from harness_test.models.component import (
    ClaudeMdComponent,
    HookComponent,
    SkillComponent,
    SubagentComponent,
)
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.runner_v2 import (
    StaticAssertionResult,
    StaticRunResult,
    run_static_spec,
)


def _spec(assertions: list[dict]) -> TestSpecV2:
    return TestSpecV2.model_validate(
        {"version": "2.0", "phase": "static", "assert": assertions}
    )


def test_empty_spec_returns_empty_results(tmp_path: Path) -> None:
    """Test 1: empty assert list returns empty assertion_results and passed=True."""
    spec = _spec([])
    result = run_static_spec(spec, tmp_path / "t.json", [], tmp_path)
    assert isinstance(result, StaticRunResult)
    assert result.assertion_results == []
    assert result.passed is True
    assert result.duration_seconds >= 0.0


def test_imports_resolve_target_none_runs_against_claude_md(tmp_path: Path) -> None:
    """Test 2: target=None with imports_resolve produces one result with target=None."""
    claude_md = tmp_path / "CLAUDE.md"
    claude_md.write_text("# Project\n")
    component = ClaudeMdComponent(path=claude_md, imports=[])
    spec = _spec([{"type": "imports_resolve"}])
    result = run_static_spec(spec, tmp_path / "t.json", [component], tmp_path)

    assert len(result.assertion_results) == 1
    ar = result.assertion_results[0]
    assert isinstance(ar, StaticAssertionResult)
    assert ar.assertion_type == "imports_resolve"
    assert ar.target is None


def test_zero_matching_components_passes_trivially(tmp_path: Path) -> None:
    """Test 3: effective_types filters to empty -> components_checked=0, passed=True.

    Covers D-04 (no findings -> pass) and Pitfall 3 (components_checked=0 is
    surfaced honestly rather than hidden).
    """
    # Only a subagent, but imports_resolve targets claude_md
    subagent_path = tmp_path / "sub.md"
    subagent_path.write_text("---\nname: s\n---\n")
    component = SubagentComponent(
        path=subagent_path, name="s", description="d"
    )
    spec = _spec([{"type": "imports_resolve"}])
    result = run_static_spec(spec, tmp_path / "t.json", [component], tmp_path)

    assert len(result.assertion_results) == 1
    ar = result.assertion_results[0]
    assert ar.components_checked == 0
    assert ar.findings == []
    assert ar.passed is True


def test_skill_missing_description_fails_frontmatter_valid(tmp_path: Path) -> None:
    """Test 4: skill with empty description triggers skill-missing-description.

    frontmatter_valid registry maps to skill-missing-description, so this
    must fail.
    """
    skill_path = tmp_path / "SKILL.md"
    skill_path.write_text("---\nname: x\n---\n")
    skill = SkillComponent(path=skill_path, name="x", description="")
    spec = _spec([{"type": "frontmatter_valid"}])
    result = run_static_spec(spec, tmp_path / "t.json", [skill], tmp_path)

    assert len(result.assertion_results) == 1
    ar = result.assertion_results[0]
    assert ar.assertion_type == "frontmatter_valid"
    assert ar.passed is False
    assert ar.components_checked == 1
    assert len(ar.findings) >= 1
    assert any(f.rule_id == "skill-missing-description" for f in ar.findings)
    assert result.passed is False


def test_target_filters_out_non_matching_component_types(tmp_path: Path) -> None:
    """Test 5: target=['skill'] on frontmatter_valid excludes subagents.

    Even if a subagent would trigger subagent-missing-description, it's
    filtered out by target=['skill'] and never checked.
    """
    # skill with empty description (would fail)
    skill_path = tmp_path / "SKILL.md"
    skill_path.write_text("---\nname: x\n---\n")
    skill = SkillComponent(path=skill_path, name="x", description="")

    # subagent with empty description (also would fail, but filtered out)
    subagent_path = tmp_path / "sub.md"
    subagent_path.write_text("---\nname: s\n---\n")
    subagent = SubagentComponent(path=subagent_path, name="", description="")

    spec = _spec([{"type": "frontmatter_valid", "target": ["skill"]}])
    result = run_static_spec(
        spec, tmp_path / "t.json", [skill, subagent], tmp_path
    )

    ar = result.assertion_results[0]
    assert ar.target == ["skill"]
    assert ar.components_checked == 1  # only the skill, not the subagent
    # Any findings must be from skill component, never subagent rule_ids
    for f in ar.findings:
        assert f.component_type == "skill"
        assert not f.rule_id.startswith("subagent-")


def test_target_with_no_matching_components_passes(tmp_path: Path) -> None:
    """Test 6: target=['subagent'] with no subagents in list -> passed=True."""
    # Only a skill, but target restricts to subagents
    skill_path = tmp_path / "SKILL.md"
    skill_path.write_text("---\nname: x\n---\n")
    skill = SkillComponent(path=skill_path, name="x", description="")

    spec = _spec([{"type": "frontmatter_valid", "target": ["subagent"]}])
    result = run_static_spec(spec, tmp_path / "t.json", [skill], tmp_path)

    ar = result.assertion_results[0]
    assert ar.components_checked == 0
    assert ar.passed is True
    assert ar.findings == []


def test_effective_types_when_target_none(tmp_path: Path) -> None:
    """Test 7: target=None -> effective_types = registry.component_types.

    imports_resolve's registry entry is {claude_md}. With target=None and
    components of mixed types, only claude_md components are checked.
    """
    claude_md_path = tmp_path / "CLAUDE.md"
    claude_md_path.write_text("# X\n")
    claude_md = ClaudeMdComponent(path=claude_md_path, imports=[])

    skill_path = tmp_path / "SKILL.md"
    skill_path.write_text("---\nname: x\n---\n")
    skill = SkillComponent(path=skill_path, name="x", description="")

    spec = _spec([{"type": "imports_resolve"}])
    result = run_static_spec(
        spec, tmp_path / "t.json", [claude_md, skill], tmp_path
    )
    ar = result.assertion_results[0]
    # Only the claude_md component is checked — skill is filtered out by
    # the registry's component_types intersection.
    assert ar.components_checked == 1


def test_effective_types_intersection_with_target(tmp_path: Path) -> None:
    """Test 8: target=['skill'] intersects with registry {skill, subagent}.

    frontmatter_valid registry has {skill, subagent}. target=['skill']
    intersects to {skill}. A subagent component is not checked.
    """
    skill_path = tmp_path / "SKILL.md"
    skill_path.write_text("---\nname: x\n---\n")
    skill = SkillComponent(path=skill_path, name="x", description="valid")

    subagent_path = tmp_path / "sub.md"
    subagent_path.write_text("---\nname: s\n---\n")
    subagent = SubagentComponent(
        path=subagent_path, name="s", description="d"
    )

    spec = _spec([{"type": "frontmatter_valid", "target": ["skill"]}])
    result = run_static_spec(
        spec, tmp_path / "t.json", [skill, subagent], tmp_path
    )
    ar = result.assertion_results[0]
    assert ar.components_checked == 1  # only skill
    # Confirm PASS for this skill (description is non-empty)
    assert ar.passed is True


def test_run_result_passed_is_conjunction_of_assertion_results(
    tmp_path: Path,
) -> None:
    """Test 9: StaticRunResult.passed = True iff ALL assertion_results pass."""
    # Create a skill that FAILS frontmatter_valid (empty description)
    skill_path = tmp_path / "SKILL.md"
    skill_path.write_text("---\nname: x\n---\n")
    failing_skill = SkillComponent(path=skill_path, name="x", description="")

    # Create a claude_md with no imports (imports_resolve passes trivially)
    claude_md_path = tmp_path / "CLAUDE.md"
    claude_md_path.write_text("# X\n")
    passing_claude_md = ClaudeMdComponent(path=claude_md_path, imports=[])

    spec = _spec(
        [{"type": "imports_resolve"}, {"type": "frontmatter_valid"}]
    )
    result = run_static_spec(
        spec,
        tmp_path / "t.json",
        [passing_claude_md, failing_skill],
        tmp_path,
    )

    assert len(result.assertion_results) == 2
    # imports_resolve passes
    assert result.assertion_results[0].passed is True
    # frontmatter_valid fails
    assert result.assertion_results[1].passed is False
    # conjunction: any failure -> overall fail
    assert result.passed is False


def test_empty_assertion_list_yields_passed_true(tmp_path: Path) -> None:
    """Test 10: assertion_results=[] -> passed=True (all([]) is True)."""
    spec = _spec([])
    result = run_static_spec(spec, tmp_path / "t.json", [], tmp_path)
    assert result.passed is True
    assert result.assertion_results == []


def test_duration_seconds_non_negative(tmp_path: Path) -> None:
    """Test 11: StaticRunResult.duration_seconds is populated and >= 0.0."""
    spec = _spec([{"type": "imports_resolve"}])
    result = run_static_spec(spec, tmp_path / "t.json", [], tmp_path)
    assert isinstance(result.duration_seconds, float)
    assert result.duration_seconds >= 0.0


def test_spec_file_is_preserved_in_result(tmp_path: Path) -> None:
    """Test 12: StaticRunResult.spec_file equals the Path passed in."""
    spec_file = tmp_path / "my-test.json"
    spec = _spec([])
    result = run_static_spec(spec, spec_file, [], tmp_path)
    assert result.spec_file == spec_file


def test_result_models_are_pydantic_and_json_serializable(tmp_path: Path) -> None:
    """Test 13: StaticAssertionResult and StaticRunResult support model_dump JSON."""
    spec_file = tmp_path / "t.json"
    spec = _spec([{"type": "imports_resolve"}])
    result = run_static_spec(spec, spec_file, [], tmp_path)

    # Top-level: model_dump_json (JSON-safe round trip)
    dumped = result.model_dump_json()
    assert isinstance(dumped, str)
    assert "spec_file" in dumped
    assert "assertion_results" in dumped
    assert "duration_seconds" in dumped
    # assertion_result: model_dump(mode="json")
    ar_dict = result.assertion_results[0].model_dump(mode="json")
    assert ar_dict["assertion_type"] == "imports_resolve"
    assert ar_dict["target"] is None
    assert "findings" in ar_dict


def test_hook_missing_script_triggers_scripts_exist_failure(tmp_path: Path) -> None:
    """Extra coverage: scripts_exist assertion catches hook-missing-script."""
    hook = HookComponent(
        path=tmp_path / "settings.json",
        event_type="PreToolUse",
        handler_type="command",
        script_path=tmp_path / "does-not-exist.sh",
    )
    spec = _spec([{"type": "scripts_exist"}])
    result = run_static_spec(spec, tmp_path / "t.json", [hook], tmp_path)

    ar = result.assertion_results[0]
    assert ar.passed is False
    assert ar.components_checked == 1
    assert any(f.rule_id == "hook-missing-script" for f in ar.findings)
