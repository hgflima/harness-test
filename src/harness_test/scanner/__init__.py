"""Harness component scanner module."""

from pathlib import Path

from harness_test.models.component import HarnessComponent
from harness_test.scanner.base import ComponentScanner

__all__ = ["ComponentScanner", "scan_project"]


def scan_project(project_root: Path) -> list[HarnessComponent]:
    """Run all registered scanners and return combined results.

    TODO: Plan 02 implements actual scanners (ClaudeMdScanner, SkillsScanner,
    HooksScanner, SubagentsScanner, AgentsMdScanner, MemoryScanner).
    """
    return []
