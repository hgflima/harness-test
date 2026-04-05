---
phase: 03-dsl-v2-models-spec-loading
plan: 01
subsystem: testing
tags: [pydantic, discriminated-union, rich, difflib, dsl-v2, strict-validation]

# Dependency graph
requires:
  - phase: 02-spec-loader
    provides: v1 Pydantic models (TestSuite/Assertion) and discriminated-union pattern that v2 mirrors
provides:
  - TestSpecV2 top-level model with Literal version/phase
  - Six StaticAssertion classes as a closed discriminated union on 'type'
  - STATIC_ASSERTION_BY_TAG dict and DISCRIMINATOR_TAGS frozenset
  - Rich-themed validation error formatter with did-you-mean suggestions
  - format_loc() helper that strips discriminator tags from Pydantic loc paths
  - suggest_field() difflib wrapper (cutoff=0.6, n=1)
affects: [03-02-spec-loader, phase-04-static-validators, phase-05-cli, phase-06-docs]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "extra='forbid' on EVERY Pydantic model (v2 strict validation, VAL-01)"
    - "Literal[...] fields for version/phase to surface wrong values as literal_error"
    - "Annotated[... Field(discriminator='type')] closed union for assertion dispatch (D-16)"
    - "populate_by_name=True + alias='assert' so Python keyword is safe"
    - "ruff-style error output (path:field → error/expected/received/hint)"
    - "Discriminator tag stripping in user-facing loc paths (Pattern 4)"

key-files:
  created:
    - src/harness_test/models/test_spec_v2.py
    - src/harness_test/spec_loader_v2/__init__.py
    - src/harness_test/spec_loader_v2/errors.py
    - tests/test_spec_v2_models.py
    - tests/test_spec_loader_v2_errors.py
  modified:
    - src/harness_test/models/__init__.py

key-decisions:
  - "Used Console(soft_wrap=True) so long temp/project paths stay on one logical line (fixed wrap break on path-prefix test)"
  - "Re-exported DISCRIMINATOR_TAGS + STATIC_ASSERTION_BY_TAG from harness_test.models so error formatter and future loader share identical tag source"

patterns-established:
  - "v2 strict models live in test_spec_v2.py — v1 test_spec.py stays frozen (D-15)"
  - "Every union member carries its own ConfigDict(extra='forbid') (Pitfall 1)"
  - "Did-you-mean suggestions are dispatched by model class: root → TestSpecV2, nested → concrete assertion class"
  - "All user-supplied strings wrapped in rich.markup.escape() to survive [bracketed] input (Pitfall 4)"

requirements-completed: [DSL-01, VAL-01, VAL-02, VAL-03]

# Metrics
duration: 7min
completed: 2026-04-04
---

# Phase 03 Plan 01: DSL v2 Models & Error Formatter Summary

**Strict-validation v2 Pydantic models (TestSpecV2 + six StaticAssertion classes in a discriminated union) and a Rich-themed error formatter that strips discriminator tags and suggests field corrections via difflib.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-04-04T22:11:02Z
- **Completed:** 2026-04-04T22:17:42Z
- **Tasks:** 2
- **Files modified:** 1 (models/__init__.py)
- **Files created:** 5 (2 source modules, 1 package init, 2 test files)

## Accomplishments

- TestSpecV2 rejects every form of schema drift that v1 silently accepted: unknown fields at any nesting level (VAL-01 via extra='forbid'), wrong version string (Literal['2.0']), wrong phase name (Literal['static'], D-14), missing required fields, and unknown assertion discriminator values
- All six static-assertion types (imports_resolve, no_duplicate_rules, frontmatter_valid, scripts_exist, scripts_executable, events_recognized) ship as concrete Pydantic classes sharing a type+target(list[str]|None) contract — ready for BRG-02 filtering in Phase 4 without further model changes
- format_v2_errors() produces ruff-style output (D-09) with themed colors (D-10), auto-respects NO_COLOR via Rich's built-in detection, and supplies "did you mean 'assert'?" suggestions for every unknown-field error (VAL-03)
- format_loc() strips discriminator tags so users see `assert[0].taregt` not `assert[0].imports_resolve.taregt` (Pattern 4) — the underlying Pydantic loc is accurate but unhelpful for humans
- v1 test_spec.py and spec_loader.py untouched per D-15 — git diff confirms zero changes to frozen v1 surfaces
- Full test suite: 247 passing (218 v1 baseline + 16 v2 models + 13 v2 error formatter), zero regressions

## Task Commits

Each task followed TDD (RED → GREEN):

1. **Task 1 RED: failing tests for v2 Pydantic models** — `cd4a75c` (test)
2. **Task 1 GREEN: implement v2 Pydantic models** — `c804fa7` (feat)
3. **Task 2 RED: failing tests for v2 error formatter** — `7f8ca28` (test)
4. **Task 2 GREEN: implement Rich-themed error formatter** — `3c4bdea` (feat)

## Files Created/Modified

- `src/harness_test/models/test_spec_v2.py` (created, 117 lines) — TestSpecV2, six StaticAssertion classes, discriminated union, STATIC_ASSERTION_BY_TAG, DISCRIMINATOR_TAGS
- `src/harness_test/spec_loader_v2/__init__.py` (created, 10 lines) — package init re-exporting format_v2_errors
- `src/harness_test/spec_loader_v2/errors.py` (created, 175 lines) — format_v2_errors, format_loc, suggest_field, _allowed_fields_for_loc helpers with Rich Theme
- `src/harness_test/models/__init__.py` (modified) — added 10 v2 symbols to imports and __all__
- `tests/test_spec_v2_models.py` (created, 322 lines) — 16 tests covering 13 behaviors plus export sanity
- `tests/test_spec_loader_v2_errors.py` (created, 176 lines) — 13 tests covering loc-stripping, did-you-mean, NO_COLOR, Rich-markup escaping

## Decisions Made

- **soft_wrap=True on the Rich Console** — Without it, long file paths (temp dirs in tests, deep project trees) wrapped mid-line and broke substring assertions. soft_wrap keeps logical lines intact; the terminal still wraps visually.
- **Re-exported tag registries from harness_test.models** — DISCRIMINATOR_TAGS and STATIC_ASSERTION_BY_TAG live in test_spec_v2.py but are re-exported so the error formatter (and the future Phase 4 validators) import from the same canonical location as the models, preventing drift between "what the model accepts" and "what the formatter recognizes as a tag."
- **Tested specific Pydantic error type codes, not just ValidationError** — Every strict-validation test asserts on exc.errors()[0]["type"] equaling the exact code (extra_forbidden, literal_error, missing, union_tag_invalid). A regression that downgraded extra='forbid' to a warning or swapped Literal for a plain str would still raise *some* ValidationError; this test pattern catches that.

## Deviations from Plan

None — plan executed exactly as written. The plan's action block contained the exact expected contents for test_spec_v2.py and the exact structure for errors.py; implementation followed them verbatim. The only adjustment was the `soft_wrap=True` choice on Console construction, which is within "Claude's discretion" per the CONTEXT.md (exact Rich style plumbing).

## Issues Encountered

- **Editable install repeatedly dropped harness_test from sys.path when `uv run` triggered an implicit reinstall.** Running tests with `uv run pytest` rebuilt and reinstalled the package on each invocation, and intermittently the .pth file stopped being loaded despite existing on disk. Worked around by invoking `.venv/bin/python -m pytest` with `PYTHONPATH=src` set explicitly — fast, deterministic, and reproduces outside the `uv run` wrapper. Not a code issue; not in scope for this plan to resolve.
- **Pre-existing ruff lint errors in tests/test_cli.py (unused imports) and other test files** — flagged during the overall `ruff check src/ tests/` sweep but are unrelated to this plan's changes. All files this plan created or modified pass lint clean.

## Next Phase Readiness

- Models and error formatter are ready to be consumed by Plan 03-02 (v2 loader + dispatch) — TestSpecV2.model_validate() + format_v2_errors() compose directly into the raise-with-formatted-details pattern that spec_loader.py already uses for v1.
- Phase 4 (static validators) has a complete assertion class list with the target: list[str] | None field already in place — no model changes needed there.
- No blockers or concerns carried forward.

## Self-Check: PASSED

All claimed files and commit hashes verified on disk and in git log.

---
*Phase: 03-dsl-v2-models-spec-loading*
*Completed: 2026-04-04*
