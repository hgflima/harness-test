---
phase: 02-behavioral-testing-and-reporting
plan: 01
subsystem: testing
tags: [pydantic, ruamel-yaml, discriminated-union, test-spec, models]

requires:
  - phase: 01-foundation-and-static-validation
    provides: "Pydantic models (component.py discriminated union pattern, config.py DefaultsConfig, validation.py result pattern), ruamel.yaml config loader"
provides:
  - "TestSuite, TestCase, TestConfig, SetupStep models for YAML test specs"
  - "6 assertion types as Pydantic discriminated union on type field"
  - "TestResult, AssertionResult, TokenUsage, RunResult, RunSummary for execution results"
  - "load_test_spec(), discover_test_specs(), load_all_specs() spec loader functions"
affects: [02-02-PLAN, 02-03-PLAN]

tech-stack:
  added: []
  patterns:
    - "Discriminated union on type field for assertion dispatch (same pattern as HarnessComponent on component_type)"
    - "ruamel.yaml + Pydantic model_validate for YAML-to-typed-model loading with error context"
    - "RunSummary.pass_rate computed property pattern for derived metrics"

key-files:
  created:
    - src/harness_test/models/test_spec.py
    - src/harness_test/models/results.py
    - src/harness_test/spec_loader.py
    - tests/test_spec_models.py
    - tests/test_spec_loader.py
  modified:
    - src/harness_test/models/__init__.py

key-decisions:
  - "Assertions use discriminated union on type field matching Phase 1 HarnessComponent pattern"
  - "Validation errors wrapped with file path and field path context for user debugging"
  - "RunSummary uses @property for pass_rate (not stored field) to stay consistent with ValidationResult pattern"

patterns-established:
  - "Discriminated union for assertion type dispatch: Assertion = Annotated[..., Field(discriminator='type')]"
  - "Spec loader pattern: ruamel.yaml load -> Pydantic model_validate -> wrapped ValueError on failure"
  - "Result model hierarchy: AssertionResult -> TestResult -> RunResult with RunSummary"

requirements-completed: [SPEC-01, SPEC-02, SPEC-03]

duration: 3min
completed: 2026-04-03
---

# Phase 2 Plan 01: Test Spec Models and Loader Summary

**Pydantic models for 6-type assertion union, test suite specs, and execution results, plus YAML spec loader with validation error context**

## Performance

- **Duration:** 3 min
- **Started:** 2026-04-03T09:21:41Z
- **Completed:** 2026-04-03T09:25:01Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- 6 assertion types (output_contains, output_not_contains, output_matches, tool_called, tool_not_called, exit_code) with Pydantic discriminated union on type field
- TestSuite/TestCase/TestConfig/SetupStep models capturing full YAML spec schema
- TestResult/AssertionResult/RunResult/RunSummary models for execution results with pass_rate computed property
- Spec loader discovers .yaml/.yml in .harness-test/tests/, validates with Pydantic, wraps errors with file path context

## Task Commits

Each task was committed atomically:

1. **Task 1: Pydantic models for test specs and results**
   - `471ed53` (test) - TDD RED: 23 failing tests for models
   - `60a4b03` (feat) - TDD GREEN: implement test_spec.py, results.py, __init__.py
2. **Task 2: YAML test spec loader with discovery and validation error context**
   - `0176de1` (test) - TDD RED: 9 failing tests for spec loader
   - `c8c5847` (feat) - TDD GREEN: implement spec_loader.py

## Files Created/Modified
- `src/harness_test/models/test_spec.py` - 6 assertion types, TestSuite, TestCase, TestConfig, SetupStep models
- `src/harness_test/models/results.py` - AssertionResult, TokenUsage, TestResult, RunSummary, RunResult models
- `src/harness_test/models/__init__.py` - Re-exports all new types (14 new exports added)
- `src/harness_test/spec_loader.py` - load_test_spec(), discover_test_specs(), load_all_specs() with validation error context
- `tests/test_spec_models.py` - 23 tests covering assertion types, test models, result models, re-exports
- `tests/test_spec_loader.py` - 9 tests covering valid specs, empty files, invalid YAML, discovery, load_all

## Decisions Made
- Assertions use discriminated union on `type` field, matching Phase 1 `HarnessComponent` pattern on `component_type` -- ensures consistency across codebase
- Validation errors wrapped with file path and `" -> ".join()` field path context per D-05
- RunSummary uses `@property` for `pass_rate` (not stored field) to stay consistent with ValidationResult's computed properties pattern

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Known Stubs
None - all models are fully implemented with no placeholder data.

## Next Phase Readiness
- Test spec models ready for runner (Plan 02) to import TestSuite, Assertion types
- Result models ready for runner to create TestResult, RunResult
- Spec loader ready for CLI run command to call load_all_specs()
- All types re-exported from models/__init__.py for clean imports

## Self-Check: PASSED

- All 6 created/modified files exist on disk
- All 4 task commits verified in git log
- test_spec_models.py: 23 test functions (>=15 required)
- test_spec_loader.py: 9 test functions (>=8 required)
- Full test suite: 32 passed, 0 failed

---
*Phase: 02-behavioral-testing-and-reporting*
*Completed: 2026-04-03*
