"""Validator protocol defining the contract for validation rules."""

from pathlib import Path
from typing import Protocol

from harness_test.models.component import HarnessComponent
from harness_test.models.validation import Finding


class ValidationRule(Protocol):
    """Protocol for validation rules.

    Each rule checks a specific aspect of harness component configuration.
    Rules are registered by component type and run against matching components.
    Implementations are provided in Plan 03.
    """

    rule_id: str
    component_types: list[str]

    def check(
        self,
        component: HarnessComponent,
        all_components: list[HarnessComponent],
        project_root: Path,
    ) -> list[Finding]:
        """Check a component against this validation rule.

        Args:
            component: The component to validate.
            all_components: All discovered components (for cross-component checks).
            project_root: Path to the project root directory.

        Returns:
            List of findings (empty if component passes this rule).
        """
        ...
