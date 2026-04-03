"""Skills scanner -- discovers and parses SKILL.md files with YAML frontmatter."""

from pathlib import Path

from ruamel.yaml import YAML

from harness_test.models.component import ExecutorType, SkillComponent

# Supporting directory names that indicate a skill has additional files
_SUPPORTING_DIRS = {"workflows", "references", "templates", "scripts"}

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

    # Find closing ---
    end = content.find("---", 3)
    if end == -1:
        return {}, content

    frontmatter_str = content[3:end].strip()
    body = content[end + 3 :].strip()

    parsed = yaml.load(frontmatter_str)
    frontmatter = dict(parsed) if parsed else {}

    return frontmatter, body


class SkillsScanner:
    """Scanner for skill SKILL.md files.

    Discovers .claude/skills/*/SKILL.md and parses YAML frontmatter.
    """

    component_type: str = "skill"

    def scan(self, project_root: Path) -> list[SkillComponent]:
        """Discover and parse skill files from the project root."""
        components: list[SkillComponent] = []

        skills_dir = project_root / ".claude" / "skills"
        if not skills_dir.is_dir():
            return components

        for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
            if not skill_md.is_file():
                continue

            skill_dir = skill_md.parent

            try:
                frontmatter, _body = _parse_frontmatter(skill_md)
            except Exception as e:
                components.append(
                    SkillComponent(
                        path=skill_md,
                        executor=ExecutorType.SDK,
                        name=skill_dir.name,
                        parse_error=str(e),
                    )
                )
                continue

            # Extract standard fields
            name = str(frontmatter.get("name", skill_dir.name))
            description = str(frontmatter.get("description", ""))

            # Check for supporting directories
            has_supporting = any((skill_dir / d).is_dir() for d in _SUPPORTING_DIRS)

            components.append(
                SkillComponent(
                    path=skill_md,
                    executor=ExecutorType.SDK,
                    name=name,
                    description=description,
                    frontmatter=frontmatter,
                    has_supporting_files=has_supporting,
                )
            )

        return components
