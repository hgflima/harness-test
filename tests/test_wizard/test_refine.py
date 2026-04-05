"""Tests for refine loop UI rendering and helpers."""

import io
from pathlib import Path
from unittest.mock import patch

import pytest
from rich.console import Console

from harness_test.models.component import SkillComponent
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.wizard.refine import (
    EditorFailure,
    build_initial_user_message,
    build_refine_user_message,
    edit_in_editor,
    render_cost_line,
    render_draft,
    render_final_cost_summary,
    render_refine_menu,
)
from harness_test.wizard.session import GenerateSession


def _console() -> tuple[Console, io.StringIO]:
    buf = io.StringIO()
    c = Console(file=buf, force_terminal=False, width=200)
    return c, buf


def _make_spec(n_asserts: int = 1) -> TestSpecV2:
    asserts = [{"type": "frontmatter_valid"} for _ in range(n_asserts)]
    return TestSpecV2.model_validate(
        {"version": "2.0", "phase": "static", "assert": asserts}
    )


def test_render_refine_menu_has_exact_items() -> None:
    c, buf = _console()
    render_refine_menu(c)
    output = buf.getvalue()
    assert "Refine:" in output
    assert "1) Accept" in output
    assert "2) Remove an assertion" in output
    assert "3) Add target filter" in output
    assert "4) Regenerate with a hint" in output
    assert "5) Edit in $EDITOR" in output


def test_render_cost_line_format() -> None:
    c, buf = _console()
    render_cost_line(tokens=1234, cost=0.0156, console=c)
    output = buf.getvalue()
    assert "Tokens: 1,234" in output
    assert "Cost: $0.0156" in output
    assert "|" in output


def test_render_final_cost_summary() -> None:
    c, buf = _console()
    s = GenerateSession(total_tokens=5000, total_cost=0.0234, turns=3)
    render_final_cost_summary(s, c)
    output = buf.getvalue()
    assert "Tokens: 5,000" in output
    assert "Cost: $0.0234" in output
    assert "Turns: 3" in output


def test_render_draft_has_assert_alias() -> None:
    c, buf = _console()
    render_draft(_make_spec(1), c)
    output = buf.getvalue()
    # Must show "assert" via by_alias=True serialization (Pitfall 1)
    assert '"assert"' in output
    assert '"assert_"' not in output
    assert "Draft:" in output


def test_build_initial_user_message_includes_metadata(tmp_path: Path) -> None:
    skill = SkillComponent(path=tmp_path / "SKILL.md", name="foo")
    msg = build_initial_user_message(skill, content="some content")
    assert "component_type: skill" in msg
    assert "some content" in msg
    assert str(skill.path) in msg


def test_build_refine_user_message_includes_hint_and_previous(tmp_path: Path) -> None:
    skill = SkillComponent(path=tmp_path / "SKILL.md")
    spec = _make_spec(1)
    msg = build_refine_user_message(spec, skill, hint="narrow to skill only")
    assert "narrow to skill only" in msg
    assert '"assert"' in msg
    assert '"assert_"' not in msg
    assert "previous draft" in msg.lower()


def test_editor_failure_when_no_editor_no_vi(monkeypatch) -> None:
    monkeypatch.delenv("EDITOR", raising=False)
    monkeypatch.delenv("VISUAL", raising=False)
    with patch("harness_test.wizard.refine.shutil.which", return_value=None):
        with pytest.raises(EditorFailure):
            edit_in_editor(_make_spec(1), editor=None)


def test_editor_subprocess_nonzero_keeps_original(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("EDITOR", "false")  # 'false' exits 1

    class FakeRun:
        returncode = 1

    with patch("harness_test.wizard.refine.subprocess.run", return_value=FakeRun()):
        original = _make_spec(1)
        result = edit_in_editor(original, editor="false")
    # Nonzero editor exit → original returned unchanged
    assert len(result.assert_) == 1
