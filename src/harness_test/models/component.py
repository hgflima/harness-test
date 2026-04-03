"""Harness component Pydantic models with discriminated union."""

from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field


class ExecutorType(StrEnum):
    """Executor categorization for harness components."""

    SDK = "sdk"
    CLI = "cli"
    UNKNOWN = "unknown"


class ComponentBase(BaseModel):
    """Base fields shared by all component types."""

    path: Path
    executor: ExecutorType = ExecutorType.UNKNOWN
    parse_error: str | None = None


class ClaudeMdComponent(ComponentBase):
    """CLAUDE.md configuration file component."""

    component_type: Literal["claude_md"] = "claude_md"
    executor: ExecutorType = ExecutorType.SDK
    sections: list[str] = []
    rules: list[str] = []
    imports: list[str] = []


class SkillComponent(ComponentBase):
    """Skill definition component (SKILL.md with YAML frontmatter)."""

    component_type: Literal["skill"] = "skill"
    executor: ExecutorType = ExecutorType.SDK
    name: str = ""
    description: str = ""
    frontmatter: dict = {}
    has_supporting_files: bool = False


class HookComponent(ComponentBase):
    """Hook configuration component from settings.json."""

    component_type: Literal["hook"] = "hook"
    executor: ExecutorType = ExecutorType.SDK
    event_type: str = ""
    matcher: str | None = None
    handler_type: str = ""
    command: str | None = None
    script_path: Path | None = None


class SubagentComponent(ComponentBase):
    """Subagent configuration component from .claude/agents/*.md."""

    component_type: Literal["subagent"] = "subagent"
    executor: ExecutorType = ExecutorType.SDK
    name: str = ""
    description: str = ""
    model: str | None = None
    tools: list[str] = []


class AgentsMdComponent(ComponentBase):
    """AGENTS.md instructions file component."""

    component_type: Literal["agents_md"] = "agents_md"
    executor: ExecutorType = ExecutorType.CLI
    sections: list[str] = []


class MemoryComponent(ComponentBase):
    """Memory files component from .claude/projects/*/memory/."""

    component_type: Literal["memory"] = "memory"
    executor: ExecutorType = ExecutorType.CLI
    memory_files: list[Path] = []


HarnessComponent = Annotated[
    ClaudeMdComponent
    | SkillComponent
    | HookComponent
    | SubagentComponent
    | AgentsMdComponent
    | MemoryComponent,
    Field(discriminator="component_type"),
]
