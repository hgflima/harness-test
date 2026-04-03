---
phase: 02-behavioral-testing-and-reporting
verified: 2026-04-03T11:00:00Z
status: passed
score: 16/16 must-haves verified
re_verification:
  previous_status: gaps_found
  previous_score: 15/16
  gaps_closed:
    - "User can run harness-test run and behavioral tests execute with real-time streaming progress showing pass/fail per test"
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Streaming progress visual appearance"
    expected: "Per-test pass/fail status updates visible in terminal as each test completes, not just a final summary"
    why_human: "Requires real behavioral test execution against Agent SDK to observe terminal behavior"
---

# Phase 2: Behavioral Testing and Reporting Verification Report

**Phase Goal:** Users can write YAML test specs, execute behavioral tests against their harness via Agent SDK, and get structured reports showing pass/fail results, assertion details, and token costs
**Verified:** 2026-04-03T11:00:00Z
**Status:** passed
**Re-verification:** Yes — after gap closure (plan 02-04)

## Goal Achievement

### Observable Truths

| #  | Truth | Status | Evidence |
|----|-------|--------|---------|
| 1  | User can define a YAML test spec with version, harness, name, config, and tests array and it parses into typed Pydantic models | VERIFIED | TestSuite model at src/harness_test/models/test_spec.py:102; 9 loader tests pass |
| 2  | User gets clear error messages with file path and field location when a test spec has invalid structure | VERIFIED | _format_validation_errors() at spec_loader.py:89 builds "field -> subfield: msg" context |
| 3  | Test specs support layer field with values static, behavioral, and statistical | VERIFIED | TestCase.layer: Literal["static", "behavioral", "statistical"] at test_spec.py:95 |
| 4  | Assertions in test specs are validated as discriminated union on type field with 6 supported types | VERIFIED | Assertion = Annotated[..., Field(discriminator="type")] at test_spec.py:62; all 6 types present |
| 5  | Runner executes test prompts via Agent SDK with setting_sources=['project'] loading the harness natively | VERIFIED | executor.py:69-74: ClaudeAgentOptions(cwd=cwd, setting_sources=["project"], permission_mode="acceptEdits") |
| 6  | Each of the 6 assertion types evaluates correctly against captured output | VERIFIED | assertions.py:37-128 uses match assertion.type: with all 6 cases; 18 assertion tests pass |
| 7  | Each test runs in an isolated session with setup commands before and teardown commands after | VERIFIED | runner/__init__.py:72-97 calls run_setup_teardown before and after each test, always runs teardown |
| 8  | Runner tracks input/output tokens and estimated USD cost per test | VERIFIED | collector.py estimate_cost() with MODEL_PRICING; executor.py captures usage and cost; TestResult fields populated |
| 9  | Runner reports results sequentially with pass/fail status per test | VERIFIED | run_tests() iterates suites sequentially; on_test_complete callback fires after each test |
| 10 | User can run harness-test run and behavioral tests execute with real-time streaming progress showing pass/fail per test | VERIFIED | cli.py:323-352: with Live(...) as live wraps asyncio.run(); on_complete calls live.update(_build_progress_table(...)); live.console.print for verbose output |
| 11 | User can run harness-test run --failed to re-run only previously failed tests | VERIFIED | cli.py:284-294: test_filter built from prev.results; FileNotFoundError and "nothing to re-run" branches present |
| 12 | User can run harness-test report and see per-component pass/fail breakdown with assertion details for failures | VERIFIED | formatter.py:23-94 renders per-component Rich tables with expanded assertion detail rows for failures |
| 13 | Report shows token usage per test and per run with estimated USD cost | VERIFIED | formatter.py:63-68 shows tokens (input+output) and cost per test; render_report_summary shows total tokens and cost |
| 14 | Report shows test coverage: components with tests vs total discovered components | VERIFIED | calculate_coverage() at formatter.py:122-131; render_report_summary shows "N/M components tested" |
| 15 | Both run and report commands support --json flag for machine-readable output | VERIFIED | cli.py:307-318 (run --json) and cli.py:390-392 (report --json) both print raw model_dump_json with no Rich markup |
| 16 | Exit codes follow convention: 0 = success, 1 = test failures found, 2 = runtime error | VERIFIED | cli.py:372-374: SystemExit(1) when failures/errors/timeouts; SystemExit(2) on runtime errors; report always exits 0 on success |

**Score:** 16/16 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/harness_test/models/test_spec.py` | TestSuite, TestCase, TestConfig, Assertion union (6 types) | VERIFIED | All 6 assertion types + discriminated union + TestSuite/TestCase/TestConfig/SetupStep present |
| `src/harness_test/models/results.py` | TestResult, AssertionResult, RunResult, RunSummary | VERIFIED | All 4 result model classes present with correct fields |
| `src/harness_test/spec_loader.py` | load_test_spec(), discover_test_specs(), load_all_specs() | VERIFIED | All 3 functions present; uses YAML() and TestSuite.model_validate with ValidationError wrapping |
| `src/harness_test/runner/executor.py` | execute_test() async wrapping Agent SDK query() | VERIFIED | execute_test() at line 57; ClaudeAgentOptions with setting_sources=["project"]; asyncio.wait_for wrapping |
| `src/harness_test/runner/assertions.py` | evaluate_assertion(), evaluate_all_assertions(), CapturedOutput | VERIFIED | All 3 exports present; match assertion.type: with all 6 cases |
| `src/harness_test/runner/collector.py` | save_results(), load_results(), estimate_cost() | VERIFIED | All 3 functions present and substantive |
| `src/harness_test/runner/__init__.py` | run_tests() orchestrator | VERIFIED | async def run_tests() at line 30; on_test_complete callback and test_filter both present |
| `src/harness_test/cli.py` | run() with behavioral dispatch, --failed flag, Rich Live streaming progress, report() command | VERIFIED | with Live() context manager at line 323; live.update(_build_progress_table(...)) at lines 331-332; live.console.print at line 339; all flags present |
| `src/harness_test/reporter/__init__.py` | render_report() orchestrator | VERIFIED | render_report() at line 27; calls scan_project, calculate_coverage, render_report_tables, render_report_summary |
| `src/harness_test/reporter/formatter.py` | Rich table rendering for test reports | VERIFIED | render_report_tables(), render_report_summary(), calculate_coverage() all present and substantive |
| `src/harness_test/main.py` | report command registration | VERIFIED | from harness_test.cli import init, report, run; app.command()(report) at line 15 |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| cli.py (_run_behavioral on_complete) | cli.py (_build_progress_table) | live.update() call inside on_complete callback | WIRED | cli.py:331-332: live.update(_build_progress_table(total_tests, completed_results)) |
| cli.py (_run_behavioral) | rich.live.Live | with Live() context manager wrapping asyncio.run() | WIRED | cli.py:323-327: with Live(_build_progress_table(...), console=console, refresh_per_second=4) as live: |
| spec_loader.py | models/test_spec.py | TestSuite.model_validate | WIRED | Line 40: TestSuite.model_validate(raw_data) |
| runner/executor.py | claude_agent_sdk | query() with ClaudeAgentOptions | WIRED | Direct import of query, ClaudeAgentOptions; used at line 84 |
| runner/__init__.py | runner/executor.py | await execute_test() per test case | WIRED | Line 101: captured = await execute_test(...) |
| cli.py | runner/__init__.py | asyncio.run(run_tests()) for behavioral | WIRED | Lines 309-317 and 344-352: asyncio.run(run_tests(...)) |
| cli.py | reporter/__init__.py | render_report() call in report command | WIRED | Line 394: render_report(run_result, project_dir, console) |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| reporter/formatter.py | run_result.results | load_results() -> latest.json | Real JSON deserialization via RunResult.model_validate_json | FLOWING |
| runner/__init__.py | results (list[TestResult]) | execute_test() -> evaluate_all_assertions() | Real Agent SDK execution (mocked in tests) | FLOWING |
| cli.py _run_behavioral | completed_results | on_complete callback from run_tests() | Per-test results appended and displayed via live.update() | FLOWING |
| cli.py report() | run_result | load_results(results_dir) | Reads real .harness-test/results/latest.json | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full phase 02 test suite | uv run pytest (218 tests) | 218 passed, 0 failed | PASS |
| CLI test suite (24 tests) | uv run pytest tests/test_cli.py | 24 passed, 0 failed | PASS |
| New streaming test: Live context used | test_run_behavioral_streams_progress | mock_live_cls.assert_called_once() and live.update.assert_called() pass | PASS |
| New streaming test: verbose uses live.console | test_run_behavioral_verbose_uses_live_console | mock_live_instance.console.print.assert_called() passes | PASS |
| Live instantiated at line 323 | grep "with Live(" cli.py | with Live(_build_progress_table(total_tests, completed_results), console=console, refresh_per_second=4) as live: | PASS |
| live.update called with progress table | grep "live.update" cli.py | live.update(_build_progress_table(total_tests, completed_results)) at line 331 | PASS |
| live.console.print for verbose output | grep "live.console.print" cli.py | live.console.print(f"  [{status_mark}] {ar.type}: ...") at line 339 | PASS |
| _build_progress_table not dead code | grep -c "_build_progress_table" cli.py | 4 hits: 1 definition + 1 initial render + 2 in on_complete | PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|---------|
| SPEC-01 | 02-01 | User can write YAML test specs with prompts, assertions, setup/teardown | SATISFIED | TestSuite/TestCase/SetupStep models; load_test_spec() verified |
| SPEC-02 | 02-01 | Test specs support Layer 1, 2, 3 test types | SATISFIED | TestCase.layer: Literal["static", "behavioral", "statistical"] |
| SPEC-03 | 02-01 | Test specs validated via Pydantic with clear error messages | SATISFIED | ValidationError wrapped with file path and field path context |
| BEHV-01 | 02-02 | Runner executes via Agent SDK with setting_sources | SATISFIED | executor.py: ClaudeAgentOptions(setting_sources=["project"]) |
| BEHV-02 | 02-02 | Runner supports 6 deterministic assertion types | SATISFIED | assertions.py match/case on all 6 types with correct evaluation logic |
| BEHV-03 | 02-02 | Each test runs in isolation with setup/teardown | SATISFIED | runner/__init__.py: run_setup_teardown before/after every test |
| BEHV-04 | 02-02 | Runner tracks tokens and estimated USD cost | SATISFIED | TokenUsage captured from SDK; estimate_cost() fallback in MODEL_PRICING |
| BEHV-05 | 02-04 | Runner streams real-time pass/fail progress per test | SATISFIED | cli.py:323-352: with Live() wraps asyncio.run(); on_complete calls live.update(); live.console.print for verbose |
| CLI-02 | 02-03 | User can run harness-test run (all layers or filtered) | SATISFIED | run() dispatches to static, behavioral, statistical (error), or unknown (error) |
| CLI-03 | 02-03 | User can run harness-test report | SATISFIED | report() command registered and functional |
| CLI-04 | 02-03 | User can run harness-test run --failed | SATISFIED | --failed flag present and functional; test_filter built from prev results |
| REPT-01 | 02-03 | Per-component pass/fail breakdown with assertion details | SATISFIED | render_report_tables() groups by harness; expands failed assertion rows |
| REPT-02 | 02-03 | Token usage per test and per run with estimated USD cost | SATISFIED | Tokens and Cost columns in table; total tokens/cost in summary |
| REPT-03 | 02-03 | Report exports to terminal and JSON format | SATISFIED | --json flag on both run and report outputs raw model_dump_json |
| REPT-04 | 02-03 | Report shows test coverage vs total components | SATISFIED | calculate_coverage() + "N/M components tested" in render_report_summary |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| src/harness_test/cli.py | 15 | `RunResult` imported but unused (ruff F401) | Info | Pre-existing from plan 02-03; noted as out-of-scope in 02-04 SUMMARY; does not affect runtime behavior |

### Human Verification Required

#### 1. Streaming progress visual appearance

**Test:** Run `harness-test run --layer behavioral` against a project with at least 2-3 behavioral test specs and observe terminal output during execution.
**Expected:** Per-test pass/fail status should appear in the terminal as each test completes (Rich table rows updating from "PENDING" to "PASS"/"FAIL"), not only after all tests are done.
**Why human:** The Live context manager, update callbacks, and table builder are all wired and unit-tested with mocks. Real visual behavior requires live Agent SDK execution against actual test specs to observe in a terminal.

### Re-verification Summary

The single gap from the initial verification (Truth #10 — Rich Live streaming progress) has been fully closed by plan 02-04.

**What was fixed (commit b77b973):**
- `_run_behavioral` non-JSON branch now wraps `asyncio.run()` with `with Live(_build_progress_table(...), console=console, refresh_per_second=4) as live:` at cli.py:323-327
- `on_complete` callback now calls `live.update(_build_progress_table(total_tests, completed_results))` at cli.py:331-332 after each test
- Verbose assertion output now uses `live.console.print()` at cli.py:339 to prevent Rich display corruption
- 2 new tests added: `test_run_behavioral_streams_progress` and `test_run_behavioral_verbose_uses_live_console` — both pass

**No regressions:** 218/218 tests pass.

**Remaining pre-existing issue:** `RunResult` unused import in cli.py:15 (ruff F401). Present before plan 04, noted as out-of-scope, does not affect functionality. Warrants a follow-up cleanup commit but does not block phase goal achievement.

All 15 requirement IDs (SPEC-01 through REPT-04) are satisfied. Phase 2 goal is fully achieved.

---

_Verified: 2026-04-03T11:00:00Z_
_Verifier: Claude (gsd-verifier)_
