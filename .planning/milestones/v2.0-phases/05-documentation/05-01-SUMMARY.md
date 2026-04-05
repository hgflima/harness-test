---
phase: 05-documentation
plan: 01
subsystem: documentation
tags: [assertions, docs, markdown, wizard, registry, phase-6-prep]

# Dependency graph
requires:
  - phase: 04-static-execution-bridge-cli
    provides: ASSERTION_REGISTRY with component_types + rule_ids as source of truth for per-assertion reference
  - phase: 03-dsl-v2-models-spec-loading
    provides: Pydantic assertion classes with canonical docstring descriptions + DISCRIMINATOR_TAGS
provides:
  - "docs/assertions.md — per-assertion reference for humans and Phase 6 wizard system prompt"
  - "tests/test_docs_assertions_structure.py — structure invariant smoke test protecting Phase 6 consumption"
  - "Stable H2+H3 documentation contract (D-05) enforced by CI-runnable test"
affects: [06-wizard-generate, wizard, system-prompt, documentation-maintenance]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Structure-as-contract: markdown docs backed by pytest smoke tests so Phase 6 wizard extraction cannot silently regress"
    - "DISCRIMINATOR_TAGS re-used for test parametrization so new assertions auto-extend coverage"

key-files:
  created:
    - docs/assertions.md
    - tests/test_docs_assertions_structure.py
  modified: []

key-decisions:
  - "Rule-ids sorted alphabetically within each 'Fails when' section for deterministic, diff-friendly ordering"
  - "HTML comment dividers (<!-- divider -->) between H2 sections instead of --- horizontal rules to keep rendered output clean"
  - "Complete TestSpecV2 example placed at top of page (per D-06) showing all 6 assertions so readers see the full wrapping contract immediately"

patterns-established:
  - "Docs-as-structured-data: Phase-6-consumable markdown enforced via parametrized pytest invariants"
  - "Single-source-of-truth reuse: import DISCRIMINATOR_TAGS from models to drive doc-structure tests"

requirements-completed: [DOC-01]

# Metrics
duration: 3min
completed: 2026-04-05
---

# Phase 05 Plan 01: Documentation — Assertion Reference Summary

**Per-assertion reference doc (docs/assertions.md) covering all 6 static assertions with fixed H2+H3 structure, plus pytest smoke test protecting Phase 6 wizard's verbatim consumption contract.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-04-05T12:21:12Z
- **Completed:** 2026-04-05T12:24:34Z
- **Tasks:** 2
- **Files modified:** 2 (both created)

## Accomplishments
- Created `docs/assertions.md` with all 6 static assertions (imports_resolve, no_duplicate_rules, frontmatter_valid, scripts_exist, scripts_executable, events_recognized) in fixed H2+H3 structure
- Each assertion section contains exactly 4 H3 subsections in D-05 order: Description, Applies to, Example, Fails when
- Descriptions copied verbatim from Pydantic class docstrings in `models/test_spec_v2.py`
- component_types and rule_ids copied exactly from `ASSERTION_REGISTRY` in `runner_v2/registry.py`
- Complete TestSpecV2 example placed at top (D-06) showing all 6 assertions for immediate full-picture comprehension
- Target filter demonstrated with `frontmatter_valid` (D-07) since it applies to >1 component_type
- agents_md/memory trivial-pass edge case documented as blockquote (D-08)
- Smoke test `tests/test_docs_assertions_structure.py` imports `DISCRIMINATOR_TAGS` from the models module, parametrizes over all 6 tags to verify each has an H2 heading with backticks, validates 4 required H3 subsections appear in every section in the correct order (D-15)
- All 12 new test cases pass; full suite green (362 tests); ruff clean

## Task Commits

Each task was committed atomically:

1. **Task 1: Write docs/assertions.md with all 6 assertion sections** — `4c01f4c` (docs)
2. **Task 2: Add structure smoke test for docs/assertions.md** — `01adc6b` (test)

## Files Created/Modified
- `docs/assertions.md` — Per-assertion reference doc: 6 H2 sections × 4 H3 subsections, complete TestSpecV2 example, target filter rules, trivial-pass note for agents_md/memory (184 lines)
- `tests/test_docs_assertions_structure.py` — Structure smoke test with 12 parametrized assertions: per-tag H2 presence, total H2 count, per-subsection presence count, per-section subsection order (103 lines)

## Decisions Made
- **Alphabetical rule_id ordering within 'Fails when':** Keeps bullet order deterministic so doc diffs reflect actual content changes rather than re-shuffling. Applied across all 6 assertion sections.
- **HTML comment dividers over horizontal rules:** `<!-- divider -->` markers between assertion H2 sections stay invisible in rendered markdown, keeping visual flow clean while marking logical boundaries in source.
- **Top-level complete example lists all 6 assertions:** Gives readers the full wrapping contract (version/phase/assert) at first glance, ensuring they see both "omit target" (all 5 non-frontmatter assertions) and "with target" (frontmatter_valid) patterns side by side.

## Deviations from Plan

None — plan executed exactly as written.

## Issues Encountered
- **uv package linkage stale in worktree:** Initial `uv run pytest` failed with `ModuleNotFoundError: No module named 'harness_test'` despite the `.pth` file pointing to `src/`. Resolved with `uv run --refresh` which rebuilt and reinstalled the local package. Did not modify any plan artifacts — purely an environment refresh.

## User Setup Required

None — no external service configuration required.

## Next Phase Readiness
- DOC-01 requirement satisfied; Phase 6 wizard can now load `docs/assertions.md` verbatim into its system prompt
- Structure invariants are enforced by `tests/test_docs_assertions_structure.py` — any future drift in assertion count or H3 subsection structure will fail CI
- Plan 05-02 (schema docs) is independent of this plan and can proceed in parallel

## Self-Check: PASSED

**Files verified:**
- FOUND: docs/assertions.md
- FOUND: tests/test_docs_assertions_structure.py

**Commits verified:**
- FOUND: 4c01f4c (Task 1: docs/assertions.md)
- FOUND: 01adc6b (Task 2: structure test)

---
*Phase: 05-documentation*
*Completed: 2026-04-05*
