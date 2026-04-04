"""Pydantic v2 models for DSL v2 JSON test specifications.

Defines strict-validation models for v2 specs with:
- Literal["2.0"] version and Literal["static"] phase (D-08, D-14)
- Discriminated union on 'type' for six static assertions (D-13, D-16)
- extra="forbid" on every model for VAL-01 strict validation
- target: list[str] | None on every assertion for BRG-02 (D-17)

v1 models in test_spec.py remain UNTOUCHED per D-15.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from harness_test.runner_v2.registry import ASSERTION_REGISTRY


# ---------------------------------------------------------------------------
# Static assertion classes (discriminated on "type" per D-16)
# Each class has its own ConfigDict(extra="forbid") per Pitfall 1.
# ---------------------------------------------------------------------------


class ImportsResolveAssertion(BaseModel):
    """Assert that all @file references resolve to existing files."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["imports_resolve"] = "imports_resolve"
    target: list[str] | None = None

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError(
                "target must not be empty — omit the field instead "
                "to mean 'all applicable'"
            )
        assertion_tag = cls.model_fields["type"].default
        allowed = ASSERTION_REGISTRY[assertion_tag].component_types
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(
                f"target values {invalid!r} not valid for "
                f"'{assertion_tag}'. Allowed: {sorted(allowed)}"
            )
        return v


class NoDuplicateRulesAssertion(BaseModel):
    """Assert that no duplicate rule IDs exist across components."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["no_duplicate_rules"] = "no_duplicate_rules"
    target: list[str] | None = None

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError(
                "target must not be empty — omit the field instead "
                "to mean 'all applicable'"
            )
        assertion_tag = cls.model_fields["type"].default
        allowed = ASSERTION_REGISTRY[assertion_tag].component_types
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(
                f"target values {invalid!r} not valid for "
                f"'{assertion_tag}'. Allowed: {sorted(allowed)}"
            )
        return v


class FrontmatterValidAssertion(BaseModel):
    """Assert that frontmatter parses and validates for all components."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["frontmatter_valid"] = "frontmatter_valid"
    target: list[str] | None = None

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError(
                "target must not be empty — omit the field instead "
                "to mean 'all applicable'"
            )
        assertion_tag = cls.model_fields["type"].default
        allowed = ASSERTION_REGISTRY[assertion_tag].component_types
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(
                f"target values {invalid!r} not valid for "
                f"'{assertion_tag}'. Allowed: {sorted(allowed)}"
            )
        return v


class ScriptsExistAssertion(BaseModel):
    """Assert that all script references point to existing files."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["scripts_exist"] = "scripts_exist"
    target: list[str] | None = None

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError(
                "target must not be empty — omit the field instead "
                "to mean 'all applicable'"
            )
        assertion_tag = cls.model_fields["type"].default
        allowed = ASSERTION_REGISTRY[assertion_tag].component_types
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(
                f"target values {invalid!r} not valid for "
                f"'{assertion_tag}'. Allowed: {sorted(allowed)}"
            )
        return v


class ScriptsExecutableAssertion(BaseModel):
    """Assert that all script references are executable."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["scripts_executable"] = "scripts_executable"
    target: list[str] | None = None

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError(
                "target must not be empty — omit the field instead "
                "to mean 'all applicable'"
            )
        assertion_tag = cls.model_fields["type"].default
        allowed = ASSERTION_REGISTRY[assertion_tag].component_types
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(
                f"target values {invalid!r} not valid for "
                f"'{assertion_tag}'. Allowed: {sorted(allowed)}"
            )
        return v


class EventsRecognizedAssertion(BaseModel):
    """Assert that all hook events are recognized Claude Code event names."""

    model_config = ConfigDict(extra="forbid")
    type: Literal["events_recognized"] = "events_recognized"
    target: list[str] | None = None

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError(
                "target must not be empty — omit the field instead "
                "to mean 'all applicable'"
            )
        assertion_tag = cls.model_fields["type"].default
        allowed = ASSERTION_REGISTRY[assertion_tag].component_types
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(
                f"target values {invalid!r} not valid for "
                f"'{assertion_tag}'. Allowed: {sorted(allowed)}"
            )
        return v


StaticAssertion = Annotated[
    ImportsResolveAssertion
    | NoDuplicateRulesAssertion
    | FrontmatterValidAssertion
    | ScriptsExistAssertion
    | ScriptsExecutableAssertion
    | EventsRecognizedAssertion,
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Top-level spec model (D-19, D-20)
# ---------------------------------------------------------------------------


class TestSpecV2(BaseModel):
    """A v2 JSON test spec with strict validation.

    Corresponds to one ``.json`` file in ``.harness-test/tests/``.
    No ``harness`` field (D-20) — static validation runs against the
    whole project; ``target`` on each assertion filters by component_type
    (implemented in Phase 4).
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    version: Literal["2.0"]
    phase: Literal["static"]
    description: str | None = None
    assert_: list[StaticAssertion] = Field(alias="assert")


# ---------------------------------------------------------------------------
# Tag → class mapping for error formatter (Pattern 4)
# ---------------------------------------------------------------------------


STATIC_ASSERTION_BY_TAG: dict[str, type[BaseModel]] = {
    "imports_resolve": ImportsResolveAssertion,
    "no_duplicate_rules": NoDuplicateRulesAssertion,
    "frontmatter_valid": FrontmatterValidAssertion,
    "scripts_exist": ScriptsExistAssertion,
    "scripts_executable": ScriptsExecutableAssertion,
    "events_recognized": EventsRecognizedAssertion,
}

DISCRIMINATOR_TAGS: frozenset[str] = frozenset(STATIC_ASSERTION_BY_TAG.keys())
