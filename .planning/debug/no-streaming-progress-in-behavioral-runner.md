---
status: diagnosed
trigger: "_run_behavioral does not show streaming progress; _build_progress_table and Rich Live are imported but never used"
created: 2026-04-03T00:00:00
updated: 2026-04-03T00:00:00
---

## Current Focus

hypothesis: _build_progress_table is dead code; _run_behavioral's non-JSON branch lacks a Live context manager wrapping the run_tests call, so on_complete callback only appends to a list without updating any live display
test: Read cli.py non-JSON branch (lines 319-342) and verify no Live() usage; check if run_tests supports callback pattern needed
expecting: No Live() context manager in the non-JSON branch; on_complete only does list.append + optional verbose print
next_action: Confirm root cause from code reading, check runner callback compatibility

## Symptoms

expected: Each behavioral test should show pass/fail status incrementally as it completes, using Rich Live display
actual: No streaming progress is shown during test execution; results only appear in final summary
errors: None (functional gap, not an error)
reproduction: Run `harness-test run` with behavioral tests and observe no incremental progress
started: Feature was never wired up -- _build_progress_table exists but is dead code

## Eliminated

## Evidence

- timestamp: 2026-04-03T00:01:00
  checked: cli.py imports (lines 1-24)
  found: `Live` is imported from rich.live at line 10, `Table` from rich.table at line 11 -- both present
  implication: The imports were added in anticipation of streaming progress but never wired

- timestamp: 2026-04-03T00:01:01
  checked: Grep for _build_progress_table usage across entire src/
  found: Only one hit -- the definition itself at cli.py:204. Zero call sites anywhere.
  implication: _build_progress_table is confirmed dead code -- never called

- timestamp: 2026-04-03T00:01:02
  checked: Grep for Live( instantiation in cli.py
  found: Zero matches. No `Live()` context manager is ever created in cli.py.
  implication: Rich Live display is never activated despite being imported

- timestamp: 2026-04-03T00:01:03
  checked: Non-JSON branch of _run_behavioral (lines 319-342)
  found: on_complete callback (line 323) only does completed_results.append() and optional verbose console.print. No Live() wraps the asyncio.run() call. No call to _build_progress_table anywhere.
  implication: During execution, user sees nothing until the final summary prints at lines 344-360

- timestamp: 2026-04-03T00:01:04
  checked: runner/__init__.py on_test_complete callback pattern (lines 34, 94-95, 158-159)
  found: run_tests accepts Callable[[TestResult], None] callback, invokes it synchronously after each test completes (both in setup-failure path at line 94 and normal path at line 158)
  implication: The runner already supports the callback pattern needed. The callback is invoked synchronously within the async function, which is compatible with Rich Live since Live.update() is synchronous

- timestamp: 2026-04-03T00:01:05
  checked: tests/test_cli.py for streaming progress test coverage
  found: test_run_behavioral_no_specs and test_run_behavioral_json_output exist but no test for streaming progress display
  implication: No test coverage would catch this missing feature

## Resolution

root_cause: _build_progress_table (cli.py:204) is dead code -- defined but never called. The non-JSON branch of _run_behavioral (cli.py:319-342) creates an on_complete callback that only appends to a list and optionally prints verbose detail. No Rich Live() context manager wraps the asyncio.run() call, so no incremental display is rendered during execution. The runner (runner/__init__.py) already supports the synchronous callback pattern needed -- it calls on_test_complete after each test. The wiring between the callback, Live display, and _build_progress_table was simply never implemented.
fix: |
  In _run_behavioral's non-JSON branch (around line 334):
  1. Wrap the asyncio.run() call inside a `with Live(console=console, refresh_per_second=4) as live:` context manager
  2. Inside the on_complete callback, after appending the result, call `live.update(_build_progress_table(total_tests, completed_results, current_test=None))`
  3. The total_tests variable (computed at line 299) is already available in scope
  4. Optionally: add a pre-test callback or use current_test param to show "Running..." state (requires runner changes to add on_test_start callback)
  
  Minimal fix (no runner changes needed):
  ```python
  # Replace lines 320-342 with:
  completed_results: list[TestResult] = []
  
  with Live(_build_progress_table(total_tests, completed_results), console=console, refresh_per_second=4) as live:
      def on_complete(test_result: TestResult) -> None:
          completed_results.append(test_result)
          live.update(_build_progress_table(total_tests, completed_results))
          if verbose:
              for ar in test_result.assertion_results:
                  status_mark = "+" if ar.passed else "-"
                  console.print(
                      f"  [{status_mark}] {ar.type}: "
                      f"expected={ar.expected}, actual={ar.actual}"
                  )
  
      result = asyncio.run(
          run_tests(
              suites=suites,
              project_dir=project_dir,
              results_dir=results_dir,
              on_test_complete=on_complete,
              test_filter=test_filter,
          )
      )
  ```
  
  Note: verbose console.print inside a Live context can cause display glitches. 
  Use `live.console.print()` or temporarily stop live display for verbose output.
verification:
files_changed: []
