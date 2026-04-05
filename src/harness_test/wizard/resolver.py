"""Component resolution + agents_md/memory refusal (D-01, D-02, D-03, D-04)."""

from pathlib import Path

from harness_test.models.component import HarnessComponent
from harness_test.scanner import scan_project

# D-03: frozenset of component types with no registry rules today
REFUSED_TYPES: frozenset[str] = frozenset({"agents_md", "memory"})


class WizardRefused(Exception):
    """Raised when the resolved component is agents_md or memory (D-03)."""

    exit_code: int = 2

    def __init__(self, component_type: str) -> None:
        self.component_type = component_type
        super().__init__(str(self))

    def __str__(self) -> str:
        return (
            f"No static assertions currently apply to "
            f"{self.component_type} components.\n"
            f"Pass a CLAUDE.md, SKILL.md, hook script, or subagent file."
        )


class WizardUnknownFile(Exception):
    """Raised when the target path is not a recognized harness component (D-04)."""

    exit_code: int = 2

    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(str(self))

    def __str__(self) -> str:
        return (
            f"File {self.path} is not a recognized harness component.\n"
            f"Expected: CLAUDE.md, SKILL.md, hook script from settings.json, "
            f"or .claude/agents/*.md."
        )


def resolve_component(target: Path, project_root: Path) -> HarnessComponent:
    """Resolve a filesystem path to its matched HarnessComponent.

    Calls scan_project() (D-02 — no duplication with scanner logic),
    matches target path against each component.path via .resolve() on
    BOTH sides (Pitfall 4 — handles './foo' vs 'foo' vs absolute paths).

    Raises:
        WizardRefused: component_type is agents_md or memory (D-03).
        WizardUnknownFile: target does not match any scanned component (D-04).
    """
    target_resolved = target.resolve()
    components = scan_project(project_root)
    for component in components:
        if component.path.resolve() == target_resolved:
            if component.component_type in REFUSED_TYPES:
                raise WizardRefused(component_type=component.component_type)
            return component
    raise WizardUnknownFile(path=target)
