# Architecture Research

**Domain:** DSL v2 Static Phase integration with existing harness-test architecture
**Researched:** 2026-04-04
**Confidence:** HIGH

## System Overview

### Current v1 Architecture (reference)

```
CLI (cli.py / main.py)
    |
    +--> init:     scan_project() -> detect_auth() -> write_config()
    +--> run:      load_config() -> scan_project() -> validate_all() -> Rich table
    |              load_config() -> load_all_specs() -> run_tests() -> Rich Live
    +--> report:   load_results() -> render_report() -> Rich tables / JSON
```

### v2 Architecture (NEW and MODIFIED components highlighted)

```
CLI (cli.py / main.py)                                      [MODIFIED]
    |
    +--> init / report:  unchanged
    |
    +--> run static:     load_config()
    |    |               -> scan_project()
    |    |               -> load_specs()                     [MODIFIED - dual format]
    |    |               -> phase_router                     [NEW logic in cli.py]
    |    |                  +-> v2 static specs present?
    |    |                  |   YES -> run_static_suite()     [NEW]
    |    |                  |          maps assertions to validators
    |    |                  |          filters ValidationResult
    |    |                  |   NO  -> validate_all()         [EXISTING, unchanged]
    |    |               -> merge & render results
    |    |               -> Rich table
    |
    +--> run behavioral: load_config() -> load_specs()       [MODIFIED return type]
    |                    -> run_tests()                       [EXISTING, unchanged]
    |
    +--> generate:       Agent SDK wizard                    [NEW command]
    |                    -> read harness file
    |                    -> prompt with docs context
    |                    -> validate & write JSON spec
    |
    spec_loader.py                                           [MODIFIED]
    |   load_test_spec() detects format by extension
    |   load_json_spec() parses JSON, validates via Pydantic
    |   discover_test_specs() adds *.json glob
    |
    models/
    |   test_spec_v2.py                                      [NEW]
    |   |   TestSuiteV2, TestCaseV2, StaticAssertion union
    |   |   ConfigDict(extra="forbid") for tight validation
    |   test_spec.py                                         [EXISTING, untouched]
    |
    validator/                                                [EXISTING, untouched]
    |   All validators reused by dsl_static runner
    |   via existing validate_all() orchestrator
    |
    runner/
    |   dsl_static.py                                        [NEW]
    |   |   Maps v2 assertion names to validator rule_ids
    |   |   Calls validate_all() once, filters per test case
    |   |   Returns ValidationResult (same model as v1 path)
    |
    generator/                                               [NEW package]
    |   wizard.py     Agent SDK conversation for spec creation
    |   templates.py  Prompt templates with assertion reference
```

## Component Responsibilities

| Component | Status | Responsibility |
|-----------|--------|----------------|
| `models/test_spec_v2.py` | **NEW** | Pydantic models for DSL v2 JSON: `TestSuiteV2`, `TestCaseV2`, `StaticAssertion` discriminated union. Strict `extra="forbid"` on all models. |
| `spec_loader.py` | **MODIFIED** | Detect format by file extension (.json vs .yaml/.yml), route to appropriate parser. Add `load_json_spec()`. Update `discover_test_specs()` to include `*.json`. |
| `runner/dsl_static.py` | **NEW** | Bridge layer: maps declarative assertion names to validator rule_ids, runs `validate_all()` once per suite, filters findings per test case. Returns `ValidationResult`. |
| `cli.py` | **MODIFIED** | Add `generate` command. Add routing in `run` command: detect v2 static specs, route through `dsl_static.py`. |
| `main.py` | **MODIFIED** | Register `generate` command on Typer app. |
| `generator/__init__.py` | **NEW** | `generate_spec()` orchestrator. |
| `generator/wizard.py` | **NEW** | Agent SDK conversational loop for interactive spec generation. |
| `generator/templates.py` | **NEW** | Prompt templates embedding assertion reference docs. |
| `validator/*` | **UNCHANGED** | All 5 validators and `validate_all()` remain as-is. Called by `dsl_static.py`. |
| `scanner/*` | **UNCHANGED** | All 6 scanners and `scan_project()` remain as-is. |
| `models/test_spec.py` | **UNCHANGED** | v1 YAML models preserved for backward compatibility. |
| `models/validation.py` | **UNCHANGED** | `ValidationResult` and `Finding` used as output by both paths. |
| `models/results.py` | **UNCHANGED** | Behavioral test result models unaffected. |
| `reporter/*` | **UNCHANGED** | Renders `ValidationResult` regardless of source. |

## Recommended Project Structure Changes

```
src/harness_test/
  cli.py              # [MODIFIED] add generate command + v2 phase routing
  main.py             # [MODIFIED] register generate command
  spec_loader.py      # [MODIFIED] dual-format loading (YAML + JSON)

  models/
    test_spec.py      # [UNCHANGED] v1 YAML spec models
    test_spec_v2.py   # [NEW] v2 JSON spec models, strict validation
    component.py      # [UNCHANGED]
    config.py         # [UNCHANGED]
    results.py        # [UNCHANGED]
    validation.py     # [UNCHANGED]

  scanner/            # [UNCHANGED] all 6 scanners
  validator/          # [UNCHANGED] all 5 validators + rules registry
  reporter/           # [UNCHANGED]

  runner/
    __init__.py       # [UNCHANGED] run_tests() for behavioral
    executor.py       # [UNCHANGED]
    assertions.py     # [UNCHANGED]
    collector.py      # [UNCHANGED]
    dsl_static.py     # [NEW] v2 static assertion executor / bridge

  generator/          # [NEW package]
    __init__.py       # generate_spec() orchestrator
    wizard.py         # Agent SDK conversation loop
    templates.py      # Prompt templates (assertion reference, examples)
```

### Structure Rationale

- **`models/test_spec_v2.py` separate from `test_spec.py`:** v1 and v2 have fundamentally different field semantics: `layer` vs `phase`, `assertions` (behavioral objects with `type` discriminator) vs `assert` (declarative check names). v1 assertions carry data (`value`, `pattern`, `tool`); v2 static assertions are bare keywords. Merging would create a confusing conditional union that validates nothing well.

- **`runner/dsl_static.py` inside `runner/`, not `validator/`:** This module interprets test specs and invokes validators -- it is an executor of spec-driven instructions, not a validation rule itself. Validators follow the `ValidationRule` protocol (component in, findings out). The DSL static runner follows a different contract (test case in, filtered validation result out). Keeping them separate preserves the clean component-driven vs spec-driven separation.

- **`generator/` as new top-level package:** The generate wizard has no dependency on the runner or validator -- it creates specs, not executes them. It uses Agent SDK differently (conversational, not assertion-based). Its only shared dependency is `models/test_spec_v2.py` for output validation. A separate package prevents responsibility creep.

## Architectural Patterns

### Pattern 1: Format-Detecting Spec Loader

**What:** `spec_loader.py` detects file format by extension, routes to the correct parser. JSON files produce `TestSuiteV2`, YAML files produce `TestSuite` (v1).
**When to use:** Every `load_test_spec()` call.
**Trade-offs:** Extension-based dispatch is unambiguous and requires zero content inspection. The alternative (parse-then-detect by `version` field) adds complexity without benefit since the project enforces `.json` for v2 and `.yaml`/`.yml` for v1.

```python
# spec_loader.py -- key changes
import json as json_lib
from harness_test.models.test_spec_v2 import TestSuiteV2

def load_test_spec(spec_path: Path) -> TestSuite | TestSuiteV2:
    """Load a test spec, detecting format by extension."""
    if spec_path.suffix == ".json":
        return load_json_spec(spec_path)
    return _load_yaml_spec(spec_path)  # existing logic, renamed

def load_json_spec(spec_path: Path) -> TestSuiteV2:
    """Load and validate a JSON test spec with strict schema."""
    with open(spec_path, encoding="utf-8") as f:
        raw_data = json_lib.load(f)
    try:
        return TestSuiteV2.model_validate(raw_data)
    except ValidationError as e:
        raise ValueError(
            f"Invalid JSON spec at {spec_path}:\n{_format_validation_errors(e)}"
        ) from e

def discover_test_specs(project_root: Path) -> list[Path]:
    """Discover test spec files (.yaml, .yml, .json)."""
    tests_dir = project_root / ".harness-test" / "tests"
    if not tests_dir.is_dir():
        return []
    files = (
        list(tests_dir.glob("*.yaml"))
        + list(tests_dir.glob("*.yml"))
        + list(tests_dir.glob("*.json"))
    )
    return sorted(files)
```

### Pattern 2: Assertion-to-Validator Bridge

**What:** `dsl_static.py` maps declarative assertion names from v2 specs to existing validator `rule_id` values. It calls `validate_all()` once per suite, then filters findings per test case based on declared assertions and optional `target` field.
**When to use:** When a v2 spec with `phase: "static"` tests are executed.
**Trade-offs:** Reuses all validator logic without modification. The cost is an explicit mapping dictionary, but this is far preferable to duplicating validation logic or modifying validators to understand DSL concepts.

```python
# runner/dsl_static.py
from harness_test.models.test_spec_v2 import TestCaseV2, TestSuiteV2
from harness_test.models.validation import Finding, ValidationResult
from harness_test.validator import validate_all

# Maps DSL v2 assertion type names to validator rule_ids
ASSERTION_RULE_MAP: dict[str, list[str]] = {
    "imports_resolve": ["references-broken-imports"],
    "no_duplicate_rules": ["claude-md-duplicate-rules"],
    "frontmatter_valid": ["skills-frontmatter"],
    "scripts_exist": ["hooks-script-exists"],
    "scripts_executable": ["hooks-script-executable"],
    "events_recognized": ["hooks-event-recognized"],
}

def run_static_suite(
    suite: TestSuiteV2,
    components: list[HarnessComponent],
    project_root: Path,
) -> list[tuple[TestCaseV2, ValidationResult]]:
    """Run all static tests in a v2 suite.

    Validates once, filters per test case. Returns paired results
    so the CLI can report per-test pass/fail.
    """
    full_result = validate_all(components, project_root)
    results = []

    for test in suite.tests:
        if test.phase != "static":
            continue

        # Collect rule_ids relevant to this test's assertions
        relevant_rule_ids: set[str] = set()
        for assertion in test.assertions:
            relevant_rule_ids.update(
                ASSERTION_RULE_MAP.get(assertion.type, [])
            )

        # Filter findings
        filtered = [
            f for f in full_result.findings
            if f.rule_id in relevant_rule_ids
            and (test.target is None or f.component_type == test.target)
        ]

        test_result = ValidationResult(
            findings=filtered,
            components_checked=full_result.components_checked,
            timestamp=full_result.timestamp,
        )
        results.append((test, test_result))

    return results
```

### Pattern 3: Strict Pydantic Models (extra="forbid")

**What:** All v2 models use `ConfigDict(extra="forbid")` to reject unknown fields. This is the "tight validation" requirement -- typos and unsupported fields produce clear Pydantic errors at parse time, not silent failures at runtime.
**When to use:** Every v2 model class.
**Trade-offs:** Strict mode means future field additions are breaking changes that require explicit version handling. This is the correct trade-off for a testing DSL where silently ignored fields cause false confidence.

```python
# models/test_spec_v2.py
from pydantic import BaseModel, ConfigDict, Field
from typing import Annotated, Literal

class TestConfigV2(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timeout: int = 60
    model: str | None = None

class TestSuiteV2(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    version: Literal["2.0"]
    harness: str
    name: str
    description: str = ""
    config: TestConfigV2 = TestConfigV2()
    tests: list["TestCaseV2"]

class TestCaseV2(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    name: str
    phase: Literal["static"]  # only static for v2.0 milestone
    target: str | None = None
    assertions: list["StaticAssertion"] = Field(alias="assert")
```

### Pattern 4: `assert` Field via Pydantic Alias

**What:** The DSL v2 design uses `assert:` as the field name (matching the design doc). Since `assert` is a Python reserved word, the Pydantic model uses `assertions` as the Python attribute with `Field(alias="assert")` for JSON deserialization. `populate_by_name=True` allows both.
**When to use:** `TestCaseV2.assertions` field.
**Trade-offs:** Standard Pydantic pattern. The only risk is forgetting `populate_by_name=True` in `model_config`, which would break programmatic construction via `assertions=`.

### Pattern 5: Discriminated Union for Static Assertions

**What:** Static assertions use the same discriminated union pattern as v1 behavioral assertions and `HarnessComponent`. Each assertion type is a separate Pydantic model with a `Literal` type field. The union uses `Field(discriminator="type")`.
**When to use:** Parsing the `assert` array in v2 test specs.
**Trade-offs:** Consistent with existing codebase patterns. Each assertion type can have its own optional fields (e.g., if `frontmatter_valid` later needs a `strict: bool` option). The string-only assertion types from the DSL design doc map to models with only a `type` field.

```python
# models/test_spec_v2.py -- assertion types

class ImportsResolveAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["imports_resolve"] = "imports_resolve"

class NoDuplicateRulesAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["no_duplicate_rules"] = "no_duplicate_rules"

class FrontmatterValidAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["frontmatter_valid"] = "frontmatter_valid"

class ScriptsExistAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["scripts_exist"] = "scripts_exist"

class ScriptsExecutableAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["scripts_executable"] = "scripts_executable"

class EventsRecognizedAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["events_recognized"] = "events_recognized"

StaticAssertion = Annotated[
    ImportsResolveAssertion
    | NoDuplicateRulesAssertion
    | FrontmatterValidAssertion
    | ScriptsExistAssertion
    | ScriptsExecutableAssertion
    | EventsRecognizedAssertion,
    Field(discriminator="type"),
]
```

## Data Flow

### v2 Static Test Execution Flow

```
harness-test run static
    |
    v
load_config(project_dir)
    |
    v
scan_project(project_dir) --> list[HarnessComponent]
    |
    v
discover_test_specs(project_dir) --> list[Path]  (*.yaml, *.yml, *.json)
    |
    v
For each spec path:
    |
    +-- .yaml/.yml --> load_yaml_spec() --> TestSuite (v1)
    |   |
    |   +-- has static tests? --> validate_all(components)
    |   |                          --> ValidationResult (unfiltered, full run)
    |   |
    |   +-- has behavioral tests? --> (skip in static mode)
    |
    +-- .json --> load_json_spec() --> TestSuiteV2
        |
        +-- run_static_suite(suite, components, project_root)
            |
            +-- validate_all(components)  [called once, cached per suite]
            |
            +-- For each test with phase=="static":
                |
                +-- Filter findings by ASSERTION_RULE_MAP
                +-- Filter by target component_type (if set)
                |
                +-- (test_case, ValidationResult) pair
    |
    v
Collect all results (v1 ValidationResult + v2 per-test ValidationResults)
    |
    v
Render: per-test pass/fail (no error findings = pass)
    |
    v
render_validation_table() for v1 / new per-test table for v2
    OR
JSON output via model_dump_json()
```

### Generate Wizard Flow

```
harness-test generate <harness-file>
    |
    v
Read harness file (CLAUDE.md, .claude/settings.json, skill file, etc.)
    |
    v
Detect component type --> determines applicable assertions
    |
    v
Build prompt context:
    - Harness file content
    - Applicable assertion types (from StaticAssertion union)
    - Example JSON specs for this component type
    |
    v
Agent SDK session (conversational):
    - Present what was found in the harness file
    - Suggest test cases with relevant assertions
    - Iterate based on user feedback (if interactive)
    |
    v
Validate generated JSON via TestSuiteV2.model_validate()
    |
    +-- Validation passes --> write .harness-test/tests/<name>.json
    |
    +-- Validation fails --> feed errors back to Agent SDK (retry, max 3)
```

### Key Data Flows

1. **Dual-format spec loading:** `discover_test_specs()` returns all paths. `load_test_spec()` dispatches by extension. Return type is `TestSuite | TestSuiteV2`. The CLI checks `isinstance()` or the `version` field to route execution. Both v1 YAML and v2 JSON specs can coexist in `.harness-test/tests/`.

2. **Validator reuse without modification:** v2 static assertions do NOT bypass or replace validators. The `dsl_static.py` bridge calls `validate_all()` (the same function the v1 path uses) and filters the resulting `Finding` list by `rule_id`. Validation logic lives in exactly one place.

3. **Per-test pass/fail from filtered findings:** A v2 static test PASSES if the filtered `ValidationResult` has zero error-severity findings. It FAILS if any error findings match its declared assertions. This transforms validators (which report "all problems found") into test cases (which assert "this specific thing should be clean").

4. **Generate output validation loop:** The wizard always validates its output through `TestSuiteV2.model_validate()` before writing. If the LLM generates invalid JSON, the Pydantic error message is fed back as context for retry. This guarantees every generated spec is parseable by the loader.

## Integration Points

### Internal Boundaries

| Boundary | Direction | Communication | Notes |
|----------|-----------|---------------|-------|
| `spec_loader` --> `models/test_spec_v2` | loader calls models | `TestSuiteV2.model_validate()` | JSON parsing + strict validation in one call |
| `runner/dsl_static` --> `validator/__init__` | bridge calls orchestrator | `validate_all(components, project_root)` | Reuses existing validator pipeline as-is |
| `runner/dsl_static` --> `models/validation` | bridge returns results | Returns `ValidationResult` | Same type as v1 path -- no new result model |
| `cli.py` --> `runner/dsl_static` | CLI dispatches to bridge | `run_static_suite(suite, components, root)` | CLI routes based on spec type |
| `cli.py` --> `generator/` | CLI invokes wizard | `generate_spec(harness_path, project_dir)` | New command, new package |
| `generator/wizard` --> Agent SDK | wizard calls SDK | Conversational session (not assertion-based) | Different usage pattern than runner executor |
| `generator/wizard` --> `models/test_spec_v2` | wizard validates output | `TestSuiteV2.model_validate()` | Ensures LLM output is valid before write |

### External Dependencies

| Dependency | Where Used | Notes |
|------------|-----------|-------|
| `json` (stdlib) | `spec_loader.py`, `generator/` | Standard `json.load()` / `json.dump()`. No new package needed. |
| Claude Agent SDK | `generator/wizard.py` | Already a project dependency. Used conversationally here, not for test execution. |
| Pydantic v2 | `models/test_spec_v2.py` | Already a project dependency. Uses `ConfigDict(extra="forbid")`, `Field(alias=...)`, `populate_by_name`. |

## Design Decisions

### Decision 1: Assertions as Shorthand Names, Not New Evaluator Logic

v2 static assertions are name tokens (`imports_resolve`, `scripts_exist`) that map to existing validator rule checks. No new evaluation logic is written.

**Rationale:** Static validation is deterministic and already fully implemented in 5 validators producing findings with unique `rule_id` values. Creating parallel evaluators would duplicate logic and create drift when validators are updated.

### Decision 2: Separate v2 Model File, Not Extended v1

`test_spec_v2.py` is a new file, not modifications to `test_spec.py`.

**Rationale:** v1 `TestCase.assertions` contains behavioral assertion objects (with `type`, `value`, `pattern`, `tool` fields). v2 `TestCaseV2.assertions` contains bare keyword assertions (just a `type` field). v1 uses `layer`, v2 uses `phase`. v1 allows `extra` fields by default, v2 forbids them. These are different enough that merging creates a model that validates nothing well.

### Decision 3: JSON Format for v2 (Not YAML v2)

v2 specs use `.json` files, not a "YAML v2" format.

**Rationale:** (1) JSON has unambiguous typing -- no YAML surprises like `yes` becoming `true`. (2) LLMs generate valid JSON more reliably than valid YAML (critical for the generate wizard). (3) `extra="forbid"` with JSON is fully predictable. (4) YAML v1 specs remain supported -- this is additive.

### Decision 4: validate_all() Called Once Per Suite, Filtered Per Test

The bridge does not call individual validator rules. It calls `validate_all()` once and filters the result list.

**Rationale:** `validate_all()` is fast (zero tokens, sub-second for typical projects). Calling individual rules would require understanding the rule registry internals and create coupling to specific validator classes. The current approach treats validators as a black box: run all, filter output.

### Decision 5: Test Pass/Fail Semantics

A v2 static test PASSES when the filtered findings contain zero errors. Warnings and info findings do not cause failure.

**Rationale:** Matches v1 behavior where `validate_all().has_errors` determines exit code. Users can tighten this per-test if needed (future: `strict: true` to fail on warnings).

## Anti-Patterns

### Anti-Pattern 1: Modifying Validators to Accept DSL Assertions

**What people do:** Add assertion-awareness to `ClaudeMdValidator`, `HooksValidator`, etc.
**Why it is wrong:** Validators follow the `ValidationRule` protocol: component in, findings out. They have no concept of test specs. Mixing concerns creates coupling between the validation layer and spec format.
**Do this instead:** Keep validators pure component validators. `dsl_static.py` is the bridge that translates between spec-driven and component-driven worlds.

### Anti-Pattern 2: Merging v1 and v2 Models

**What people do:** Add `phase` as alias for `layer`, JSON assertions alongside YAML assertions, all in one `test_spec.py`.
**Why it is wrong:** Creates a model that accepts anything (`layer` OR `phase`, behavioral assertions OR static assertions) and validates nothing meaningfully. Pydantic discriminated unions require distinct type values -- mixing v1 and v2 assertion types creates ambiguous discrimination.
**Do this instead:** Separate files. `spec_loader.py` returns a union type. CLI dispatches by `isinstance()`.

### Anti-Pattern 3: Re-implementing Validation in Assertion Evaluators

**What people do:** Create `evaluate_assertion("imports_resolve")` that reimplements import-checking from `ReferencesValidator`.
**Why it is wrong:** Duplicated logic drifts. When `ReferencesValidator` is updated (new patterns, better messages), the evaluator stays stale. Two code paths, one truth.
**Do this instead:** Bridge pattern -- call the real validator, filter the real findings.

### Anti-Pattern 4: Generate Wizard Writing Unvalidated JSON

**What people do:** Agent SDK generates JSON, wizard writes directly to disk.
**Why it is wrong:** LLM output has typos, wrong field names, invalid assertion types. User discovers errors only when running tests (bad DX).
**Do this instead:** Always `TestSuiteV2.model_validate()` before writing. Feed validation errors back to Agent SDK for correction. Max 3 retries, then surface the error to the user.

### Anti-Pattern 5: Premature Phase Generalization

**What people do:** Build a generic "phase router" that handles static, trigger, trace, conformance, and compliance in v2.0.
**Why it is wrong:** Only `phase: "static"` exists in this milestone. Trigger/trace/conformance/compliance have fundamentally different execution models (LLM calls, tool tracing, statistical runs, judge evaluations). A generic router built now would be speculative and wrong.
**Do this instead:** Build `dsl_static.py` for static only. When future phases are added, they get their own runner modules. The CLI routing logic is simple `if/elif` on `phase` -- no framework needed.

## Build Order (Dependency-Aware)

```
Phase 1:  models/test_spec_v2.py         [no dependencies on existing code]
              |
Phase 2:  spec_loader.py                 [depends on test_spec_v2 models]
              |
Phase 3:  runner/dsl_static.py           [depends on test_spec_v2 + validator/]
              |
Phase 4:  cli.py run routing             [depends on phases 1-3]
              |
Phase 5:  generator/ package             [depends on test_spec_v2 for output validation]
              |
Phase 6:  cli.py + main.py generate cmd  [depends on generator/]
              |
Phase 7:  Documentation                  [parallel with phases 5-6]
```

### Phase 1: Foundation Models (zero existing code changes)

**Build:** `models/test_spec_v2.py`
**Why first:** Everything depends on these types. No existing code is modified.
**Deliverable:** `TestSuiteV2`, `TestCaseV2`, `TestConfigV2`, all 6 `StaticAssertion` types, `StaticAssertion` discriminated union.
**Test:** Unit tests with valid/invalid JSON fixtures. Verify `extra="forbid"` rejects unknown fields. Verify `Field(alias="assert")` works.

### Phase 2: Spec Loading (one existing file modified)

**Build:** Update `spec_loader.py` with `load_json_spec()`, updated `discover_test_specs()`, updated `load_test_spec()` return type.
**Why second:** Spec loader is the entry point for v2 specs. Everything downstream needs loaded specs.
**Risk:** Return type change (`TestSuite` -> `TestSuite | TestSuiteV2`) affects callers. `load_all_specs()` return type also changes. The CLI and runner currently assume `list[TestSuite]`.
**Mitigation:** Use `isinstance()` checks at call sites. Type narrowing is clean in Python 3.12+.

### Phase 3: Static Execution Bridge (new file, read-only dependency on validators)

**Build:** `runner/dsl_static.py` with `ASSERTION_RULE_MAP` and `run_static_suite()`.
**Why third:** Depends on `test_spec_v2.py` models and existing `validator/` infrastructure.
**Key detail:** Must audit existing validator `rule_id` values to build accurate `ASSERTION_RULE_MAP`. The mapping must exactly match the strings in `ClaudeMdValidator.rule_id`, `HooksValidator.rule_id`, etc.

### Phase 4: CLI Integration (modifies cli.py)

**Build:** Update `run` command to detect v2 specs and route to `dsl_static.py`. Add per-test pass/fail rendering for v2 static results.
**Why fourth:** Depends on all three previous phases.
**Key detail:** The existing `run static` path (v1) must continue working unchanged for projects without v2 specs.

### Phase 5: Generate Command (independent once models exist)

**Build:** `generator/` package -- wizard, templates, orchestrator.
**Why fifth:** Only depends on `test_spec_v2.py` for output validation. Independent of phases 2-4.
**Key detail:** Agent SDK usage here is fundamentally different from the runner. The wizard creates a conversational session with context about the user's harness file and the assertion reference.

### Phase 6: Command Registration

**Build:** Register `generate` on Typer app in `main.py`, add `generate` function in `cli.py`.
**Why sixth:** Trivial wiring once `generator/` exists.

### Phase 7: Documentation

**Build:** Assertion reference, JSON spec format guide, examples, generate command guide.
**Can start in parallel with phases 5-6.**

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1-20 JSON specs | `validate_all()` per suite is fine. Validation is sub-second. |
| 20-100 JSON specs | Cache `validate_all()` across suites in the same `run` invocation (one validation pass total, filtered N times). |
| 100+ specs | Lazy validation: invert `ASSERTION_RULE_MAP` to determine which validators are needed, skip unused ones. |

### Scaling Priorities

1. **First bottleneck:** Not performance. Static validation is fast. The real bottleneck is assertion coverage -- the 6 static assertions cover common checks but users will want more. `ASSERTION_RULE_MAP` makes adding new assertions trivial: add a model to the union, add a dict entry.

2. **Second bottleneck:** Phase expansion. `phase: "trigger"` and `phase: "trace"` need actual LLM calls, not validator filtering. `dsl_static.py` deliberately does NOT generalize -- future phases get their own runner modules (`dsl_trigger.py`, `dsl_trace.py`). The architecture cleanly separates by putting static logic in a static-specific file.

## Sources

- Existing codebase at `src/harness_test/` -- all files read directly (HIGH confidence)
- DSL v2 design doc at `.harn/docs/insights/dsl-v2-all-phases.md` (HIGH confidence, project-internal)
- Project context at `.planning/PROJECT.md` (HIGH confidence, project-internal)
- Architecture docs at `agent_docs/architecture.md` (HIGH confidence, project-internal)
- Pydantic v2 `ConfigDict(extra="forbid")` -- standard documented feature (HIGH confidence)
- Pydantic v2 `Field(alias=...)` with `populate_by_name=True` -- standard documented feature (HIGH confidence)
- Pydantic v2 discriminated unions via `Field(discriminator=...)` -- already used in `test_spec.py` and `component.py` (HIGH confidence)

---
*Architecture research for: DSL v2 Static Phase integration with existing harness-test*
*Researched: 2026-04-04*
