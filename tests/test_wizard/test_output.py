"""Tests for output path derivation, dry-run emit, write, and collision prompt."""

import io
from pathlib import Path
from unittest.mock import patch

from rich.console import Console

from harness_test.models.component import (
    ClaudeMdComponent,
    HookComponent,
    SkillComponent,
    SubagentComponent,
)
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.wizard.output import (
    derive_output_path,
    emit_dry_run,
    resolve_collision,
    write_spec_to_file,
)


def test_derives_skill_path(tmp_path: Path) -> None:
    skill = SkillComponent(path=tmp_path / "skills" / "foo" / "SKILL.md")
    result = derive_output_path(skill, project_root=tmp_path, override=None)
    assert result == (tmp_path / ".harness-test" / "tests" / "skill.json").resolve()


def test_derives_claude_md_special_case(tmp_path: Path) -> None:
    claude = ClaudeMdComponent(path=tmp_path / "CLAUDE.md")
    result = derive_output_path(claude, project_root=tmp_path, override=None)
    assert result == (tmp_path / ".harness-test" / "tests" / "claude_md.json").resolve()


def test_derives_subagent_path(tmp_path: Path) -> None:
    subagent = SubagentComponent(path=tmp_path / ".claude" / "agents" / "reviewer.md")
    result = derive_output_path(subagent, project_root=tmp_path, override=None)
    assert result == (tmp_path / ".harness-test" / "tests" / "reviewer.json").resolve()


def test_derives_hook_path(tmp_path: Path) -> None:
    hook = HookComponent(path=tmp_path / ".claude" / "hooks" / "pre_tool.py")
    result = derive_output_path(hook, project_root=tmp_path, override=None)
    assert result == (tmp_path / ".harness-test" / "tests" / "pre_tool.json").resolve()


def test_override_relative_resolved_against_project_root(tmp_path: Path) -> None:
    skill = SkillComponent(path=tmp_path / "skills" / "foo" / "SKILL.md")
    result = derive_output_path(
        skill, project_root=tmp_path, override=Path("custom/out.json")
    )
    assert result == (tmp_path / "custom" / "out.json").resolve()


def test_override_absolute_kept_asis(tmp_path: Path) -> None:
    skill = SkillComponent(path=tmp_path / "skills" / "foo" / "SKILL.md")
    abs_out = tmp_path / "abs" / "out.json"
    result = derive_output_path(skill, project_root=tmp_path, override=abs_out)
    assert result == abs_out


def test_emit_dry_run_uses_assert_alias(capsys) -> None:
    # Pitfall 1: JSON output must contain "assert", not "assert_"
    spec = TestSpecV2.model_validate({
        "version": "2.0",
        "phase": "static",
        "assert": [{"type": "frontmatter_valid"}],
    })
    emit_dry_run(spec)
    out = capsys.readouterr().out
    assert '"assert":' in out
    assert '"assert_"' not in out
    # Round-trip: output must re-validate
    parsed = TestSpecV2.model_validate_json(out)
    assert parsed.version == "2.0"


def test_write_spec_to_file_creates_parents(tmp_path: Path) -> None:
    spec = TestSpecV2.model_validate({
        "version": "2.0", "phase": "static", "assert": [],
    })
    out_path = tmp_path / "deep" / "nested" / "dir" / "spec.json"
    write_spec_to_file(spec, out_path)
    assert out_path.is_file()
    content = out_path.read_text(encoding="utf-8")
    assert content.endswith("\n")
    assert '"assert": []' in content
    assert '"assert_"' not in content
    # Round-trip validation
    parsed = TestSpecV2.model_validate_json(content)
    assert parsed.version == "2.0"


def test_collision_returns_overwrite_when_file_missing(tmp_path: Path) -> None:
    console = Console(file=io.StringIO(), force_terminal=False)
    missing = tmp_path / "does_not_exist.json"
    assert resolve_collision(missing, force=False, console=console) == "overwrite"


def test_collision_returns_overwrite_with_force(tmp_path: Path) -> None:
    console = Console(file=io.StringIO(), force_terminal=False)
    existing = tmp_path / "exists.json"
    existing.write_text("{}")
    assert resolve_collision(existing, force=True, console=console) == "overwrite"


def test_collision_prompts_without_force(tmp_path: Path) -> None:
    console = Console(file=io.StringIO(), force_terminal=False)
    existing = tmp_path / "exists.json"
    existing.write_text("{}")
    with patch("harness_test.wizard.output.Prompt.ask", return_value="abort"):
        result = resolve_collision(existing, force=False, console=console)
    assert result == "abort"


def test_collision_rename_choice(tmp_path: Path) -> None:
    console = Console(file=io.StringIO(), force_terminal=False)
    existing = tmp_path / "exists.json"
    existing.write_text("{}")
    with patch("harness_test.wizard.output.Prompt.ask", return_value="rename"):
        result = resolve_collision(existing, force=False, console=console)
    assert result == "rename"
