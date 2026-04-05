---
phase: 06-generate-wizard
verified: 2026-04-05T17:36:31Z
human_verified: 2026-04-05T17:55:00Z
status: passed
score: 3/3 success criteria verified (automated + human)
human_verification:
  - test: "Run `harness-test generate CLAUDE.md` against a real Claude API key"
    expected: "Wizard scans the file, calls Agent SDK, shows spinner 'Generating spec...', renders Draft panel, presents the 5-option Refine menu"
    why_human: "Agent SDK requires a live API call; cannot mock in static verification"
  - test: "Accept the draft (press 1 or Enter), verify write prompt 'Write to .harness-test/tests/claude_md.json? [Y/n]'"
    expected: "File written to .harness-test/tests/claude_md.json; final output shows '[green]Written:[/green] [cyan]<path>[/cyan]' then cost summary line"
    why_human: "Requires live SDK + interactive stdin to exercise the full accept-and-write path"
  - test: "Run `harness-test generate CLAUDE.md --dry-run` with a real API key"
    expected: "Valid v2 JSON printed to stdout with 'assert' (not 'assert_') key. No file written. Exit code 0."
    why_human: "Requires live Agent SDK call to generate the actual JSON spec"
  - test: "Exercise option 4 (Regenerate with a hint) in the refine loop"
    expected: "Spinner shows 'Regenerating...', new draft appears, per-turn cost line updates"
    why_human: "Requires interactive terminal + live SDK for the regeneration turn"
  - test: "Press Ctrl+C during the refine loop (after draft is shown)"
    expected: "Output shows '[red]Aborted.[/red]' followed by '[dim]No file written. Tokens: N | Cost: $N[/dim]'. Exit code 1."
    why_human: "Requires interactive terminal to send SIGINT at the correct point in the refine loop"
---

# Phase 6: Generate Wizard Verification Report

**Phase Goal:** Users can run `harness-test generate <harness-file>` to have Claude generate a valid v2 JSON test spec for any harness component
**Verified:** 2026-04-05T17:36:31Z
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (from ROADMAP.md Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `harness-test generate <harness-file>` scans the target harness file, invokes Agent SDK with documentation context, and produces a valid v2 JSON spec | ? HUMAN NEEDED | All mechanical parts verified (resolver, prompt builder, sdk_call, validate_or_retry wired end-to-end). Live API call cannot be automated. |
| 2 | `--dry-run` displays the proposed JSON spec to stdout without writing any file | ? HUMAN NEEDED | `emit_dry_run()` uses `print()` (pipe-safe); test `test_generate_dry_run_prints_json` passes with mock; confirmed `"assert"` not `"assert_"` in output. Live end-to-end requires API key. |
| 3 | Generated specs pass v2 model validation before being written to disk | ✓ VERIFIED | `validate_or_retry()` calls `TestSpecV2.model_validate_json()` per attempt; validation exhaustion raises `WizardValidationExhausted` with `exit_code=1`; test `test_validates_on_first_attempt`, `test_raises_exhausted_after_3_attempts` pass. |

**Score:** 1/3 fully automated, 3/3 mechanically verified (2 require live API call for end-to-end confirmation)

### Required Artifacts

All artifacts from both plan `must_haves` sections verified at all three levels (exists, substantive, wired).

**Plan 06-01 Artifacts:**

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/harness_test/wizard/__init__.py` | Public wizard package API re-exports | ✓ VERIFIED | Exports all 15 public symbols; `GenerateSession`, all exceptions, all functions |
| `src/harness_test/wizard/session.py` | GenerateSession Pydantic model | ✓ VERIFIED | `class GenerateSession` with `add_turn(tokens, cost)`, all fields zero-initialized |
| `src/harness_test/wizard/resolver.py` | Component resolution via scan_project() | ✓ VERIFIED | `def resolve_component`, dual `.resolve()` path matching, `REFUSED_TYPES` frozenset |
| `src/harness_test/wizard/prompt.py` | System prompt builder loading docs verbatim | ✓ VERIFIED | `def build_system_prompt`, loads `assertions.md` + `schema.json` via `Path.read_text()` |
| `src/harness_test/wizard/sdk_call.py` | Async query() wrapper | ✓ VERIFIED | `async def call_agent_for_draft`, omits `setting_sources`, uses `permission_mode="default"`, `max_turns=1` |
| `src/harness_test/wizard/validate.py` | Validation retry loop | ✓ VERIFIED | `def validate_or_retry`, `extract_json()`, 3-attempt loop with Pydantic feedback injection |

**Plan 06-02 Artifacts:**

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/harness_test/wizard/output.py` | Output path derivation + collision + file write + dry-run emit | ✓ VERIFIED | `def derive_output_path` (with `_SPECIAL_STEMS`), `emit_dry_run`, `write_spec_to_file`, `resolve_collision` |
| `src/harness_test/wizard/refine.py` | Refine loop state machine + $EDITOR escape + sub-prompts | ✓ VERIFIED | `def refine_loop` (as `_refine_loop` in runner), all render/ask functions, `edit_in_editor`, `EditorFailure` |
| `src/harness_test/wizard/runner.py` | Top-level generate() orchestrator | ✓ VERIFIED | `def generate_spec` — full pipeline: resolve → prompt → agent → dry-run check → refine → write |
| `src/harness_test/cli.py` | New generate() Typer command | ✓ VERIFIED | `def generate(` at line 477 with all 4 options (harness_file, dry_run, output, force) |
| `src/harness_test/main.py` | app.command() registration | ✓ VERIFIED | `app.command()(generate)` at line 17 |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `wizard/resolver.py` | `harness_test.scanner.scan_project` | `from harness_test.scanner import scan_project` + call at line 58 | ✓ WIRED | `scan_project(project_root)` called in `resolve_component` body |
| `wizard/validate.py` | `harness_test.models.test_spec_v2.TestSpecV2` | `TestSpecV2.model_validate_json` at line 96 | ✓ WIRED | Called once per retry attempt on the extracted `spec` from wrapper JSON |
| `wizard/sdk_call.py` | `claude_agent_sdk.query` | `from claude_agent_sdk import ... query` + `async for message in query(...)` | ✓ WIRED | Imported from package, called with `ClaudeAgentOptions` — no `setting_sources` |
| `cli.py` | `harness_test.wizard.runner.generate_spec` | `from harness_test.wizard import ... generate_spec` + `asyncio.run(generate_spec(...))` | ✓ WIRED | Lazy import at line 517 inside `generate()` body; called via `asyncio.run` |
| `main.py` | `harness_test.cli.generate` | `from harness_test.cli import ... generate` + `app.command()(generate)` | ✓ WIRED | Both import and registration present (lines 5 and 17) |
| `wizard/runner.py` | `harness_test.wizard.validate.validate_or_retry` | `from harness_test.wizard.validate import validate_or_retry` + call in `_call_with_spinner` | ✓ WIRED | Called at line 60 inside spinner wrapper |
| `wizard/runner.py` | `harness_test.wizard.refine.refine_loop` | All refine functions imported + `_refine_loop` internal | ✓ WIRED | `_refine_loop` called at line 164 in `generate_spec` |

### Data-Flow Trace (Level 4)

Not applicable — this phase produces a CLI command backed by Agent SDK (external data source). The data flow is: user harness file → agent → JSON spec → Pydantic validation → disk. The full flow requires a live API call (see Human Verification).

### Behavioral Spot-Checks (Step 7b)

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| `generate` appears in CLI help | `PYTHONPATH=src uv run harness-test --help \| grep generate` | `generate  Generate a v2 JSON test spec for a harness component via Claude.` | ✓ PASS |
| `generate --help` shows all options | `PYTHONPATH=src uv run harness-test generate --help` | Shows `--dry-run`, `--output`, `--force`, `--project-dir` | ✓ PASS |
| 54 wizard tests pass | `PYTHONPATH=src uv run pytest tests/test_wizard/ tests/test_cli_generate.py` | `54 passed, 2 warnings in 0.28s` | ✓ PASS |
| Full suite 421 tests pass | `PYTHONPATH=src uv run pytest tests/` | `421 passed, 12 warnings in 0.64s` | ✓ PASS |
| Wizard package 0 pyright errors | `PYTHONPATH=src uv run pyright src/harness_test/wizard/` | `0 errors, 0 warnings, 0 informations` | ✓ PASS |
| New files pass ruff | `uv run ruff check src/harness_test/wizard/ tests/test_wizard/ tests/test_cli_generate.py` | `All checks passed!` | ✓ PASS |
| `--dry-run` emits valid JSON with `assert` key (mock) | `test_generate_dry_run_prints_json` | `"assert"` present, `"assert_"` absent, `"version": "2.0"` present | ✓ PASS |
| Unknown file exits 2 | `test_generate_unknown_file_exits_2` | exit_code=2, "is not a recognized harness component" in output | ✓ PASS |
| agents_md refusal exits 2 | `test_generate_agents_md_refusal_exits_2` | exit_code=2, "No static assertions currently apply to agents_md components" | ✓ PASS |
| Missing docs exits 2 | `test_generate_missing_docs_exits_2` | exit_code=2, "assertions.md" or "docs" in output | ✓ PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| WIZ-01 | 06-01-PLAN.md, 06-02-PLAN.md | `harness-test generate <harness-file>` scans the harness, uses Agent SDK + documentation as context, and guides the user to generate a valid JSON spec | ✓ SATISFIED (mechanical) / ? LIVE API NEEDED | All mechanical layers wired: resolver, prompt, SDK wrapper, retry loop, refine UI, CLI command. End-to-end requires live API call. |
| WIZ-02 | 06-02-PLAN.md | `--dry-run` shows the proposed JSON without writing to disk | ✓ SATISFIED (mechanical) / ? LIVE API NEEDED | `emit_dry_run()` uses `print()`, short-circuits refine loop before any file write. Mock test confirms `assert` key and exit 0. |

**No orphaned requirements found.** REQUIREMENTS.md traceability table maps WIZ-01 and WIZ-02 to Phase 6 only. Both plans claim coverage of both requirements.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `src/harness_test/cli.py` | 574-576 | `except KeyboardInterrupt: raise SystemExit(2)` | ℹ️ Info | CLI-level Ctrl+C handler (pre-draft or before asyncio.run) exits 2. Runner-level Ctrl+C (during refine loop, after draft shown) correctly exits 1. The plan truth specifies exit 1 for Ctrl+C; this only fires for interrupts during component resolution or doc loading — a narrow edge case with acceptable semantics. Not a blocker. |

**No TODO/FIXME/placeholder patterns found in wizard package.**
**No empty return stubs found in wizard package.**

### Human Verification Required

The following items require a live Claude API key and interactive terminal. All automated layers are verified — these tests confirm the live Agent SDK integration works end-to-end.

#### 1. Full Generate Flow (Interactive)

**Test:** With a valid `ANTHROPIC_API_KEY`, run `harness-test generate CLAUDE.md` from the project root.
**Expected:** Spinner shows "Generating spec...", resolves to a draft within 10-30 seconds, renders "[bold]Draft:[/bold]" with Syntax-highlighted JSON in a Panel, then shows the 5-option Refine menu.
**Why human:** Agent SDK requires live network call; cannot be mocked in static verification.

#### 2. Accept Draft + Write

**Test:** At the Refine menu from test 1, press Enter (default "1" = Accept). Confirm the write prompt with Y.
**Expected:** "[green]Written:[/green] [cyan].harness-test/tests/claude_md.json[/cyan]" followed by "[dim]Tokens: N,NNN | Cost: $0.XXXX | Turns: 1[/dim]". File at `.harness-test/tests/claude_md.json` contains valid v2 JSON with `"version": "2.0"`.
**Why human:** Write path + cost display requires live session data.

#### 3. --dry-run with Live API

**Test:** Run `harness-test generate CLAUDE.md --dry-run`.
**Expected:** Valid v2 JSON printed to stdout. Field key is `"assert"` (not `"assert_"`). No file written. Exit code 0. Output is pipe-safe (plain `print()`, no Rich markup).
**Why human:** Live API call required to confirm agent output is properly extracted and printed.

#### 4. Regenerate with Hint (Option 4)

**Test:** At the Refine menu, press 4, enter a hint such as "Also check scripts_exist for hook components".
**Expected:** Spinner shows "Regenerating...", per-turn cost line updates, new draft appears. The regenerated spec reflects the hint.
**Why human:** Second agent turn requires live API; cannot mock the regeneration semantics.

#### 5. Ctrl+C After Draft Shown

**Test:** Run `harness-test generate CLAUDE.md` and press Ctrl+C after the Draft panel appears (inside the Refine menu).
**Expected:** "[red]Aborted.[/red]" on one line, "[dim]No file written. Tokens: N | Cost: $N.NNNN[/dim]" on the next line. Exit code 1.
**Why human:** Requires live interactive terminal + SIGINT at a specific point in execution.

### Gaps Summary

No blocking gaps found. All artifacts exist, are substantive (non-stub), properly wired, and the 54 wizard-specific tests pass alongside the 421-test full suite with zero regressions. Both WIZ-01 and WIZ-02 are mechanically satisfied.

The only open items are the five human verification tests above, all of which require a live Agent SDK API call. The `status: human_needed` reflects that the live end-to-end flow (the core user experience of the wizard) has not been manually exercised — not that any code is missing or broken.

The ℹ️ Info anti-pattern (CLI-level `KeyboardInterrupt` exits 2 vs runner-level exits 1) is not a blocker. It affects only the narrow case of Ctrl+C during component resolution before the first agent call — a case the plan's success criteria does not directly test.

---

_Verified: 2026-04-05T17:36:31Z_
_Verifier: Claude (gsd-verifier)_
