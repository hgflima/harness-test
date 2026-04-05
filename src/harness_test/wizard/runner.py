"""Top-level wizard orchestrator (D-05 refine loop flow)."""

from pathlib import Path

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.spinner import Spinner
from rich.syntax import Syntax

from harness_test.models.component import HarnessComponent
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.wizard.output import (
    derive_output_path,
    emit_dry_run,
    resolve_collision,
    write_spec_to_file,
)
from harness_test.wizard.prompt import build_system_prompt
from harness_test.wizard.refine import (
    EditorFailure,
    ask_assertion_index,
    ask_hint,
    ask_refine_choice,
    ask_target_types,
    build_initial_user_message,
    build_refine_user_message,
    edit_in_editor,
    render_cost_line,
    render_draft,
    render_final_cost_summary,
    render_final_spec,
    render_refine_menu,
)
from harness_test.wizard.resolver import resolve_component
from harness_test.wizard.sdk_call import call_agent_for_draft
from harness_test.wizard.session import GenerateSession
from harness_test.wizard.validate import (
    WizardValidationExhausted,
    validate_or_retry,
)


async def _call_with_spinner(
    spinner_label: str,
    system_prompt: str,
    user_message: str,
    cwd: str,
    console: Console,
) -> tuple[TestSpecV2, int, float, int]:
    """Show spinner during validate_or_retry; returns (spec, turns, cost, tokens)."""
    spinner = Spinner("dots", text=spinner_label)
    with Live(
        spinner, console=console, refresh_per_second=10, transient=True
    ):
        async def agent_call(sp: str, um: str):
            return await call_agent_for_draft(sp, um, cwd=cwd)

        spec, turns, cost, tokens = await validate_or_retry(
            system_prompt=system_prompt,
            initial_user_message=user_message,
            call_agent=agent_call,
            max_attempts=3,
        )
    return spec, turns, cost, tokens


def _apply_remove_assertion(
    spec: TestSpecV2, index_1based: int
) -> TestSpecV2:
    """Return a new spec with assertion at 1-based index removed."""
    new_asserts = [
        a for i, a in enumerate(spec.assert_, start=1) if i != index_1based
    ]
    return TestSpecV2(
        version=spec.version,
        phase=spec.phase,
        description=spec.description,
        **{"assert": new_asserts},
    )


def _apply_add_target(
    spec: TestSpecV2, index_1based: int, targets: list[str]
) -> TestSpecV2:
    """Return a new spec with targets applied to assertion at 1-based index."""
    import copy

    new_asserts = []
    for i, a in enumerate(spec.assert_, start=1):
        if i == index_1based:
            # Re-validate with new target — use model_validate to re-run validators
            dumped = a.model_dump()
            dumped["target"] = targets
            new_a = type(a).model_validate(dumped)
            new_asserts.append(new_a)
        else:
            new_asserts.append(copy.deepcopy(a))
    return TestSpecV2(
        version=spec.version,
        phase=spec.phase,
        description=spec.description,
        **{"assert": new_asserts},
    )


async def generate_spec(
    harness_file: Path,
    project_root: Path,
    dry_run: bool,
    force: bool,
    output: Path | None,
    docs_root: Path,
    console: Console,
    editor: str | None = None,
) -> int:
    """Top-level wizard orchestrator. Returns process exit code.

    Raises on unhandled errors; caller translates to sys.exit.
    Exit codes:
      0: success (written, declined, or dry-run emitted)
      1: validation exhaustion, user Ctrl+C after draft shown
      2: unknown file, agents_md/memory refusal, missing docs
    """
    # Step 1: resolve component (raises WizardRefused / WizardUnknownFile → exit 2)
    component = resolve_component(target=harness_file, project_root=project_root)

    # Step 2: build system prompt (raises WizardDocsMissing → exit 2)
    system_prompt = build_system_prompt(docs_root=docs_root)

    # Step 3: read file content
    content = component.path.read_text(encoding="utf-8")

    # Step 4: initial agent call with spinner
    session = GenerateSession()
    initial_msg = build_initial_user_message(component=component, content=content)
    try:
        spec, turns, cost, tokens = await _call_with_spinner(
            "Generating spec…",
            system_prompt,
            initial_msg,
            cwd=str(project_root),
            console=console,
        )
    except WizardValidationExhausted as e:
        _render_validation_exhausted(e, console)
        return 1

    session.add_turn(tokens=tokens, cost=cost)

    # Step 5: dry-run short-circuits the refine loop — emit JSON and exit
    if dry_run:
        emit_dry_run(spec)
        return 0

    render_cost_line(tokens=tokens, cost=cost, console=console)
    console.print()  # section break (1 blank line)
    render_draft(spec, console)
    console.print()

    # Step 6: refine loop (interactive mode only)
    try:
        final_spec = await _refine_loop(
            initial_spec=spec,
            component=component,
            system_prompt=system_prompt,
            session=session,
            console=console,
            project_root=project_root,
            editor=editor,
        )
    except KeyboardInterrupt:
        console.print("[red]Aborted.[/red]")
        console.print(
            f"[dim]No file written. Tokens: {session.total_tokens:,} | "
            f"Cost: ${session.total_cost:.4f}[/dim]"
        )
        return 1
    except WizardValidationExhausted as e:
        _render_validation_exhausted(e, console)
        return 1

    # Step 7: interactive write prompt + collision handling
    output_path = derive_output_path(
        component=component, project_root=project_root, override=output
    )
    render_final_spec(final_spec, console)
    console.print()

    if force:
        should_write = True
    else:
        should_write = Confirm.ask(
            f"Write to [cyan]{output_path}[/cyan]?",
            default=True,
            console=console,
        )
    if not should_write:
        console.print("[dim]Not written.[/dim]")
        return 0

    # Collision resolution
    while True:
        decision = resolve_collision(output_path, force=force, console=console)
        if decision == "abort":
            console.print(
                "[dim]Write aborted. Existing file left unchanged.[/dim]"
            )
            return 0
        if decision == "rename":
            new_name = _prompt_rename(console)
            output_path = output_path.parent / new_name
            continue
        break  # "overwrite"

    write_spec_to_file(final_spec, output_path)
    console.print(f"[green]Written:[/green] [cyan]{output_path}[/cyan]")
    render_final_cost_summary(session, console)
    return 0


async def _refine_loop(
    initial_spec: TestSpecV2,
    component: HarnessComponent,
    system_prompt: str,
    session: GenerateSession,
    console: Console,
    project_root: Path,
    editor: str | None,
) -> TestSpecV2:
    """Unbounded refine loop until user accepts (D-08)."""
    current = initial_spec
    while True:
        render_refine_menu(console)
        choice = ask_refine_choice(console)
        if choice == "1":
            return current
        if choice == "5":
            try:
                current = edit_in_editor(current, editor=editor)
            except EditorFailure:
                console.print("[red]Could not open $EDITOR.[/red]")
                console.print(
                    "Set $EDITOR to your preferred editor (e.g., export EDITOR=vim) "
                    "and try again, or use options 1-4."
                )
            console.print()
            render_draft(current, console)
            console.print()
            continue
        # Options 2, 3, 4 → refinement (agent call for 3, 4; local for 2)
        if choice == "2":
            n = len(current.assert_)
            if n == 0:
                console.print("[dim]No assertions to remove.[/dim]")
                console.print()
                continue
            idx = ask_assertion_index(max_n=n, console=console)
            current = _apply_remove_assertion(current, index_1based=idx)
            console.print()
            render_draft(current, console)
            console.print()
            continue
        if choice == "3":
            n = len(current.assert_)
            if n == 0:
                console.print("[dim]No assertions to add targets to.[/dim]")
                console.print()
                continue
            idx = ask_assertion_index(max_n=n, console=console)
            targets = ask_target_types(console)
            current = _apply_add_target(
                current, index_1based=idx, targets=targets
            )
            console.print()
            render_draft(current, console)
            console.print()
            continue
        if choice == "4":
            hint = ask_hint(console)
            refine_msg = build_refine_user_message(
                previous_spec=current, component=component, hint=hint
            )
            spec, turns, cost, tokens = await _call_with_spinner(
                "Regenerating…",
                system_prompt,
                refine_msg,
                cwd=str(project_root),
                console=console,
            )
            session.add_turn(tokens=tokens, cost=cost)
            current = spec
            render_cost_line(tokens=tokens, cost=cost, console=console)
            console.print()
            render_draft(current, console)
            console.print()
            continue


def _prompt_rename(console: Console) -> str:
    return Prompt.ask("New filename", console=console)


def _render_validation_exhausted(
    e: WizardValidationExhausted, console: Console
) -> None:
    console.print(
        "[red]Validation failed after 3 attempts. Last error:[/red]"
    )
    console.print(f"  {e.last_error}")
    console.print("[dim]Last draft:[/dim]")
    try:
        syntax = Syntax(e.last_raw, "json", theme="monokai")
        console.print(Panel(syntax, padding=(1, 2)))
    except Exception:
        console.print(e.last_raw)
    console.print(
        f"[dim]Tokens: {e.cumulative_tokens:,} | "
        f"Cost: ${e.cumulative_cost:.4f}[/dim]"
    )
