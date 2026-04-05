---
phase: 06-generate-wizard
plan: 02
subsystem: testing
tags: [claude-agent-sdk, wizard, typer, rich, pydantic, cli, json-authoring]

# Dependency graph
requires:
  - phase: 06-generate-wizard
    provides: wizard foundation package (GenerateSession, resolve_component, build_system_prompt, call_agent_for_draft, validate_or_retry, exceptions)
  - phase: 05-documentation
    provides: docs/assertions.md + docs/schema.json verbatim artifacts for system prompt
  - phase: 04-static-execution-bridge-cli
    provides: TestSpecV2 strict validation via ASSERTION_REGISTRY
provides:
  - harness-test generate CLI command (Typer) wired to wizard package
  - Output path derivation with CLAUDE.md → claude_md.json special-case
  - Dry-run stdout emit via print() (not console.print) per CLAUDE.md convention
  - Interactive refine loop (Accept / Remove / Add target / Regenerate / $EDITOR)
  - $EDITOR escape hatch with fallback to vi and EditorFailure exception
  - Collision resolution prompt (overwrite/rename/abort) with safe "abort" default
  - Spinner-wrapped async agent calls ("Generating spec…" / "Regenerating…")
  - End-to-end exit code mapping: 0=success, 1=validation exhausted/Ctrl+C, 2=refused/unknown/missing-docs
affects: [future-wizard-enhancements, phase-07-examples]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Dry-run short-circuits the refine loop (non-interactive semantics: one-shot JSON emit)"
    - "Spinner=Live(Spinner('dots'), transient=True, refresh_per_second=10) wraps await validate_or_retry"
    - "Rich Prompt.ask with choices=[...] + default=safe-choice for user confirmations"
    - "$EDITOR escape hatch: NamedTemporaryFile(suffix='.json') → subprocess.run(check=False) → model_validate_json → fallback-original-on-failure"
    - "Typer --force/--yes dual alias follows existing harness-test run conventions"
    - "spec.model_dump(by_alias=True) + json.dumps(indent=2) for ALL spec serialization (Pitfall 1 round-trip safety)"

key-files:
  created:
    - src/harness_test/wizard/output.py
    - src/harness_test/wizard/refine.py
    - src/harness_test/wizard/runner.py
    - tests/test_wizard/test_output.py
    - tests/test_wizard/test_refine.py
    - tests/test_wizard/test_runner.py
    - tests/test_cli_generate.py
  modified:
    - src/harness_test/wizard/__init__.py
    - src/harness_test/cli.py
    - src/harness_test/main.py

key-decisions:
  - "Dry-run short-circuits refine loop — emits JSON immediately after first agent call, skipping interactive menu (deviation from plan code, fixes non-interactive dry-run semantics)"
  - "spec.model_dump(by_alias=True) + json.dumps is the canonical serialization path — used 4 places (output emit, output write, refine render, refine user-message-building)"
  - "CLAUDE → claude_md stem mapping lives in module-level _SPECIAL_STEMS dict for extensibility"
  - "Refine menu rendered via 6 separate console.print() calls (not multi-line template) for readable exact-copy enforcement"
  - "_VALID_COMPONENT_TYPES is frozenset mirroring HarnessComponent discriminated union — closed vocabulary validation in ask_target_types"
  - "generate_spec ONLY receives project_root + docs_root as Path — no env/config coupling, fully injectable for tests"
  - "Editor invalid-JSON returns original spec silently (v1 UX choice — avoid interruption; re-prompt deferred)"
  - "CLI --force/--yes dual alias matches existing CLI conventions; bool flag skips BOTH write confirmation AND collision prompt"

patterns-established:
  - "Dry-run = non-interactive: skip refine loop entirely, emit after validation succeeds"
  - "All TestSpecV2 JSON serialization goes through model_dump(by_alias=True) — never model_dump_json directly"
  - "CliRunner() without kwargs for typer.testing compatibility (not mix_stderr)"
  - "Normalize whitespace with ' '.join(output.split()) for assertions against Rich-wrapped console output"

requirements-completed: [WIZ-01, WIZ-02]

# Metrics
duration: 6min
completed: 2026-04-05
---

# Phase 06 Plan 02: Wizard CLI + Refine Loop Summary

**End-to-end `harness-test generate` CLI command with interactive refine loop, $EDITOR escape hatch, dry-run stdout emit, and collision-safe file write — wires Plan 06-01 wizard foundation into a shipping Typer command.**

## Performance

- **Duration:** ~6 min
- **Started:** 2026-04-05T17:20:53Z
- **Completed:** 2026-04-05T17:27:42Z
- **Tasks:** 3
- **Files created:** 7 (3 source + 4 test)
- **Files modified:** 3 (__init__.py, cli.py, main.py)
- **Tests added:** 29 (12 output + 8 refine + 4 runner + 5 cli_generate)
- **Total tests after:** 421 (was 392 after 06-01; no regressions)

## Accomplishments

- `harness-test generate <harness-file>` command shipped with full UX per 06-UI-SPEC.md
- WIZ-01 satisfied: wizard scans file, calls Agent SDK with docs context, validates v2 JSON, interactive refinement loop
- WIZ-02 satisfied: `--dry-run` emits JSON to stdout via print() (pipe-safe) without writing any file
- Output path derivation: skill/subagent/hook stems + CLAUDE.md → claude_md.json special-case
- Refine menu renders exact 5-line UI-SPEC: Accept / Remove an assertion / Add target filter / Regenerate with a hint / Edit in $EDITOR
- `$EDITOR` escape hatch with vi fallback, EditorFailure exception, NamedTemporaryFile with .json suffix, nonzero-exit keeps original
- Collision resolution: overwrite/rename/abort prompt with safe "abort" default; --force skips prompt silently
- Spinner-wrapped async agent calls ("Generating spec…", "Regenerating…") via Rich Live + Spinner("dots")
- Error paths all exit 2 with exact UI-SPEC copy: agents_md/memory refusal, unknown file, missing docs
- KeyboardInterrupt after draft → exit 1 with cumulative cost/tokens display
- All round-trip serialization uses `by_alias=True` so `"assert"` (not `"assert_"`) always emits — Pitfall 1 honored in 4 places

## Task Commits

Each task followed TDD (RED → GREEN):

1. **Task 1 RED: Failing tests for output module** — `84e85de` (test)
2. **Task 1 GREEN: Output path derive, dry-run emit, write, collision** — `2f70bdf` (feat)
3. **Task 2 RED: Failing tests for refine loop + runner** — `7f00978` (test)
4. **Task 2 GREEN: Refine loop, runner orchestrator, __init__ exports** — `9e9046a` (feat)
5. **Task 3 RED: Failing CLI end-to-end tests** — `ac73fcc` (test)
6. **Task 3 GREEN: Wire generate Typer command** — `7135372` (feat)

## Files Created

- `src/harness_test/wizard/output.py` — derive_output_path + emit_dry_run + write_spec_to_file + resolve_collision + _SPECIAL_STEMS mapping
- `src/harness_test/wizard/refine.py` — render_draft/render_final_spec/render_cost_line/render_final_cost_summary/render_refine_menu + ask_refine_choice/ask_assertion_index/ask_hint/ask_target_types + edit_in_editor + build_initial_user_message/build_refine_user_message + EditorFailure exception + _VALID_COMPONENT_TYPES frozenset
- `src/harness_test/wizard/runner.py` — generate_spec() async orchestrator + _call_with_spinner + _refine_loop + _apply_remove_assertion + _apply_add_target + _render_validation_exhausted + _prompt_rename
- `tests/test_wizard/test_output.py` — 12 tests (path derivation, dry-run emit, write, collision)
- `tests/test_wizard/test_refine.py` — 8 tests (menu rendering, cost line, draft, message builders, editor failure paths)
- `tests/test_wizard/test_runner.py` — 4 async tests (dry-run, happy write, agents_md refusal, unknown file)
- `tests/test_cli_generate.py` — 5 typer.testing.CliRunner end-to-end tests (help, unknown, refusal, dry-run, missing docs)

## Files Modified

- `src/harness_test/wizard/__init__.py` — added exports for generate_spec, derive_output_path, emit_dry_run, resolve_collision, write_spec_to_file, EditorFailure
- `src/harness_test/cli.py` — added `def generate(...)` Typer command with Argument + 4 Options + WizardRefused/WizardUnknownFile/WizardDocsMissing/KeyboardInterrupt error handling → SystemExit(2)
- `src/harness_test/main.py` — imported generate and registered via `app.command()(generate)`

## Decisions Made

- **Dry-run short-circuits refine loop** — the plan's runner code ran the refine loop even in `--dry-run`, causing tests to hit stdin reads. Fixed: `if dry_run: emit_dry_run(spec); return 0` immediately after first agent call. This matches the UI-SPEC intent (dry-run = one-shot non-interactive emit) and satisfies the test contract.
- **Whitespace-normalized CLI assertions** — `runner.invoke(app, ...)` returns `result.stdout` with Rich's line-wrapped console output. Tests that check for multi-word strings normalize via `" ".join(result.stdout.split())` because Rich splits "harness component" across lines at the default test-console width.
- **Removed `mix_stderr=False`** — `typer.testing.CliRunner` in this project's version does not accept `mix_stderr`; existing CLI tests use bare `CliRunner()` — aligned test style with repo convention.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Dry-run code path entered refine loop**
- **Found during:** Task 2 (test_dry_run_emits_json_to_stdout failed with stdin read error)
- **Issue:** Plan's runner.py placed `if dry_run: emit_dry_run(final_spec); return 0` AFTER the refine loop. In dry-run mode, the refine loop called `Prompt.ask()` which tried to read stdin, causing `OSError: pytest: reading from stdin while output is captured!`
- **Fix:** Moved the dry-run check to BEFORE the refine loop — emits JSON immediately after the first agent call succeeds. Matches UI-SPEC intent (dry-run = non-interactive single-shot emit) and aligns with the test's no-prompt expectation.
- **Files modified:** src/harness_test/wizard/runner.py (moved ~6 lines earlier in generate_spec)
- **Verification:** `uv run pytest tests/test_wizard/test_runner.py::test_dry_run_emits_json_to_stdout -v` passes; all other runner tests still pass
- **Committed in:** 9e9046a (Task 2 GREEN commit — fix applied before commit)

**2. [Rule 3 - Blocking] typer.testing.CliRunner does not accept mix_stderr**
- **Found during:** Task 3 (test_cli_generate.py collection failed with TypeError)
- **Issue:** The plan specified `CliRunner(mix_stderr=False)` but this project's typer version does not accept `mix_stderr` kwarg
- **Fix:** Changed to bare `CliRunner()` — matches the pattern used in all existing `tests/test_cli*.py` files (test_cli.py, test_cli_schema.py, test_cli_run_static_v2.py)
- **Files modified:** tests/test_cli_generate.py (1 line)
- **Verification:** Tests now collect and run successfully
- **Committed in:** ac73fcc (bundled into the Task 3 RED test commit before finalizing)

**3. [Rule 1 - Bug] Rich console line-wrapping broke multi-word assertion matching**
- **Found during:** Task 3 (test_generate_unknown_file_exits_2 failed)
- **Issue:** Rich wraps long paths in console output, inserting newlines mid-sentence. The test's literal substring check `"is not a recognized harness component" in result.stdout` failed because the string appeared as "is not a recognized \nharness component" in the output.
- **Fix:** Added whitespace normalization: `normalized = " ".join(result.stdout.split())` and assert against normalized form. Pre-existing Rich behavior; test-side fix only.
- **Files modified:** tests/test_cli_generate.py (1 test assertion)
- **Verification:** Test now passes deterministically
- **Committed in:** 7135372 (Task 3 GREEN commit)

---

**Total deviations:** 3 auto-fixed (2 bugs, 1 blocking)
**Impact on plan:** All fixes necessary for tests to pass. Deviation #1 is a meaningful UX improvement (dry-run becomes truly non-interactive per UI-SPEC intent). Deviations #2 and #3 are test-harness adjustments. No scope creep; all planned tasks completed.

## Issues Encountered

- **Worktree initially at Phase 2 commit** — had to `git merge main --ff-only` to pull Phase 3-6 artifacts (docs/assertions.md, docs/schema.json, wizard foundation package). Resolved with single fast-forward merge.
- **Pre-existing ruff/format violations in tests/** — 30 lint errors and 47 format violations in files created by earlier phases (test_validator, test_scanner, test_runner, etc.). Out of scope; left as-is.
- **Pre-existing pyright errors in cli.py lines 345/347/354/389** — `TestSpec` vs `TestSuite` type mismatches from Phase 2 `_run_behavioral`. Unrelated to Plan 06-02 code (which starts at line 475+). Out of scope.
- **Pre-existing unused `RunResult` import in cli.py** — existed in commit 9bbec25 (Phase 6 Plan 1 merge). Out of scope.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- **`harness-test generate` command is shipping-ready** — handles all 4 harness component types (claude_md, skill, hook, subagent), rejects agents_md/memory with clear error, emits exit code 2 on unknown files and missing docs, exit code 1 on validation exhaustion, exit code 0 on success/declined-write/dry-run.
- **WIZ-01 + WIZ-02 both satisfied** — no remaining wizard requirements in the active requirements list.
- **Phase 06 complete** (2 of 2 plans done): ready for `/gsd:verify-work 06` and milestone review.
- **Tests clean**: 421/421 passing (+29 from 06-02), ruff clean on all new files, pyright clean on wizard/, 0 regressions.
- **Public API surface** on harness_test.wizard exports everything needed for downstream integration or future reuse: `generate_spec, GenerateSession, derive_output_path, emit_dry_run, write_spec_to_file, resolve_collision, EditorFailure` + all Plan 06-01 exceptions.

---
*Phase: 06-generate-wizard*
*Completed: 2026-04-05*

## Self-Check: PASSED

- All 7 created files verified present on disk
- All 6 commits verified in git log (84e85de, 2f70bdf, 7f00978, 9e9046a, ac73fcc, 7135372)
- 29 new wizard/CLI tests pass; 421 total tests pass (no regressions)
- Ruff clean on all new files; pyright clean on wizard package (0 errors)
- `harness-test generate --help` and `harness-test --help` both show the new command
