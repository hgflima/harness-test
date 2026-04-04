---
phase: 04-static-execution-bridge-cli
plan: 03
subsystem: testing

tags: [python, typer, pydantic, json-schema, cli, rich, tdd, discriminated-union]

# Dependency graph
requires:
  - phase: 04-static-execution-bridge-cli
    provides: "run_static_spec + render_static_results from Plan 04-02; ASSERTION_REGISTRY from Plan 04-01"
  - phase: 03-dsl-v2-models-spec-loading
    provides: "TestSpecV2 + discover_test_specs + load_test_spec dispatcher"
provides:
  - "harness-test schema CLI command exporting TestSpecV2 JSON Schema (CLI-02)"
  - "harness-test run static extended to partition v1 YAML + v2 JSON specs (CLI-01, BRG-01, BRG-02)"
  - "Aggregated exit codes across legacy and v2 paths (D-20)"
  - "Two-section output: Legacy validation + Static specs (D-19)"
  - "--json output wraps legacy result + static_specs array"
affects: [05-documentation, 06-wizard]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Bare print() for JSON output (CLAUDE.md rule) to keep pipes Rich-free"
    - "Extension-based partition loop preserving file paths (Pitfall 4 workaround)"
    - "Typer CliRunner for Typer-app integration tests"
    - "TDD: RED tests first, GREEN implementation, verified via uv run pytest"

key-files:
  created:
    - "tests/test_cli_schema.py"
    - "tests/test_cli_run_static_v2.py"
  modified:
    - "src/harness_test/cli.py"
    - "src/harness_test/main.py"
    - "tests/test_cli.py"

key-decisions:
  - "schema() is a top-level Typer command with no arguments (D-22) — the schema is the whole contract"
  - "schema output uses bare print() (CLAUDE.md convention) so piping to a file yields clean JSON without Rich markup or ANSI escapes"
  - "run() iterates discover_test_specs + load_test_spec individually instead of load_all_specs to retain file paths for StaticRunResult.spec_file (Pitfall 4 workaround)"
  - "JSON output contract changed: now wraps legacy + static_specs (D-19) — updated one existing test to match the new contract"
  - "Spec load/validation errors (ValueError from loader) caught in run() and exit 2 (D-20), distinct from assertion failures (exit 1)"

requirements-completed: [CLI-01, CLI-02, BRG-01, BRG-02]

# Metrics
duration: 4min
completed: 2026-04-04
---

# Phase 4 Plan 3: CLI Dispatch + Schema Command Summary

**harness-test schema exports TestSpecV2 JSON Schema and run static partitions v1 YAML specs through validate_all while dispatching v2 JSON specs through run_static_spec with unified D-19 sections and D-20 exit codes**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-04T23:32:34Z
- **Completed:** 2026-04-04T23:36:18Z
- **Tasks:** 2
- **Files modified:** 5 (2 created, 3 modified)
- **Tests added:** 20 (10 schema + 10 run_static_v2)
- **Test suite:** 350 passing (330 baseline + 10 Task 1 + 10 Task 2), zero regressions

## Accomplishments

- Added `harness-test schema` top-level Typer command emitting `TestSpecV2.model_json_schema(mode="validation")` as indented JSON to stdout via bare `print()`, ready for `harness-test schema > schema.json` IDE and wizard consumption (CLI-02).
- Extended `cli.run()` to partition discovered specs by extension: `.yaml`/`.yml` route through the unchanged legacy `validate_all()` path, `.json` route through `run_static_spec()` from Plan 04-02, with results aggregated into a "Legacy validation" + "Static specs" two-section output (D-19) (CLI-01).
- Exit codes unified across both paths per D-20: `0` when everything passes, `1` when legacy OR v2 has any failure, `2` when spec loading raises `ValueError` (malformed JSON, invalid target, unknown field).
- `--json` flag now emits a combined payload `{"legacy": <ValidationResult>, "static_specs": [<StaticRunResult>...]}` — captures both phases' results for CI consumers.

## Task Commits

Each task was committed atomically (TDD RED + GREEN combined per task):

1. **Task 1: harness-test schema command** — `5f75c98` (feat)
2. **Task 2: run static v2 dispatch** — `d2fe645` (feat)

## Files Created/Modified

**Created:**
- `tests/test_cli_schema.py` — 94 lines. 10 tests covering exit code, valid-JSON parseability, all 6 assertion `$defs`, `version`/`phase` const, discriminator `propertyName="type"`, `additionalProperties=false`, `--help`, positional-argument rejection, no ANSI codes in output.
- `tests/test_cli_run_static_v2.py` — 245 lines. 10 tests covering v2-only, v1-only, mixed specs, D-19 section ordering, exit codes 0/1/2, malformed JSON, invalid target, JSON output contract, no-specs backward compat, v2-failure-precedence.

**Modified:**
- `src/harness_test/cli.py` — added 5 imports (TestSpecV2, render_static_results, run_static_spec, StaticRunResult, discover_test_specs, load_test_spec), appended `schema()` function after `report()`, replaced `run()`'s post-`scan_project` block with the new partition + aggregation logic (renamed `result` to `legacy_result`).
- `src/harness_test/main.py` — imported `schema` alongside `init, report, run`, added `app.command()(schema)`.
- `tests/test_cli.py` — updated `test_run_static_json_output` assertions from top-level `findings`/`components_checked` to nested `data["legacy"]["findings"]` + new `data["static_specs"]` array per D-19.

## Decisions Made

- **schema command uses bare `print()`, not `console.print()`** — CLAUDE.md convention for `--json`-style output. Rich would inject ANSI color codes that would corrupt pipe consumers (IDEs reading via `harness-test schema > schema.json`).
- **Loop `discover_test_specs` + `load_test_spec` individually, skip `load_all_specs`** — Pitfall 4 workaround. `load_all_specs()` returns loaded models but discards paths, and `StaticRunResult.spec_file` requires the path (D-14). The individual loop is the cleanest path-preserving dispatch.
- **`ValueError` from spec loader caught in `run()` and exited 2** — spec-load errors are config-level problems per D-20, distinct from assertion failures. Printed with `console.print(f"[red]{e}[/red]")` for visibility; `from e` chaining preserves the traceback for debugging.
- **Existing `test_run_static_json_output` updated** — the JSON contract change from `{"findings": [...]}` to `{"legacy": {...}, "static_specs": [...]}` is a deliberate D-19 redesign. The one existing test asserting on the old shape was updated inside Task 2's scope to reflect the new contract (this is test-level migration, not a CLAUDE.md convention violation).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Updated `test_run_static_json_output` to match new D-19 JSON contract**
- **Found during:** Task 2 regression check (full test suite after implementing partition logic)
- **Issue:** The existing `tests/test_cli.py::test_run_static_json_output` asserted on top-level `findings` and `components_checked` keys. Plan 04-03 D-19 explicitly restructures the JSON output to wrap `legacy` + `static_specs`, which would have caused this single test to fail post-implementation.
- **Fix:** Updated the test assertions to check `data["legacy"]["findings"]`, `data["legacy"]["components_checked"]`, and `isinstance(data["static_specs"], list)` — matches the new contract specified in the plan's action block.
- **Files modified:** `tests/test_cli.py`
- **Verification:** `uv run pytest tests/test_cli.py tests/test_cli_run_static_v2.py` — 34 passed; full suite `uv run pytest tests/` — 350 passed.
- **Committed in:** `d2fe645` (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug fix — test contract migration to match D-19)
**Impact on plan:** Minimal. The test update follows directly from D-19's JSON contract redesign specified in the plan's action block; the old assertions would have been inconsistent with the documented behavior. No scope creep.

## Issues Encountered

- **Editable install lost between `uv run` invocations** (same environment quirk documented in Plans 04-01 and 04-02): `uv pip install -e . --force-reinstall --no-deps` re-run multiple times during both tasks. Does not affect shipped code — environment-level only.

## Deferred Issues

Pre-existing out-of-scope lint/pyright errors in `src/harness_test/cli.py` remain (SCOPE BOUNDARY rule):
- Unused `RunResult` import (ruff F401) — pre-existing, unrelated to Plan 04-03.
- 4 pyright errors on `TestSpecV2.tests` / `TestSpecV2.name` attribute access in `_run_behavioral` and `TestSpec` vs `TestSuite` invariance mismatch — pre-existing, flows from Phase 3 introducing `TestSpec = TestSuite | TestSpecV2` union without updating `load_all_specs` callers in the behavioral path. Not touched here because behavioral execution is Plan 04-03 out-of-scope.

These are tracked for a future cleanup task (likely Phase 5 hygiene or Phase 6 wizard integration).

## Next Phase Readiness

- **CLI-01 and CLI-02 complete:** `harness-test schema > schema.json` works; `harness-test run static` dispatches v2 JSON specs through the bridge with per-assertion pass/fail output.
- **Phase 4 complete across all 4 requirements:** BRG-01 (registry→validators, Plans 01+02+03), BRG-02 (target filtering, Plans 01+02+03), CLI-01 (run static v2, Plan 03), CLI-02 (schema command, Plan 03).
- **Ready for Phase 5 (Documentation):** The `schema` command output is the canonical v2 contract reference — Phase 5's assertion reference, examples, and wizard system-prompt context can all derive from `TestSpecV2.model_json_schema()`.
- **No blockers for Phase 5 or Phase 6.**

## Self-Check: PASSED

Verified files exist:
- FOUND: tests/test_cli_schema.py
- FOUND: tests/test_cli_run_static_v2.py
- FOUND: src/harness_test/cli.py (modified)
- FOUND: src/harness_test/main.py (modified)
- FOUND: tests/test_cli.py (modified)

Verified commits:
- FOUND: 5f75c98 (Task 1)
- FOUND: d2fe645 (Task 2)

Verified tests:
- 350 tests passing (330 baseline + 10 Task 1 + 10 Task 2)
- 0 ruff errors in new Plan 04-03 files (main.py, test_cli_schema.py, test_cli_run_static_v2.py)
- 0 pyright errors in main.py

Verified acceptance criteria:
- `uv run harness-test schema | jq '.type'` returns `"object"` ✓
- `uv run harness-test schema | jq '."$defs" | keys | length'` returns `6` ✓
- `uv run harness-test schema | jq '.properties.version.const'` returns `"2.0"` ✓
- `uv run harness-test schema | jq '.properties.phase.const'` returns `"static"` ✓
- `uv run harness-test schema | jq '.properties.assert.items.discriminator.propertyName'` returns `"type"` ✓
- `uv run harness-test schema --help` exits 0 ✓
- `uv run harness-test run static --project-dir /tmp/ht-test-04-03` (with a v2 .json spec) shows "Legacy validation" then "Static specs" sections and exits 0 ✓

---
*Phase: 04-static-execution-bridge-cli*
*Completed: 2026-04-04*
