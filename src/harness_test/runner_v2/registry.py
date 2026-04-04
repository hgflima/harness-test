"""Assertion -> validator rule_id registry.

Maps each of the 6 v2 static assertion names (BRG-01) to the set of:
- component_types: which HarnessComponent types the assertion applies to
- rule_ids: which Finding.rule_id literals count as failures for this assertion

This is the SINGLE source of truth for the bridge (BRG-01). Any change
here must be paired with a corresponding validator change and a test
update. The audit test in tests/test_runner_v2/test_registry.py
parametrizes over every rule_id literal in validator/*.py and fails
if any are unmapped.

MUST NOT import from harness_test.* — prevents circular imports when
models/test_spec_v2.py imports ASSERTION_REGISTRY for target validation
(04-RESEARCH.md Pitfall 6).
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AssertionSpec:
    """Which components and rule_ids a v2 static assertion covers.

    Frozen + slots to guarantee the registry is effectively read-only
    at runtime (D-01).
    """

    component_types: frozenset[str]
    rule_ids: frozenset[str]


ASSERTION_REGISTRY: dict[str, AssertionSpec] = {
    "imports_resolve": AssertionSpec(
        component_types=frozenset({"claude_md"}),
        rule_ids=frozenset({"broken-import"}),
    ),
    "no_duplicate_rules": AssertionSpec(
        component_types=frozenset({"claude_md"}),
        rule_ids=frozenset({
            "claude-md-duplicate-rules",
            # Parse errors prevent duplicate detection from running safely;
            # fail loudly rather than silently pass a malformed file.
            "claude-md-parse-error",
        }),
    ),
    "frontmatter_valid": AssertionSpec(
        component_types=frozenset({"skill", "subagent"}),
        rule_ids=frozenset({
            # skills
            "skill-parse-error",
            "skill-missing-description",
            "skill-invalid-field-type",
            "skill-invalid-effort",
            # subagents
            "subagent-parse-error",
            "subagent-missing-name",
            "subagent-missing-description",
        }),
    ),
    "scripts_exist": AssertionSpec(
        component_types=frozenset({"hook"}),
        rule_ids=frozenset({
            "hook-missing-script",
            "broken-hook-script",
            # Unparseable hook config means script existence cannot be verified
            "hook-parse-error",
        }),
    ),
    "scripts_executable": AssertionSpec(
        component_types=frozenset({"hook"}),
        rule_ids=frozenset({"hook-not-executable"}),
    ),
    "events_recognized": AssertionSpec(
        component_types=frozenset({"hook"}),
        rule_ids=frozenset({
            "hook-unknown-event",
            # Parse errors prevent event name extraction
            "hook-parse-error",
        }),
    ),
}
