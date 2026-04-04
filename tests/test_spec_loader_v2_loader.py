"""Tests for v2 JSON spec loader.

Covers:
- Happy path: valid JSON -> TestSpecV2 (with various assertion types)
- D-06 version guard: JSON with version: "1.0" is rejected
- Malformed JSON (JSONDecodeError -> ValueError with line/col/path)
- Unknown field validation (with did-you-mean hints from format_v2_errors)
- Missing/invalid required fields
- Error messages start with spec path
"""

import json
from pathlib import Path

import pytest


def test_load_valid_v2_json_empty_assertions(tmp_path: Path):
    """Valid JSON with empty assert list returns a TestSpecV2."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "test.json"
    spec_path.write_text(
        json.dumps({"version": "2.0", "phase": "static", "description": "x", "assert": []})
    )
    spec = load_test_spec_v2(spec_path)
    assert spec.version == "2.0"
    assert spec.phase == "static"
    assert spec.description == "x"
    assert spec.assert_ == []


def test_load_valid_v2_json_with_imports_resolve(tmp_path: Path):
    """Valid JSON with one imports_resolve assertion returns properly-typed assertion."""
    from harness_test.models.test_spec_v2 import ImportsResolveAssertion
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "test.json"
    spec_path.write_text(
        json.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve"}],
            }
        )
    )
    spec = load_test_spec_v2(spec_path)
    assert len(spec.assert_) == 1
    assert isinstance(spec.assert_[0], ImportsResolveAssertion)
    assert spec.assert_[0].type == "imports_resolve"
    assert spec.assert_[0].target is None


def test_load_valid_v2_json_with_all_six_assertion_types(tmp_path: Path):
    """Valid JSON with all 6 assertion types loads with correct types."""
    from harness_test.models.test_spec_v2 import (
        EventsRecognizedAssertion,
        FrontmatterValidAssertion,
        ImportsResolveAssertion,
        NoDuplicateRulesAssertion,
        ScriptsExecutableAssertion,
        ScriptsExistAssertion,
    )
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "test.json"
    spec_path.write_text(
        json.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [
                    {"type": "imports_resolve"},
                    {"type": "no_duplicate_rules"},
                    {"type": "frontmatter_valid"},
                    {"type": "scripts_exist"},
                    {"type": "scripts_executable"},
                    {"type": "events_recognized"},
                ],
            }
        )
    )
    spec = load_test_spec_v2(spec_path)
    assert len(spec.assert_) == 6
    assert isinstance(spec.assert_[0], ImportsResolveAssertion)
    assert isinstance(spec.assert_[1], NoDuplicateRulesAssertion)
    assert isinstance(spec.assert_[2], FrontmatterValidAssertion)
    assert isinstance(spec.assert_[3], ScriptsExistAssertion)
    assert isinstance(spec.assert_[4], ScriptsExecutableAssertion)
    assert isinstance(spec.assert_[5], EventsRecognizedAssertion)


def test_load_v2_json_with_v1_version_rejected(tmp_path: Path):
    """JSON with version="1.0" raises ValueError with D-06 text."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "bad.json"
    spec_path.write_text(json.dumps({"version": "1.0", "phase": "static", "assert": []}))
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert 'JSON specs require version: "2.0"' in msg
    assert '"1.0"' in msg
    assert "v1 uses YAML" in msg


def test_load_v2_json_malformed_raises_with_line_col(tmp_path: Path):
    """Malformed JSON raises ValueError including path, line, col from JSONDecodeError."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "broken.json"
    # Missing closing brace
    spec_path.write_text('{"version": "2.0", "phase": "static", "assert": []')
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert str(spec_path) in msg
    # Line and column from JSONDecodeError
    assert ":1:" in msg or ":1\n" in msg or "line 1" in msg.lower() or "1:" in msg
    assert "JSON parse error" in msg


def test_load_v2_json_unknown_top_level_field_suggests_assert(tmp_path: Path):
    """Unknown field 'asert' at top-level raises ValueError with did-you-mean hint."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "typo.json"
    spec_path.write_text(json.dumps({"version": "2.0", "phase": "static", "asert": []}))
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert "asert" in msg
    assert "did you mean 'assert'?" in msg


def test_load_v2_json_unknown_nested_assertion_field_suggests_target(tmp_path: Path):
    """Unknown nested field 'taregt' raises ValueError with did-you-mean hint."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "nested_typo.json"
    spec_path.write_text(
        json.dumps(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve", "taregt": []}],
            }
        )
    )
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert "taregt" in msg
    assert "did you mean 'target'?" in msg


def test_load_v2_json_missing_version_field(tmp_path: Path):
    """Missing version field raises ValueError with 'version' in error path."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "noversion.json"
    spec_path.write_text(json.dumps({"phase": "static", "assert": []}))
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert "version" in msg


def test_load_v2_json_wrong_phase_value(tmp_path: Path):
    """phase="behavioral" raises ValueError with static expected and behavioral received."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "wrongphase.json"
    spec_path.write_text(
        json.dumps({"version": "2.0", "phase": "behavioral", "assert": []})
    )
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert "static" in msg
    assert "behavioral" in msg


def test_load_v2_json_empty_object(tmp_path: Path):
    """Empty JSON object {} raises ValueError listing at least version and phase as missing."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "empty.json"
    spec_path.write_text(json.dumps({}))
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert "version" in msg
    assert "phase" in msg


def test_load_v2_json_error_messages_include_spec_path(tmp_path: Path):
    """All error messages include the spec path string."""
    from harness_test.spec_loader_v2.loader import load_test_spec_v2

    spec_path = tmp_path / "anywhere.json"
    spec_path.write_text(
        json.dumps({"version": "2.0", "phase": "static", "asert": []})
    )
    with pytest.raises(ValueError) as excinfo:
        load_test_spec_v2(spec_path)
    msg = str(excinfo.value)
    assert str(spec_path) in msg
