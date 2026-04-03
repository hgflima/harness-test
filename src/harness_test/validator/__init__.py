"""Harness component validator module."""

from pathlib import Path

from harness_test.models.component import HarnessComponent
from harness_test.models.validation import ValidationResult
from harness_test.validator.base import ValidationRule

__all__ = ["ValidationRule", "validate_all"]


def validate_all(
    components: list[HarnessComponent], project_root: Path
) -> ValidationResult:
    """Run all registered validation rules against discovered components.

    TODO: Plan 03 implements actual validators (ClaudeMdValidator, SkillsValidator,
    HooksValidator, SubagentsValidator, ReferencesValidator).
    """
    return ValidationResult(components_checked=len(components))
