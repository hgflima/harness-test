---
status: diagnosed
phase: 02-behavioral-testing-and-reporting
source: [02-01-SUMMARY.md, 02-02-SUMMARY.md, 02-03-SUMMARY.md]
started: 2026-04-03T10:00:00Z
updated: 2026-04-03T10:30:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Test Spec Discovery
expected: Place a .yaml test spec in .harness-test/tests/. The system discovers it automatically. Running `harness-test run --layer behavioral` picks up the spec without any manual registration.
result: pass

### 2. Spec Validation Error Messages
expected: Feed an invalid YAML test spec (e.g., missing required fields or wrong assertion type). The system shows a clear error message that includes the file path and which field failed validation.
result: pass

### 3. Run Behavioral Tests via CLI
expected: Run `harness-test run --layer behavioral`. The CLI executes discovered test specs against the Agent SDK, showing streaming progress as each test completes (pass/fail status appears incrementally).
result: issue
reported: "No streaming progress shown. _build_progress_table and Rich Live are defined but never wired into _run_behavioral. Only final summary appears."
severity: major

### 4. Rerun Failed Tests Only
expected: After a run with failures, run `uv run harness-test run --layer behavioral --failed`. Only previously failed tests from latest.json are re-executed, not the full suite.
result: pass

### 5. View Test Report
expected: Run `harness-test report`. A Rich-formatted table appears grouped by harness component, showing pass/fail status per test. Failed tests show assertion details (expected vs actual).
result: pass

### 6. Report JSON Output
expected: Run `harness-test report --json`. Structured JSON output is printed to stdout with test results, suitable for CI pipeline consumption.
result: pass

### 7. Report Coverage Display
expected: The report includes a coverage section showing which harness components have test specs and which are untested, giving visibility into testing gaps.
result: pass

## Summary

total: 7
passed: 6
issues: 1
pending: 0
skipped: 0
blocked: 0

## Gaps

- truth: "CLI shows streaming progress as each test completes (pass/fail status appears incrementally)"
  status: failed
  reason: "User reported: No streaming progress shown. _build_progress_table and Rich Live are defined but never wired into _run_behavioral. Only final summary appears."
  severity: major
  test: 3
  root_cause: "_build_progress_table is dead code (zero call sites). _run_behavioral non-JSON branch lacks Live() context manager. on_complete callback only appends to list, never updates display."
  artifacts:
    - path: "src/harness_test/cli.py"
      issue: "_build_progress_table defined at line 204 but never called. Live imported but never instantiated."
  missing:
    - "Wrap asyncio.run() in with Live() context manager"
    - "In on_complete callback, call live.update(_build_progress_table(total_tests, completed_results))"
    - "Use live.console.print() for verbose output inside Live context"
  debug_session: ".planning/debug/no-streaming-progress-in-behavioral-runner.md"
