"""Tests for HooksValidator."""

import os
import stat
from pathlib import Path

from harness_test.models.component import HookComponent
from harness_test.models.validation import Severity
from harness_test.validator.hooks import HooksValidator


class TestHooksValidator:
    """Tests for hook script and event validation."""

    def setup_method(self) -> None:
        self.validator = HooksValidator()
        self.project_root = Path("/fake/project")

    def test_detects_nonexistent_hook_script(self, tmp_path: Path) -> None:
        """Hook referencing a non-existent script produces an ERROR."""
        script = tmp_path / "missing.sh"
        component = HookComponent(
            path=tmp_path / ".claude" / "settings.json",
            event_type="PreToolUse",
            handler_type="command",
            command=str(script),
            script_path=script,
        )
        findings = self.validator.check(component, [], tmp_path)
        script_findings = [f for f in findings if f.rule_id == "hook-missing-script"]
        assert len(script_findings) == 1
        assert script_findings[0].severity == Severity.ERROR

    def test_detects_non_executable_hook_script(self, tmp_path: Path) -> None:
        """Hook referencing a non-executable script produces a WARNING."""
        script = tmp_path / "hook.sh"
        script.write_text("#!/bin/bash\necho hello\n")
        # Make sure it's NOT executable
        script.chmod(stat.S_IRUSR | stat.S_IWUSR)
        component = HookComponent(
            path=tmp_path / ".claude" / "settings.json",
            event_type="PreToolUse",
            handler_type="command",
            command=str(script),
            script_path=script,
        )
        findings = self.validator.check(component, [], tmp_path)
        exec_findings = [f for f in findings if f.rule_id == "hook-not-executable"]
        assert len(exec_findings) == 1
        assert exec_findings[0].severity == Severity.WARNING

    def test_known_event_no_findings(self) -> None:
        """Hook with recognized event type produces no event-related findings."""
        component = HookComponent(
            path=Path("/fake/.claude/settings.json"),
            event_type="PreToolUse",
            handler_type="command",
            command="echo test",
        )
        findings = self.validator.check(component, [], self.project_root)
        event_findings = [f for f in findings if f.rule_id == "hook-unknown-event"]
        assert len(event_findings) == 0

    def test_detects_unknown_event_type(self) -> None:
        """Hook with unrecognized event type produces a WARNING (not ERROR, per Pitfall 3)."""
        component = HookComponent(
            path=Path("/fake/.claude/settings.json"),
            event_type="OnMagicHappens",
            handler_type="command",
            command="echo magic",
        )
        findings = self.validator.check(component, [], self.project_root)
        event_findings = [f for f in findings if f.rule_id == "hook-unknown-event"]
        assert len(event_findings) == 1
        assert event_findings[0].severity == Severity.WARNING
        assert "OnMagicHappens" in event_findings[0].message
