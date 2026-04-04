---
phase: 04-static-execution-bridge-cli
verified: 2026-04-04T00:00:00Z
status: passed
score: 4/4 success criteria verified
re_verification: false
---

# Phase 4: Static Execution Bridge & CLI Verification Report

**Phase Goal:** Users can run `harness-test run static` with v2 JSON specs and see per-test pass/fail results, and export JSON Schema for IDE support
**Verified:** 2026-04-04
**Status:** passed
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths (from ROADMAP.md Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | All 6 static assertions execute correct v1 validators via the assertion registry | VERIFIED | `ASSERTION_REGISTRY` in `registry.py` maps all 6 names to `AssertionSpec` with correct `component_types` and `rule_ids`; `test_registry_has_all_six_assertion_names` + `test_registry_entries_are_frozen` parametrized tests pass; live spot-check confirms all 6 keys present |
| 2 | User can filter assertions by component type using `target` field and only matching components are validated | VERIFIED | `ImportsResolveAssertion` (and all 5 others) carry `@field_validator("target")` that rejects empty list and invalid component types; `executor.py` computes `effective_types = reg.component_types & frozenset(assertion.target)` when target is set; `test_target_filters_out_non_matching_component_types` passes |
| 3 | `harness-test run static` with a v2 JSON spec displays per-test-case pass/fail results | VERIFIED | `cli.py::run()` partitions `.json` specs → `run_static_spec` → `render_static_results`; `test_run_static_with_only_v2_json_spec` and `test_run_static_with_mixed_specs_shows_both_sections` pass; "Legacy validation" / "Static specs" two-section output confirmed |
| 4 | `harness-test schema` outputs the v2 JSON Schema to stdout | VERIFIED | `cli.py::schema()` calls `TestSpecV2.model_json_schema(mode='validation')` and `print(json.dumps(…, indent=2))`; registered in `main.py` via `app.command()(schema)`; `test_schema_output_is_valid_json` + `test_schema_contains_all_six_assertion_defs` pass |

**Score:** 4/4 truths verified

---

### Required Artifacts

| Artifact | Min Lines | Actual Lines | Key Content | Status |
|----------|-----------|--------------|-------------|--------|
| `src/harness_test/runner_v2/registry.py` | 50 | 82 | `ASSERTION_REGISTRY`, `AssertionSpec` frozen dataclass, stdlib-only imports | VERIFIED |
| `src/harness_test/runner_v2/__init__.py` | — | 51 | Exports `ASSERTION_REGISTRY`, lazy-loads executor/display symbols to break circular import | VERIFIED |
| `src/harness_test/runner_v2/executor.py` | 80 | 102 | `run_static_spec`, `StaticAssertionResult`, `StaticRunResult` | VERIFIED |
| `src/harness_test/runner_v2/display.py` | 40 | 102 | `render_static_results` with table + FAIL detail rows + verbose mode | VERIFIED |
| `src/harness_test/validator/__init__.py` | — | 100 | `run_rules_filtered` helper added alongside `validate_all` | VERIFIED |
| `src/harness_test/models/test_spec_v2.py` | — | 239 | All 6 assertion classes with `@field_validator("target")`, `TestSpecV2`, `DISCRIMINATOR_TAGS` | VERIFIED |
| `src/harness_test/cli.py` | — | 474 | `schema()` command, v2 dispatch in `run()`, `render_static_results` call | VERIFIED |
| `src/harness_test/main.py` | — | 19 | `app.command()(schema)` registered | VERIFIED |
| `tests/test_runner_v2/test_registry.py` | 60 | 134 | `test_every_emitted_rule_id`, `test_registry_entries_are_frozen` parametrized | VERIFIED |
| `tests/test_runner_v2/test_executor.py` | 100 | 287 | Full executor behaviour tests | VERIFIED |
| `tests/test_runner_v2/test_display.py` | 40 | 288 | Render output tests | VERIFIED |
| `tests/test_validator/test_run_rules_filtered.py` | 40 | 113 | Filtering behaviour tests | VERIFIED |
| `tests/test_cli_schema.py` | 40 | 94 | Schema command tests incl. valid JSON, 6 defs, no args | VERIFIED |
| `tests/test_cli_run_static_v2.py` | 80 | 245 | Mixed spec dispatch, exit codes, error paths | VERIFIED |

---

### Key Link Verification

| From | To | Via | Status | Detail |
|------|----|-----|--------|--------|
| `models/test_spec_v2.py` | `runner_v2/registry.py` | `from harness_test.runner_v2.registry import ASSERTION_REGISTRY` | WIRED | Line 16 imports ASSERTION_REGISTRY for target `field_validator` |
| `runner_v2/registry.py` | stdlib only | `from dataclasses import` | WIRED | Line 18; no harness_test imports, preventing circular import (Pitfall 6) |
| `validator/__init__.py` | `get_all_rules` | `get_all_rules()` call in `run_rules_filtered` | WIRED | Line 89 calls `get_all_rules()` from `validator.rules` |
| `runner_v2/executor.py` | `runner_v2/registry.py` | `ASSERTION_REGISTRY[assertion.type]` | WIRED | Line 70; registry lookup drives per-assertion execution |
| `runner_v2/executor.py` | `validator` | `run_rules_filtered(...)` | WIRED | Lines 80-85; calls the filtered execution helper |
| `cli.py` | `runner_v2` | `from harness_test.runner_v2 import render_static_results, run_static_spec` | WIRED | Line 21 |
| `cli.py` | `spec_loader.py` | `discover_test_specs` + `load_test_spec` | WIRED | Lines 24, 190, 194; `.json` suffix check on line 192 partitions v2 specs |
| `cli.py` | `models/test_spec_v2.py` | `isinstance(spec, TestSpecV2)` | WIRED | Line 195 |
| `main.py` | `cli.py` | `app.command()(schema)` | WIRED | Line 16; schema imported from `harness_test.cli` |

---

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `runner_v2/display.py::render_static_results` | `run_results: list[StaticRunResult]` | `run_static_spec()` → `run_rules_filtered()` → real validator `check()` calls on scanned components | Yes — findings come from v1 validators operating on filesystem components | FLOWING |
| `cli.py::run()` static section | `static_run_results` | `run_static_spec(spec, path, components, project_dir)` after `scan_project()` | Yes — components from real filesystem scan, specs from real `.json` files | FLOWING |
| `cli.py::schema()` | `schema_dict` | `TestSpecV2.model_json_schema(mode="validation")` | Yes — Pydantic generates real JSON Schema from model class definitions | FLOWING |

---

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Registry has all 6 assertions | `python -c "from harness_test.runner_v2.registry import ASSERTION_REGISTRY; print(sorted(ASSERTION_REGISTRY.keys()))"` | `['events_recognized', 'frontmatter_valid', 'imports_resolve', 'no_duplicate_rules', 'scripts_executable', 'scripts_exist']` | PASS |
| Schema is valid JSON with 6 assertion defs | `python -c "from harness_test.models.test_spec_v2 import TestSpecV2; import json; s=TestSpecV2.model_json_schema(mode='validation'); print(list(s.get('$defs',{}).keys()))"` | `['EventsRecognizedAssertion', 'FrontmatterValidAssertion', 'ImportsResolveAssertion', 'NoDuplicateRulesAssertion', 'ScriptsExecutableAssertion', 'ScriptsExistAssertion']` | PASS |
| target=[] rejected with ValueError | Live Python import + instantiation attempt | `PASS: empty target rejected: 1 validation error … target must not be empty` | PASS |
| target=['hook'] rejected on imports_resolve | Live Python import + instantiation attempt | `PASS: invalid type rejected: 1 validation error … target values ['hook'] not valid` | PASS |
| target=None accepted | Live Python import + instantiation | `PASS: target=None accepted, value = None` | PASS |
| Phase 4 test suite (61 tests) | `PYTHONPATH=src uv run pytest tests/test_runner_v2/ tests/test_cli_schema.py tests/test_cli_run_static_v2.py tests/test_validator/test_run_rules_filtered.py` | `61 passed, 1 warning in 0.27s` | PASS |
| Full suite (350 tests, no regressions) | `PYTHONPATH=src uv run pytest tests/ -q --tb=no` | `350 passed, 9 warnings in 0.58s` | PASS |

---

### Requirements Coverage

| Requirement | Source Plan(s) | Description | Status | Evidence |
|-------------|----------------|-------------|--------|----------|
| BRG-01 | 04-01-PLAN, 04-02-PLAN, 04-03-PLAN | 6 static assertions execute corresponding v1 validators via registry | SATISFIED | `ASSERTION_REGISTRY` wires all 6 assertion names to `AssertionSpec`; `executor.py` looks up registry per assertion; `run_rules_filtered` dispatches to v1 validators; `test_every_emitted_rule_id_is_mapped_or_whitelisted` passes |
| BRG-02 | 04-01-PLAN, 04-02-PLAN, 04-03-PLAN | User can filter assertions by component type via `target` field | SATISFIED | All 6 assertion classes have `@field_validator("target")` rejecting empty list and out-of-registry types; executor computes `effective_types` intersection; `test_target_filters_out_non_matching_component_types` passes |
| CLI-01 | 04-02-PLAN, 04-03-PLAN | `harness-test run static` executes JSON v2 specs and displays per-test-case pass/fail | SATISFIED | `cli.py::run()` discovers `.json` specs, dispatches via `run_static_spec`, renders with `render_static_results`; all `test_cli_run_static_v2.py` tests pass |
| CLI-02 | 04-03-PLAN | `harness-test schema` exports v2 models JSON Schema to stdout | SATISFIED | `schema()` in `cli.py` calls `TestSpecV2.model_json_schema(mode="validation")` and `print(json.dumps(…))`; registered in `main.py`; all `test_cli_schema.py` tests pass |

No orphaned requirements: REQUIREMENTS.md traceability table maps all 4 phase 4 requirements (BRG-01, BRG-02, CLI-01, CLI-02) to Phase 4 with status "Complete", and all 4 appear in plan frontmatter.

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `src/harness_test/cli.py` | 158 | `"Layer 'statistical' is not yet implemented (v2)."` | Info | Expected — statistical layer is explicitly out-of-scope for v2.0 per REQUIREMENTS.md and ROADMAP.md |

No blockers or warnings. The one "not implemented" string is an intentional guard for a future layer, not a Phase 4 deliverable.

---

### Human Verification Required

None. All observable truths are fully verifiable programmatically for this phase.

---

### Gaps Summary

No gaps. All four success criteria are verified by:

1. Direct source inspection confirming ASSERTION_REGISTRY maps all 6 assertions to correct component_types and rule_ids, with every v1 validator rule_id covered
2. Direct source inspection confirming all 6 assertion classes carry working `@field_validator("target")` rejecting empty lists and out-of-registry types
3. Direct source inspection confirming `cli.py::run()` partitions `.json` v2 specs through `run_static_spec` and `render_static_results`
4. Direct source inspection confirming `cli.py::schema()` is implemented and registered in `main.py`
5. Behavioral spot-checks confirming live import/execution produces correct results
6. Full test suite: 61 phase 4 tests pass, 350 total tests pass (no regressions)

---

_Verified: 2026-04-04_
_Verifier: Claude (gsd-verifier)_
