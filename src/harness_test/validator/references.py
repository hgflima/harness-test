"""Cross-component reference resolution validator."""

from pathlib import Path

from harness_test.models.component import (
    ClaudeMdComponent,
    HarnessComponent,
    HookComponent,
)
from harness_test.models.validation import Finding, Severity


class ReferencesValidator:
    """Validates cross-component references: @imports in CLAUDE.md, hook script paths.

    Covers STAT-03 (file references resolve) and STAT-05 (cross-component references).
    """

    rule_id: str = "cross-references"
    component_types: list[str] = ["claude_md", "hook"]

    def check(
        self,
        component: HarnessComponent,
        all_components: list[HarnessComponent],
        project_root: Path,
    ) -> list[Finding]:
        """Check cross-component references for resolution."""
        findings: list[Finding] = []

        if isinstance(component, ClaudeMdComponent):
            findings.extend(self._check_claude_md_imports(component, project_root))
        elif isinstance(component, HookComponent):
            findings.extend(self._check_hook_script(component))

        return findings

    def _check_claude_md_imports(
        self, component: ClaudeMdComponent, project_root: Path
    ) -> list[Finding]:
        """Check @path imports in CLAUDE.md resolve to existing files."""
        findings: list[Finding] = []

        for import_path in component.imports:
            # Resolve relative to project root (where CLAUDE.md typically lives)
            resolved = project_root / import_path
            if not resolved.exists():
                findings.append(
                    Finding(
                        component_path=component.path,
                        component_type=component.component_type,
                        severity=Severity.ERROR,
                        rule_id="broken-import",
                        message=f"Import reference not found: @{import_path}",
                        suggestion=f"Check that '{import_path}' exists relative to project root",
                    )
                )

        return findings

    def _check_hook_script(self, component: HookComponent) -> list[Finding]:
        """Check hook script_path exists."""
        findings: list[Finding] = []

        if component.script_path is not None and not component.script_path.exists():
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.ERROR,
                    rule_id="broken-hook-script",
                    message=f"Hook script not found: {component.script_path}",
                )
            )

        return findings
