"""Validation rule registry.

All validators are registered here. New validators are added to get_all_rules().
"""

from harness_test.validator.claude_md import ClaudeMdValidator
from harness_test.validator.hooks import HooksValidator
from harness_test.validator.references import ReferencesValidator
from harness_test.validator.skills import SkillsValidator
from harness_test.validator.subagents import SubagentsValidator


def get_all_rules() -> list:
    """Return all registered validation rule instances.

    This is the rule registry. To add a new validator:
    1. Create a new module in harness_test/validator/
    2. Implement a class following the ValidationRule protocol
    3. Add an instance to the list below
    """
    return [
        ClaudeMdValidator(),
        SkillsValidator(),
        HooksValidator(),
        SubagentsValidator(),
        ReferencesValidator(),
    ]
