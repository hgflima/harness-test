"""Subagent configuration validation rules."""

from pathlib import Path

from harness_test.models.component import HarnessComponent, SubagentComponent
from harness_test.models.validation import Finding, Severity


class SubagentsValidator:
    """Validates subagent configurations: required name, description."""

    rule_id: str = "subagent-config"
    component_types: list[str] = ["subagent"]

    def check(
        self,
        component: HarnessComponent,
        all_components: list[HarnessComponent],
        project_root: Path,
    ) -> list[Finding]:
        """Check a subagent component for configuration issues."""
        assert isinstance(component, SubagentComponent)
        findings: list[Finding] = []

        # Parse error takes priority
        if component.parse_error:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.ERROR,
                    rule_id="subagent-parse-error",
                    message=component.parse_error,
                )
            )
            return findings

        # Check name exists and is non-empty
        if not component.name:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.ERROR,
                    rule_id="subagent-missing-name",
                    message=f"Subagent at {component.path} has no name field",
                    suggestion="Add name field to subagent frontmatter",
                )
            )

        # Check description exists
        if not component.description:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.WARNING,
                    rule_id="subagent-missing-description",
                    message=f"Subagent '{component.name}' has no description",
                )
            )

        return findings
