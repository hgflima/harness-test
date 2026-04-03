"""Tests for scan_project() orchestrator."""

from pathlib import Path
from unittest.mock import patch

import pytest

from harness_test.scanner import scan_project
from harness_test.models.component import (
    ClaudeMdComponent,
    HookComponent,
    SkillComponent,
    SubagentComponent,
)


class TestScanProject:
    """Tests for scan_project() orchestrator."""

    def test_calls_all_scanners_returns_combined(self, sample_project: Path) -> None:
        """scan_project() calls all 6 scanners and returns combined list."""
        results = scan_project(sample_project)
        assert len(results) >= 1
        # sample_project has CLAUDE.md, settings.json hooks, a skill, and a subagent
        component_types = {c.component_type for c in results}
        assert "claude_md" in component_types
        assert "hook" in component_types
        assert "skill" in component_types
        assert "subagent" in component_types

    def test_does_not_crash_on_scanner_exception(self, sample_project: Path) -> None:
        """scan_project() does not crash when one scanner raises an exception (D-08)."""
        with patch(
            "harness_test.scanner.claude_md.ClaudeMdScanner.scan",
            side_effect=RuntimeError("Scanner exploded"),
        ):
            results = scan_project(sample_project)
            # Should still have results from other scanners
            assert len(results) >= 1
            # Should include a parse_error entry for the failed scanner
            errors = [c for c in results if c.parse_error is not None]
            assert len(errors) >= 1

    def test_empty_project_returns_empty(self, empty_project: Path) -> None:
        """scan_project() on empty directory returns empty list."""
        results = scan_project(empty_project)
        assert results == []
