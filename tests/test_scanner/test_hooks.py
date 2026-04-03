"""Tests for HooksScanner."""

from pathlib import Path

import pytest

from harness_test.scanner.hooks import HooksScanner
from harness_test.models.component import HookComponent, ExecutorType


@pytest.fixture
def scanner() -> HooksScanner:
    return HooksScanner()


class TestHooksDiscovery:
    """Tests for hook discovery from settings.json."""

    def test_discovers_hooks_from_settings(self, scanner: HooksScanner, sample_project: Path) -> None:
        """HooksScanner.scan() parses .claude/settings.json hooks and returns HookComponent per handler."""
        results = scanner.scan(sample_project)
        assert len(results) >= 1
        assert all(isinstance(c, HookComponent) for c in results)

    def test_returns_empty_no_settings_file(self, scanner: HooksScanner, empty_project: Path) -> None:
        """HooksScanner.scan() returns empty list when .claude/settings.json does not exist."""
        results = scanner.scan(empty_project)
        assert results == []

    def test_returns_empty_no_hooks_key(self, scanner: HooksScanner, tmp_path: Path) -> None:
        """HooksScanner.scan() returns empty list when settings.json has no hooks key."""
        claude_dir = tmp_path / ".claude"
        claude_dir.mkdir()
        (claude_dir / "settings.json").write_text('{"permissions": {}}')

        results = scanner.scan(tmp_path)
        assert results == []


class TestHooksParsing:
    """Tests for hook field extraction."""

    def test_extracts_event_type(self, scanner: HooksScanner, sample_project: Path) -> None:
        """HooksScanner.scan() extracts event_type from hook config."""
        results = scanner.scan(sample_project)
        hook = results[0]
        assert hook.event_type == "PreToolUse"

    def test_extracts_handler_type(self, scanner: HooksScanner, sample_project: Path) -> None:
        """HooksScanner.scan() extracts handler_type from hook config."""
        results = scanner.scan(sample_project)
        hook = results[0]
        assert hook.handler_type == "command"

    def test_extracts_command(self, scanner: HooksScanner, sample_project: Path) -> None:
        """HooksScanner.scan() extracts command from hook config."""
        results = scanner.scan(sample_project)
        hook = results[0]
        assert hook.command == "echo pre-tool-check"

    def test_extracts_matcher(self, scanner: HooksScanner, sample_project: Path) -> None:
        """HooksScanner.scan() extracts matcher from hook config."""
        results = scanner.scan(sample_project)
        hook = results[0]
        assert hook.matcher == "Bash"

    def test_component_is_sdk_executor(self, scanner: HooksScanner, sample_project: Path) -> None:
        """HookComponent has executor set to SDK."""
        results = scanner.scan(sample_project)
        for c in results:
            assert c.executor == ExecutorType.SDK

    def test_multiple_hooks_multiple_events(self, scanner: HooksScanner, tmp_path: Path) -> None:
        """HooksScanner handles multiple events with multiple handlers."""
        claude_dir = tmp_path / ".claude"
        claude_dir.mkdir()
        (claude_dir / "settings.json").write_text(
            '{\n'
            '  "hooks": {\n'
            '    "PreToolUse": [\n'
            '      {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo 1"}]}\n'
            '    ],\n'
            '    "PostToolUse": [\n'
            '      {"hooks": [{"type": "command", "command": "echo 2"}]}\n'
            '    ]\n'
            '  }\n'
            '}\n'
        )

        results = scanner.scan(tmp_path)
        assert len(results) == 2
        events = {h.event_type for h in results}
        assert events == {"PreToolUse", "PostToolUse"}
