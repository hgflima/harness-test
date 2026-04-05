"""Output path derivation + write + collision prompt (D-17, D-18, D-19, D-20)."""

import json as json_lib
from pathlib import Path

from rich.console import Console
from rich.prompt import Prompt

from harness_test.models.component import HarnessComponent
from harness_test.models.test_spec_v2 import TestSpecV2


# D-17: special-case basename → stem mapping
_SPECIAL_STEMS: dict[str, str] = {
    "CLAUDE": "claude_md",
    "AGENTS": "agents_md",
}


def derive_output_path(
    component: HarnessComponent,
    project_root: Path,
    override: Path | None = None,
) -> Path:
    """Derive the default output path for a generated spec (D-17, D-18).

    Default: .harness-test/tests/<basename>.json, derived from the component's
    file basename. Special case: CLAUDE.md → claude_md.json (to avoid v1 collisions).

    If override is provided:
      - absolute: returned as-is
      - relative: resolved against project_root
    """
    if override is not None:
        if override.is_absolute():
            return override
        return (project_root / override).resolve()

    basename = component.path.name
    stem = Path(basename).stem  # strips extension (e.g., "SKILL.md" → "SKILL")
    # Map special uppercase names to canonical lowercased form (D-17)
    mapped_stem = _SPECIAL_STEMS.get(stem, stem.lower())
    return (project_root / ".harness-test" / "tests" / f"{mapped_stem}.json").resolve()


def emit_dry_run(spec: TestSpecV2) -> None:
    """Emit spec as JSON to stdout via print() (D-20).

    CLAUDE.md convention: JSON output uses print() not console.print() (pipe-safety).
    CRITICAL: by_alias=True so "assert" emits (not "assert_") — Pitfall 1.
    """
    # print() is correct here — NOT console.print() per CLAUDE.md
    print(json_lib.dumps(spec.model_dump(by_alias=True), indent=2))


def write_spec_to_file(spec: TestSpecV2, path: Path) -> None:
    """Write spec to file with by_alias=True (D-17) — Pitfall 1 round-trip safety."""
    path.parent.mkdir(parents=True, exist_ok=True)
    json_text = json_lib.dumps(spec.model_dump(by_alias=True), indent=2)
    path.write_text(json_text + "\n", encoding="utf-8")


def resolve_collision(
    path: Path,
    force: bool,
    console: Console,
) -> str:
    """Resolve output-path collision. Returns 'overwrite' | 'rename' | 'abort'.

    D-19: If path does not exist → returns "overwrite" (no prompt).
    If --force → returns "overwrite" silently.
    Otherwise prompts user with default "abort" (safe default).
    """
    if not path.exists():
        return "overwrite"
    if force:
        return "overwrite"
    console.print(f"[yellow]{path} exists.[/yellow]")
    console.print("Overwrite, rename, or abort?")
    choice = Prompt.ask(
        "",
        choices=["overwrite", "rename", "abort"],
        default="abort",
        console=console,
    )
    return choice
