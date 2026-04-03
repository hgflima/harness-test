---
phase: 01-foundation-and-static-validation
plan: 03
subsystem: testing
tags: [validation, rich, typer, pydantic, static-analysis, cli]

# Dependency graph
requires:
  - phase: 01-foundation-and-static-validation (plan 01)
    provides: Pydantic models (Finding, ValidationResult, Severity, ValidationRule protocol, all component models)
  - phase: 01-foundation-and-static-validation (plan 02)
    provides: scan_project(), load_config(), CLI init command, scanner implementations
provides:
  - 5 static validators (ClaudeMd, Skills, Hooks, Subagents, References)
  - validate_all() orchestrator with rule registry
  - CLI `harness-test run --layer static` with Rich table output
  - Full e2e flow: init -> run --layer static
affects: [phase-02-behavioral-testing]

# Tech tracking
tech-stack:
  added: []
  patterns: [validation-rule-protocol, rule-registry-pattern, rich-table-grouped-output]

key-files:
  created:
    - src/harness_test/validator/claude_md.py
    - src/harness_test/validator/skills.py
    - src/harness_test/validator/hooks.py
    - src/harness_test/validator/subagents.py
    - src/harness_test/validator/references.py
    - src/harness_test/validator/rules.py
    - tests/test_validator/__init__.py
    - tests/test_validator/test_claude_md.py
    - tests/test_validator/test_skills.py
    - tests/test_validator/test_hooks.py
    - tests/test_validator/test_references.py
    - tests/test_validator/test_integration.py
  modified:
    - src/harness_test/validator/__init__.py
    - src/harness_test/cli.py
    - tests/test_cli.py

key-decisions:
  - "ValidationRule implementations use assert isinstance() for type narrowing from HarnessComponent union"
  - "Unknown hook events are WARNING not ERROR per Pitfall 3 -- Claude Code may add new events"
  - "render_validation_table shows suggestions in dim style below the message line"
  - "run command re-scans project for fresh components rather than using cached config data"

patterns-established:
  - "Validation rule protocol: class with rule_id, component_types, check() method returning list[Finding]"
  - "Rule registry in rules.py: get_all_rules() returns all validator instances"
  - "Rich output: grouped by component path, sorted by severity within each group"

requirements-completed: [STAT-01, STAT-02, STAT-03, STAT-04, STAT-05, STAT-06, SCAN-06]

# Metrics
duration: 4min
completed: 2026-04-03
---

# Phase 1 Plan 3: Static Validators and CLI Run Summary

**5 static validators with rule registry, Rich table output, and `harness-test run --layer static` delivering zero-token validation across all harness component types**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-03T08:26:27Z
- **Completed:** 2026-04-03T08:31:18Z
- **Tasks:** 2
- **Files modified:** 15

## Accomplishments
- All 5 validators detect their specific issues: duplicate CLAUDE.md rules, missing skill descriptions, broken @imports, non-executable hook scripts, unknown event types, missing subagent names
- validate_all() orchestrator runs all rules via get_all_rules() registry and returns complete ValidationResult with timestamp
- `harness-test run --layer static` loads config, scans project, validates, and displays Rich table output grouped by component with severity sorting
- Exit codes follow spec: 0 (clean), 1 (validation errors), 2 (runtime errors/unsupported layers)
- --json flag outputs machine-readable JSON, full e2e flow (init -> run) works end-to-end
- 133 tests passing across entire test suite in 0.22s

## Task Commits

Each task was committed atomically:

1. **Task 1: All validator implementations and rule registry** (TDD)
   - RED: `b5f2015` (test: add failing tests for all validators)
   - GREEN: `4d9bb90` (feat: implement all 5 validators, rule registry, validate_all)
2. **Task 2: CLI run --layer static with Rich output and e2e integration** - `5f4dd69` (feat)

## Files Created/Modified
- `src/harness_test/validator/claude_md.py` - ClaudeMdValidator: duplicate rules (WARNING), empty files (INFO), parse errors (ERROR)
- `src/harness_test/validator/skills.py` - SkillsValidator: missing description (WARNING), invalid effort (ERROR), field type validation
- `src/harness_test/validator/hooks.py` - HooksValidator: unknown events (WARNING), missing scripts (ERROR), non-executable (WARNING)
- `src/harness_test/validator/subagents.py` - SubagentsValidator: missing name (ERROR), missing description (WARNING)
- `src/harness_test/validator/references.py` - ReferencesValidator: broken @imports (ERROR), broken hook scripts (ERROR)
- `src/harness_test/validator/rules.py` - Rule registry returning all 5 validator instances
- `src/harness_test/validator/__init__.py` - validate_all() orchestrator replacing stub
- `src/harness_test/cli.py` - render_validation_table() with Rich tables, run command implementation
- `tests/test_validator/` - 21 validator tests across 5 test files
- `tests/test_cli.py` - 8 run command tests (broken imports, clean project, JSON, behavioral rejection, init-first, e2e)

## Decisions Made
- ValidationRule implementations use `assert isinstance()` for type narrowing from the HarnessComponent discriminated union
- Unknown hook event types produce WARNING (not ERROR) per Pitfall 3: Claude Code adds new events over time
- `render_validation_table` shows suggestions in dim style below the main message for cleaner output
- Run command always re-scans the project for fresh components rather than relying on cached config data

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None - all validators, the rule registry, validate_all orchestrator, CLI run command, and Rich output are fully implemented with no placeholder data.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Phase 1 complete: all 3 plans delivered (models, scanners, validators + CLI)
- `harness-test init` and `harness-test run --layer static` provide the full zero-token validation experience
- Component models and scanner output are ready for Phase 2 behavioral testing
- Agent SDK integration (Phase 2) can build on the established patterns

## Self-Check: PASSED

All 16 files verified present. All 3 commits (b5f2015, 4d9bb90, 5f4dd69) verified in git log.

---
*Phase: 01-foundation-and-static-validation*
*Completed: 2026-04-03*
