"""Refine loop state machine + $EDITOR escape hatch + sub-prompts (D-05, D-07, D-08).

EXACT copy from 06-UI-SPEC.md — do NOT paraphrase any user-facing strings.
"""

import json as json_lib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.syntax import Syntax

from harness_test.models.component import HarnessComponent
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.wizard.session import GenerateSession


# Closed vocabulary per HarnessComponent discriminated union
_VALID_COMPONENT_TYPES: frozenset[str] = frozenset(
    {"claude_md", "skill", "hook", "subagent", "agents_md", "memory"}
)


class EditorFailure(Exception):
    """Raised when $EDITOR is unset AND fallback vi is missing."""


def _spec_to_json_text(spec: TestSpecV2) -> str:
    """Serialize spec with by_alias=True (Pitfall 1)."""
    return json_lib.dumps(spec.model_dump(by_alias=True), indent=2)


def render_draft(spec: TestSpecV2, console: Console) -> None:
    """Render draft preview: '[bold]Draft:[/bold]' label + Syntax panel."""
    console.print("[bold]Draft:[/bold]")
    json_text = _spec_to_json_text(spec)
    syntax = Syntax(json_text, "json", theme="monokai", line_numbers=False)
    console.print(Panel(syntax, padding=(1, 2)))


def render_final_spec(spec: TestSpecV2, console: Console) -> None:
    """Render final spec preview: '[bold]Final spec:[/bold]' label + Syntax panel."""
    console.print("[bold]Final spec:[/bold]")
    json_text = _spec_to_json_text(spec)
    syntax = Syntax(json_text, "json", theme="monokai", line_numbers=False)
    console.print(Panel(syntax, padding=(1, 2)))


def render_cost_line(tokens: int, cost: float, console: Console) -> None:
    """Print per-turn cost line (D-10). EXACT UI-SPEC format."""
    console.print(f"[dim]Tokens: {tokens:,} | Cost: ${cost:.4f}[/dim]")


def render_final_cost_summary(session: GenerateSession, console: Console) -> None:
    """Print final session cost summary (D-10)."""
    console.print(
        f"[dim]Tokens: {session.total_tokens:,} | "
        f"Cost: ${session.total_cost:.4f} | "
        f"Turns: {session.turns}[/dim]"
    )


def render_refine_menu(console: Console) -> None:
    """Print the refine menu header + 5 numbered items. EXACT UI-SPEC copy."""
    console.print("[bold]Refine:[/bold]")
    console.print("  1) Accept")
    console.print("  2) Remove an assertion")
    console.print("  3) Add target filter")
    console.print("  4) Regenerate with a hint")
    console.print("  5) Edit in $EDITOR")


def ask_refine_choice(console: Console) -> str:
    """Ask for refine menu choice. Returns '1'..'5'. Default '1'."""
    return Prompt.ask(
        "",
        choices=["1", "2", "3", "4", "5"],
        default="1",
        console=console,
    )


def ask_assertion_index(max_n: int, console: Console) -> int:
    """Ask 'Which assertion to remove? [1-{N}]:' until a valid int in range."""
    while True:
        raw = Prompt.ask(
            f"Which assertion to remove? [1-{max_n}]",
            console=console,
        )
        try:
            idx = int(raw)
        except ValueError:
            console.print(
                f"[red]Enter a number between 1 and {max_n}.[/red]"
            )
            continue
        if 1 <= idx <= max_n:
            return idx
        console.print(
            f"[red]Enter a number between 1 and {max_n}.[/red]"
        )


def ask_hint(console: Console) -> str:
    """Ask for regeneration hint; reject empty/whitespace-only."""
    while True:
        hint = Prompt.ask("Hint for regeneration", console=console)
        if hint and hint.strip():
            return hint
        console.print(
            "[red]Hint cannot be empty.[/red] Press Ctrl+C to abort."
        )


def ask_target_types(console: Console) -> list[str]:
    """Ask 'Target component types (comma-separated):' until all valid."""
    while True:
        raw = Prompt.ask(
            "Target component types (comma-separated)", console=console
        )
        if not raw or not raw.strip():
            console.print(
                "[red]Target list cannot be empty.[/red] "
                "Enter comma-separated component types (e.g., skill,claude_md)."
            )
            continue
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        invalid = [p for p in parts if p not in _VALID_COMPONENT_TYPES]
        if invalid:
            console.print(
                f"[red]Unknown component_type: '{invalid[0]}'.[/red] "
                f"Valid: claude_md, skill, hook, subagent, agents_md, memory."
            )
            continue
        return parts


def edit_in_editor(spec: TestSpecV2, editor: str | None = None) -> TestSpecV2:
    """Open spec in $EDITOR, re-validate on return (D-07 option 5).

    Raises EditorFailure if $EDITOR is unset AND fallback 'vi' is not available.
    Uses subprocess.run(check=False) so editor aborts are treated as no-change.
    """
    chosen_editor = editor or os.environ.get("EDITOR") or os.environ.get("VISUAL")
    if chosen_editor is None:
        if shutil.which("vi") is None:
            raise EditorFailure(
                "$EDITOR is not set and 'vi' is not available in PATH."
            )
        chosen_editor = "vi"

    json_text = _spec_to_json_text(spec)
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as tf:
        tf.write(json_text)
        tmp_path = Path(tf.name)

    try:
        result = subprocess.run([chosen_editor, str(tmp_path)], check=False)
        if result.returncode != 0:
            # Editor aborted — return original spec unchanged
            return spec
        edited_text = tmp_path.read_text(encoding="utf-8")
        try:
            return TestSpecV2.model_validate_json(edited_text)
        except Exception:
            # Invalid JSON after edit — return original (could be enhanced to
            # re-prompt later; for v1 we keep the prior draft).
            return spec
    finally:
        tmp_path.unlink(missing_ok=True)


def build_initial_user_message(
    component: HarnessComponent, content: str
) -> str:
    """Build the initial user message for the agent from component metadata + content."""
    return (
        f"Generate a v2 JSON spec for this harness component.\n"
        f"\n"
        f"component_type: {component.component_type}\n"
        f"path: {component.path}\n"
        f"\n"
        f"=== file content ===\n"
        f"{content}\n"
        f"=== end file content ===\n"
    )


def build_refine_user_message(
    previous_spec: TestSpecV2, component: HarnessComponent, hint: str
) -> str:
    """Build a refinement user message: previous draft + user's hint."""
    prev_json = _spec_to_json_text(previous_spec)
    return (
        f"Refine this v2 JSON spec based on the user's hint.\n"
        f"\n"
        f"component_type: {component.component_type}\n"
        f"path: {component.path}\n"
        f"\n"
        f"=== previous draft ===\n"
        f"{prev_json}\n"
        f"=== end previous draft ===\n"
        f"\n"
        f"user hint: {hint}\n"
    )
