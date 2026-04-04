"""Tests for DSL v2 Pydantic models with strict validation.

Covers 13 behaviors enumerated in Plan 03-01 Task 1:
- Valid spec parsing, discriminated union dispatch, extra="forbid",
  literal fields (version/phase), missing-field detection, and alias.

These tests assert on the SPECIFIC Pydantic error type code
(``exc.errors()[0]["type"]``) so that a regression in strict validation
cannot hide behind a generic ``ValidationError``.
"""

from pydantic import ValidationError

from harness_test.models import (
    DISCRIMINATOR_TAGS,
    EventsRecognizedAssertion,
    FrontmatterValidAssertion,
    ImportsResolveAssertion,
    NoDuplicateRulesAssertion,
    STATIC_ASSERTION_BY_TAG,
    ScriptsExecutableAssertion,
    ScriptsExistAssertion,
    TestSpecV2,
)


# ---------------------------------------------------------------------------
# Happy paths
# ---------------------------------------------------------------------------


def test_valid_spec_parses_successfully() -> None:
    """Test 1: Valid TestSpecV2 with version, phase, empty assert list."""
    spec = TestSpecV2.model_validate(
        {"version": "2.0", "phase": "static", "assert": []}
    )
    assert spec.version == "2.0"
    assert spec.phase == "static"
    assert spec.assert_ == []


def test_spec_with_all_six_assertion_types_parses() -> None:
    """Test 2: Valid TestSpecV2 with all 6 assertion types parses (D-13)."""
    spec = TestSpecV2.model_validate(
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
    assert len(spec.assert_) == 6
    # Each parsed to the correct type (Test 13 verification below)
    assert isinstance(spec.assert_[0], ImportsResolveAssertion)
    assert isinstance(spec.assert_[1], NoDuplicateRulesAssertion)
    assert isinstance(spec.assert_[2], FrontmatterValidAssertion)
    assert isinstance(spec.assert_[3], ScriptsExistAssertion)
    assert isinstance(spec.assert_[4], ScriptsExecutableAssertion)
    assert isinstance(spec.assert_[5], EventsRecognizedAssertion)


def test_assertion_accepts_optional_target_list() -> None:
    """Test 3: Each assertion class accepts optional target=['hooks'] (D-17, D-18)."""
    spec = TestSpecV2.model_validate(
        {
            "version": "2.0",
            "phase": "static",
            "assert": [
                {"type": "imports_resolve", "target": ["hooks"]},
                {"type": "scripts_exist", "target": ["hooks", "subagents"]},
            ],
        }
    )
    assert spec.assert_[0].target == ["hooks"]
    assert spec.assert_[1].target == ["hooks", "subagents"]


def test_assertion_target_defaults_to_none() -> None:
    """Target is optional and defaults to None when omitted."""
    a = ImportsResolveAssertion.model_validate({"type": "imports_resolve"})
    assert a.target is None


# ---------------------------------------------------------------------------
# extra="forbid" enforcement (VAL-01)
# ---------------------------------------------------------------------------


def test_unknown_top_level_field_rejected() -> None:
    """Test 4: TestSpecV2 with unknown top-level 'asert' field raises
    ValidationError type='extra_forbidden' (VAL-01)."""
    try:
        TestSpecV2.model_validate(
            {"version": "2.0", "phase": "static", "asert": []}
        )
    except ValidationError as exc:
        errors = exc.errors()
        # Find the extra_forbidden error on "asert"
        matches = [
            e
            for e in errors
            if e["type"] == "extra_forbidden" and e["loc"][-1] == "asert"
        ]
        assert matches, (
            f"Expected extra_forbidden error on 'asert'; got {errors!r}"
        )
    else:
        raise AssertionError("ValidationError not raised")


def test_unknown_nested_assertion_field_rejected() -> None:
    """Test 5: Assertion with unknown nested field raises extra_forbidden
    (proves extra='forbid' cascades to union members per Pitfall 1)."""
    try:
        TestSpecV2.model_validate(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve", "taregt": []}],
            }
        )
    except ValidationError as exc:
        errors = exc.errors()
        matches = [
            e
            for e in errors
            if e["type"] == "extra_forbidden" and e["loc"][-1] == "taregt"
        ]
        assert matches, (
            f"Expected extra_forbidden error on 'taregt'; got {errors!r}"
        )
    else:
        raise AssertionError("ValidationError not raised")


# ---------------------------------------------------------------------------
# Literal field enforcement (version, phase)
# ---------------------------------------------------------------------------


def test_wrong_version_rejected() -> None:
    """Test 6: TestSpecV2 with version='1.0' raises literal_error (Pitfall 6)."""
    try:
        TestSpecV2.model_validate(
            {"version": "1.0", "phase": "static", "assert": []}
        )
    except ValidationError as exc:
        errors = exc.errors()
        matches = [
            e
            for e in errors
            if e["type"] == "literal_error" and e["loc"][-1] == "version"
        ]
        assert matches, (
            f"Expected literal_error on 'version'; got {errors!r}"
        )
    else:
        raise AssertionError("ValidationError not raised")


def test_wrong_phase_rejected() -> None:
    """Test 7: TestSpecV2 with phase='behavioral' raises literal_error (D-14)."""
    try:
        TestSpecV2.model_validate(
            {"version": "2.0", "phase": "behavioral", "assert": []}
        )
    except ValidationError as exc:
        errors = exc.errors()
        matches = [
            e
            for e in errors
            if e["type"] == "literal_error" and e["loc"][-1] == "phase"
        ]
        assert matches, f"Expected literal_error on 'phase'; got {errors!r}"
    else:
        raise AssertionError("ValidationError not raised")


# ---------------------------------------------------------------------------
# Required fields
# ---------------------------------------------------------------------------


def test_missing_version_field_rejected() -> None:
    """Test 8: TestSpecV2 with missing version raises type='missing' (D-08)."""
    try:
        TestSpecV2.model_validate({"phase": "static", "assert": []})
    except ValidationError as exc:
        errors = exc.errors()
        matches = [
            e for e in errors if e["type"] == "missing" and "version" in e["loc"]
        ]
        assert matches, f"Expected missing error on 'version'; got {errors!r}"
    else:
        raise AssertionError("ValidationError not raised")


def test_missing_phase_field_rejected() -> None:
    """Test 9: TestSpecV2 with missing phase raises type='missing'."""
    try:
        TestSpecV2.model_validate({"version": "2.0", "assert": []})
    except ValidationError as exc:
        errors = exc.errors()
        matches = [
            e for e in errors if e["type"] == "missing" and "phase" in e["loc"]
        ]
        assert matches, f"Expected missing error on 'phase'; got {errors!r}"
    else:
        raise AssertionError("ValidationError not raised")


# ---------------------------------------------------------------------------
# Discriminated union dispatch
# ---------------------------------------------------------------------------


def test_unknown_assertion_type_rejected() -> None:
    """Test 10: Assertion with unknown type raises union discriminator error."""
    try:
        TestSpecV2.model_validate(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "import_resolve"}],  # typo
            }
        )
    except ValidationError as exc:
        errors = exc.errors()
        # Pydantic emits 'union_tag_invalid' for bad discriminator value
        union_errors = [
            e for e in errors if e["type"].startswith("union_tag")
        ]
        assert union_errors, (
            f"Expected union_tag error on bad discriminator; got {errors!r}"
        )
    else:
        raise AssertionError("ValidationError not raised")


# ---------------------------------------------------------------------------
# Alias support (populate_by_name=True)
# ---------------------------------------------------------------------------


def test_assert_alias_accessible_as_assert_field() -> None:
    """Test 11: 'assert' alias maps to assert_ attribute."""
    spec = TestSpecV2.model_validate(
        {"version": "2.0", "phase": "static", "assert": []}
    )
    # attribute access uses the Python name (assert_)
    assert spec.assert_ == []


def test_populate_by_name_accepts_assert_underscore() -> None:
    """Test 12: populate_by_name=True lets assert_ be used as the input key."""
    spec = TestSpecV2.model_validate(
        {"version": "2.0", "phase": "static", "assert_": []}
    )
    assert spec.assert_ == []


# ---------------------------------------------------------------------------
# Discriminator retains class identity
# ---------------------------------------------------------------------------


def test_parsed_assertion_retains_concrete_class() -> None:
    """Test 13: Parsed assertion retains concrete class via discriminator."""
    spec = TestSpecV2.model_validate(
        {
            "version": "2.0",
            "phase": "static",
            "assert": [{"type": "frontmatter_valid"}],
        }
    )
    assert isinstance(spec.assert_[0], FrontmatterValidAssertion)
    assert spec.assert_[0].type == "frontmatter_valid"


# ---------------------------------------------------------------------------
# Module-level exports sanity
# ---------------------------------------------------------------------------


def test_discriminator_tags_has_six_entries() -> None:
    """DISCRIMINATOR_TAGS frozenset has exactly the six static assertion names."""
    assert len(DISCRIMINATOR_TAGS) == 6
    assert DISCRIMINATOR_TAGS == frozenset(
        [
            "imports_resolve",
            "no_duplicate_rules",
            "frontmatter_valid",
            "scripts_exist",
            "scripts_executable",
            "events_recognized",
        ]
    )


def test_static_assertion_by_tag_maps_to_classes() -> None:
    """STATIC_ASSERTION_BY_TAG maps each tag to its concrete class."""
    assert STATIC_ASSERTION_BY_TAG["imports_resolve"] is ImportsResolveAssertion
    assert (
        STATIC_ASSERTION_BY_TAG["no_duplicate_rules"] is NoDuplicateRulesAssertion
    )
    assert (
        STATIC_ASSERTION_BY_TAG["frontmatter_valid"] is FrontmatterValidAssertion
    )
    assert STATIC_ASSERTION_BY_TAG["scripts_exist"] is ScriptsExistAssertion
    assert (
        STATIC_ASSERTION_BY_TAG["scripts_executable"]
        is ScriptsExecutableAssertion
    )
    assert (
        STATIC_ASSERTION_BY_TAG["events_recognized"] is EventsRecognizedAssertion
    )
