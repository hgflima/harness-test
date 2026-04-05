---
phase: 05-documentation
plan: 02
subsystem: documentation
tags: [json-schema, pydantic, drift-test, readme, dsl-v2]

# Dependency graph
requires:
  - phase: 03-dsl-v2-models-spec-loading
    provides: TestSpecV2 Pydantic model with discriminated union on type
  - phase: 04-static-execution-bridge-cli
    provides: harness-test schema CLI command
provides:
  - docs/schema.json committed JSON Schema artifact (IDE integration, Phase 6 wizard offline loading)
  - docs/schema.md prose walkthrough with per-model field tables
  - tests/test_schema_drift.py CI-enforced byte-for-byte drift test
  - README.md Documentation section discoverable from landing page
affects: [06-wizard, future schema evolution, IDE tooling]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Committed JSON Schema artifact with drift test as single-source-of-truth enforcement"
    - "Per-model field tables (Field/Type/Required/Description) as prose documentation format"

key-files:
  created:
    - docs/schema.json
    - docs/schema.md
    - tests/test_schema_drift.py
  modified:
    - README.md

key-decisions:
  - "docs/schema.json is a DERIVED artifact generated from TestSpecV2.model_json_schema(mode='validation') — never hand-edited"
  - "Drift test reproduces cli.py §schema command byte-for-byte (mode='validation', indent=2, trailing newline) without importing from cli.py to avoid Typer init overhead"
  - "schema.md uses prose + per-model field tables (4-column format per D-09) instead of raw schema dump for readability"
  - "5 drift tests provide defense-in-depth: existence, byte-for-byte match, JSON validity, trailing newline, 6 discriminator tag presence"

patterns-established:
  - "Schema artifact + drift test: commit generated artifact, enforce parity via byte-for-byte test with clear regeneration hint in error message"
  - "Cross-linking: docs/schema.md links to schema.json (canonical) and assertions.md (per-assertion reference); README links to all three docs"

requirements-completed: [DOC-02]

# Metrics
duration: 6min
completed: 2026-04-05
---

# Phase 05 Plan 02: Schema Documentation Summary

**Committed JSON Schema artifact (`docs/schema.json`) generated from `TestSpecV2`, prose walkthrough (`docs/schema.md`) with per-model field tables, and CI-enforced byte-for-byte drift test protecting the single-source-of-truth invariant.**

## Performance

- **Duration:** ~6 min
- **Started:** 2026-04-05T12:21:43Z
- **Completed:** 2026-04-05T12:27:13Z
- **Tasks:** 4
- **Files modified:** 4 (3 created, 1 edited)

## Accomplishments

- `docs/schema.json` committed as derived JSON Schema artifact (byte-for-byte identical to `harness-test schema` output)
- `docs/schema.md` prose walkthrough documents TestSpecV2, discriminated union, and all 6 assertion classes with 4-column field tables
- `tests/test_schema_drift.py` enforces byte-for-byte parity with 5 tests including defense-in-depth discriminator tag check
- README.md gets a new `## Documentation` section linking to all 3 doc artifacts (schema.json, schema.md, assertions.md)
- Destructive regression verified: modifying `TestSpecV2` correctly fails the drift check with the regeneration hint `uv run harness-test schema > docs/schema.json`

## Task Commits

Each task was committed atomically:

1. **Task 1: Generate committed docs/schema.json from TestSpecV2** - `3e57cd0` (feat)
2. **Task 2: Write docs/schema.md prose walkthrough with per-model field tables** - `aaf8644` (docs)
3. **Task 3: Add schema drift test enforcing byte-for-byte match** - `07e394b` (test)
4. **Task 4: Add Documentation section to README.md linking new docs** - `663bf95` (docs)

## Files Created/Modified

- `docs/schema.json` (created, 6390 bytes) - Committed JSON Schema artifact generated from `TestSpecV2.model_json_schema(mode='validation')`
- `docs/schema.md` (created, 138 lines) - Prose walkthrough with per-model field tables, cross-links to schema.json and assertions.md
- `tests/test_schema_drift.py` (created, 100 lines) - 5 drift tests reproducing cli.py §schema byte-for-byte
- `README.md` (modified, +12 lines) - New `## Documentation` section with 3-row table linking to all docs

## Decisions Made

- Followed plan specification exactly — no design deviations needed
- Reproduced cli.py §schema command in test helper function (not via import) to avoid Typer app initialization overhead at pytest collection time
- Used H2 backtick style for model names (`## \`TestSpecV2\``) per CONTEXT.md discretion guidance

## Deviations from Plan

None - plan executed exactly as written.

All 4 tasks followed the plan's specified content, structure, and verification commands without modification.

## Issues Encountered

- **Worktree was on a stale branch** (pre-Phase 3 state, missing `src/harness_test/models/test_spec_v2.py`). Resolved by merging `main` into the worktree branch before starting work. No impact on plan scope — this was infrastructure setup.
- **New worktree venv needed to be created** — `uv sync` ran automatically on first `uv run`. Required a `uv sync --reinstall-package harness-test` after initial sync to pick up the worktree's local source.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

**DOC-02 satisfied.** Phase 5 (documentation) remaining work:
- None — this is the last plan in Phase 5 (Plan 05-01 completed assertions.md via parallel worker at commit `4c01f4c`).

**Ready for Phase 6 (wizard):**
- `docs/schema.json` available as offline JSON Schema artifact for wizard context
- `docs/schema.md` and `docs/assertions.md` provide prose documentation suitable for wizard system prompt
- Drift test protects the invariant that these artifacts stay derived from `TestSpecV2`

## Self-Check: PASSED

All 4 created files verified present (docs/schema.json, docs/schema.md, tests/test_schema_drift.py, .planning/phases/05-documentation/05-02-SUMMARY.md).
README.md modification verified (Documentation section exists).
All 4 task commits verified present in git log (3e57cd0, aaf8644, 07e394b, 663bf95).

---
*Phase: 05-documentation*
*Completed: 2026-04-05*
