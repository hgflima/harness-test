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
