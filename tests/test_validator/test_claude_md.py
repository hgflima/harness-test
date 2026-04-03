"""Tests for ClaudeMdValidator."""

from pathlib import Path

from harness_test.models.component import ClaudeMdComponent
from harness_test.models.validation import Severity
from harness_test.validator.claude_md import ClaudeMdValidator


class TestClaudeMdValidator:
    """Tests for CLAUDE.md structural validation."""

    def setup_method(self) -> None:
        self.validator = ClaudeMdValidator()
        self.project_root = Path("/fake/project")

    def test_detects_duplicate_rules(self) -> None:
        """Duplicate rules in CLAUDE.md produce a WARNING finding."""
        component = ClaudeMdComponent(
            path=Path("/fake/project/CLAUDE.md"),
            rules=["Always use type hints", "Follow PEP 8", "Always use type hints"],
        )
        findings = self.validator.check(component, [], self.project_root)
        assert len(findings) >= 1
        dup_findings = [f for f in findings if f.rule_id == "claude-md-duplicate-rules"]
        assert len(dup_findings) == 1
        assert dup_findings[0].severity == Severity.WARNING
        assert "Always use type hints" in dup_findings[0].message

    def test_detects_empty_claude_md(self) -> None:
        """Empty CLAUDE.md (no sections, no rules) produces an INFO finding."""
        component = ClaudeMdComponent(
            path=Path("/fake/project/CLAUDE.md"),
            sections=[],
            rules=[],
        )
        findings = self.validator.check(component, [], self.project_root)
        assert len(findings) >= 1
        empty_findings = [f for f in findings if f.rule_id == "claude-md-empty"]
        assert len(empty_findings) == 1
        assert empty_findings[0].severity == Severity.INFO

    def test_no_findings_for_valid_claude_md(self) -> None:
        """Well-formed CLAUDE.md produces no findings."""
        component = ClaudeMdComponent(
            path=Path("/fake/project/CLAUDE.md"),
            sections=["Code Style", "Testing"],
            rules=["Always use type hints", "Follow PEP 8"],
        )
        findings = self.validator.check(component, [], self.project_root)
        assert len(findings) == 0

    def test_parse_error_produces_error_finding(self) -> None:
        """Component with parse_error produces an ERROR finding."""
        component = ClaudeMdComponent(
            path=Path("/fake/project/CLAUDE.md"),
            parse_error="Failed to read file",
        )
        findings = self.validator.check(component, [], self.project_root)
        assert len(findings) >= 1
        assert findings[0].severity == Severity.ERROR
        assert "Failed to read file" in findings[0].message
