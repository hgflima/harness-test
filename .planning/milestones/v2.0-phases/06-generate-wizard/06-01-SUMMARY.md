---
phase: 06-generate-wizard
plan: 01
subsystem: testing
tags: [claude-agent-sdk, wizard, pydantic, async, json-authoring]

# Dependency graph
requires:
  - phase: 03-dsl-v2-models-spec-loading
    provides: TestSpecV2 Pydantic model with strict validation
  - phase: 04-static-execution-bridge-cli
    provides: scan_project() orchestrator + assertion registry
  - phase: 05-documentation
    provides: docs/assertions.md + docs/schema.json verbatim artifacts
provides:
  - harness_test.wizard package foundation (6 source files)
  - GenerateSession cumulative cost/token/turn tracker
  - resolve_component() path -> HarnessComponent matcher
  - build_system_prompt() verbatim docs loader
  - call_agent_for_draft() async SDK wrapper (no setting_sources)
  - validate_or_retry() 3-attempt validation loop with feedback injection
  - Exception hierarchy (WizardRefused, WizardUnknownFile, WizardDocsMissing, WizardValidationExhausted)
affects: [06-02-wizard-cli-refine-loop, future-wizard-plans]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "isinstance(block, TextBlock) over hasattr() for pyright-clean SDK block narrowing"
    - "Agent emits {summary, spec} wrapping; executor extracts spec for TestSpecV2 validation"
    - "Pydantic ValidationError formatted as indented feedback lines for agent retry injection"
    - "Omitting setting_sources in ClaudeAgentOptions when using Claude as JSON-writer (not harness runner)"

key-files:
  created:
    - src/harness_test/wizard/__init__.py
    - src/harness_test/wizard/session.py
    - src/harness_test/wizard/resolver.py
    - src/harness_test/wizard/prompt.py
    - src/harness_test/wizard/sdk_call.py
    - src/harness_test/wizard/validate.py
    - tests/test_wizard/__init__.py
    - tests/test_wizard/test_session.py
    - tests/test_wizard/test_resolver.py
    - tests/test_wizard/test_prompt.py
    - tests/test_wizard/test_sdk_call.py
    - tests/test_wizard/test_validate.py
  modified: []

key-decisions:
  - "resolve_component() reuses scan_project() — no scanner duplication (D-02)"
  - "Path matching uses .resolve() on BOTH target and component sides (Pitfall 4)"
  - "REFUSED_TYPES is a module-level frozenset so additions are type-safe (D-03)"
  - "call_agent_for_draft OMITS setting_sources entirely — wizard is JSON author, not harness runner"
  - "Used isinstance(block, TextBlock) instead of hasattr(block, 'text') for pyright compliance"
  - "Agent emits {summary, spec} wrapping; validator extracts spec before TestSpecV2.model_validate_json"
  - "WizardValidationExhausted tracks cumulative tokens AND cost (extended constructor arg) for final cost reporting"
  - "extract_json strips both ```json and bare ``` fences defensively (Pitfall 2)"

patterns-established:
  - "Exception-as-exit-code-carrier: each wizard exception has class-level exit_code for CLI dispatch"
  - "Callable injection for agent-under-test: validate_or_retry accepts call_agent parameter for testability without SDK mocking"
  - "Verbatim doc loading: prompt loads raw files via Path.read_text() with divider labels — no parser in between"

requirements-completed: [WIZ-01]

# Metrics
duration: 15min
completed: 2026-04-05
---

# Phase 06 Plan 01: Wizard Core Package Foundation Summary

**Wizard foundation package with async SDK wrapper, 3-attempt validation-retry loop, verbatim docs-to-system-prompt loader, and component resolver — all testable without SDK mocking.**

## Performance

- **Duration:** ~15 min
- **Tasks:** 2
- **Files created:** 12 (6 source + 6 test)
- **Files modified:** 0
- **Tests added:** 25
- **Total tests after:** 392 (no regressions)

## Accomplishments

- Wizard package scaffold at `src/harness_test/wizard/` with clean boundaries for Plan 02
- Component resolution refuses agents_md/memory components (D-03) with exit_code=2
- Path matching handles relative/absolute/./ variants via dual .resolve() (Pitfall 4)
- System prompt loads `docs/assertions.md` + `docs/schema.json` VERBATIM with labeled divider lines
- Async SDK wrapper calls `claude_agent_sdk.query()` with `setting_sources` OMITTED (JSON-writer mode)
- 3-attempt validation retry loop with Pydantic error injection as agent feedback
- Extracts `spec` from `{summary, spec}` wrapping JSON before TestSpecV2.model_validate_json
- Exception hierarchy (WizardRefused, WizardUnknownFile, WizardDocsMissing, WizardValidationExhausted) with class-level exit_code attribute for CLI dispatch
- Pyright-clean (0 errors) — used `isinstance(block, TextBlock)` pattern for type narrowing

## Task Commits

Each task followed TDD (RED → GREEN):

1. **Task 1 RED: Failing tests for session + resolver** — `da6349b` (test)
2. **Task 1 GREEN: Session, resolver, exceptions** — `ac132b5` (feat)
3. **Task 2 RED: Failing tests for prompt, sdk_call, validate** — `d547a4f` (test)
4. **Task 2 GREEN: Prompt builder, SDK wrapper, retry loop** — `860d84e` (feat)

## Files Created

- `src/harness_test/wizard/__init__.py` — Public API re-exports (GenerateSession, resolve_component, build_system_prompt, call_agent_for_draft, validate_or_retry, all 4 exceptions)
- `src/harness_test/wizard/session.py` — GenerateSession Pydantic model (total_tokens, total_cost, turns, add_turn())
- `src/harness_test/wizard/resolver.py` — resolve_component() + WizardRefused + WizardUnknownFile + REFUSED_TYPES frozenset
- `src/harness_test/wizard/prompt.py` — build_system_prompt() + WizardDocsMissing + verbatim docs template
- `src/harness_test/wizard/sdk_call.py` — call_agent_for_draft() async wrapper with ClaudeAgentOptions
- `src/harness_test/wizard/validate.py` — validate_or_retry() + extract_json() + WizardValidationExhausted
- `tests/test_wizard/` — 5 test files + __init__.py (25 tests total)

## Decisions Made

- **isinstance(block, TextBlock)** chosen over `hasattr(block, "text")` — the hasattr pattern in runner/executor.py already fails pyright; isinstance keeps wizard pyright-clean without touching legacy code
- **WizardValidationExhausted constructor** extended with `cumulative_tokens: int = 0` so final error block can report full session cost metrics (required by D-15)
- **validate_or_retry return tuple** is `(TestSpecV2, turn_count, cumulative_cost, cumulative_tokens)` — tokens added because GenerateSession tracks them separately from cost
- **resolve_component does NOT validate file existence** — scan_project() handles that via parse_error field on components; resolver only matches paths that survived scanning

## Deviations from Plan

**1. [Rule 1 - Bug] Used isinstance(block, TextBlock) instead of hasattr(block, "text")**
- **Found during:** Task 2 (pyright verification)
- **Issue:** The plan's action used `hasattr(block, "text")` which matches the runner/executor.py pattern, but pyright errors on `block.text` access because block union includes ThinkingBlock/ToolUseBlock/ToolResultBlock that lack .text
- **Fix:** Imported TextBlock from claude_agent_sdk and used `isinstance(block, TextBlock)` for type narrowing — equivalent behavior, zero pyright errors
- **Files modified:** src/harness_test/wizard/sdk_call.py
- **Verification:** `uv run pyright src/harness_test/wizard/` exits 0
- **Committed in:** 860d84e (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Pyright acceptance criterion required the fix; pre-existing runner/executor.py pyright debt left as-is (out of scope).

## Issues Encountered

- **Worktree initially lacked Phase 3-5 artifacts** (docs/assertions.md, docs/schema.json, test_spec_v2.py, runner_v2, etc.) — worktree was at Phase 2 commit. Fast-forward merged main to get all required dependencies before starting.
- **harness_test package not installed in editable mode in worktree venv** — ran `uv pip install -e .` to register the package before tests could import harness_test.* modules.

## Next Phase Readiness

- Full public API surface ready for Plan 02 (wizard CLI + refine loop): `from harness_test.wizard import GenerateSession, resolve_component, build_system_prompt, call_agent_for_draft, validate_or_retry` + all exceptions
- No SDK mocking bleed-through: Plan 02 can inject `call_agent_for_draft` into `validate_or_retry` via the `call_agent: Callable[[str, str], Awaitable[tuple[str, dict, float]]]` parameter
- All tests pass (25 new, 392 total), ruff clean, pyright clean (0 errors on wizard/)

---
*Phase: 06-generate-wizard*
*Completed: 2026-04-05*

## Self-Check: PASSED

- All 12 files verified present on disk
- All 4 commits verified in git log (da6349b, ac132b5, d547a4f, 860d84e)
- 25 wizard tests pass; 392 total tests pass (no regressions)
- Ruff + pyright both clean on wizard package
