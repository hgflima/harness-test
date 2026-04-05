"""Tests for build_system_prompt() verbatim doc loading."""

from pathlib import Path

import pytest

from harness_test.wizard.prompt import WizardDocsMissing, build_system_prompt


def _make_docs(tmp_path: Path, assertions: str = "# assertions", schema: str = '{"a":1}') -> Path:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "assertions.md").write_text(assertions, encoding="utf-8")
    (docs / "schema.json").write_text(schema, encoding="utf-8")
    return docs


def test_includes_both_docs_verbatim(tmp_path: Path) -> None:
    docs = _make_docs(tmp_path, assertions="HELLO_ASSERTIONS", schema="SCHEMA_CONTENT")
    prompt = build_system_prompt(docs)
    assert "HELLO_ASSERTIONS" in prompt
    assert "SCHEMA_CONTENT" in prompt


def test_has_divider_labels(tmp_path: Path) -> None:
    docs = _make_docs(tmp_path)
    prompt = build_system_prompt(docs)
    assert "docs/assertions.md" in prompt
    assert "docs/schema.json" in prompt
    assert "============================================================" in prompt


def test_missing_assertions_raises(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "schema.json").write_text("{}")
    with pytest.raises(WizardDocsMissing) as exc_info:
        build_system_prompt(docs)
    assert exc_info.value.missing == "assertions.md"
    assert exc_info.value.exit_code == 2


def test_missing_schema_raises(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "assertions.md").write_text("x")
    with pytest.raises(WizardDocsMissing) as exc_info:
        build_system_prompt(docs)
    assert exc_info.value.missing == "schema.json"
    assert exc_info.value.exit_code == 2


def test_instructs_assert_not_assert_underscore(tmp_path: Path) -> None:
    # Pitfall 3: prompt must instruct the agent to emit "assert", not "assert_"
    docs = _make_docs(tmp_path)
    prompt = build_system_prompt(docs)
    assert '"assert"' in prompt
