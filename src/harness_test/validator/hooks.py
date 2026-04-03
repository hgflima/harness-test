"""Hook script and event validation rules."""

import os
from pathlib import Path

from harness_test.models.component import HarnessComponent, HookComponent
from harness_test.models.validation import Finding, Severity
from harness_test.scanner.hooks import KNOWN_EVENTS


class HooksValidator:
    """Validates hook configurations: event types, script existence, executability."""

    rule_id: str = "hook-validity"
    component_types: list[str] = ["hook"]

    def check(
        self,
        component: HarnessComponent,
        all_components: list[HarnessComponent],
        project_root: Path,
    ) -> list[Finding]:
        """Check a hook component for validity issues."""
        assert isinstance(component, HookComponent)
        findings: list[Finding] = []

        # Parse error takes priority
        if component.parse_error:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.ERROR,
                    rule_id="hook-parse-error",
                    message=component.parse_error,
                )
            )
            return findings

        # Check event type is recognized
        # WARNING not ERROR per Pitfall 3: Claude Code may add new events
        if component.event_type and component.event_type not in KNOWN_EVENTS:
            findings.append(
                Finding(
                    component_path=component.path,
                    component_type=component.component_type,
                    severity=Severity.WARNING,
                    rule_id="hook-unknown-event",
                    message=(
                        f"Unrecognized event type '{component.event_type}' -- "
                        f"may be valid in newer Claude Code versions"
                    ),
                    suggestion="Verify event name matches Claude Code documentation",
                )
            )

        # Check script existence and executability for command handlers
        if component.handler_type == "command" and component.script_path is not None:
            if not component.script_path.exists():
                findings.append(
                    Finding(
                        component_path=component.path,
                        component_type=component.component_type,
                        severity=Severity.ERROR,
                        rule_id="hook-missing-script",
                        message=f"Hook script not found: {component.script_path}",
                    )
                )
            elif not os.access(component.script_path, os.X_OK):
                findings.append(
                    Finding(
                        component_path=component.path,
                        component_type=component.component_type,
                        severity=Severity.WARNING,
                        rule_id="hook-not-executable",
                        message=f"Hook script is not executable: {component.script_path}",
                        suggestion=f"Run chmod +x {component.script_path}",
                    )
                )

        return findings
