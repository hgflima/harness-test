"""Harness component scanner module.

Provides scan_project() orchestrator that runs all 6 scanners and returns
combined results. Individual scanner failures are caught and reported as
components with parse_error set (D-08 graceful handling).
"""

from pathlib import Path

from harness_test.models.component import (
    ClaudeMdComponent,
    ExecutorType,
    HarnessComponent,
)
from harness_test.scanner.agents_md import AgentsMdScanner
from harness_test.scanner.base import ComponentScanner
from harness_test.scanner.claude_md import ClaudeMdScanner
from harness_test.scanner.hooks import HooksScanner
from harness_test.scanner.memory import MemoryScanner
from harness_test.scanner.skills import SkillsScanner
from harness_test.scanner.subagents import SubagentsScanner

__all__ = [
    "AgentsMdScanner",
    "ClaudeMdScanner",
    "ComponentScanner",
    "HooksScanner",
    "MemoryScanner",
    "SkillsScanner",
    "SubagentsScanner",
    "scan_project",
]

# Scanner type to fallback component_type mapping for error reporting
_SCANNER_ERROR_TYPES = {
    "claude_md": "claude_md",
    "skill": "skill",
    "hook": "hook",
    "subagent": "subagent",
    "agents_md": "agents_md",
    "memory": "memory",
}


def scan_project(project_root: Path) -> list[HarnessComponent]:
    """Run all registered scanners and return combined results.

    Each scanner is wrapped in try/except -- on exception, a component with
    parse_error is appended rather than crashing the whole scan (D-08).
    """
    scanners: list[ComponentScanner] = [
        ClaudeMdScanner(),
        SkillsScanner(),
        HooksScanner(),
        SubagentsScanner(),
        AgentsMdScanner(),
        MemoryScanner(),
    ]

    components: list[HarnessComponent] = []

    for scanner in scanners:
        try:
            found = scanner.scan(project_root)
            components.extend(found)
        except Exception as e:
            # D-08: graceful handling -- report failure, don't crash.
            # Use ClaudeMdComponent as a generic error carrier since we
            # need a concrete type for the discriminated union.
            components.append(
                ClaudeMdComponent(
                    path=project_root,
                    executor=ExecutorType.UNKNOWN,
                    parse_error=f"Scanner '{scanner.component_type}' failed: {e}",
                )
            )

    return components
