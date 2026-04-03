"""Subagents scanner -- discovers and parses .claude/agents/*.md files."""

from pathlib import Path

from ruamel.yaml import YAML

from harness_test.models.component import ExecutorType, SubagentComponent

yaml = YAML()
yaml.preserve_quotes = True


def _parse_frontmatter(file_path: Path) -> tuple[dict, str]:
    """Extract YAML frontmatter and markdown body from a file.

    Returns (frontmatter_dict, body_string).
    Returns ({}, full_content) if no frontmatter found.
    """
    content = file_path.read_text(encoding="utf-8")
    if not content.startswith("---"):
        return {}, content

    end = content.find("---", 3)
    if end == -1:
        return {}, content

    frontmatter_str = content[3:end].strip()
    body = content[end + 3 :].strip()

    parsed = yaml.load(frontmatter_str)
    frontmatter = dict(parsed) if parsed else {}

    return frontmatter, body


def _normalize_tools(tools_value: object) -> list[str]:
    """Normalize tools field from various formats to list[str].

    Handles: YAML list, comma-separated string, single string.
    """
    if tools_value is None:
        return []
    if isinstance(tools_value, list):
        return [str(t).strip() for t in tools_value if str(t).strip()]
    if isinstance(tools_value, str):
        return [t.strip() for t in tools_value.split(",") if t.strip()]
    return []


class SubagentsScanner:
    """Scanner for subagent configuration files.

    Discovers .claude/agents/*.md and parses YAML frontmatter.
    """

    component_type: str = "subagent"

    def scan(self, project_root: Path) -> list[SubagentComponent]:
        """Discover and parse subagent files from the project root."""
        components: list[SubagentComponent] = []

        agents_dir = project_root / ".claude" / "agents"
        if not agents_dir.is_dir():
            return components

        for agent_md in sorted(agents_dir.glob("*.md")):
            if not agent_md.is_file():
                continue

            try:
                frontmatter, _body = _parse_frontmatter(agent_md)
            except Exception as e:
                components.append(
                    SubagentComponent(
                        path=agent_md,
                        executor=ExecutorType.SDK,
                        name=agent_md.stem,
                        parse_error=str(e),
                    )
                )
                continue

            name = str(frontmatter.get("name", agent_md.stem))
            description = str(frontmatter.get("description", ""))
            model = frontmatter.get("model")
            if model is not None:
                model = str(model)
            tools = _normalize_tools(frontmatter.get("tools"))

            components.append(
                SubagentComponent(
                    path=agent_md,
                    executor=ExecutorType.SDK,
                    name=name,
                    description=description,
                    model=model,
                    tools=tools,
                )
            )

        return components
