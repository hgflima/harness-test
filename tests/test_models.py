"""Tests for harness_test Pydantic models."""

from pathlib import Path

import pytest
from pydantic import TypeAdapter

from harness_test.models.component import (
    AgentsMdComponent,
    ClaudeMdComponent,
    ComponentBase,
    ExecutorType,
    HarnessComponent,
    HookComponent,
    MemoryComponent,
    SkillComponent,
    SubagentComponent,
)
from harness_test.models.config import (
    AuthConfig,
    DefaultsConfig,
    ProjectConfig,
)
from harness_test.models.validation import (
    Finding,
    Severity,
    ValidationResult,
)


# --- ExecutorType ---


class TestExecutorType:
    def test_sdk_value(self):
        assert ExecutorType.SDK == "sdk"

    def test_cli_value(self):
        assert ExecutorType.CLI == "cli"

    def test_unknown_value(self):
        assert ExecutorType.UNKNOWN == "unknown"


# --- Component Models ---


class TestClaudeMdComponent:
    def test_component_type(self):
        c = ClaudeMdComponent(path=Path("CLAUDE.md"))
        assert c.component_type == "claude_md"

    def test_default_executor_is_sdk(self):
        c = ClaudeMdComponent(path=Path("CLAUDE.md"))
        assert c.executor == ExecutorType.SDK

    def test_fields(self):
        c = ClaudeMdComponent(
            path=Path("CLAUDE.md"),
            sections=["## Rules", "## Context"],
            rules=["Always use TypeScript"],
            imports=["@tools/lint.md"],
        )
        assert c.sections == ["## Rules", "## Context"]
        assert c.rules == ["Always use TypeScript"]
        assert c.imports == ["@tools/lint.md"]

    def test_default_fields(self):
        c = ClaudeMdComponent(path=Path("CLAUDE.md"))
        assert c.sections == []
        assert c.rules == []
        assert c.imports == []


class TestSkillComponent:
    def test_component_type(self):
        c = SkillComponent(path=Path(".claude/skills/example/SKILL.md"))
        assert c.component_type == "skill"

    def test_default_executor_is_sdk(self):
        c = SkillComponent(path=Path(".claude/skills/example/SKILL.md"))
        assert c.executor == ExecutorType.SDK

    def test_fields(self):
        c = SkillComponent(
            path=Path(".claude/skills/example/SKILL.md"),
            name="example",
            description="An example skill",
            frontmatter={"name": "example"},
            has_supporting_files=True,
        )
        assert c.name == "example"
        assert c.description == "An example skill"
        assert c.frontmatter == {"name": "example"}
        assert c.has_supporting_files is True


class TestHookComponent:
    def test_component_type(self):
        c = HookComponent(path=Path(".claude/settings.json"))
        assert c.component_type == "hook"

    def test_default_executor_is_sdk(self):
        c = HookComponent(path=Path(".claude/settings.json"))
        assert c.executor == ExecutorType.SDK

    def test_fields(self):
        c = HookComponent(
            path=Path(".claude/settings.json"),
            event_type="PreToolUse",
            matcher="Bash",
            handler_type="command",
            command="echo hello",
            script_path=Path("scripts/check.sh"),
        )
        assert c.event_type == "PreToolUse"
        assert c.matcher == "Bash"
        assert c.handler_type == "command"
        assert c.command == "echo hello"
        assert c.script_path == Path("scripts/check.sh")


class TestSubagentComponent:
    def test_component_type(self):
        c = SubagentComponent(path=Path(".claude/agents/reviewer.md"))
        assert c.component_type == "subagent"

    def test_default_executor_is_sdk(self):
        c = SubagentComponent(path=Path(".claude/agents/reviewer.md"))
        assert c.executor == ExecutorType.SDK

    def test_fields(self):
        c = SubagentComponent(
            path=Path(".claude/agents/reviewer.md"),
            name="reviewer",
            description="Code reviewer agent",
            model="claude-sonnet-4-6",
            tools=["Read", "Grep"],
        )
        assert c.name == "reviewer"
        assert c.description == "Code reviewer agent"
        assert c.model == "claude-sonnet-4-6"
        assert c.tools == ["Read", "Grep"]


class TestAgentsMdComponent:
    def test_component_type(self):
        c = AgentsMdComponent(path=Path("AGENTS.md"))
        assert c.component_type == "agents_md"

    def test_default_executor_is_cli(self):
        c = AgentsMdComponent(path=Path("AGENTS.md"))
        assert c.executor == ExecutorType.CLI

    def test_fields(self):
        c = AgentsMdComponent(
            path=Path("AGENTS.md"),
            sections=["## Overview", "## Workflow"],
        )
        assert c.sections == ["## Overview", "## Workflow"]


class TestMemoryComponent:
    def test_component_type(self):
        c = MemoryComponent(path=Path(".claude/projects/default/memory/"))
        assert c.component_type == "memory"

    def test_default_executor_is_cli(self):
        c = MemoryComponent(path=Path(".claude/projects/default/memory/"))
        assert c.executor == ExecutorType.CLI

    def test_fields(self):
        c = MemoryComponent(
            path=Path(".claude/projects/default/memory/"),
            memory_files=[Path("context.md"), Path("notes.md")],
        )
        assert c.memory_files == [Path("context.md"), Path("notes.md")]


# --- Discriminated Union ---


class TestHarnessComponent:
    def test_accepts_claude_md(self):
        adapter = TypeAdapter(HarnessComponent)
        data = {"component_type": "claude_md", "path": "CLAUDE.md"}
        result = adapter.validate_python(data)
        assert isinstance(result, ClaudeMdComponent)

    def test_accepts_skill(self):
        adapter = TypeAdapter(HarnessComponent)
        data = {"component_type": "skill", "path": ".claude/skills/example/SKILL.md"}
        result = adapter.validate_python(data)
        assert isinstance(result, SkillComponent)

    def test_accepts_hook(self):
        adapter = TypeAdapter(HarnessComponent)
        data = {"component_type": "hook", "path": ".claude/settings.json"}
        result = adapter.validate_python(data)
        assert isinstance(result, HookComponent)

    def test_accepts_subagent(self):
        adapter = TypeAdapter(HarnessComponent)
        data = {"component_type": "subagent", "path": ".claude/agents/reviewer.md"}
        result = adapter.validate_python(data)
        assert isinstance(result, SubagentComponent)

    def test_accepts_agents_md(self):
        adapter = TypeAdapter(HarnessComponent)
        data = {"component_type": "agents_md", "path": "AGENTS.md"}
        result = adapter.validate_python(data)
        assert isinstance(result, AgentsMdComponent)

    def test_accepts_memory(self):
        adapter = TypeAdapter(HarnessComponent)
        data = {"component_type": "memory", "path": ".claude/projects/default/memory/"}
        result = adapter.validate_python(data)
        assert isinstance(result, MemoryComponent)


# --- Validation Models ---


class TestSeverity:
    def test_error_value(self):
        assert Severity.ERROR == "error"

    def test_warning_value(self):
        assert Severity.WARNING == "warning"

    def test_info_value(self):
        assert Severity.INFO == "info"


class TestFinding:
    def test_fields(self):
        f = Finding(
            component_path=Path("CLAUDE.md"),
            component_type="claude_md",
            severity=Severity.ERROR,
            rule_id="CMD-001",
            message="Duplicate rule detected",
            suggestion="Remove the duplicate",
        )
        assert f.component_path == Path("CLAUDE.md")
        assert f.component_type == "claude_md"
        assert f.severity == Severity.ERROR
        assert f.rule_id == "CMD-001"
        assert f.message == "Duplicate rule detected"
        assert f.suggestion == "Remove the duplicate"

    def test_suggestion_optional(self):
        f = Finding(
            component_path=Path("CLAUDE.md"),
            component_type="claude_md",
            severity=Severity.WARNING,
            rule_id="CMD-002",
            message="Unused section",
        )
        assert f.suggestion is None


class TestValidationResult:
    def _make_finding(self, severity: Severity) -> Finding:
        return Finding(
            component_path=Path("test.md"),
            component_type="claude_md",
            severity=severity,
            rule_id="TEST-001",
            message="Test finding",
        )

    def test_error_count(self):
        result = ValidationResult(
            findings=[
                self._make_finding(Severity.ERROR),
                self._make_finding(Severity.ERROR),
                self._make_finding(Severity.WARNING),
            ],
            components_checked=1,
        )
        assert result.error_count == 2

    def test_warning_count(self):
        result = ValidationResult(
            findings=[
                self._make_finding(Severity.WARNING),
                self._make_finding(Severity.WARNING),
                self._make_finding(Severity.WARNING),
            ],
            components_checked=1,
        )
        assert result.warning_count == 3

    def test_info_count(self):
        result = ValidationResult(
            findings=[
                self._make_finding(Severity.INFO),
            ],
            components_checked=2,
        )
        assert result.info_count == 1

    def test_summary_line(self):
        result = ValidationResult(
            findings=[
                self._make_finding(Severity.ERROR),
                self._make_finding(Severity.WARNING),
                self._make_finding(Severity.WARNING),
                self._make_finding(Severity.INFO),
            ],
            components_checked=3,
        )
        assert result.summary_line() == "1 errors, 2 warnings, 1 info across 3 components"

    def test_has_errors_true(self):
        result = ValidationResult(
            findings=[self._make_finding(Severity.ERROR)],
            components_checked=1,
        )
        assert result.has_errors is True

    def test_has_errors_false_with_warnings(self):
        result = ValidationResult(
            findings=[self._make_finding(Severity.WARNING)],
            components_checked=1,
        )
        assert result.has_errors is False

    def test_has_errors_false_empty(self):
        result = ValidationResult(components_checked=0)
        assert result.has_errors is False


# --- Config Models ---


class TestProjectConfig:
    def test_default_values(self):
        config = ProjectConfig()
        assert config.version == "1.0"
        assert config.auth.method == "subscription"

    def test_auth_defaults(self):
        auth = AuthConfig()
        assert auth.method == "subscription"
        assert auth.api_key_env == "ANTHROPIC_API_KEY"

    def test_defaults_config(self):
        defaults = DefaultsConfig()
        assert defaults.model == "claude-sonnet-4-6"
        assert defaults.executor == "sdk"
        assert defaults.timeout == 60
