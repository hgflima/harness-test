---
phase: 04-static-execution-bridge-cli
plan: 01
subsystem: testing

tags: [python, pydantic, dataclass, frozen, registry, validator, field-validator, tdd]

# Dependency graph
requires:
  - phase: 03-dsl-v2-models-spec-loading
    provides: "TestSpecV2 models with 6 static assertion classes + target field + format_v2_errors formatter"
provides:
  - "ASSERTION_REGISTRY mapping 6 v2 assertion names to validator rule_ids (BRG-01)"
  - "AssertionSpec frozen dataclass (stdlib-only, no harness_test imports)"
  - "run_rules_filtered helper for per-assertion filtered rule execution (D-08)"
  - "target field_validator on every v2 assertion class enforcing BRG-02"
  - "Audit test (D-03) freezing every validator rule_id literal against the registry"
affects: [04-02-static-executor, 04-03-cli-schema, 05-documentation]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Registry pattern as single source of truth for assertion->rule_id mapping"
    - "@dataclass(frozen=True, slots=True) for runtime-immutable registry entries"
    - "Pydantic @field_validator(mode='after') with classmethod accessing model_fields['type'].default"
    - "Static-analysis audit test scanning validator/*.py for rule_id literals"
    - "Stdlib-only modules at the base of import graphs to avoid circular deps"

key-files:
  created:
    - "src/harness_test/runner_v2/__init__.py"
    - "src/harness_test/runner_v2/registry.py"
    - "tests/test_runner_v2/__init__.py"
    - "tests/test_runner_v2/test_registry.py"
    - "tests/test_validator/test_run_rules_filtered.py"
  modified:
    - "src/harness_test/validator/__init__.py"
    - "src/harness_test/models/test_spec_v2.py"
    - "tests/test_spec_v2_models.py"

key-decisions:
  - "Option-B registry: drop never-emitted class-level rule_ids (skill-frontmatter, subagent-config, hook-validity, cross-references, claude-md-structure), add parse-error safety mappings"
  - "Parse-error rule_ids mapped to the assertions they would block (claude-md-parse-error → no_duplicate_rules; hook-parse-error → scripts_exist + events_recognized)"
  - "Registry uses stdlib-only imports (dataclass) to stay at base of import graph — test_spec_v2.py imports registry, not vice versa"
  - "target field_validator duplicates 6 times across classes (no shared base) — keeps each class self-contained per plan guidance"
  - "cls.model_fields['type'].default returns the Literal discriminator tag for registry lookup"
  - "_WHITELIST_UNMAPPED tracks claude-md-empty (INFO severity, not a v2 failure)"

patterns-established:
  - "Registry lives in base package with no project imports; models import registry, not vice versa"
  - "TDD cycle: RED tests first, GREEN implementation, verified via uv run pytest"
  - "Audit tests that scan source code statically catch drift between layers at test time"

requirements-completed: [BRG-01, BRG-02]

# Metrics
duration: 6min
completed: 2026-04-04
---

# Phase 4 Plan 1: Registry + Target Validation Foundation Summary

**Registry mapping 6 static assertions to validator rule_ids with audit test, run_rules_filtered helper, and per-assertion target field validators wired through ASSERTION_REGISTRY**

## Performance

- **Duration:** 6 min
- **Started:** 2026-04-04T23:13:53Z
- **Completed:** 2026-04-04T23:19:30Z
- **Tasks:** 3
- **Files modified:** 8 (5 created, 3 modified)

## Accomplishments

- Built the foundation bridge layer: v2 assertion names now have explicit, auditable connections to v1 validator rule_ids via ASSERTION_REGISTRY
- Audit test freezes every `rule_id=` literal from `validator/*.py` — any new validator rule that forgets to register fails loudly (addresses STATE.md concern "mismatch causes silent false passes")
- Extracted `run_rules_filtered(components, rule_id_filter, component_type_filter, project_root)` from `validate_all()` loop without touching validate_all's behavior — enables per-assertion execution in Plan 04-02
- Every v2 assertion class now rejects `target=[]` and `target` values outside its registry component_types set at `model_validate` time, with clear error messages naming both the invalid value and the allowed set
- Error flows through Phase 3's `format_v2_errors` unchanged (discriminator tag stripped per existing `format_loc` logic)

## Task Commits

Each task was committed atomically (TDD RED+GREEN combined per task):

1. **Task 1: runner_v2 registry with AssertionSpec + audit tests** - `3259409` (feat)
2. **Task 2: run_rules_filtered helper in validator** - `c46ec8f` (feat)
3. **Task 3: target field_validator on all 6 v2 assertion classes** - `5e773b3` (feat)

## Files Created/Modified

**Created:**
- `src/harness_test/runner_v2/__init__.py` — package init re-exporting ASSERTION_REGISTRY and AssertionSpec
- `src/harness_test/runner_v2/registry.py` — frozen AssertionSpec dataclass + ASSERTION_REGISTRY dict (stdlib-only, zero harness_test imports)
- `tests/test_runner_v2/__init__.py` — pytest package marker
- `tests/test_runner_v2/test_registry.py` — 10 tests: registry shape, freeze, audit, parametrized entry assertions
- `tests/test_validator/test_run_rules_filtered.py` — 6 tests: filter semantics + validate_all regression

**Modified:**
- `src/harness_test/validator/__init__.py` — appended `run_rules_filtered()` after `validate_all()`, added to `__all__` alphabetically; validate_all body byte-for-byte unchanged
- `src/harness_test/models/test_spec_v2.py` — added `field_validator` import, ASSERTION_REGISTRY import, `@field_validator("target", mode="after")` method on all 6 assertion classes
- `tests/test_spec_v2_models.py` — appended 19 new target-validation tests; fixed 1 pre-existing test using bogus plural component_type literals

## Decisions Made

- **Option-B registry (drops class-level sentinel rule_ids):** Plan 04-RESEARCH audited each validator and found each class has a declarative `rule_id` attribute (`claude-md-structure`, `hook-validity`, etc.) that is never actually emitted in Finding objects. Only the concrete emission-site rule_ids are mapped. This keeps the registry honest about what runtime signal exists.
- **Parse-error rule_ids get dual mapping:** `claude-md-parse-error` mapped to `no_duplicate_rules` (parse failure blocks duplicate detection); `hook-parse-error` mapped to both `scripts_exist` and `events_recognized` (parse failure blocks every downstream check). A malformed file must fail loudly rather than silently pass.
- **Registry is stdlib-only:** `registry.py` only imports from `dataclasses`. This prevents the circular dependency that would otherwise form when `models/test_spec_v2.py` imports `ASSERTION_REGISTRY` for target field validation (Plan's Pitfall 6).
- **No shared base for field_validator:** The 12-line validator is duplicated across 6 classes (72 lines total) rather than inherited from a base class. Each class stays self-contained and the `cls.model_fields["type"].default` call works naturally per subclass.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed Phase 3 test using invalid component_type literals**
- **Found during:** Task 3 (target field_validator on all 6 classes)
- **Issue:** `tests/test_spec_v2_models.py::test_assertion_accepts_optional_target_list` used `target=["hooks"]` and `target=["hooks", "subagents"]` — plural forms that were never valid `component_type` values. The test passed in Phase 3 because no validator enforced `target` values. Now that Task 3's field_validator enforces the registry, those bogus values correctly raise ValidationError.
- **Fix:** Updated the test to use singular `component_type` literals matching `component.py` — `target=["claude_md"]` for `imports_resolve` and `target=["skill", "subagent"]` for `frontmatter_valid`.
- **Files modified:** `tests/test_spec_v2_models.py`
- **Verification:** `uv run pytest tests/test_spec_v2_models.py` → 35 passed
- **Committed in:** `5e773b3` (Task 3 commit)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug fix in pre-existing test)
**Impact on plan:** Minimal. The fix brings a Phase 3 test in line with the correct component_type vocabulary now enforced at the model layer. No scope creep.

## Issues Encountered

- **Editable install repeatedly lost between `uv run` invocations:** `uv pip install -e .` needed to be re-run several times during execution. Resolved by using `uv pip install -e . --force-reinstall --no-deps` before test runs. Does not affect shipped code — environment-level quirk only.

## Deferred Issues

None from this plan's own scope. One pre-existing out-of-scope lint finding was logged to `deferred-items.md`:
- `tests/test_validator/test_hooks.py:3` has unused `import os` (F401) — pre-existing, unrelated to Plan 04-01.

## Next Phase Readiness

- **Ready for Plan 04-02 (Static Executor):** `ASSERTION_REGISTRY` and `run_rules_filtered` are the exact primitives needed for `run_static_spec()` — look up AssertionSpec, intersect with target, filter components, call `run_rules_filtered`.
- **Ready for Plan 04-03 (CLI + schema):** `TestSpecV2.model_json_schema(mode='validation')` now includes the target field descriptions and all 6 discriminated assertion classes — `harness-test schema` can emit it unchanged.
- **No blockers for downstream plans.**

## Self-Check: PASSED

Verified files exist:
- FOUND: src/harness_test/runner_v2/__init__.py
- FOUND: src/harness_test/runner_v2/registry.py
- FOUND: src/harness_test/validator/__init__.py (modified)
- FOUND: src/harness_test/models/test_spec_v2.py (modified)
- FOUND: tests/test_runner_v2/__init__.py
- FOUND: tests/test_runner_v2/test_registry.py
- FOUND: tests/test_validator/test_run_rules_filtered.py
- FOUND: tests/test_spec_v2_models.py (modified)

Verified commits:
- FOUND: 3259409 (Task 1)
- FOUND: c46ec8f (Task 2)
- FOUND: 5e773b3 (Task 3)

Verified tests:
- 305 tests passing (270 baseline + 10 Task 1 + 6 Task 2 + 19 Task 3)
- 0 ruff errors in Plan 04-01 files
- 0 pyright errors in Plan 04-01 files

---
*Phase: 04-static-execution-bridge-cli*
*Completed: 2026-04-04*
