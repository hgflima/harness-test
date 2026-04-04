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
    """Test 3: Each assertion class accepts optional target=[...] (D-17, D-18).

    Target values must be valid component_type literals for the assertion's
    registry entry (enforced by Task 3 @field_validator("target")).
    """
    spec = TestSpecV2.model_validate(
        {
            "version": "2.0",
            "phase": "static",
            "assert": [
                {"type": "imports_resolve", "target": ["claude_md"]},
                {"type": "frontmatter_valid", "target": ["skill", "subagent"]},
            ],
        }
    )
    assert spec.assert_[0].target == ["claude_md"]
    assert spec.assert_[1].target == ["skill", "subagent"]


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


# ---------------------------------------------------------------------------
# Task 3 (04-01): target field validators (BRG-02, D-09/D-10/D-11/D-12)
# ---------------------------------------------------------------------------


def test_imports_resolve_target_none_validates() -> None:
    """D-09: target=None validates."""
    a = ImportsResolveAssertion(target=None)
    assert a.target is None


def test_imports_resolve_target_omitted_validates() -> None:
    """D-09: omitted target defaults to None and validates."""
    a = ImportsResolveAssertion()
    assert a.target is None


def test_imports_resolve_target_valid_subset_validates() -> None:
    """target=['claude_md'] is a subset of the registry entry for imports_resolve."""
    a = ImportsResolveAssertion(target=["claude_md"])
    assert a.target == ["claude_md"]


def test_imports_resolve_target_invalid_type_rejected() -> None:
    """D-10/D-11: target=['hook'] is outside registry for imports_resolve."""
    import pytest

    with pytest.raises(ValidationError) as exc_info:
        ImportsResolveAssertion(target=["hook"])
    msg = str(exc_info.value)
    assert "hook" in msg
    assert "imports_resolve" in msg


def test_imports_resolve_target_empty_list_rejected() -> None:
    """D-12: target=[] is rejected — must omit the field instead."""
    import pytest

    with pytest.raises(ValidationError) as exc_info:
        ImportsResolveAssertion(target=[])
    msg = str(exc_info.value).lower()
    assert "omit" in msg or "empty" in msg


def test_frontmatter_valid_target_skill_validates() -> None:
    a = FrontmatterValidAssertion(target=["skill"])
    assert a.target == ["skill"]


def test_frontmatter_valid_target_subagent_validates() -> None:
    a = FrontmatterValidAssertion(target=["subagent"])
    assert a.target == ["subagent"]


def test_frontmatter_valid_target_both_validates() -> None:
    a = FrontmatterValidAssertion(target=["skill", "subagent"])
    assert a.target == ["skill", "subagent"]


def test_frontmatter_valid_target_hook_rejected() -> None:
    import pytest

    with pytest.raises(ValidationError) as exc_info:
        FrontmatterValidAssertion(target=["hook"])
    msg = str(exc_info.value)
    assert "hook" in msg
    assert "frontmatter_valid" in msg


def test_frontmatter_valid_target_memory_rejected() -> None:
    """memory IS a valid component_type but NOT in frontmatter_valid's set."""
    import pytest

    with pytest.raises(ValidationError) as exc_info:
        FrontmatterValidAssertion(target=["memory"])
    msg = str(exc_info.value)
    assert "memory" in msg
    assert "frontmatter_valid" in msg


def test_scripts_exist_target_hook_validates() -> None:
    a = ScriptsExistAssertion(target=["hook"])
    assert a.target == ["hook"]


def test_scripts_executable_target_hook_validates() -> None:
    a = ScriptsExecutableAssertion(target=["hook"])
    assert a.target == ["hook"]


def test_events_recognized_target_hook_validates() -> None:
    a = EventsRecognizedAssertion(target=["hook"])
    assert a.target == ["hook"]


def test_no_duplicate_rules_target_claude_md_validates() -> None:
    a = NoDuplicateRulesAssertion(target=["claude_md"])
    assert a.target == ["claude_md"]


def test_no_duplicate_rules_target_skill_rejected() -> None:
    import pytest

    with pytest.raises(ValidationError) as exc_info:
        NoDuplicateRulesAssertion(target=["skill"])
    msg = str(exc_info.value)
    assert "skill" in msg
    assert "no_duplicate_rules" in msg


def test_target_error_mentions_invalid_value_and_allowed_set() -> None:
    """The ValidationError mentions the bad value and the allowed set."""
    import pytest

    with pytest.raises(ValidationError) as exc_info:
        ImportsResolveAssertion(target=["hook"])
    msg = str(exc_info.value)
    assert "hook" in msg
    assert "claude_md" in msg  # allowed set


def test_target_rejected_via_test_spec_v2_model_validate() -> None:
    """Invalid target rejected when routed through TestSpecV2.model_validate."""
    import pytest

    with pytest.raises(ValidationError):
        TestSpecV2.model_validate(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve", "target": ["hook"]}],
            }
        )


def test_empty_target_rejected_via_test_spec_v2_model_validate() -> None:
    import pytest

    with pytest.raises(ValidationError):
        TestSpecV2.model_validate(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve", "target": []}],
            }
        )


def test_target_error_flows_through_format_v2_errors(tmp_path) -> None:
    """Pydantic target error flows through Phase 3 format_v2_errors unchanged."""
    import pytest

    from harness_test.spec_loader_v2.errors import format_v2_errors

    try:
        TestSpecV2.model_validate(
            {
                "version": "2.0",
                "phase": "static",
                "assert": [{"type": "imports_resolve", "target": ["hook"]}],
            }
        )
    except ValidationError as e:
        output = format_v2_errors(e, tmp_path / "spec.json")
        # Discriminator tag "imports_resolve" stripped per Phase 3 format_loc
        assert "assert[0].target" in output
        assert "imports_resolve.target" not in output
    else:
        pytest.fail("Expected ValidationError")
