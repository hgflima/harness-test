"""Memory scanner -- discovers memory directory and lists memory files."""

from pathlib import Path

from harness_test.models.component import ExecutorType, MemoryComponent


class MemoryScanner:
    """Scanner for memory files.

    Discovers memory directory at ~/.claude/projects/*/memory/ or via
    explicit memory_path config override (D-06). Never fails on missing
    memory (Pitfall 6).
    """

    component_type: str = "memory"

    def __init__(self, memory_path: Path | None = None) -> None:
        """Initialize with optional explicit memory path.

        Args:
            memory_path: Direct path to memory directory (config override).
                         If None, attempts auto-discovery from ~/.claude/projects/.
        """
        self._memory_path = memory_path

    def scan(self, project_root: Path) -> list[MemoryComponent]:
        """Discover memory directory and list memory files."""
        memory_dir = self._resolve_memory_dir(project_root)
        if memory_dir is None or not memory_dir.is_dir():
            return []

        # List all .md files in the memory directory
        memory_files = sorted(
            f for f in memory_dir.iterdir() if f.is_file() and f.suffix == ".md"
        )

        if not memory_files:
            return []

        return [
            MemoryComponent(
                path=memory_dir,
                executor=ExecutorType.CLI,
                memory_files=memory_files,
            )
        ]

    def _resolve_memory_dir(self, project_root: Path) -> Path | None:
        """Resolve the memory directory path.

        Priority:
        1. Explicit memory_path from config override
        2. Auto-discovery from ~/.claude/projects/
        """
        if self._memory_path is not None:
            return self._memory_path

        # Attempt auto-discovery: ~/.claude/projects/*/memory/
        claude_projects = Path.home() / ".claude" / "projects"
        if not claude_projects.is_dir():
            return None

        # Try to match by project directory name
        project_name = project_root.resolve().name
        for project_dir in claude_projects.iterdir():
            if not project_dir.is_dir():
                continue
            # Match by directory name suffix (the project hash includes the path)
            if project_name in project_dir.name:
                memory_dir = project_dir / "memory"
                if memory_dir.is_dir():
                    return memory_dir

        return None
