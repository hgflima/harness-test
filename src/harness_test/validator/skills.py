"""Skill frontmatter validation rules."""

from pathlib import Path

from harness_test.models.component import HarnessComponent, SkillComponent
from harness_test.models.validation import Finding, Severity

# Valid effort values per Claude Code docs
_VALID_EFFORT_VALUES = {"low", "medium", "high", "max"}

# Known frontmatter fields and their expected types
_KNOWN_FIELDS = {
    "name": str,
    "description": str,
    "allowed-tools": (str, list),
    "model": str,
    "effort": str,
}


class SkillsValidator:
    """Validates skill YAML frontmatter: required fields, valid values."""

    rule_id: str = "skill-frontmatter"
    component_types: list[str] = ["skill"]

    def check(
        self,
        component: HarnessComponent,
        all_components: list[HarnessComponent],
        project_root: Path,
    ) -> list[Finding]:
        """Check a skill component for frontmatter issues."""
        assert isinstance(component, SkillComponent)
        findings: list[Finding] = []

        # Parse error takes priority
        if component.parse_error:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.ERROR,
                    rule_id="skill-parse-error",
                    message=component.parse_error,
                )
            )
            return findings

        # Check description exists and is non-empty
        if not component.description:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.WARNING,
                    rule_id="skill-missing-description",
                    message=f"Skill '{component.name}' has no description",
                    suggestion="Add a description field to SKILL.md frontmatter",
                )
            )

        # Validate known frontmatter field types
        for field_name, value in component.frontmatter.items():
            if field_name in _KNOWN_FIELDS:
                expected = _KNOWN_FIELDS[field_name]
                if isinstance(expected, tuple):
                    if not isinstance(value, expected):
                        findings.append(
                            Finding(
                                component_path=component.path,
                                component_type=component.component_type,
                                severity=Severity.ERROR,
                                rule_id="skill-invalid-field-type",
                                message=(
                                    f"Field '{field_name}' has invalid type "
                                    f"{type(value).__name__}, expected one of "
                                    f"{', '.join(t.__name__ for t in expected)}"
                                ),
                            )
                        )
                else:
                    if not isinstance(value, expected):
                        findings.append(
                            Finding(
                                component_path=component.path,
                                component_type=component.component_type,
                                severity=Severity.ERROR,
                                rule_id="skill-invalid-field-type",
                                message=(
                                    f"Field '{field_name}' has invalid type "
                                    f"{type(value).__name__}, expected {expected.__name__}"
                                ),
                            )
                        )

        # Check effort value if present
        effort = component.frontmatter.get("effort")
        if effort is not None and isinstance(effort, str):
            if effort not in _VALID_EFFORT_VALUES:
                findings.append(
                    Finding(
                        component_path=component.path,
                        component_type=component.component_type,
                        severity=Severity.ERROR,
                        rule_id="skill-invalid-effort",
                        message=(
                            f"Invalid effort value '{effort}'. "
                            f"Must be one of: {', '.join(sorted(_VALID_EFFORT_VALUES))}"
                        ),
                    )
                )

        return findings
