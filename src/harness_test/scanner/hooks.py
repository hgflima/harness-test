"""Hooks scanner -- discovers and parses hooks from .claude/settings.json."""

import json
from pathlib import Path

from harness_test.models.component import ExecutorType, HookComponent

# All 27 known hook event types (per Claude Code docs).
# Unknown events get a WARNING during validation, not an error (Pitfall 3).
KNOWN_EVENTS = {
    "SessionStart",
    "UserPromptSubmit",
    "PreToolUse",
    "PermissionRequest",
    "PermissionDenied",
    "PostToolUse",
    "PostToolUseFailure",
    "Notification",
    "SubagentStart",
    "SubagentStop",
    "TaskCreated",
    "TaskCompleted",
    "Stop",
    "StopFailure",
    "TeammateIdle",
    "InstructionsLoaded",
    "ConfigChange",
    "CwdChanged",
    "FileChanged",
    "WorktreeCreate",
    "WorktreeRemove",
    "PreCompact",
    "PostCompact",
    "Elicitation",
    "ElicitationResult",
    "SessionEnd",
}


class HooksScanner:
    """Scanner for hook configurations in settings.json.

    Discovers hooks from .claude/settings.json (and .claude/settings.local.json).
    """

    component_type: str = "hook"

    def scan(self, project_root: Path) -> list[HookComponent]:
        """Discover and parse hooks from settings.json files."""
        components: list[HookComponent] = []

        # Check both settings.json and settings.local.json
        settings_files = [
            project_root / ".claude" / "settings.json",
            project_root / ".claude" / "settings.local.json",
        ]

        for settings_path in settings_files:
            if settings_path.is_file():
                components.extend(self._parse_hooks(settings_path))

        return components

    def _parse_hooks(self, settings_path: Path) -> list[HookComponent]:
        """Parse hooks from a settings.json file."""
        try:
            data = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            return [
                HookComponent(
                    path=settings_path,
                    executor=ExecutorType.SDK,
                    parse_error=str(e),
                )
            ]

        hooks_config = data.get("hooks", {})
        if not isinstance(hooks_config, dict):
            return []

        components: list[HookComponent] = []

        for event_name, matcher_groups in hooks_config.items():
            if not isinstance(matcher_groups, list):
                continue

            for group in matcher_groups:
                if not isinstance(group, dict):
                    continue

                matcher = group.get("matcher")

                for handler in group.get("hooks", []):
                    if not isinstance(handler, dict):
                        continue

                    handler_type = handler.get("type", "unknown")
                    command = handler.get("command")

                    # Extract script path from command if it references a file
                    script_path = None
                    if handler_type == "command" and command:
                        script_path = self._extract_script_path(
                            command, settings_path.parent.parent
                        )

                    components.append(
                        HookComponent(
                            path=settings_path,
                            executor=ExecutorType.SDK,
                            event_type=event_name,
                            matcher=matcher,
                            handler_type=handler_type,
                            command=command,
                            script_path=script_path,
                        )
                    )

        return components

    def _extract_script_path(self, command: str, project_root: Path) -> Path | None:
        """Try to extract a script file path from a hook command string."""
        # Replace $CLAUDE_PROJECT_DIR with project root
        resolved = command.replace("$CLAUDE_PROJECT_DIR", str(project_root))

        # Simple heuristic: if the command looks like a file path, return it
        parts = resolved.split()
        for part in parts:
            candidate = Path(part)
            if candidate.suffix in {".sh", ".py", ".js", ".ts", ".bash"}:
                return candidate

        return None
