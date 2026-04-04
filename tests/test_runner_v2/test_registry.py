"""Registry audit and freeze tests (D-03)."""

import re
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from harness_test.runner_v2.registry import ASSERTION_REGISTRY, AssertionSpec

VALIDATOR_DIR = (
    Path(__file__).resolve().parents[2] / "src" / "harness_test" / "validator"
)

VALID_COMPONENT_TYPES: frozenset[str] = frozenset({
    "claude_md", "skill", "hook", "subagent", "agents_md", "memory",
})

# Emitted rule_ids intentionally NOT surfaced to v2 assertions.
# Each exclusion must have a comment justifying it.
_WHITELIST_UNMAPPED: set[str] = {
    "claude-md-empty",  # INFO severity; Phase 1 only warns, not a failure
}


def _extract_emitted_rule_ids() -> set[str]:
    """Static-scan all validator .py files for rule_id="..." literals."""
    pattern = re.compile(r'rule_id\s*=\s*["\']([^"\']+)["\']')
    ids: set[str] = set()
    for py_file in VALIDATOR_DIR.glob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        for m in pattern.finditer(text):
            ids.add(m.group(1))
    return ids


def test_registry_has_all_six_assertion_names() -> None:
    assert set(ASSERTION_REGISTRY.keys()) == {
        "imports_resolve",
        "no_duplicate_rules",
        "frontmatter_valid",
        "scripts_exist",
        "scripts_executable",
        "events_recognized",
    }


def test_assertion_spec_is_frozen() -> None:
    spec = ASSERTION_REGISTRY["imports_resolve"]
    with pytest.raises(FrozenInstanceError):
        spec.component_types = frozenset({"hook"})  # type: ignore[misc]


def test_every_emitted_rule_id_is_mapped_or_whitelisted() -> None:
    """D-03 audit: every rule_id in validators/ maps to at least one assertion."""
    emitted = _extract_emitted_rule_ids()
    all_registry_ids: set[str] = set()
    for spec in ASSERTION_REGISTRY.values():
        all_registry_ids |= spec.rule_ids

    unmapped = emitted - all_registry_ids - _WHITELIST_UNMAPPED
    assert not unmapped, (
        f"Validator emits rule_ids not in the v2 assertion registry: "
        f"{sorted(unmapped)}. Either add them to a registry entry or "
        f"whitelist in _WHITELIST_UNMAPPED with justification."
    )


def test_all_registry_component_types_are_valid() -> None:
    for name, spec in ASSERTION_REGISTRY.items():
        invalid = spec.component_types - VALID_COMPONENT_TYPES
        assert not invalid, (
            f"Registry entry '{name}' references invalid "
            f"component_types: {sorted(invalid)}"
        )


@pytest.mark.parametrize(
    "assertion_name,expected_component_types,expected_rule_ids",
    [
        (
            "imports_resolve",
            frozenset({"claude_md"}),
            frozenset({"broken-import"}),
        ),
        (
            "no_duplicate_rules",
            frozenset({"claude_md"}),
            frozenset({"claude-md-duplicate-rules", "claude-md-parse-error"}),
        ),
        (
            "frontmatter_valid",
            frozenset({"skill", "subagent"}),
            frozenset({
                "skill-parse-error",
                "skill-missing-description",
                "skill-invalid-field-type",
                "skill-invalid-effort",
                "subagent-parse-error",
                "subagent-missing-name",
                "subagent-missing-description",
            }),
        ),
        (
            "scripts_exist",
            frozenset({"hook"}),
            frozenset({
                "hook-missing-script",
                "broken-hook-script",
                "hook-parse-error",
            }),
        ),
        (
            "scripts_executable",
            frozenset({"hook"}),
            frozenset({"hook-not-executable"}),
        ),
        (
            "events_recognized",
            frozenset({"hook"}),
            frozenset({"hook-unknown-event", "hook-parse-error"}),
        ),
    ],
)
def test_registry_entries_are_frozen(
    assertion_name: str,
    expected_component_types: frozenset[str],
    expected_rule_ids: frozenset[str],
) -> None:
    """Freeze the registry — any change requires updating this test."""
    spec = ASSERTION_REGISTRY[assertion_name]
    assert spec.component_types == expected_component_types
    assert spec.rule_ids == expected_rule_ids
    assert isinstance(spec, AssertionSpec)
