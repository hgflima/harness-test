"""Tests for ReferencesValidator."""

from pathlib import Path

from harness_test.models.component import ClaudeMdComponent, HookComponent
from harness_test.models.validation import Severity
from harness_test.validator.references import ReferencesValidator


class TestReferencesValidator:
    """Tests for cross-component reference resolution."""

    def setup_method(self) -> None:
        self.validator = ReferencesValidator()

    def test_detects_broken_import(self, tmp_path: Path) -> None:
        """Broken @path import in CLAUDE.md produces an ERROR finding."""
        component = ClaudeMdComponent(
            path=tmp_path / "CLAUDE.md",
            imports=["tools/nonexistent.md"],
        )
        findings = self.validator.check(component, [], tmp_path)
        import_findings = [f for f in findings if f.rule_id == "broken-import"]
        assert len(import_findings) == 1
        assert import_findings[0].severity == Severity.ERROR

    def test_valid_import_no_findings(self, tmp_path: Path) -> None:
        """Valid @path import that exists produces no findings."""
        tools_dir = tmp_path / "tools"
        tools_dir.mkdir()
        (tools_dir / "lint.md").write_text("# Lint rules")
        component = ClaudeMdComponent(
            path=tmp_path / "CLAUDE.md",
            imports=["tools/lint.md"],
        )
        findings = self.validator.check(component, [], tmp_path)
        import_findings = [f for f in findings if f.rule_id == "broken-import"]
        assert len(import_findings) == 0

    def test_detects_broken_hook_script_path(self, tmp_path: Path) -> None:
        """Hook with non-existent script_path produces an ERROR."""
        script = tmp_path / "scripts" / "missing.sh"
        component = HookComponent(
            path=tmp_path / ".claude" / "settings.json",
            event_type="PreToolUse",
            handler_type="command",
            command=str(script),
            script_path=script,
        )
        findings = self.validator.check(component, [], tmp_path)
        script_findings = [f for f in findings if f.rule_id == "broken-hook-script"]
        assert len(script_findings) == 1
        assert script_findings[0].severity == Severity.ERROR
