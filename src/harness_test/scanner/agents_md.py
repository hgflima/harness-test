"""AGENTS.md scanner -- discovers and parses AGENTS.md at project root."""

import re
from pathlib import Path

from harness_test.models.component import AgentsMdComponent, ExecutorType


class AgentsMdScanner:
    """Scanner for AGENTS.md instructions file.

    Discovers ./AGENTS.md at the project root and extracts sections.
    """

    component_type: str = "agents_md"

    def scan(self, project_root: Path) -> list[AgentsMdComponent]:
        """Discover and parse AGENTS.md from the project root."""
        agents_md = project_root / "AGENTS.md"
        if not agents_md.is_file():
            return []

        try:
            content = agents_md.read_text(encoding="utf-8")
        except OSError as e:
            return [
                AgentsMdComponent(
                    path=agents_md,
                    executor=ExecutorType.CLI,
                    parse_error=str(e),
                )
            ]

        sections = re.findall(r"^#{1,6}\s+(.+)$", content, re.MULTILINE)

        return [
            AgentsMdComponent(
                path=agents_md,
                executor=ExecutorType.CLI,
                sections=sections,
            )
        ]
