"""CLAUDE.md scanner -- discovers and parses CLAUDE.md files and rules directory."""

import re
from pathlib import Path

from harness_test.models.component import ClaudeMdComponent, ExecutorType


class ClaudeMdScanner:
    """Scanner for CLAUDE.md configuration files.

    Discovers:
      - ./CLAUDE.md
      - ./.claude/CLAUDE.md
      - ./CLAUDE.local.md
      - ./.claude/rules/*.md (recursive)
    """

    component_type: str = "claude_md"

    def scan(self, project_root: Path) -> list[ClaudeMdComponent]:
        """Discover and parse CLAUDE.md files from the project root."""
        components: list[ClaudeMdComponent] = []

        # Check standard CLAUDE.md locations
        candidates = [
            project_root / "CLAUDE.md",
            project_root / ".claude" / "CLAUDE.md",
            project_root / "CLAUDE.local.md",
        ]

        for path in candidates:
            if path.is_file():
                components.append(self._parse_claude_md(path))

        # Check .claude/rules/*.md recursively (per Pitfall 1)
        rules_dir = project_root / ".claude" / "rules"
        if rules_dir.is_dir():
            for rule_file in sorted(rules_dir.rglob("*.md")):
                if rule_file.is_file():
                    components.append(self._parse_claude_md(rule_file))

        return components

    def _parse_claude_md(self, path: Path) -> ClaudeMdComponent:
        """Parse a single CLAUDE.md file and extract sections, rules, imports."""
        try:
            content = path.read_text(encoding="utf-8")
        except OSError as e:
            return ClaudeMdComponent(
                path=path,
                executor=ExecutorType.SDK,
                parse_error=str(e),
            )

        sections = self._extract_sections(content)
        rules = self._extract_rules(content)
        imports = self._extract_imports(content)

        return ClaudeMdComponent(
            path=path,
            executor=ExecutorType.SDK,
            sections=sections,
            rules=rules,
            imports=imports,
        )

    def _extract_sections(self, content: str) -> list[str]:
        """Extract markdown header names from content."""
        return re.findall(r"^#{1,6}\s+(.+)$", content, re.MULTILINE)

    def _extract_rules(self, content: str) -> list[str]:
        """Extract bullet-point rules (lines starting with - or *)."""
        rules: list[str] = []
        for match in re.finditer(r"^[-*]\s+(.+)$", content, re.MULTILINE):
            rule_text = match.group(1).strip()
            if rule_text:
                rules.append(rule_text)
        return rules

    def _extract_imports(self, content: str) -> list[str]:
        """Extract @path import references."""
        return re.findall(r"@([\w./-]+(?:\.\w+)?)", content)
