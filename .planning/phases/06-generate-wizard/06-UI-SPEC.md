---
phase: 6
slug: generate-wizard
status: approved
shadcn_initialized: false
preset: none
created: 2026-04-05
reviewed_at: 2026-04-05
---

# Phase 6 — UI Design Contract

> Visual and interaction contract for the `harness-test generate` terminal wizard. This is a Rich-powered CLI wizard (not a web frontend). All tokens below describe **terminal surface area**: Rich text styles, theme colors, blank-line rhythm, and prompt copy.

---

## Design System

| Property | Value |
|----------|-------|
| Tool | none (terminal CLI, not web) |
| Preset | not applicable |
| Component library | Rich >=14.0 (already in `pyproject.toml`) |
| Icon library | none — ASCII + Rich styled text only |
| Font | terminal-native monospace (user's terminal font) |

**Reuses established Rich primitives** from `src/harness_test/cli.py`, `src/harness_test/reporter/formatter.py`, and `src/harness_test/runner_v2/display.py` (Phases 1, 2, 4). **Introduces new Rich primitives** for this phase: `rich.prompt.Prompt.ask`, `rich.prompt.Confirm.ask`, `rich.panel.Panel`, `rich.syntax.Syntax`, `rich.spinner.Spinner` / `rich.live.Live` with spinner renderable. All new primitives MUST follow the color + copywriting contracts below.

**Source of truth for existing Rich conventions:** `src/harness_test/cli.py:30-72` (`render_validation_table`), `src/harness_test/cli.py:247-282` (`_build_progress_table`), `src/harness_test/runner_v2/display.py` (`render_static_results`), `src/harness_test/cli.py:410-412` (cost-summary line format).

---

## Spacing Scale

Terminal CLI has no pixel scale. Spacing = **blank-line rhythm** between sections, indentation within sections, and panel padding. Declared values:

| Token | Value | Usage |
|-------|-------|-------|
| tight | 0 blank lines | Between related lines within a section (cost line under spinner, findings under FAIL row) |
| section | 1 blank line | Between distinct sections (`console.print()` with no args — already convention in `cli.py:397`, `cli.py:220`) |
| major | 2 blank lines | Never — avoid; too loose for CLI |
| indent-1 | 2 spaces | Findings/detail rows under a header line (matches `runner_v2/display.py:69` `f"    [dim]..."`) |
| indent-menu | 2 spaces | Refine-menu numbered items under "Refine:" header |
| panel-pad | `(1, 2)` (row, col) | Padding inside `Panel` when used for explanation / final spec — Rich default-equivalent |

**Rhythm rule:** Exactly ONE blank line between:
1. Agent explanation block and draft panel
2. Draft panel and cost line
3. Cost line and refine menu
4. Refine menu and next turn's spinner
5. Final spec panel and write-prompt

**Exceptions:** none. The wizard MUST NOT emit more than 1 consecutive blank line. The wizard MUST NOT print trailing blank lines before exit (matches `cli.py:397` `console.print()` single-blank pattern).

**Indentation convention:** 2-space indent for nested detail, copied from `runner_v2/display.py:69-71`. Refine menu items use 2-space indent. Findings in retry-exhausted error use 2-space indent.

---

## Typography

Terminal typography = **Rich text styles** (markup tags). Declared roles, mapped to existing codebase conventions:

| Role | Rich markup | Weight | Usage |
|------|-------------|--------|-------|
| Body | (no markup, terminal default) | regular | Default text: prompts, menu labels, prose explanations, summary lines |
| Bold | `[bold]...[/bold]` | bold | Section headers ("Draft:", "Refine:", "Validating…"); bold-red for critical failure ("[bold red]FAIL[/bold red]" per `runner_v2/display.py:64`) |
| Dim | `[dim]...[/dim]` | regular (dimmed) | Secondary metadata: cost summaries, footnotes, file paths in findings, inline hints ("[dim](default: 1)[/dim]"); matches `cli.py:410-412` pattern |
| Code | Rich `Syntax` lexer="json" theme="monokai" | regular (monospace) | The draft JSON spec + final spec preview. MUST use `Syntax` (not raw print) so JSON is colorized + line-counted |

**Line-height is terminal-native** (single rows). No multi-line-spacing decisions apply.

**Heading hierarchy (3 levels max):**
- **Level 1** (`[bold]Text:[/bold]`): "Draft:", "Refine:", "Final spec:" — section titles in the wizard flow
- **Level 2** (plain text with trailing colon): "Tokens:", "Cost:", "Turns:" — inline field labels inside summary lines
- **Level 3** (dim): `[dim]..[/dim]` — tertiary metadata below a bold label

**No ALL-CAPS except:** status words from existing convention (PASS, FAIL, ERROR, TIMEOUT per `runner_v2/display.py:98-102`). Wizard does not introduce new ALL-CAPS labels.

---

## Color

Rich theme palette. Terminal CLI has no "60/30/10 surface split" — instead: **dominant = terminal default (unstyled), secondary = dim, accent = semantic colors**. Strictly follows existing project conventions from `cli.py` and `reporter/formatter.py`.

| Role | Rich color | Usage |
|------|-----------|-------|
| Dominant (60%) | terminal default (no markup) | All body prose, prompts, menu labels, neutral status (the bulk of wizard output) |
| Secondary (30%) | `dim` | Cost summaries, file paths, inline hints, defaults display, footnotes (matches `cli.py:410-412`, `runner_v2/display.py:69`) |
| Accent (10%) | `cyan` | Component names, spec filenames, primary identifiers (matches `cli.py:53` Table style="cyan", `runner_v2/display.py:39` Spec column, `runner_v2/display.py:65` spec_file.name) |
| Success | `green` | Only for "Written: <path>" confirmation + terminal success states (matches `cli.py:408` `[green]` passed summary, `runner_v2/display.py:100` PASS label) |
| Warning | `yellow` | Retry-in-progress spinner label ("Retrying after validation error…") + non-fatal warnings (matches `cli.py:50` warning severity, `cli.py:263` ERROR status) |
| Error | `red` | Validation-failed-after-retries error block, unknown-file refusal, agents_md/memory refusal, abort message, user-interrupt line (matches `cli.py:130` `[red]Error:[/red]`, `runner_v2/display.py:63` `[bold red]FAIL[/bold red]`) |
| Info | `blue` | Reserved — NOT used by this wizard (reserved for future validator "info" severity per `cli.py:50`). Wizard MUST NOT introduce blue. |

**Accent (cyan) reserved for:**
1. Component paths in the agent's explanation block (e.g., "[cyan]skills/foo/SKILL.md[/cyan]")
2. Spec filename in the "Write to …?" prompt (e.g., "[cyan].harness-test/tests/foo.json[/cyan]")
3. "Written: [cyan]<path>[/cyan]" success line

**Cyan MUST NOT be used for:** menu items, prompts, prose explanation, generic status text, assertion names (assertion names stay unstyled or `white` per `runner_v2/display.py:40`).

**Destructive styling:**
- Overwrite-collision prompt uses `[yellow]...[/yellow]` on the WARNING word and default action stays "abort" (safe default), matching the existing `[yellow]WARNING[/yellow]` convention
- Retry-exhausted error uses `[red]` for the error heading
- Ctrl+C abort line uses `[red]` on the "Aborted." word

**Color usage budget per refine turn:** dim ≤3 lines, cyan ≤2 lines, red 0 (happy path), yellow 0 (happy path), green 0 until final write. Keeps the terminal quiet; color draws the eye only to cost + identifiers.

---

## Copywriting Contract

All user-facing strings for Phase 6, prescriptive and exact. **These strings are the contract**: planner and executor MUST copy them verbatim (modulo format-string substitution).

### Spinner labels (D-10)

| State | Exact copy |
|-------|-----------|
| First-turn agent call | `Generating spec…` |
| Refinement-turn agent call | `Regenerating…` |
| Validation-retry agent call | `Retrying after validation error…` |

Spinner uses Rich `Spinner("dots")` renderable inside `Live(refresh_per_second=10)` (mirrors `cli.py:366` `Live(..., refresh_per_second=4)` but faster for spinner smoothness).

### Cost summary (D-08, D-10)

**Per-turn line (printed after each agent call, even on retry):**
```
[dim]Tokens: {tokens:,} | Cost: ${cost:.4f}[/dim]
```

**Final session summary (printed once at end, after write or on retry exhaustion):**
```
[dim]Tokens: {total_tokens:,} | Cost: ${total_cost:.4f} | Turns: {turns}[/dim]
```

Format matches `cli.py:410-412` exactly (same label names, same separator `" | "`, same `{:,}` thousands formatting, same 4-decimal USD).

### Agent explanation block (D-09)

**Rendered as:** plain body text above the draft panel, 2-3 sentences. No panel, no markup except optional `[cyan]` on component-type mentions and `[bold]` on the component type word. Example produced by agent (NOT a template — agent writes this fresh per component):

> This is a **skill** ([cyan]SKILL.md[/cyan]). Frontmatter failures are the most common skill issue, so I included `frontmatter_valid` targeting `skill`. The skill has no hook references, so I skipped `scripts_exist`.

Agent-generated copy MUST: start with "This is a", mention the `component_type` as bold, end without trailing period on the last clause only if ending with an assertion name.

### Draft preview label (D-05)

Rendered above the `Syntax`-highlighted JSON panel:
```
[bold]Draft:[/bold]
```

Trailing colon, bold markup, no blank padding. One blank line between label and panel.

### Refine menu (D-07) — EXACT rendering

```
[bold]Refine:[/bold]
  1) Accept
  2) Remove an assertion
  3) Add target filter
  4) Regenerate with a hint
  5) Edit in $EDITOR
```

Then `Prompt.ask` call:
```
[1]: 
```

- 2-space indent on each numbered item
- `)` after the digit (not `.`, matches CONTEXT.md D-07 sketch)
- Label words are imperative-verb-first: **Accept / Remove / Add / Regenerate / Edit**
- `[1]:` shows default-choice in brackets per Rich `Prompt.ask(default="1")` convention
- Accept default on bare Enter

### Sub-prompts per menu option

| Menu # | Sub-prompt copy |
|--------|-----------------|
| 2) Remove | `Which assertion to remove? [1-{N}]: ` (list assertions numbered 1..N above the prompt) |
| 3) Add target | `Which assertion? [1-{N}]: ` then `Target component types (comma-separated): ` |
| 4) Regenerate | `Hint for regeneration: ` (free-text input, empty string rejected with "Hint cannot be empty. Press Ctrl+C to abort.") |
| 5) Edit | (no sub-prompt — opens `$EDITOR` directly; on editor-exit, re-validate and show the diff-less updated draft) |

### Empty state

There is NO "empty state" surface for this wizard in the conventional sense (no lists, no grids). The closest analogue is **no assertions generated** in the first-turn draft. In that case, the agent returns a valid spec with `assert: []` and the explanation block MUST contain a sentence warning the user. Example agent output (not a template):

> This component has no applicable static assertions — the draft `assert` list is empty. Choose option 4 to give the agent a hint, or accept to write an empty-assertion spec.

### Primary CTA — final write-prompt (D-11)

Rendered after user picks "1) Accept":

```
[bold]Final spec:[/bold]
{Syntax panel with JSON}

Write to [cyan]{output_path}[/cyan]? [Y/n]: 
```

- Uses Rich `Confirm.ask(default=True)` → displays `[Y/n]` (capital Y = default)
- Uppercase "Write" verb-first, lowercase "to" preposition
- `{output_path}` wrapped in `[cyan]`
- Bare Enter writes the file (default=True); `n` aborts without writing (exit 0 on explicit decline)

**Post-write confirmation (exit 0):**
```
[green]Written:[/green] [cyan]{output_path}[/cyan]
[dim]Tokens: {tokens:,} | Cost: ${cost:.4f} | Turns: {turns}[/dim]
```

**Decline (user picks `n`, exit 0):**
```
[dim]Not written.[/dim]
```

No cost line on decline — user gets quiet exit (matches "abort" philosophy).

### Error states (each a single paragraph, red heading, no panel)

| Scenario | Exact copy |
|----------|-----------|
| D-03: agents_md/memory refusal | `[red]No static assertions currently apply to {component_type} components.[/red]\nPass a CLAUDE.md, SKILL.md, hook script, or subagent file.` |
| D-04: unknown file | `[red]File {path} is not a recognized harness component.[/red]\nExpected: CLAUDE.md, SKILL.md, hook script from settings.json, or .claude/agents/*.md.` |
| D-15: retry-exhausted | `[red]Validation failed after 3 attempts. Last error:[/red]\n  {formatted_pydantic_error}\n[dim]Last draft:[/dim]\n{Syntax panel with failing JSON}\n[dim]Tokens: {tokens:,} \| Cost: ${cost:.4f}[/dim]` |
| Ctrl+C abort (before write) | `[red]Aborted.[/red]\n[dim]No file written. Tokens: {tokens:,} \| Cost: ${cost:.4f}[/dim]` |
| Editor-launch failure ($EDITOR unset or process fails) | `[red]Could not open $EDITOR.[/red]\nSet $EDITOR to your preferred editor (e.g., export EDITOR=vim) and try again, or use options 1-4.` |
| User cancels overwrite collision | `[dim]Write aborted. Existing file left unchanged.[/dim]` |

**Error state format rules:**
1. All error headings end with a period.
2. All errors have a **next-step sentence** after the heading (what the user should do), per CLAUDE.md-style "error + solution path" convention.
3. File paths in error messages are NOT color-styled (they are inside the red heading or a dim footer; avoiding nested markup).
4. No stack traces shown — errors are translated to operator-friendly prose.

### Destructive actions

Two destructive surfaces in this phase. Both require explicit confirmation.

| Action | Confirmation surface |
|--------|---------------------|
| **Overwrite existing spec file (D-19)** | `Prompt.ask` with choices: `overwrite`, `rename`, `abort`. Default: `abort` (safe). Exact copy: `[yellow]{output_path} exists.[/yellow]\nOverwrite, rename, or abort? [overwrite/rename/abort]: ` default `abort`. On `rename`, ask `New filename: ` and retry collision check. `--force` flag bypasses entirely and writes silently (matches `--force` convention). |
| **Write file to disk (any write)** | The `Confirm.ask` "Write to …? [Y/n]:" IS the confirmation. `--yes`/`--force` bypass. `--dry-run` never reaches this surface (prints to stdout only). |

**There is no "delete" action** in this phase. The wizard only creates/overwrites files.

### Hint-input validation (menu option 4)

| Input | Response |
|-------|----------|
| Empty string (bare Enter) | `[red]Hint cannot be empty.[/red] Press Ctrl+C to abort.` then re-ask |
| Whitespace-only | same as empty |
| Valid text (≥1 non-whitespace char) | Accept and feed to agent |

### Target-filter validation (menu option 3)

| Input | Response |
|-------|----------|
| Empty string | `[red]Target list cannot be empty.[/red] Enter comma-separated component types (e.g., skill,claude_md).` then re-ask |
| Unknown component_type | `[red]Unknown component_type: '{value}'.[/red] Valid: claude_md, skill, hook, subagent, agents_md, memory.` then re-ask (closed vocabulary per `HarnessComponent` discriminated union) |
| Valid list | Accept |

---

## Interaction Contract (CLI-specific surface)

Not in the web-frontend template, but CRITICAL for this phase. Lists every interactive surface the executor MUST implement.

| Interaction | Mechanism | Library | Default | Abort |
|-------------|-----------|---------|---------|-------|
| Refine menu selection | `Prompt.ask(choices=["1","2","3","4","5"], default="1")` | `rich.prompt.Prompt` | `1` (Accept) | Ctrl+C → exit 1 with `[red]Aborted.[/red]` |
| "Which assertion to remove?" | `Prompt.ask` with int-range validation | `rich.prompt.IntPrompt` or `Prompt.ask` with custom validator | none | Ctrl+C → re-show menu (don't exit wizard) |
| Hint free-text | `Prompt.ask` with non-empty-string validator | `rich.prompt.Prompt` | none | Ctrl+C → re-show menu |
| Target component-types | `Prompt.ask` with comma-split + closed-vocabulary validator | `rich.prompt.Prompt` | none | Ctrl+C → re-show menu |
| Write-to confirmation | `Confirm.ask(default=True)` | `rich.prompt.Confirm` | `Y` | `n` → exit 0 with "Not written." |
| Overwrite collision | `Prompt.ask(choices=["overwrite","rename","abort"], default="abort")` | `rich.prompt.Prompt` | `abort` | `abort` → exit 0 with "Write aborted." |
| `$EDITOR` handoff | `subprocess.run([$EDITOR, tempfile])` with `check=False` | stdlib | user's editor | editor exit nonzero → treat as no-change, re-show menu |
| Spinner (agent call) | `Live(Spinner("dots"), refresh_per_second=10)` context manager | `rich.live.Live` + `rich.spinner.Spinner` | N/A | Ctrl+C → kill spinner + exit 1 (per Rich default signal handling) |

**Ctrl+C semantics:**
- **Before first draft shown:** exit 2 (config-class abort, no cost incurred)
- **Inside refine loop (after draft shown):** exit 1 with `[red]Aborted.[/red]` and final cost line
- **Inside sub-prompt (menu 2/3/4):** return to refine menu (NOT exit)
- **Inside `$EDITOR`:** depends on $EDITOR — `check=False` means we never raise; editor-abort treated as no-change

**Turn boundary timing:**
- Each refine turn: spinner start → agent call (with 3-retry inner loop) → spinner stop → print cost line → print explanation → print Draft panel → print blank line → print refine menu → await input
- Retry attempts WITHIN a turn do NOT print their own cost line; only the final (successful or exhausted) attempt prints cost. This prevents noise during auto-retry (matches D-13 "user never sees the failure unless all retries exhaust").

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| not applicable | N/A | Not a shadcn project |

This is a Python Rich-based CLI. No shadcn, no npm-package-based UI registry. All Rich primitives come from the `rich>=14.0` dependency already vendored in `pyproject.toml`.

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending
