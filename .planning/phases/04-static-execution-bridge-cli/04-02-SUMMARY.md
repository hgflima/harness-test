---
phase: 04-static-execution-bridge-cli
plan: 02
subsystem: testing

tags: [python, pydantic, rich, executor, display, tdd, pep562, lazy-imports]

# Dependency graph
requires:
  - phase: 04-static-execution-bridge-cli
    provides: "ASSERTION_REGISTRY + run_rules_filtered from Plan 04-01"
provides:
  - "run_static_spec(spec, spec_file, components, project_root) -> StaticRunResult (BRG-01)"
  - "StaticAssertionResult + StaticRunResult Pydantic result models (D-13, D-14)"
  - "render_static_results(run_results, console, verbose) Rich table renderer (D-15, D-16, D-17)"
  - "target filter semantics (D-09 None->all, D-10 intersection) implemented in executor"
affects: [04-03-cli-schema, 05-documentation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "PEP 562 __getattr__ lazy module re-exports to break circular imports"
    - "time.monotonic for duration measurement (monotonic clock, never decreases)"
    - "Rich Table with styled Text cells for PASS/FAIL status"
    - "Per-assertion row + indented finding detail rows (mirrors render_validation_table)"
    - "TDD: RED tests fail, GREEN implementation, REFACTOR when needed"

key-files:
  created:
    - "src/harness_test/runner_v2/executor.py"
    - "src/harness_test/runner_v2/display.py"
    - "tests/test_runner_v2/test_executor.py"
    - "tests/test_runner_v2/test_display.py"
  modified:
    - "src/harness_test/runner_v2/__init__.py"
    - "src/harness_test/models/__init__.py"

key-decisions:
  - "PEP 562 __getattr__ lazy re-exports in runner_v2/__init__.py and models/__init__.py to break circular import between runner_v2.executor and models.test_spec_v2 (which imports ASSERTION_REGISTRY at class-definition time)"
  - "Executor is sync (D-06) — static validation is CPU-bound, no I/O awaits needed"
  - "Target formatting: None -> 'all' textual sentinel in table (never 'None' or empty); list -> comma-joined"
  - "FAIL detail rendering happens AFTER the table so the table layout stays fixed-width; detail rows are free-form indented with Rich markup"
  - "verbose=True adds an extra indented line per PASS row showing count (not full component listing) to keep output scannable"

requirements-completed: [BRG-01, BRG-02, CLI-01]

# Metrics
duration: 7min
completed: 2026-04-04
---

# Phase 4 Plan 2: v2 Static Executor + Rich Display Summary

**run_static_spec wires ASSERTION_REGISTRY + run_rules_filtered into per-assertion Pydantic result models; render_static_results renders one table row per assertion with indented finding details beneath FAIL rows and optional verbose PASS expansion**

## Performance

- **Duration:** 7 min
- **Started:** 2026-04-04T23:22:40Z
- **Completed:** 2026-04-04T23:29:30Z
- **Tasks:** 2
- **Files modified:** 6 (4 created, 2 modified)
- **Tests added:** 25 (14 executor + 11 display)
- **Test suite:** 330 passing (305 baseline + 25 new), zero regressions

## Accomplishments

- Built the v2 static execution entry point: `run_static_spec(spec, spec_file, components, project_root) -> StaticRunResult`. Per assertion, looks up the registry, intersects `target` with `component_types` per D-09/D-10, calls `run_rules_filtered` with the registry's rule_ids, and packages findings into a `StaticAssertionResult` (passed iff findings empty per D-04).
- Created Pydantic result models `StaticAssertionResult` and `StaticRunResult` re-exported from both `harness_test.runner_v2` and `harness_test.models` public surfaces, supporting `model_dump_json()` for downstream CLI/JSON consumption.
- Built `render_static_results` Rich table renderer matching the existing `cli.render_validation_table` style: columns `Spec | Assertion | Target | Status | Checked | Findings`, one row per assertion (D-15), indented `file: message (rule_id)` detail rows beneath FAIL assertions (D-16), and a verbose mode that adds per-PASS-row expansion (D-17).
- Fixed a circular-import trap introduced by the Plan 04-01 architecture (`models.test_spec_v2` imports `ASSERTION_REGISTRY` at class-definition time, and the executor imports `TestSpecV2`). Used PEP 562 `__getattr__` lazy re-exports in both `runner_v2/__init__.py` and `models/__init__.py` so cyclic access paths resolve correctly at runtime.

## Task Commits

Each task was committed atomically (TDD RED+GREEN combined per task):

1. **Task 1: run_static_spec executor + result models** — `e651dd4` (feat)
2. **Task 2: render_static_results Rich table renderer** — `8fe9cb2` (feat)

## Files Created/Modified

**Created:**
- `src/harness_test/runner_v2/executor.py` — 102 lines. Sync `run_static_spec` entry point, `StaticAssertionResult` + `StaticRunResult` Pydantic models. Uses `time.monotonic` for duration, `run_rules_filtered` for per-assertion execution, `ASSERTION_REGISTRY` for bridge.
- `src/harness_test/runner_v2/display.py` — 99 lines. `render_static_results` Rich table renderer, `_format_target` helper (None -> 'all', list -> comma-joined), `_status_text` helper (green/red bold markup).
- `tests/test_runner_v2/test_executor.py` — 287 lines. 14 behavior tests covering D-04 passed-iff-empty-findings, D-09 target=None semantics, D-10 intersection semantics, run result conjunction logic, duration non-negativity, spec_file preservation, Pydantic JSON round-trip, and an extra scripts_exist regression case.
- `tests/test_runner_v2/test_display.py` — 288 lines. 11 tests covering empty-list message, PASS row, spec basename, one-row-per-assertion (D-15), FAIL findings (D-16), verbose mode (D-17), column headers, target None/list formatting, and mixed PASS/FAIL output.

**Modified:**
- `src/harness_test/runner_v2/__init__.py` — added PEP 562 `__getattr__` lazy re-exports for `StaticAssertionResult`, `StaticRunResult`, `run_static_spec`, `render_static_results`. Registry remains eager (needed by models/test_spec_v2.py at class-def time).
- `src/harness_test/models/__init__.py` — added PEP 562 `__getattr__` lazy re-exports for `StaticAssertionResult`, `StaticRunResult` and added them to `__all__` alphabetically.

## Decisions Made

- **PEP 562 lazy __getattr__ for re-exports:** `runner_v2.executor` imports `TestSpecV2` from `models.test_spec_v2`, which imports `ASSERTION_REGISTRY` from `runner_v2.registry` at class-definition time. A naive eager `from harness_test.runner_v2.executor import ...` in either `__init__.py` caused a circular import. The fix keeps the registry eagerly importable (so models' target field_validator can still use it) while deferring executor/display loading to first attribute access. This is the standard Python pattern for this class of problem (PEP 562, Python ≥3.7).
- **Sync executor (D-06 confirmed):** Static validation has no `await` — it's pure CPU work walking components and rule checks. Keeping `run_static_spec` synchronous avoids coloring the CLI dispatch path with async unnecessarily.
- **FAIL detail rendering AFTER the table:** Rich tables are fixed-layout; mixing free-form indented detail rows INSIDE the table breaks the column alignment. Plan 04-RESEARCH's Pattern 3 places findings beneath, not within — this preserves the table's scannability.
- **Target column sentinel is 'all', not '-' or empty:** `None` reads as "all applicable" per D-09 semantics, not "no filter" — the word `all` is the clearest mapping.
- **verbose line shows count, not component listing:** `(checked 4)` is one line per PASS assertion. Listing 4+ components inline bloats output for the common case. Plan 04-03's CLI can add a `--show-components` flag if users need full listings later.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking Issue] Fixed circular import between runner_v2 and models packages**
- **Found during:** Task 1 verification (grep/import acceptance checks)
- **Issue:** The plan's exact code produced `ImportError: cannot import name 'StaticAssertionResult' from partially initialized module 'harness_test.runner_v2.executor'` when importing via either `harness_test.runner_v2` or `harness_test.models` as entry point. Cycle: `models.test_spec_v2` imports `ASSERTION_REGISTRY` at class-def time (for target field_validator) → triggers `runner_v2/__init__.py` → which eagerly imported `executor` → which imports `TestSpecV2` from `models.test_spec_v2`. Each path-of-entry left one module partially loaded when the other needed it.
- **Fix:** Used PEP 562 `__getattr__` in both `runner_v2/__init__.py` and `models/__init__.py` to defer the problematic imports to first attribute access. The registry stays eager (needed at class-def time). All public surface APIs (`from harness_test.runner_v2 import run_static_spec`, `from harness_test.models import StaticRunResult`) work identically to an eager re-export, but without the circular.
- **Files modified:** `src/harness_test/runner_v2/__init__.py`, `src/harness_test/models/__init__.py` (beyond the plan's exact strings)
- **Verification:** Both `from harness_test.runner_v2 import run_static_spec, StaticAssertionResult, StaticRunResult, render_static_results` and `from harness_test.models import StaticAssertionResult, StaticRunResult` succeed; `TestSpecV2.model_validate(...)` still works; 330 tests pass.
- **Committed in:** `e651dd4` (Task 1) and extended in `8fe9cb2` (Task 2)

**2. [Rule 1 - Bug] Removed unused import from display.py**
- **Found during:** Task 2 lint check (ruff F401)
- **Issue:** The plan's exact code for display.py imported both `StaticAssertionResult` and `StaticRunResult`, but only `StaticRunResult` is referenced (assertion results are accessed via `run.assertion_results` attribute).
- **Fix:** Changed `from harness_test.runner_v2.executor import (StaticAssertionResult, StaticRunResult)` to `from harness_test.runner_v2.executor import StaticRunResult`.
- **Verification:** `uv run ruff check src/harness_test/runner_v2/` exits 0.
- **Committed in:** `8fe9cb2` (Task 2)

---

**Total deviations:** 2 auto-fixed (1 Rule 3 blocking-issue, 1 Rule 1 bug)
**Impact on plan:** Small. The circular-import fix is a standard Python pattern and doesn't change any public API — all plan-specified imports work. The unused-import removal is trivial. No scope creep.

## Issues Encountered

- **Editable install lost between `uv run` invocations** (same issue documented in Plan 04-01): `uv pip install -e . --force-reinstall --no-deps` had to be re-run multiple times during Task 1 and Task 2. Does not affect shipped code — environment-level quirk only.

## Deferred Issues

None from this plan's own scope. Pre-existing out-of-scope lint findings in `src/harness_test/cli.py`, `src/harness_test/runner/executor.py`, `tests/test_cli.py` were logged but not fixed (SCOPE BOUNDARY rule). The plan 04-01 deferred-items.md entry for `tests/test_validator/test_hooks.py:3` unused `os` still stands.

## Next Phase Readiness

- **Ready for Plan 04-03 (CLI + schema):** `run_static_spec` + `render_static_results` are the exact pair the CLI needs — `cli.run()` (when dispatching a TestSpecV2) scans the project once, calls `run_static_spec(spec, spec_file, components, project_root)` per v2 spec, aggregates into `list[StaticRunResult]`, then calls `render_static_results(results, console, verbose=verbose)`. Exit code derives from `all(r.passed for r in results)`.
- **JSON output ready:** Both result models support `model_dump_json()` cleanly; Plan 04-03 can emit structured JSON via `print()` per CLAUDE.md convention.
- **No blockers for Plan 04-03.**

## Self-Check: PASSED

Verified files exist:
- FOUND: src/harness_test/runner_v2/executor.py
- FOUND: src/harness_test/runner_v2/display.py
- FOUND: src/harness_test/runner_v2/__init__.py (modified)
- FOUND: src/harness_test/models/__init__.py (modified)
- FOUND: tests/test_runner_v2/test_executor.py
- FOUND: tests/test_runner_v2/test_display.py

Verified commits:
- FOUND: e651dd4 (Task 1)
- FOUND: 8fe9cb2 (Task 2)

Verified tests:
- 330 tests passing (305 baseline + 14 Task 1 + 11 Task 2)
- 0 ruff errors in Plan 04-02 files
- 0 pyright errors in runner_v2 module

---
*Phase: 04-static-execution-bridge-cli*
*Completed: 2026-04-04*
