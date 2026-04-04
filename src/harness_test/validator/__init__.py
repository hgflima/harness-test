"""Harness component validator module.

Provides validate_all() orchestrator and all validator implementations.
"""

from datetime import datetime, timezone
from pathlib import Path

from harness_test.models.component import HarnessComponent
from harness_test.models.validation import Finding, ValidationResult
from harness_test.validator.base import ValidationRule
from harness_test.validator.claude_md import ClaudeMdValidator
from harness_test.validator.hooks import HooksValidator
from harness_test.validator.references import ReferencesValidator
from harness_test.validator.rules import get_all_rules
from harness_test.validator.skills import SkillsValidator
from harness_test.validator.subagents import SubagentsValidator

__all__ = [
    "ClaudeMdValidator",
    "HooksValidator",
    "ReferencesValidator",
    "SkillsValidator",
    "SubagentsValidator",
    "ValidationRule",
    "get_all_rules",
    "run_rules_filtered",
    "validate_all",
]


def validate_all(
    components: list[HarnessComponent], project_root: Path
) -> ValidationResult:
    """Run all registered validation rules against discovered components.

    For each component, iterates through all rules whose component_types
    include the component's type, and collects findings.

    Args:
        components: List of discovered harness components from scanners.
        project_root: Path to the project root directory.

    Returns:
        ValidationResult with all findings, component count, and timestamp.
    """
    rules = get_all_rules()
    findings: list[Finding] = []

    for component in components:
        for rule in rules:
            if component.component_type in rule.component_types:
                findings.extend(rule.check(component, components, project_root))

    return ValidationResult(
        findings=findings,
        components_checked=len(components),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


def run_rules_filtered(
    components: list[HarnessComponent],
    rule_id_filter: frozenset[str],
    component_type_filter: frozenset[str],
    project_root: Path,
) -> list[Finding]:
    """Run rules against components, returning findings matching rule_id_filter.

    Rules whose component_types don't intersect component_type_filter are
    skipped entirely. Remaining rules run their full check() but only
    findings with rule_id in rule_id_filter are returned.

    This is the primitive that runner_v2 uses to implement per-assertion
    execution — it replaces a full validate_all() + post-filter, which
    would waste work and blur ownership (04-CONTEXT.md D-08).

    Args:
        components: Scanned components (caller pre-filters by type if needed).
        rule_id_filter: The set of Finding.rule_id values that count
            as failures for the caller's assertion.
        component_type_filter: The effective set of component_types
            to check (caller-computed target intersection).
        project_root: Project root for rules that resolve imports/paths.

    Returns:
        Findings whose rule_id is in rule_id_filter.
    """
    rules = get_all_rules()
    findings: list[Finding] = []
    for component in components:
        if component.component_type not in component_type_filter:
            continue
        for rule in rules:
            if component.component_type not in rule.component_types:
                continue
            for finding in rule.check(component, components, project_root):
                if finding.rule_id in rule_id_filter:
                    findings.append(finding)
    return findings
