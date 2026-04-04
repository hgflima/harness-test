# Phase 4: Static Execution Bridge & CLI - Context

**Gathered:** 2026-04-04 (auto mode)
**Status:** Ready for planning

<domain>
## Phase Boundary

Users can run `harness-test run static` with v2 JSON specs and see per-test pass/fail results, and export JSON Schema for IDE support. Scope covers: (1) an **assertion registry** that maps each of the 6 v2 static assertion names to the correct v1 validator rules, (2) a **v2 static executor** that runs assertions against scanned components with `target` filtering, (3) extending **`run static`** to dispatch v2 JSON specs through the new executor and display per-test-case pass/fail, and (4) a new **`schema`** command that emits the v2 JSON Schema to stdout. The behavioral-layer execution, statistical layer, wizard, and documentation are explicitly OUT of scope.

**Carrying forward from Phase 3** (locked decisions from `03-CONTEXT.md`):
- **D-13 / D-14** — 6 static assertion names are fixed by `Literal` union; `phase: "static"` only.
- **D-17** — `target: list[str] | None = None` already exists on every assertion class.
- **D-18** — Static assertions carry only `type` + `target` (no extra parameters).
- **D-19** — v2 spec is a thin declarative contract: one JSON file = one set of assertions.
- **D-20** — No `harness` field in v2; `target` filters by `component_type`.
- **D-15** — v1 models and v1 `runner/` are frozen; v2 work lives in new modules.

</domain>

<decisions>
## Implementation Decisions

### Assertion Registry (BRG-01)
- **D-01:** The registry is an **explicit mapping table**: one dict literal in a new `src/harness_test/runner_v2/registry.py` that maps each of the 6 assertion names to the tuple `(applicable_component_types, list_of_rule_ids)`. Static, reviewable, unambiguous. Directly addresses the STATE.md concern "Exact rule_id strings in validators must be audited — mismatch causes silent false passes".
- **D-02:** Registry shape:
  ```python
  ASSERTION_REGISTRY: dict[str, AssertionSpec] = {
      "imports_resolve":     AssertionSpec(component_types={"claude_md"}, rule_ids={"broken-import"}),
      "no_duplicate_rules":  AssertionSpec(component_types={"claude_md"}, rule_ids={"claude-md-duplicate-rules"}),
      "frontmatter_valid":   AssertionSpec(component_types={"skill", "subagent"}, rule_ids={"skill-frontmatter", "skill-parse-error", "skill-missing-description", "skill-invalid-field-type", "skill-invalid-effort", "subagent-config", "subagent-parse-error", "subagent-missing-name", "subagent-missing-description"}),
      "scripts_exist":       AssertionSpec(component_types={"hook"}, rule_ids={"hook-missing-script", "broken-hook-script"}),
      "scripts_executable":  AssertionSpec(component_types={"hook"}, rule_ids={"hook-not-executable"}),
      "events_recognized":   AssertionSpec(component_types={"hook"}, rule_ids={"hook-unknown-event"}),
  }
  ```
  Exact rule_ids will be verified during planning by reading each `src/harness_test/validator/*.py` file.
- **D-03:** Planning MUST include an audit task that greps every `rule_id=` literal in `src/harness_test/validator/` and verifies each appears in the registry. A test case will freeze the mapping so regressions surface loudly.
- **D-04:** Assertion → findings evaluation is "assertion passes if zero findings from its rule_ids against components matching its component_types" (after `target` filter). One or more findings = FAIL.

### Static Execution Flow (BRG-01, BRG-02)
- **D-05:** New module `src/harness_test/runner_v2/` parallel to `runner/`. Keeps v1 behavioral runner untouched per D-15.
- **D-06:** Entry point: `run_static_spec(spec: TestSpecV2, components: list[HarnessComponent], project_root: Path) -> StaticRunResult`. Sync function (no `async` — static validation is CPU-bound, no I/O awaits needed).
- **D-07:** Flow per assertion: (1) look up `AssertionSpec` in registry, (2) intersect `target` field with `component_types` in registry to get effective component type set, (3) filter scanned components by type, (4) run only the registry's `rule_ids` against those components, (5) collect findings, (6) emit pass/fail + findings.
- **D-08:** Reuse `validate_all()` plumbing surgically: extract the per-component rule-iteration helper into a reusable function that takes an explicit `rule_id_filter`. Do NOT run the full validator suite and post-filter — that would waste work and blur ownership.

### target Filter Semantics (BRG-02)
- **D-09:** `target: None` (not provided) → use the registry's full `component_types` set for that assertion. Example: `imports_resolve` with no target runs against all `claude_md` components.
- **D-10:** `target: list[str]` → must be a subset of the registry's `component_types` for that assertion. Values are `component_type` literals: `claude_md`, `skill`, `hook`, `subagent`, `agents_md`, `memory`.
- **D-11:** Invalid target (type outside registry's set for that assertion) → validation error at spec load time, surfaced via the v2 error formatter from Phase 3. Not a runtime failure. Requires Pydantic validator on the assertion classes.
- **D-12:** Empty target list `target: []` is rejected as invalid (Pydantic `min_length=1`). The absence of filtering is expressed by omitting the field, not by empty list.

### Result Model & Per-Test Display (CLI-01)
- **D-13:** New model `StaticAssertionResult` (one per assertion in the spec): `assertion_type`, `target`, `passed: bool`, `components_checked: int`, `findings: list[Finding]`. Reuses existing `Finding` from `models/validation.py`.
- **D-14:** New model `StaticRunResult`: `spec_file: Path`, `assertion_results: list[StaticAssertionResult]`, `passed: bool` (all assertions passed), `duration_seconds: float`.
- **D-15:** Display granularity is **per assertion per spec file** (one table row per assertion). Spec `my-test.json` with 3 asserts produces 3 rows. Each row shows: spec name, assertion type, target, PASS/FAIL, #components checked, #findings.
- **D-16:** On FAIL, render findings beneath the row (indented) with `file:line: message` format — mirrors `render_validation_table()` detail style from `reporter/formatter.py`.
- **D-17:** `--verbose` expands PASS rows to show which components were checked. Default output keeps PASS rows single-line.

### CLI Integration (CLI-01, CLI-02)
- **D-18:** `run static` becomes a dispatcher when specs are mixed: load all via `load_all_specs()` (already dispatches v1/v2 in Phase 3), partition by type (`TestSuite` → legacy validator path, `TestSpecV2` → new static executor), run each through its native path, aggregate into a unified output.
- **D-19:** Aggregated display keeps v1 and v2 results in separate sections: "Legacy validation" (current table) followed by "Static specs" (per-assertion rows). No commingling — keeps mental model simple.
- **D-20:** Exit codes match v1 convention: `0` all passed, `1` any failure, `2` config/runtime error. Spec load errors (Phase 3 territory) exit `2`; assertion failures exit `1`.
- **D-21:** New command: `harness-test schema` — outputs `TestSpecV2.model_json_schema(mode='validation')` as JSON to **stdout only**, via `print()` (not `console.print()`) — matches CLAUDE.md rule: "`--json` output uses `print()` not `console.print()`".
- **D-22:** `schema` command takes no arguments; the schema is the whole contract. Pydantic's default schema generation is sufficient for v2.0; docstrings on model fields become schema `description`s. Wizard and IDE consumers (Phase 5/6) will read from this.

### Component Type Vocabulary
- **D-23:** `target` values are validated against the closed set of `component_type` literals already in `models/component.py`: `claude_md`, `skill`, `hook`, `subagent`, `agents_md`, `memory`. No `"all"` sentinel — absence of `target` means "all applicable".
- **D-24:** Registry entries currently use a subset (the 6 assertions only touch `claude_md`, `skill`, `hook`, `subagent`). `agents_md` and `memory` have no v1 rules today, so assertions targeting them would produce zero findings and pass trivially. Document this in the assertion reference (Phase 5), don't block it in Phase 4.

### Claude's Discretion
- Exact module name (`runner_v2` vs `executor_v2` vs `static_runner`) — pick during planning based on naming symmetry with `spec_loader_v2`.
- Exact rich theme/colors for the static results table (follow existing `formatter.py` patterns).
- Whether to reuse `_build_progress_table` styling or create a static-specific table renderer.
- Whether `AssertionSpec` is a `@dataclass(frozen=True)`, a `NamedTuple`, or a tiny Pydantic model — all three are fine for a static internal registry.
- Test file organization: one test file per concern (registry mapping tests, executor tests, CLI integration tests) or one big `test_runner_v2.py`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project planning
- `.planning/REQUIREMENTS.md` §v2.0 Requirements — BRG-01, BRG-02, CLI-01, CLI-02 definitions
- `.planning/REQUIREMENTS.md` §Out of Scope — confirms behavioral/statistical/wizard NOT in this phase
- `.planning/ROADMAP.md` §Phase 4 — success criteria and dependency chain
- `.planning/PROJECT.md` §Current Milestone — milestone constraints
- `.planning/phases/03-dsl-v2-models-spec-loading/03-CONTEXT.md` — Phase 3 locked decisions (D-13, D-14, D-17, D-18, D-19, D-20, D-15)

### v1 validator code to wire to v2 assertions (registry source of truth)
- `src/harness_test/validator/__init__.py` — `validate_all()` orchestrator pattern to extend
- `src/harness_test/validator/base.py` — `ValidationRule` protocol + `rule_id` field
- `src/harness_test/validator/claude_md.py` — `claude-md-structure`, `claude-md-duplicate-rules`, `claude-md-parse-error`, `claude-md-empty`
- `src/harness_test/validator/hooks.py` — `hook-validity`, `hook-parse-error`, `hook-unknown-event`, `hook-missing-script`, `hook-not-executable`
- `src/harness_test/validator/references.py` — `cross-references`, `broken-import`, `broken-hook-script`
- `src/harness_test/validator/skills.py` — `skill-frontmatter`, `skill-parse-error`, `skill-missing-description`, `skill-invalid-field-type`, `skill-invalid-effort`
- `src/harness_test/validator/subagents.py` — `subagent-config`, `subagent-parse-error`, `subagent-missing-name`, `subagent-missing-description`
- `src/harness_test/validator/rules.py` — `get_all_rules()` aggregator

### v2 models and loader built in Phase 3 (integration points)
- `src/harness_test/models/test_spec_v2.py` — `TestSpecV2`, 6 `StaticAssertion*` classes with `target: list[str] | None`
- `src/harness_test/models/__init__.py` — v2 re-exports
- `src/harness_test/spec_loader.py` — `load_test_spec()` extension-based dispatcher, `load_all_specs()`
- `src/harness_test/spec_loader_v2/loader.py` — v2 JSON loader
- `src/harness_test/spec_loader_v2/errors.py` — `format_v2_errors()` for target-field validation errors

### Existing CLI and display patterns to mirror
- `src/harness_test/cli.py` §`run()` — current static dispatch (~ line 131), v2 integration point
- `src/harness_test/cli.py` §`_build_progress_table()` — table-building reference
- `src/harness_test/reporter/formatter.py` — `render_validation_table()` Rich output pattern
- `src/harness_test/models/validation.py` — existing `Finding` model to reuse
- `src/harness_test/models/component.py` — `component_type` Literal values for `target` validation
- `src/harness_test/models/results.py` — `TestResult` / `RunResult` naming for new static result types

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`validate_all()` loop** (`validator/__init__.py:31-58`): iterates `rules × components`, intersects `component.component_type` with `rule.component_types`. Extract a filtered variant that accepts a `rule_id_filter` set.
- **`Finding` model** (`models/validation.py:17`): already carries `rule_id`, `component_type`, file/line metadata. Reuse as-is inside `StaticAssertionResult`.
- **`scan_project()`** (`scanner/__init__.py`): already returns `list[HarnessComponent]` with all component types. Called once per `run` invocation — reuse output across v1 and v2 paths.
- **`render_validation_table()`** (`reporter/formatter.py`): table rendering pattern with status colors. Static-spec table can mirror its layout for visual consistency.
- **`_build_progress_table()`** (`cli.py:204`): Rich `Table` construction reference.
- **`print()` vs `console.print()`** (CLAUDE.md convention): `schema` command must use raw `print()` — JSON output must not be Rich-formatted.

### Established Patterns
- Pydantic discriminated unions everywhere (D-16 in Phase 3) — already in place.
- Exit codes: `0 / 1 / 2` convention (CLAUDE.md).
- Data crosses boundaries as Pydantic models, never raw dicts (CLAUDE.md).
- "v2 lives in new module" pattern: `spec_loader_v2/` exists, `runner_v2/` follows the same shape.
- Tests mirror `src/` structure (CLAUDE.md).

### Integration Points
- `cli.py` `run()` function — add v2 partition path and new mixed-result rendering (~30 lines of wiring).
- `cli.py` — add new `schema` Typer command (~10 lines).
- `models/__init__.py` — re-export new `StaticAssertionResult`, `StaticRunResult`.
- `validator/__init__.py` — may need a new exported helper `run_rules_filtered(components, rule_ids, project_root)` for `runner_v2` to call without reimporting every validator class.

### Constraints From Existing Code
- `validate_all()` returns a single `ValidationResult` with a flat `findings` list — not structured per-rule. `runner_v2` needs finer granularity (per-assertion), so it must iterate rules itself rather than calling `validate_all()` directly.
- 270 passing tests must stay green. v1 behavioral runner and v1 validator must remain untouched.
- `component_type` values are the closed set: `claude_md`, `skill`, `hook`, `subagent`, `agents_md`, `memory`. `target` field validation uses this exact set.

</code_context>

<specifics>
## Specific Ideas

- Registry entry shape (illustrative):
  ```python
  @dataclass(frozen=True)
  class AssertionSpec:
      component_types: frozenset[str]
      rule_ids: frozenset[str]
  ```
- Static results table columns: `Spec | Assertion | Target | Status | Checked | Findings`
- Failure row expansion (indented under the row):
  ```
  claude_md.md:42: import target not found: './missing.md' (broken-import)
  claude_md.md:67: import target not found: './also-missing.md' (broken-import)
  ```
- `harness-test schema` output: a single JSON document on stdout, pipe-ready: `harness-test schema > schema.json`.
- Audit test idea: parametrize over every `rule_id=` literal found via static analysis of `validator/*.py`, assert each is reachable from at least one registry entry (or explicitly whitelisted as "not surfaced to v2 users").

</specifics>

<deferred>
## Deferred Ideas

- **Behavioral assertion execution for v2 specs** — `phase: "static"` only in Phase 4; behavioral/statistical phases are future milestones (DSL-F01).
- **Custom user-defined assertions / plugin system** — hardcoded 6 assertions (D-13 from Phase 3).
- **`target` values that reference specific files** (e.g., `target: ["./specific-hook.yaml"]`) — only `component_type` literals in Phase 4.
- **Pretty-printed schema with examples** — Phase 5 (Documentation) will layer on examples and prose; `harness-test schema` stays minimal.
- **Filtering `run static` by spec name** (e.g., `run static --only my-test`) — not in success criteria; add if users ask.
- **Streaming / progress bar during static execution** — static validation is fast (<1s typical); progress UI is not needed.
- **`target: ["all"]` sentinel or `"*"` glob** — explicit vocabulary only; absence of field already means "all applicable".

### Reviewed Todos (not folded)
None — no pending todos matched this phase.

</deferred>

---

*Phase: 04-static-execution-bridge-cli*
*Context gathered: 2026-04-04 (auto mode — recommended defaults applied)*
