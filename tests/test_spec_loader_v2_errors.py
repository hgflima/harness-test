"""Tests for v2 Rich-themed validation error formatter.

Covers 13 behaviors enumerated in Plan 03-01 Task 2:
- format_loc strips discriminator tags (Pattern 4)
- suggest_field honors difflib cutoff (D-11, Pitfall 7)
- format_v2_errors produces ruff-style output with did-you-mean (D-09, D-12, VAL-03)
- NO_COLOR env var suppresses ANSI codes (D-10)
- User input containing Rich markup chars is escaped (Pitfall 4)
"""

from pathlib import Path

import pytest

from harness_test.models import TestSpecV2
from harness_test.spec_loader_v2.errors import (
    format_loc,
    format_v2_errors,
    suggest_field,
)


# ---------------------------------------------------------------------------
# format_loc: discriminator tag stripping (Pattern 4)
# ---------------------------------------------------------------------------


def test_format_loc_strips_discriminator_tag() -> None:
    """Test 1: discriminator tag stripped from loc path."""
    result = format_loc(("assert", 0, "imports_resolve", "taregt"))
    assert result == "assert[0].taregt"


def test_format_loc_returns_single_field_name() -> None:
    """Test 2: simple single-segment loc returns the field name."""
    assert format_loc(("asert",)) == "asert"


def test_format_loc_preserves_type_field() -> None:
    """Test 3: 'type' field NOT treated as discriminator tag — kept in path."""
    assert format_loc(("assert", 0, "type")) == "assert[0].type"


def test_format_loc_empty_returns_root() -> None:
    """Test 4: empty loc tuple returns '<root>'."""
    assert format_loc(()) == "<root>"


# ---------------------------------------------------------------------------
# suggest_field: difflib-backed did-you-mean (D-11, Pitfall 7)
# ---------------------------------------------------------------------------


def test_suggest_field_finds_close_match_asert() -> None:
    """Test 5: typo 'asert' matches 'assert'."""
    result = suggest_field(
        "asert", ["version", "phase", "description", "assert"]
    )
    assert result == "assert"


def test_suggest_field_finds_close_match_taregt() -> None:
    """Test 6: typo 'taregt' matches 'target'."""
    assert suggest_field("taregt", ["type", "target"]) == "target"


def test_suggest_field_returns_none_on_no_match() -> None:
    """Test 7: unrelated input yields None (below 0.6 cutoff)."""
    assert suggest_field("xyz", ["version", "phase"]) is None


# ---------------------------------------------------------------------------
# format_v2_errors: end-to-end output shape
# ---------------------------------------------------------------------------


def _assert_extra_forbidden_error() -> Exception:
    """Helper: build a ValidationError with an extra_forbidden + did-you-mean."""
    try:
        TestSpecV2.model_validate(
            {"version": "2.0", "phase": "static", "asert": []}
        )
    except Exception as exc:  # noqa: BLE001 — we need the raw ValidationError
        return exc
    raise AssertionError("validation did not fail")


def test_format_v2_errors_contains_did_you_mean_for_unknown_field(
    tmp_path: Path,
) -> None:
    """Test 8: extra_forbidden produces did-you-mean hint (VAL-03)."""
    spec_path = tmp_path / "spec.json"
    exc = _assert_extra_forbidden_error()
    out = format_v2_errors(exc, spec_path)  # type: ignore[arg-type]
    assert "asert" in out
    assert "did you mean" in out
    assert "'assert'" in out  # the suggestion itself


def test_format_v2_errors_reports_literal_error_for_version(
    tmp_path: Path,
) -> None:
    """Test 9: literal_error on version shows expected + received."""
    spec_path = tmp_path / "spec.json"
    try:
        TestSpecV2.model_validate(
            {"version": "1.0", "phase": "static", "assert": []}
        )
    except Exception as exc:  # noqa: BLE001
        out = format_v2_errors(exc, spec_path)  # type: ignore[arg-type]
    else:
        raise AssertionError("validation did not fail")
    assert "version" in out
    assert "'2.0'" in out  # expected literal value
    assert "1.0" in out  # received value


def test_format_v2_errors_reports_missing_required_field(
    tmp_path: Path,
) -> None:
    """Test 10: missing required field shows field path 'version'."""
    spec_path = tmp_path / "spec.json"
    try:
        TestSpecV2.model_validate({"phase": "static", "assert": []})
    except Exception as exc:  # noqa: BLE001
        out = format_v2_errors(exc, spec_path)  # type: ignore[arg-type]
    else:
        raise AssertionError("validation did not fail")
    assert "version" in out
    assert "field required" in out.lower() or "missing" in out.lower()


def test_format_v2_errors_includes_spec_path_prefix(tmp_path: Path) -> None:
    """Test 11: output contains the spec path."""
    spec_path = tmp_path / "my-test.json"
    exc = _assert_extra_forbidden_error()
    out = format_v2_errors(exc, spec_path)  # type: ignore[arg-type]
    assert str(spec_path) in out


def test_format_v2_errors_respects_no_color_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test 12: NO_COLOR=1 strips ANSI escape codes (D-10 via Rich autodetect)."""
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("TERM", "dumb")
    spec_path = tmp_path / "spec.json"
    exc = _assert_extra_forbidden_error()
    out = format_v2_errors(exc, spec_path)  # type: ignore[arg-type]
    assert "\x1b[" not in out


def test_format_v2_errors_escapes_bracket_chars_in_input(
    tmp_path: Path,
) -> None:
    """Test 13: user input with [ brackets does not break Rich markup (Pitfall 4)."""
    spec_path = tmp_path / "spec.json"
    # Pass a value that, if not escaped, Rich would try to interpret as markup
    # Force a literal_error on version, where the received value has brackets
    try:
        TestSpecV2.model_validate(
            {
                "version": "[1,2,3]",
                "phase": "static",
                "assert": [],
            }
        )
    except Exception as exc:  # noqa: BLE001
        # Must NOT raise; Rich should not interpret markup here
        out = format_v2_errors(exc, spec_path)  # type: ignore[arg-type]
    else:
        raise AssertionError("validation did not fail")
    # Output should contain the raw bracketed string (escaped form)
    # Rich escapes [1,2,3] by doubling brackets in markup stream and then
    # rendering them back to literal '[1,2,3]' in the captured output.
    assert "[1,2,3]" in out or "\\[1,2,3]" in out
