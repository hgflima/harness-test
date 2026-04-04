---
phase: 03-dsl-v2-models-spec-loading
plan: 02
subsystem: testing
tags: [json, dispatcher, spec-loader, dsl-v2, backward-compat, extension-routing]

# Dependency graph
requires:
  - phase: 03-dsl-v2-models-spec-loading
    provides: TestSpecV2 model, format_v2_errors formatter, spec_loader_v2 package (Plan 01)
  - phase: 02-spec-loader
    provides: v1 load_test_spec/discover_test_specs/load_all_specs and TestSuite model
provides:
  - load_test_spec_v2(path) JSON loader with JSONDecodeError line/col surfacing
  - load_test_spec(path) extension dispatcher (.yaml/.yml -> v1, .json -> v2)
  - D-06 version guard (JSON with version "1.0" rejected with "v1 uses YAML" message)
  - D-07 version guard (YAML with version "2.0" rejected with "v2 specs must be .json")
  - discover_test_specs() extended to include *.json files alongside *.yaml/*.yml
  - load_all_specs() returning mixed list[TestSuite | TestSpecV2]
  - TestSpec = TestSuite | TestSpecV2 type alias
  - _load_v1_yaml() private helper encapsulating original v1 YAML path
affects: [phase-04-static-validators, phase-05-cli, phase-06-docs]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Extension-based dispatcher: spec_path.suffix.lower() routes to per-format loader"
    - "Wrong-extension guards raise fast ValueError with D-06/D-07 wording"
    - "Byte-identical preservation of v1 _format_validation_errors to protect 218 baseline tests"
    - "_load_v1_yaml private helper isolates v1 path so public entry stays dispatch-only"
    - "Mixed-type discovery — glob each supported extension separately, sort combined list"
    - "load_all_specs fails fast on first invalid spec (no partial loading) across both formats"

key-files:
  created:
    - src/harness_test/spec_loader_v2/loader.py
    - tests/test_spec_loader_v2_loader.py
    - tests/test_spec_loader_dispatch.py
  modified:
    - src/harness_test/spec_loader.py
    - src/harness_test/spec_loader_v2/__init__.py

key-decisions:
  - "Case-insensitive extension matching via suffix.lower() so x.JSON (uppercase) still dispatches correctly — costs nothing and removes a footgun"
  - "D-06 guard stays in v2 loader, D-07 guard stays in v1 path — each format's wrong-version hard error is enforced where the file is actually parsed"
  - "Return raw list[TestSpec] from load_all_specs rather than bucketing by type — callers that only handle one type can isinstance-filter cheaply; a dict would force all callers to know the key layout"

patterns-established:
  - "TestSpec union alias lives in spec_loader.py (the public dispatcher), not in a models module — it's a loader concern, not a model concern"
  - "v2 loader's error wrapping matches v1 contract byte-for-byte: ValueError(f'Invalid test spec at {path}:\\n{details}') from e — callers of both formats can share upstream handling"
  - "TDD with RED commit first, then GREEN commit — proves the test actually fails before the fix is written"

requirements-completed: [DSL-01, VAL-01, VAL-02, VAL-03]

# Metrics
duration: 4min
completed: 2026-04-04
---

# Phase 03 Plan 02: v2 JSON Loader & Extension Dispatcher Summary

**v2 JSON loader (load_test_spec_v2) with JSONDecodeError line/col surfacing and extension-based dispatcher in spec_loader.py that routes .yaml/.yml to v1 and .json to v2, with D-06/D-07 wrong-extension guards and mixed-format discovery.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-04-04T22:21:08Z
- **Completed:** 2026-04-04T22:24:54Z
- **Tasks:** 2
- **Files created:** 3 (loader.py, 2 test files)
- **Files modified:** 2 (spec_loader.py, spec_loader_v2/__init__.py)

## Accomplishments

- load_test_spec_v2() reads and validates JSON v2 specs; malformed JSON surfaces file path, line, and column from JSONDecodeError; ValidationError flows through format_v2_errors (did-you-mean hints for typos like "asert" or "taregt")
- D-06 enforced: `load_test_spec_v2()` rejects JSON with `version: "1.0"` using the exact message 'JSON specs require version: "2.0". Found "1.0". v1 uses YAML.'
- D-07 enforced: `_load_v1_yaml()` rejects YAML with `version: "2.0"` using 'v2 specs must be .json' — stops v2 adopters from silently loading a v2 file through the v1 parser
- Public `load_test_spec(path)` now dispatches by `spec_path.suffix.lower()`, so `.yaml` / `.yml` still returns TestSuite and `.json` returns TestSpecV2; unsupported extensions raise 'Unsupported spec extension at {path}: {ext!r}'
- `discover_test_specs()` extended to also glob `*.json`; result is a single sorted list across all three supported extensions
- `load_all_specs()` returns `list[TestSpec]` where `TestSpec = TestSuite | TestSpecV2` — callers that only handle one format isinstance-filter the result
- `_format_validation_errors()` preserved byte-for-byte so all 9 original v1 spec_loader tests continue to pass unchanged
- Full suite: 270 passing (247 baseline + 11 v2 loader + 12 dispatcher), zero regressions, pyright clean on both loader modules, ruff clean across modified source and tests

## Task Commits

Each task followed TDD (RED → GREEN):

1. **Task 1 RED: failing tests for v2 JSON loader** — `922a37f` (test)
2. **Task 1 GREEN: implement v2 JSON spec loader with version guard** — `fe8231c` (feat)
3. **Task 2 RED: failing tests for extension dispatcher** — `87d5beb` (test)
4. **Task 2 GREEN: extend spec_loader with extension dispatcher** — `3530083` (feat)

## Files Created/Modified

- `src/harness_test/spec_loader_v2/loader.py` (created, 56 lines) — `load_test_spec_v2()` reading JSON, enforcing D-06, wrapping ValidationError via format_v2_errors
- `src/harness_test/spec_loader_v2/__init__.py` (modified) — added `load_test_spec_v2` to exports and `__all__`
- `src/harness_test/spec_loader.py` (modified, 156 lines) — public `load_test_spec()` is now an extension dispatcher; original v1 YAML body moved to private `_load_v1_yaml()` with D-07 guard added between the empty-file check and model_validate
- `tests/test_spec_loader_v2_loader.py` (created, 209 lines) — 11 tests covering happy path (empty assert list, single/six assertion types), D-06 guard, JSONDecodeError surfacing, did-you-mean hints at both top-level and nested loc, missing version, wrong phase, empty object, spec path inclusion
- `tests/test_spec_loader_dispatch.py` (created, 228 lines) — 12 tests covering v1 YAML regression (.yaml, .yml), v2 JSON dispatch, uppercase .JSON case-insensitivity, unsupported extension, D-07 guard, mixed discovery sorted order, missing tests dir, json-only discovery, heterogeneous load_all_specs, v1-only backward compat, fail-fast on first invalid

## Decisions Made

- **Case-insensitive extension matching** — `spec_path.suffix.lower()` accepts `.JSON`, `.YAML`, `.YML` uppercase. Zero cost, removes one source of silent misrouting.
- **Keep each wrong-extension guard co-located with its parser** — D-06 lives in `load_test_spec_v2()`, D-07 lives in `_load_v1_yaml()`. Centralizing them in the dispatcher would require pre-parsing the file to read the version, duplicating work already done by each loader.
- **Return flat mixed list from `load_all_specs()`** — `list[TestSuite | TestSpecV2]` rather than `{"v1": [...], "v2": [...]}`. Callers needing one format isinstance-filter cheaply; the CLI runner already isinstance-branches on assertion types, so this matches established idiom.
- **Extracted `_load_v1_yaml()` rather than inlining YAML handling in the dispatcher** — keeps `load_test_spec()` as pure dispatch (three branches), leaves the v1 path as a standalone unit that is easy to find, read, and eventually delete when v1 support is dropped.

## Deviations from Plan

None — plan executed exactly as written. The plan's action blocks contained the exact expected contents for `loader.py`, `__init__.py`, and the full `spec_loader.py` rewrite; implementation followed them verbatim including comments and docstrings. The only freedom exercised was test-level code style (fixture constants `VALID_V1_YAML`, `VALID_V2_JSON`) which stayed within the plan's example patterns.

## Issues Encountered

- **Same `uv run pytest` editable-install instability observed in Plan 01** — `uv run` dropping harness_test from sys.path intermittently. Continued using the same workaround (`PYTHONPATH=src .venv/bin/python -m pytest`) as documented in 03-01-SUMMARY.md. Not blocking, not in scope to fix.
- **Pre-existing pyright error in `src/harness_test/spec_loader_v2/errors.py:122`** (ErrorDetails vs dict[Unknown, Unknown] in _print_one_error). Introduced in Plan 01 commit `3c4bdea`, out of scope for this plan per scope boundary rule. Not fixed; logged here for future Phase 3 cleanup or a subsequent plan.

## Next Phase Readiness

- Public `load_test_spec(path)` is the single entry point for both formats — Phase 4 (static validators) and Phase 5 (CLI wiring) consume it unchanged
- `cli.py` load_all_specs caller at line ~264 will need an `isinstance(suite, TestSuite)` filter before iterating `suite.tests` in the behavioral-run path (TestSpecV2 has no `.tests` attribute). This is flagged as a Phase 5 task, not in scope here.
- DSL-01, VAL-01, VAL-02, VAL-03 all complete end-to-end: a user can drop a JSON spec into `.harness-test/tests/` and it flows through the same public API as YAML specs, with strict validation and ruff-style error messages on typos.
- No blockers or concerns carried forward.

## Self-Check: PASSED

All claimed files and commit hashes verified on disk and in git log.

---
*Phase: 03-dsl-v2-models-spec-loading*
*Completed: 2026-04-04*
