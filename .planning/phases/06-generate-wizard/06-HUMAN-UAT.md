---
status: resolved
phase: 06-generate-wizard
source: [06-VERIFICATION.md]
started: 2026-04-05T17:36:31Z
updated: 2026-04-05T17:55:00Z
---

## Current Test

[all complete]

## Tests

### 1. Full generate flow (interactive)
expected: With a valid `ANTHROPIC_API_KEY`, running `harness-test generate CLAUDE.md` from the project root shows spinner "Generating spec...", resolves to a draft within 10-30 seconds, renders "[bold]Draft:[/bold]" with Syntax-highlighted JSON in a Panel, then shows the 5-option Refine menu (1=Accept, 2=Remove assertion, 3=Add target filter, 4=Regenerate with hint, 5=Edit in $EDITOR — matches plan spec).
result: [pass]

### 2. Accept draft + write
expected: At the Refine menu, pressing Enter (default "1" = Accept) and confirming the write prompt with Y shows "[green]Written:[/green] [cyan].harness-test/tests/claude_md.json[/cyan]" followed by "[dim]Tokens: N,NNN | Cost: $0.XXXX | Turns: 1[/dim]". File at `.harness-test/tests/claude_md.json` contains valid v2 JSON with `"version": "2.0"`.
result: [pass]

### 3. --dry-run with live API
expected: Running `harness-test generate CLAUDE.md --dry-run` prints valid v2 JSON to stdout. Field key is `"assert"` (not `"assert_"`). No file written. Exit code 0. Output is pipe-safe (plain `print()`, no Rich markup).
result: [pass]

### 4. Regenerate with hint (option 4)
expected: At the Refine menu, pressing 4 and entering a hint like "Also check scripts_exist for hook components" shows spinner "Regenerating...", per-turn cost line updates, new draft appears, and the regenerated spec reflects the hint.
result: [pass]

### 5. Ctrl+C after draft shown
expected: Running `harness-test generate CLAUDE.md` and pressing Ctrl+C after the Draft panel appears (inside the Refine menu) shows "[red]Aborted.[/red]" on one line, "[dim]No file written. Tokens: N | Cost: $N.NNNN[/dim]" on the next line. Exit code 1.
result: [pass]

## Summary

total: 5
passed: 5
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps
