"""CLAUDE.md structural validation rules."""

from collections import Counter
from pathlib import Path

from harness_test.models.component import ClaudeMdComponent, HarnessComponent
from harness_test.models.validation import Finding, Severity


class ClaudeMdValidator:
    """Validates CLAUDE.md structure: duplicate rules, empty files, parse errors.

    Does NOT perform semantic/NLP analysis of conflicting rules -- that is
    Phase 2 behavioral territory. Only checks for exact string duplicates.
    """

    rule_id: str = "claude-md-structure"
    component_types: list[str] = ["claude_md"]

    def check(
        self,
        component: HarnessComponent,
        all_components: list[HarnessComponent],
        project_root: Path,
    ) -> list[Finding]:
        """Check a CLAUDE.md component for structural issues."""
        assert isinstance(component, ClaudeMdComponent)
        findings: list[Finding] = []

        # Parse error takes priority
        if component.parse_error:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.ERROR,
                    rule_id="claude-md-parse-error",
                    message=component.parse_error,
                )
            )
            return findings

        # Check for duplicate rules (exact string match)
        if component.rules:
            counts = Counter(component.rules)
            duplicates = [rule for rule, count in counts.items() if count > 1]
            if duplicates:
                dup_list = ", ".join(f"'{d}'" for d in duplicates)
                findings.append(
                    Finding(
                        component_path=component.path,
                        component_type=component.component_type,
                        severity=Severity.WARNING,
                        rule_id="claude-md-duplicate-rules",
                        message=f"Duplicate rules found: {dup_list}",
                        suggestion="Remove duplicate rule definitions",
                    )
                )

        # Check for empty CLAUDE.md
        if not component.sections and not component.rules:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.INFO,
                    rule_id="claude-md-empty",
                    message="CLAUDE.md has no extractable rules or sections",
                    suggestion="Add rules and sections to guide Claude's behavior",
                )
            )

        return findings
