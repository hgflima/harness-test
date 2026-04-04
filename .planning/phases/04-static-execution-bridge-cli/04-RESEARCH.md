# Phase 4: Static Execution Bridge & CLI - Research

**Researched:** 2026-04-04
**Domain:** Python CLI glue code (assertion → validator registry, Typer command, Pydantic JSON Schema export)
**Confidence:** HIGH

## Summary

Phase 4 is pure integration — no new frameworks, no new dependencies. All three sub-problems (registry mapping, v2 static executor, `schema` command, `run static` v2 dispatch) are solved by standard Python patterns already established in this codebase.

The only research-heavy question is the **rule_id audit** (STATE.md concern, CONTEXT.md D-03): I've audited every `rule_id="..."` literal in `src/harness_test/validator/*.py` and cross-checked them against CONTEXT.md D-02. **The mapping in D-02 is functionally correct but contains 4 "never emitted" class-level rule_ids** that are safe to include but misleading to readers — a corrected registry is provided below.

A second discovery: `target` has **no runtime validation today** — the Pydantic field is `list[str] | None = None` with no `min_length` and no value constraint. Phase 4 MUST add both (`min_length=1` for D-12 + a validator enforcing per-assertion allowed `component_type` values for D-11). This requires edits to `models/test_spec_v2.py`, which Phase 3 delivered but did NOT freeze (Phase 3 froze only the v1 models per D-15).

**Primary recommendation:** Implement the registry as `frozen dataclass` + module-level `dict[str, AssertionSpec]`, extract `validate_all`'s double loop into `run_rules_filtered(components, rule_id_filter, project_root) -> list[Finding]` inside `validator/__init__.py`, add per-assertion `field_validator` for `target` on each assertion class, and wire both `run static` dispatch and the new `schema` command as 10-30 line additions to `cli.py` + 1 line in `main.py`.

## User Constraints (from CONTEXT.md)

### Locked Decisions

**Assertion Registry (BRG-01):**
- **D-01:** The registry is an **explicit mapping table**: one dict literal in a new `src/harness_test/runner_v2/registry.py` that maps each of the 6 assertion names to the tuple `(applicable_component_types, list_of_rule_ids)`. Static, reviewable, unambiguous. Directly addresses the STATE.md concern "Exact rule_id strings in validators must be audited — mismatch causes silent false passes".
- **D-02:** Registry shape (exact rule_ids will be verified during planning by reading each `src/harness_test/validator/*.py` file):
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
- **D-03:** Planning MUST include an audit task that greps every `rule_id=` literal in `src/harness_test/validator/` and verifies each appears in the registry. A test case will freeze the mapping so regressions surface loudly.
- **D-04:** Assertion → findings evaluation is "assertion passes if zero findings from its rule_ids against components matching its component_types" (after `target` filter). One or more findings = FAIL.

**Static Execution Flow (BRG-01, BRG-02):**
- **D-05:** New module `src/harness_test/runner_v2/` parallel to `runner/`. Keeps v1 behavioral runner untouched per D-15.
- **D-06:** Entry point: `run_static_spec(spec: TestSpecV2, components: list[HarnessComponent], project_root: Path) -> StaticRunResult`. Sync function (no `async` — static validation is CPU-bound, no I/O awaits needed).
- **D-07:** Flow per assertion: (1) look up `AssertionSpec` in registry, (2) intersect `target` field with `component_types` in registry to get effective component type set, (3) filter scanned components by type, (4) run only the registry's `rule_ids` against those components, (5) collect findings, (6) emit pass/fail + findings.
- **D-08:** Reuse `validate_all()` plumbing surgically: extract the per-component rule-iteration helper into a reusable function that takes an explicit `rule_id_filter`. Do NOT run the full validator suite and post-filter — that would waste work and blur ownership.

**target Filter Semantics (BRG-02):**
- **D-09:** `target: None` (not provided) → use the registry's full `component_types` set for that assertion. Example: `imports_resolve` with no target runs against all `claude_md` components.
- **D-10:** `target: list[str]` → must be a subset of the registry's `component_types` for that assertion. Values are `component_type` literals: `claude_md`, `skill`, `hook`, `subagent`, `agents_md`, `memory`.
- **D-11:** Invalid target (type outside registry's set for that assertion) → validation error at spec load time, surfaced via the v2 error formatter from Phase 3. Not a runtime failure. Requires Pydantic validator on the assertion classes.
- **D-12:** Empty target list `target: []` is rejected as invalid (Pydantic `min_length=1`). The absence of filtering is expressed by omitting the field, not by empty list.

**Result Model & Per-Test Display (CLI-01):**
- **D-13:** New model `StaticAssertionResult` (one per assertion in the spec): `assertion_type`, `target`, `passed: bool`, `components_checked: int`, `findings: list[Finding]`. Reuses existing `Finding` from `models/validation.py`.
- **D-14:** New model `StaticRunResult`: `spec_file: Path`, `assertion_results: list[StaticAssertionResult]`, `passed: bool` (all assertions passed), `duration_seconds: float`.
- **D-15:** Display granularity is **per assertion per spec file** (one table row per assertion). Spec `my-test.json` with 3 asserts produces 3 rows. Each row shows: spec name, assertion type, target, PASS/FAIL, #components checked, #findings.
- **D-16:** On FAIL, render findings beneath the row (indented) with `file:line: message` format — mirrors `render_validation_table()` detail style from `reporter/formatter.py`.
- **D-17:** `--verbose` expands PASS rows to show which components were checked. Default output keeps PASS rows single-line.

**CLI Integration (CLI-01, CLI-02):**
- **D-18:** `run static` becomes a dispatcher when specs are mixed: load all via `load_all_specs()` (already dispatches v1/v2 in Phase 3), partition by type (`TestSuite` → legacy validator path, `TestSpecV2` → new static executor), run each through its native path, aggregate into a unified output.
- **D-19:** Aggregated display keeps v1 and v2 results in separate sections: "Legacy validation" (current table) followed by "Static specs" (per-assertion rows). No commingling — keeps mental model simple.
- **D-20:** Exit codes match v1 convention: `0` all passed, `1` any failure, `2` config/runtime error. Spec load errors (Phase 3 territory) exit `2`; assertion failures exit `1`.
- **D-21:** New command: `harness-test schema` — outputs `TestSpecV2.model_json_schema(mode='validation')` as JSON to **stdout only**, via `print()` (not `console.print()`) — matches CLAUDE.md rule: "`--json` output uses `print()` not `console.print()`".
- **D-22:** `schema` command takes no arguments; the schema is the whole contract. Pydantic's default schema generation is sufficient for v2.0; docstrings on model fields become schema `description`s. Wizard and IDE consumers (Phase 5/6) will read from this.

**Component Type Vocabulary:**
- **D-23:** `target` values are validated against the closed set of `component_type` literals already in `models/component.py`: `claude_md`, `skill`, `hook`, `subagent`, `agents_md`, `memory`. No `"all"` sentinel — absence of `target` means "all applicable".
- **D-24:** Registry entries currently use a subset (the 6 assertions only touch `claude_md`, `skill`, `hook`, `subagent`). `agents_md` and `memory` have no v1 rules today, so assertions targeting them would produce zero findings and pass trivially. Document this in the assertion reference (Phase 5), don't block it in Phase 4.

### Claude's Discretion

- Exact module name (`runner_v2` vs `executor_v2` vs `static_runner`) — pick during planning based on naming symmetry with `spec_loader_v2`.
- Exact rich theme/colors for the static results table (follow existing `formatter.py` patterns).
- Whether to reuse `_build_progress_table` styling or create a static-specific table renderer.
- Whether `AssertionSpec` is a `@dataclass(frozen=True)`, a `NamedTuple`, or a tiny Pydantic model — all three are fine for a static internal registry.
- Test file organization: one test file per concern (registry mapping tests, executor tests, CLI integration tests) or one big `test_runner_v2.py`.

### Deferred Ideas (OUT OF SCOPE)

- **Behavioral assertion execution for v2 specs** — `phase: "static"` only in Phase 4; behavioral/statistical phases are future milestones (DSL-F01).
- **Custom user-defined assertions / plugin system** — hardcoded 6 assertions (D-13 from Phase 3).
- **`target` values that reference specific files** (e.g., `target: ["./specific-hook.yaml"]`) — only `component_type` literals in Phase 4.
- **Pretty-printed schema with examples** — Phase 5 (Documentation) will layer on examples and prose; `harness-test schema` stays minimal.
- **Filtering `run static` by spec name** (e.g., `run static --only my-test`) — not in success criteria; add if users ask.
- **Streaming / progress bar during static execution** — static validation is fast (<1s typical); progress UI is not needed.
- **`target: ["all"]` sentinel or `"*"` glob** — explicit vocabulary only; absence of field already means "all applicable".

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| BRG-01 | The 6 static assertions execute corresponding v1 validators via registry | Registry audit (below) + extracted `run_rules_filtered()` helper pattern |
| BRG-02 | User can filter assertions by component type via `target` field | Pydantic `field_validator` per assertion class + intersection logic in executor |
| CLI-01 | `harness-test run static` executes JSON v2 test specs and displays per-test-case pass/fail results | Existing `load_all_specs()` + new partition pattern in `cli.run()` + new Rich table in `runner_v2/` |
| CLI-02 | `harness-test schema` exports the v2 models JSON Schema to stdout | `TestSpecV2.model_json_schema(mode='validation')` + `print(json.dumps(..., indent=2))` |

## Project Constraints (from CLAUDE.md)

These are directives the planner MUST honor:

- **Tech stack (locked):** Python 3.12+, Typer CLI, Pydantic models, Rich output, ruamel.yaml, claude-agent-sdk. Package manager `uv`, linter `ruff`, type checker `pyright`, tests `pytest` + `pytest-asyncio`.
- **All data crosses module boundaries as Pydantic models, never raw dicts.** `StaticAssertionResult` and `StaticRunResult` MUST be Pydantic models.
- **YAML parsing uses ruamel.yaml (not PyYAML).** Irrelevant for Phase 4 (JSON only), but don't switch parsers.
- **Exit codes:** `0` = success, `1` = failures/errors, `2` = runtime/config errors. (D-20 reiterates this.)
- **`--json` output uses Pydantic `model_dump_json()` via `print()`** (not `console.print()`). The `schema` command MUST use `print()`.
- **Tests mirror `src/` structure.** New `runner_v2/` code gets `tests/test_runner_v2/` mirror.
- **Each harness component type has a matched scanner + validator pair.** Phase 4 doesn't add new component types, so nothing new here.

## Standard Stack

### Core (already installed, verified versions)

| Library | Installed Version | Purpose | Why Standard |
|---------|-------------------|---------|--------------|
| Pydantic | 2.12.5 | Model validation, JSON Schema export | Already in use; `model_json_schema()` supports discriminated-union schema generation natively |
| Typer | 0.24.1 | CLI command registration | Already in use; `app.command()(func)` pattern established in `main.py` |
| Rich | (14.x per pyproject) | Terminal tables, styled output | Already in use in `cli.py` and `reporter/formatter.py` |
| Python stdlib `json` | 3.12 | JSON Schema serialization to stdout | No external dependency; `json.dumps(schema, indent=2)` |
| Python stdlib `dataclasses` | 3.12 | `AssertionSpec` frozen dataclass | Standard for internal registry entries; no Pydantic overhead needed |

### Supporting (no new dependencies needed)

| Library | Purpose | When to Use |
|---------|---------|-------------|
| `frozenset` (builtin) | Immutable set for registry entries' `component_types` and `rule_ids` | Prevents mutation at runtime; hashable |
| `pytest.mark.parametrize` | Audit test: freeze every rule_id literal in the registry | Regression detection |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `@dataclass(frozen=True) AssertionSpec` | `NamedTuple` | NamedTuple is lighter but less obvious when extending fields; dataclass with `slots=True` gives same memory footprint and clearer field semantics. **Recommend dataclass.** |
| `@dataclass(frozen=True) AssertionSpec` | Tiny Pydantic model | Pydantic adds validation overhead for a purely internal constant table. **Reject.** |
| `print(json.dumps(schema, indent=2))` | `print(json.dumps(schema))` (compact) | Indent makes schema human-inspectable when piped to a file; IDEs don't care. **Recommend indent=2.** |
| `print(json.dumps(..., sort_keys=True))` | Default key order | Pydantic already produces a stable order; `sort_keys=True` would fight with `$defs` being placed consistently. **Reject sort_keys.** |

**Installation:** No new dependencies required. All stack elements are already installed.

**Version verification (completed 2026-04-04):**
- `pydantic 2.12.5` — verified via `.venv/bin/python -c "import pydantic; print(pydantic.VERSION)"` ✓
- `typer 0.24.1` — verified via `.venv/bin/python -c "import typer; print(typer.__version__)"` ✓

## Architecture Patterns

### Recommended Project Structure

```
src/harness_test/
├── runner_v2/                     # NEW — parallel to runner/ (D-05)
│   ├── __init__.py                # exports: run_static_spec, StaticAssertionResult, StaticRunResult
│   ├── registry.py                # ASSERTION_REGISTRY, AssertionSpec dataclass
│   ├── executor.py                # run_static_spec() entry point
│   └── display.py                 # Rich table rendering for static results
├── validator/
│   └── __init__.py                # MODIFIED — add run_rules_filtered() helper
├── models/
│   ├── test_spec_v2.py            # MODIFIED — add field_validator for target on each assertion
│   └── __init__.py                # MODIFIED — re-export StaticAssertionResult, StaticRunResult
├── cli.py                         # MODIFIED — add schema() + v2 partition path in run()
└── main.py                        # MODIFIED — register schema command

tests/
├── test_runner_v2/                # NEW — mirrors src/runner_v2/
│   ├── __init__.py
│   ├── test_registry.py           # Registry mapping audit (D-03)
│   ├── test_executor.py           # run_static_spec() behavior
│   └── test_display.py            # Table rendering (optional)
├── test_validator/
│   └── test_run_rules_filtered.py # NEW — tests for the extracted helper
├── test_spec_v2_models.py         # MODIFIED — add tests for target validation (D-11, D-12)
└── test_cli.py                    # MODIFIED — add tests for run static v2 path + schema command
```

### Pattern 1: Frozen Dataclass Registry

**What:** Module-level constant dict mapping assertion names to frozen `AssertionSpec` values.
**When to use:** Static, closed, hand-curated mappings where runtime mutation is a bug.
**Example:**

```python
# src/harness_test/runner_v2/registry.py
"""Assertion → validator rule_id registry.

Maps each of the 6 v2 static assertion names to the set of:
- component_types: which HarnessComponent types the assertion applies to
- rule_ids: which Finding.rule_id literals count as failures for this assertion

This is the SINGLE source of truth for the bridge (BRG-01). Any change here
must be paired with a corresponding validator change and a test update.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AssertionSpec:
    """Which components and rule_ids a v2 static assertion covers."""
    component_types: frozenset[str]
    rule_ids: frozenset[str]


ASSERTION_REGISTRY: dict[str, AssertionSpec] = {
    "imports_resolve": AssertionSpec(
        component_types=frozenset({"claude_md"}),
        rule_ids=frozenset({"broken-import"}),
    ),
    "no_duplicate_rules": AssertionSpec(
        component_types=frozenset({"claude_md"}),
        rule_ids=frozenset({"claude-md-duplicate-rules"}),
    ),
    "frontmatter_valid": AssertionSpec(
        component_types=frozenset({"skill", "subagent"}),
        rule_ids=frozenset({
            # skills
            "skill-parse-error",
            "skill-missing-description",
            "skill-invalid-field-type",
            "skill-invalid-effort",
            # subagents
            "subagent-parse-error",
            "subagent-missing-name",
            "subagent-missing-description",
        }),
    ),
    "scripts_exist": AssertionSpec(
        component_types=frozenset({"hook"}),
        rule_ids=frozenset({"hook-missing-script", "broken-hook-script"}),
    ),
    "scripts_executable": AssertionSpec(
        component_types=frozenset({"hook"}),
        rule_ids=frozenset({"hook-not-executable"}),
    ),
    "events_recognized": AssertionSpec(
        component_types=frozenset({"hook"}),
        rule_ids=frozenset({"hook-unknown-event"}),
    ),
}
```

**Note:** This differs from CONTEXT.md D-02 — I removed the class-level rule_ids (`skill-frontmatter`, `subagent-config`) that are never emitted as `Finding.rule_id` values. See "Rule ID Audit" section below for the full explanation. The planner should decide: match D-02 verbatim (safe, includes dead entries) or use the cleaner variant above (tighter, audit-derived). Both behave identically at runtime.

### Pattern 2: Filtered Rule Execution Helper

**What:** Extract the per-component × per-rule loop from `validate_all()` into a helper that accepts an explicit `rule_id_filter`.
**When to use:** When a caller needs a *subset* of findings, filtered by rule identity, without re-running unwanted rules.
**Source:** Current `validator/__init__.py:validate_all()` lines 31-58.

```python
# src/harness_test/validator/__init__.py (new function)

def run_rules_filtered(
    components: list[HarnessComponent],
    rule_id_filter: frozenset[str],
    component_type_filter: frozenset[str],
    project_root: Path,
) -> list[Finding]:
    """Run all registered rules against components and return findings
    matching the given rule_id filter.

    Rules whose `component_types` don't intersect `component_type_filter`
    are skipped entirely. Remaining rules run their full check() but only
    findings with `rule_id in rule_id_filter` are returned.

    This is the primitive that runner_v2 uses to implement per-assertion
    execution — it replaces a full validate_all() + post-filter, which
    would waste work and blur ownership (CONTEXT.md D-08).

    Args:
        components: Scanned components (pre-filtered by caller to the
            intersection of target and registry component_types).
        rule_id_filter: The set of Finding.rule_id values that count
            as failures for this assertion.
        component_type_filter: The effective set of component_types
            to check (target ∩ registry.component_types).
        project_root: Project root for rules that resolve imports/paths.

    Returns:
        Findings whose rule_id is in rule_id_filter.
    """
    rules = get_all_rules()
    findings: list[Finding] = []
    for component in components:
        if component.component_type not in component_type_filter:
            continue
        for rule in rules:
            # Only invoke rules that could possibly produce findings
            # of interest (rule's component_types must overlap, and at
            # least one of its rule_ids must be in the filter — but we
            # don't have a forward index of rule -> emitted rule_ids,
            # so we rely on the rule_id_filter on the finding itself).
            if component.component_type not in rule.component_types:
                continue
            for finding in rule.check(component, components, project_root):
                if finding.rule_id in rule_id_filter:
                    findings.append(finding)
    return findings
```

**Why not call `validate_all()` and filter?** CONTEXT.md D-08. Example: the `scripts_executable` assertion only cares about `hook-not-executable`. If we called `validate_all()`, we'd run `ClaudeMdValidator`, `SkillsValidator`, `SubagentsValidator`, `ReferencesValidator` against every component — wasted work, and the output would need filtering anyway. The helper above runs `HooksValidator` + `ReferencesValidator` (only rules whose `component_types` include `"hook"`) and discards findings with non-matching rule_id.

### Pattern 3: Per-Assertion Result Model

```python
# src/harness_test/runner_v2/executor.py (sketch)

from pathlib import Path
from pydantic import BaseModel

from harness_test.models.component import HarnessComponent
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.models.validation import Finding
from harness_test.runner_v2.registry import ASSERTION_REGISTRY
from harness_test.validator import run_rules_filtered


class StaticAssertionResult(BaseModel):
    """Result of evaluating a single static assertion."""
    assertion_type: str
    target: list[str] | None
    passed: bool
    components_checked: int
    findings: list[Finding] = []


class StaticRunResult(BaseModel):
    """Result of running all assertions in a v2 static spec."""
    spec_file: Path
    assertion_results: list[StaticAssertionResult] = []
    passed: bool
    duration_seconds: float


def run_static_spec(
    spec: TestSpecV2,
    spec_file: Path,
    components: list[HarnessComponent],
    project_root: Path,
) -> StaticRunResult:
    """Execute all assertions in a v2 spec against scanned components.

    For each assertion:
      1. Look up AssertionSpec in the registry.
      2. Compute effective component_types = assertion.target ∩ registry.component_types
         (or registry.component_types if target is None per D-09).
      3. Filter components by type.
      4. Run filtered rules, collect findings with rule_id in registry.rule_ids.
      5. Emit per-assertion pass/fail (D-04: zero findings = pass).
    """
    import time
    start = time.monotonic()

    results: list[StaticAssertionResult] = []
    for assertion in spec.assert_:
        reg = ASSERTION_REGISTRY[assertion.type]
        # D-09 + D-10: target None → full registry set; list → intersection
        effective_types = (
            reg.component_types
            if assertion.target is None
            else reg.component_types & frozenset(assertion.target)
        )
        checked = [c for c in components if c.component_type in effective_types]
        findings = run_rules_filtered(
            components=checked,
            rule_id_filter=reg.rule_ids,
            component_type_filter=effective_types,
            project_root=project_root,
        )
        results.append(
            StaticAssertionResult(
                assertion_type=assertion.type,
                target=assertion.target,
                passed=(len(findings) == 0),
                components_checked=len(checked),
                findings=findings,
            )
        )

    return StaticRunResult(
        spec_file=spec_file,
        assertion_results=results,
        passed=all(r.passed for r in results),
        duration_seconds=time.monotonic() - start,
    )
```

### Pattern 4: Typer Subcommand Addition

**What:** Add a new command function to `cli.py`, register it in `main.py`.
**Source:** `src/harness_test/main.py` current pattern.

```python
# src/harness_test/cli.py (append at end)

def schema() -> None:
    """Export the v2 JSON Schema for test specs to stdout.

    Usage: harness-test schema > schema.json

    The emitted schema is suitable for IDE integration (VSCode, JSON Schema
    Store) and for the generate wizard (Phase 6) to use as system-prompt
    context.
    """
    import json
    from harness_test.models.test_spec_v2 import TestSpecV2
    schema_dict = TestSpecV2.model_json_schema(mode="validation")
    # CLAUDE.md: --json output uses print() not console.print()
    print(json.dumps(schema_dict, indent=2))
```

```python
# src/harness_test/main.py (add one line)

from harness_test.cli import init, report, run, schema   # MODIFIED

app.command()(init)
app.command()(run)
app.command()(report)
app.command()(schema)   # NEW
```

### Pattern 5: Pydantic field_validator for target

**What:** Add a `@field_validator("target")` to each assertion class that enforces BOTH `min_length=1` AND the per-assertion allowed `component_type` set.
**When to use:** When validation must reference external data (the registry) not available in the type annotation alone.

```python
# src/harness_test/models/test_spec_v2.py (modified)

from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

# Keep this in sync with runner_v2/registry.py — or import it directly
# (forward import is safe: registry imports only from standard lib + dataclasses).
from harness_test.runner_v2.registry import ASSERTION_REGISTRY


class _AssertionBase(BaseModel):
    """Common target-field validation for all static assertions.

    NOT exported — used only via inheritance for shared validator logic.
    """
    model_config = ConfigDict(extra="forbid")

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError(
                "target must not be empty — omit the field instead to mean 'all applicable'"
            )
        # Look up the allowed component_types for this assertion class
        # via its `type` default value (Literal default is accessible via model_fields)
        assertion_tag = cls.model_fields["type"].default
        allowed = ASSERTION_REGISTRY[assertion_tag].component_types
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(
                f"target values {invalid!r} not valid for '{assertion_tag}'. "
                f"Allowed: {sorted(allowed)}"
            )
        return v


class ImportsResolveAssertion(_AssertionBase):
    """Assert that all @file references resolve to existing files."""
    type: Literal["imports_resolve"] = "imports_resolve"
    target: list[str] | None = None

# ... same for the other 5 assertion classes
```

**Important:** The Pydantic error raised here flows through `format_v2_errors()` from Phase 3 **automatically** — Pydantic wraps the `ValueError` as a `value_error` validation error, and `format_loc()` in `errors.py` already strips discriminator tags, so the user sees `assert[0].target` not `assert[0].imports_resolve.target`. No Phase 3 error formatter changes required.

### Pattern 6: `run static` Dispatcher

**What:** Partition the mixed `load_all_specs()` output by type, run each through its native path, aggregate output.
**Source:** `src/harness_test/cli.py:131` current `run()` function (lines 131-201).

```python
# src/harness_test/cli.py — modified run() (sketch)

def run(
    layer: str = typer.Argument("static", help="..."),
    project_dir: Path = typer.Option(Path("."), "--project-dir", "-d", help="..."),
    json: bool = typer.Option(False, "--json", help="..."),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="..."),
    failed: bool = typer.Option(False, "--failed", help="..."),
) -> None:
    try:
        project_dir = project_dir.resolve()

        if failed or layer == "behavioral":
            _run_behavioral(project_dir, json, verbose, failed)
            return
        if layer == "statistical":
            console.print("[red]Layer 'statistical' is not yet implemented (v2).[/red]")
            raise SystemExit(2)
        if layer != "static":
            console.print(f"[red]Unknown layer: '{layer}'...[/red]")
            raise SystemExit(2)

        try:
            load_config(project_dir)
        except FileNotFoundError:
            console.print("[red]No .harness-test/config.yaml found...[/red]")
            raise SystemExit(2)

        start_time = time.monotonic()
        components = scan_project(project_dir)

        # NEW: partition specs + run v1 legacy path + v2 static path
        from harness_test.models.test_spec import TestSuite
        from harness_test.models.test_spec_v2 import TestSpecV2
        from harness_test.runner_v2 import run_static_spec, render_static_results

        try:
            all_specs = load_all_specs(project_dir)
        except ValueError as e:
            # Spec load errors → exit 2 per D-20
            console.print(f"[red]{e}[/red]")
            raise SystemExit(2)

        # v2 specs we found (paired with their file paths)
        # NOTE: load_all_specs() currently returns the models without paths —
        # see "Known Gap" below. Phase 4 needs to either extend load_all_specs
        # to return (path, spec) tuples, OR re-call discover + load_test_spec
        # individually to keep paths.
        v2_specs: list[tuple[Path, TestSpecV2]] = [...]  # see Known Gap

        # ---- v1 legacy path (unchanged behavior) ----
        legacy_result = validate_all(components, project_dir)

        # ---- v2 static path ----
        static_run_results = [
            run_static_spec(spec, path, components, project_dir)
            for path, spec in v2_specs
        ]

        elapsed = time.monotonic() - start_time

        if json:
            payload = {
                "legacy": legacy_result.model_dump(mode="json"),
                "static_specs": [r.model_dump(mode="json") for r in static_run_results],
            }
            print(json_lib.dumps(payload, indent=2, default=str))
        else:
            # D-19: Legacy section first, then static specs section
            console.print("[bold]Legacy validation[/bold]")
            render_validation_table(legacy_result, console)
            if static_run_results:
                console.print()
                console.print("[bold]Static specs[/bold]")
                render_static_results(static_run_results, console, verbose=verbose)

        if verbose:
            console.print(f"\n[dim]Validation completed in {elapsed:.2f}s[/dim]")

        # D-20: exit codes
        any_v2_failed = any(not r.passed for r in static_run_results)
        if legacy_result.has_errors or any_v2_failed:
            raise SystemExit(1)
    except SystemExit:
        raise
    except Exception as e:
        console.print(f"[red]Runtime error: {e}[/red]")
        raise SystemExit(2) from e
```

### Anti-Patterns to Avoid

- **Calling `validate_all()` and then filtering findings by rule_id.** Wastes work; CONTEXT.md D-08 explicitly rejects this. Use `run_rules_filtered()` instead.
- **Hardcoding component_type strings across multiple files.** `ASSERTION_REGISTRY` + the `component_type` Literal union in `models/component.py` ARE the source of truth. The Pydantic validator reads from `ASSERTION_REGISTRY` dynamically — don't duplicate the vocabulary.
- **Putting `target` validation logic in the executor.** It's a spec-load-time concern (D-11). Validation runs at `TestSpecV2.model_validate()` time, before the executor sees the spec.
- **Using Typer callbacks or groups for the `schema` command.** The current project uses flat `app.command()(func)` registration — don't introduce subcommand groups for one additional command.
- **Asynchronously running static assertions.** Static validation is sync (D-06). The `runner/` module uses `async` for Agent SDK I/O; `runner_v2/` is pure CPU work.
- **Using `console.print()` for the `schema` command output.** CLAUDE.md rule: JSON output uses bare `print()`. Rich colorization would corrupt the JSON for pipe consumers.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON Schema generation | Custom schema dict builder | `TestSpecV2.model_json_schema(mode="validation")` | Pydantic v2.12.5 emits `$defs` + `oneOf` + `discriminator` correctly for discriminated unions; verified empirically (see Code Examples) |
| CLI argument parsing | Manual `argparse` or `sys.argv` handling | Typer `app.command()` registration | Already in use; supports docstring → help text, type-annotated options |
| Pretty-printing the schema | String manipulation | `json.dumps(schema, indent=2)` | Stdlib handles indentation, escaping, Unicode |
| Validation error formatting for target field | Custom error message | Pydantic `@field_validator` raising `ValueError` | Automatically flows through existing `format_v2_errors()` Phase 3 formatter — loc path, did-you-mean, NO_COLOR all free |
| Per-finding filtering | Post-process list comprehension in executor | `rule_id_filter` arg on `run_rules_filtered()` | Keeps filter colocated with iteration; avoids double-loop |
| Table rendering with styled status | Manual string formatting with ANSI codes | `rich.table.Table` matching `render_validation_table()` pattern | Consistent UX with existing `cli.py` output; handles terminal width |
| Registry immutability | `MappingProxyType` or class-level attrs | `@dataclass(frozen=True)` + module-level `dict` literal | Frozen dataclass prevents field mutation; Python dicts at module scope are effectively read-only by convention |

**Key insight:** Every problem in Phase 4 has been solved in the project's existing code or in stdlib/Pydantic. This phase is wiring, not invention.

## Rule ID Audit (Answers STATE.md concern + D-03)

I grepped every `rule_id=` literal in `src/harness_test/validator/*.py` and every class-level `rule_id: str = ...` declaration. Results:

### Class-level `rule_id` declarations (validator instance identity)
| File | Line | Class `rule_id` | Emitted as Finding.rule_id? |
|---|---|---|---|
| `claude_md.py` | 17 | `claude-md-structure` | **NEVER** — class metadata only |
| `skills.py` | 24 | `skill-frontmatter` | **NEVER** — class metadata only |
| `hooks.py` | 14 | `hook-validity` | **NEVER** — class metadata only |
| `subagents.py` | 12 | `subagent-config` | **NEVER** — class metadata only |
| `references.py` | 19 | `cross-references` | **NEVER** — class metadata only |

### Emitted `Finding.rule_id` literals (what `findings[i].rule_id` can be)
| File | Line | Emitted rule_id | Component type |
|---|---|---|---|
| `claude_md.py` | 37 | `claude-md-parse-error` | claude_md |
| `claude_md.py` | 54 | `claude-md-duplicate-rules` | claude_md |
| `claude_md.py` | 67 | `claude-md-empty` | claude_md |
| `references.py` | 53 | `broken-import` | claude_md |
| `references.py` | 71 | `broken-hook-script` | hook |
| `skills.py` | 44 | `skill-parse-error` | skill |
| `skills.py` | 57 | `skill-missing-description` | skill |
| `skills.py` | 74 | `skill-invalid-field-type` | skill |
| `skills.py` | 89 | `skill-invalid-field-type` | skill (duplicate literal, same rule_id) |
| `skills.py` | 106 | `skill-invalid-effort` | skill |
| `subagents.py` | 32 | `subagent-parse-error` | subagent |
| `subagents.py` | 45 | `subagent-missing-name` | subagent |
| `subagents.py` | 58 | `subagent-missing-description` | subagent |
| `hooks.py` | 34 | `hook-parse-error` | hook |
| `hooks.py` | 48 | `hook-unknown-event` | hook |
| `hooks.py` | 65 | `hook-missing-script` | hook |
| `hooks.py` | 75 | `hook-not-executable` | hook |

**Total: 16 distinct emitted `Finding.rule_id` values**, 5 class-level `rule_id` declarations that are **never** emitted as findings.

### Comparison vs. CONTEXT.md D-02

| Assertion | D-02 rule_ids | Correct? |
|---|---|---|
| `imports_resolve` | `{"broken-import"}` | ✓ Exact |
| `no_duplicate_rules` | `{"claude-md-duplicate-rules"}` | ✓ Exact |
| `frontmatter_valid` | `{"skill-frontmatter", "skill-parse-error", "skill-missing-description", "skill-invalid-field-type", "skill-invalid-effort", "subagent-config", "subagent-parse-error", "subagent-missing-name", "subagent-missing-description"}` | ⚠ Includes 2 never-emitted class-level ids (`skill-frontmatter`, `subagent-config`) |
| `scripts_exist` | `{"hook-missing-script", "broken-hook-script"}` | ✓ Exact |
| `scripts_executable` | `{"hook-not-executable"}` | ✓ Exact |
| `events_recognized` | `{"hook-unknown-event"}` | ✓ Exact |

### Unmapped emitted rule_ids (NOT in any registry entry)

These findings WILL be silently ignored by the v2 static executor:

| Emitted rule_id | Surfaced to v2? | Recommendation |
|---|---|---|
| `claude-md-parse-error` | NO | Add to `no_duplicate_rules`? No — parse errors are structural, not about duplicates. **Consider:** Add to `imports_resolve` (parse errors prevent imports from being extracted). OR: Add a new `frontmatter_valid` coverage for `claude_md` (expand D-02). OR: Accept as gap and document. **Recommendation: Add to `no_duplicate_rules` as structural coverage** — a CLAUDE.md that can't parse has "unknown" duplicate state, so failing loudly is correct. Planner decision. |
| `claude-md-empty` | NO | Severity is INFO only; probably fine to ignore. Not a failure condition in Phase 1. |
| `hook-parse-error` | NO | Parse errors should fail both `scripts_exist` and `events_recognized`. **Recommend adding to both.** |
| `skill-parse-error` | YES (under `frontmatter_valid`) | ✓ Already mapped |
| `subagent-parse-error` | YES (under `frontmatter_valid`) | ✓ Already mapped |

### Recommendation for Registry

Give the planner TWO options; let them pick:

**Option A (literal D-02):** Match CONTEXT.md D-02 exactly. Include `skill-frontmatter` and `subagent-config` in `frontmatter_valid`. These class-level ids never match any finding, so they're inert filter entries. Safe but misleading.

**Option B (audit-derived):** Drop the 2 never-emitted class-level ids. ADD `claude-md-parse-error` to `no_duplicate_rules` AND ADD `hook-parse-error` to both `scripts_exist` and `events_recognized` for parse-error coverage. This closes gaps where a malformed file would currently pass all v2 assertions.

**My recommendation: Option B**, with a test case that parametrizes over every emitted rule_id in the validators and asserts each one is reachable from at least one registry entry (D-03's "freeze the mapping so regressions surface loudly"). This catches new validators that add rule_ids without updating the registry.

### Audit Test Stub (for the planner)

```python
# tests/test_runner_v2/test_registry.py

import re
from pathlib import Path
import pytest
from harness_test.runner_v2.registry import ASSERTION_REGISTRY

VALIDATOR_DIR = Path(__file__).parents[2] / "src" / "harness_test" / "validator"

def _extract_emitted_rule_ids() -> set[str]:
    """Static-scan all validator .py files for rule_id="..." literals."""
    pattern = re.compile(r'rule_id\s*=\s*["\']([^"\']+)["\']')
    ids: set[str] = set()
    for py_file in VALIDATOR_DIR.glob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        for m in pattern.finditer(text):
            ids.add(m.group(1))
    return ids


# Intentionally NOT in the registry (INFO-only, structural gaps).
# Each exclusion must have a comment justifying it.
_WHITELIST_UNMAPPED: set[str] = {
    "claude-md-empty",  # INFO severity; Phase 1 only warns, not a failure
}


def test_every_emitted_rule_id_is_in_registry_or_whitelisted() -> None:
    """Audit: every rule_id in validators/ maps to at least one assertion."""
    emitted = _extract_emitted_rule_ids()
    all_registry_ids: set[str] = set()
    for spec in ASSERTION_REGISTRY.values():
        all_registry_ids |= spec.rule_ids

    unmapped = emitted - all_registry_ids - _WHITELIST_UNMAPPED
    assert not unmapped, (
        f"Validator emits rule_ids not in the v2 assertion registry: {unmapped}. "
        f"Either add them to a registry entry or whitelist with justification."
    )


@pytest.mark.parametrize("assertion_name,expected_rule_ids", [
    ("imports_resolve", {"broken-import"}),
    ("no_duplicate_rules", {"claude-md-duplicate-rules"}),
    # ... full mapping frozen here
])
def test_registry_entries_are_frozen(assertion_name, expected_rule_ids) -> None:
    """Freeze the registry — any change requires updating this test."""
    assert ASSERTION_REGISTRY[assertion_name].rule_ids == frozenset(expected_rule_ids)
```

## Common Pitfalls

### Pitfall 1: Modifying v1 validators to satisfy v2 assertion semantics
**What goes wrong:** Editing `validator/skills.py` to emit a new rule_id that fits a v2 assertion name.
**Why it happens:** "The mapping is awkward; let me just rename `skill-missing-description` to `frontmatter-invalid-skill`."
**How to avoid:** v1 validator rule_ids are the source of truth. The registry adapts to v1, not vice versa. If a v2 assertion needs coverage that doesn't exist in v1, create a NEW v1 validator rule — don't rewrite existing ones (271 tests depend on them).
**Warning signs:** Any diff in `validator/*.py` files that renames a rule_id, or changes a Finding.rule_id literal.

### Pitfall 2: `target` filter applied at executor level instead of spec load level
**What goes wrong:** User writes `target: ["memory"]` on `imports_resolve`. Executor silently runs with empty component list, returns `passed=True` with `components_checked=0`. Looks like success, but the spec was invalid.
**Why it happens:** D-11 says "validation error at spec load time" — easy to forget and enforce only at execution.
**How to avoid:** The Pydantic `field_validator` on each assertion class enforces the allowed subset BEFORE `run_static_spec()` sees the spec. Test: construct a `TestSpecV2` with invalid `target` and assert that `model_validate()` raises.
**Warning signs:** Tests where `components_checked=0` passes without a warning; absence of `field_validator` tests in `test_spec_v2_models.py`.

### Pitfall 3: `components_checked=0` counted as PASS with no indication
**What goes wrong:** Assertion `events_recognized` with `target: ["hook"]` runs on a project with zero hooks. Zero findings → passed=True → silent "false success".
**Why it happens:** D-04 says "zero findings = PASS" literally. Technically correct but UX-unfriendly.
**How to avoid:** Per D-17, verbose mode already shows "which components were checked". Default mode should show `Checked: 0` in the row; a user eyeballing the output sees it immediately. No special-case logic needed, but the display MUST surface the count prominently.
**Warning signs:** PASS rows in the static table that hide `components_checked`.

### Pitfall 4: `load_all_specs()` returns models without file paths
**What goes wrong:** D-14 requires `StaticRunResult.spec_file: Path`, but `load_all_specs()` returns `list[TestSuite | TestSpecV2]` — paths are discarded inside the loader.
**Why it happens:** Phase 3 made this design choice (see 03-02-SUMMARY.md "Decisions Made"). Callers isinstance-filter the result but can't recover which file each spec came from.
**How to avoid:** Either (a) call `discover_test_specs()` + loop over `load_test_spec(path)` yourself in `cli.run()` to keep paths, OR (b) add a new function `load_all_specs_with_paths(project_root) -> list[tuple[Path, TestSpec]]` to `spec_loader.py`. **Option (a) is simpler and requires no Phase 3 changes.** Option (b) is cleaner but touches Phase 3 surfaces.
**Warning signs:** `StaticRunResult.spec_file` populated with `Path(".")` or an empty path; test that asserts the spec file path is the actual source file.

### Pitfall 5: Forgetting to register `schema` in `main.py`
**What goes wrong:** Command defined in `cli.py`, test calls `runner.invoke(app, ["schema"])` — Typer returns "No such command 'schema'".
**Why it happens:** Two-file registration pattern: function in `cli.py`, wiring in `main.py`. Easy to forget the wiring.
**How to avoid:** Include `main.py` in the same PR/commit as the `schema` function. Add `test_schema_command_is_registered` that invokes `["--help"]` and asserts `schema` appears in the command list.
**Warning signs:** `schema` works when called directly from Python but not from `harness-test schema` CLI invocation.

### Pitfall 6: Forward-import cycle between `models/test_spec_v2.py` and `runner_v2/registry.py`
**What goes wrong:** `test_spec_v2.py` imports `ASSERTION_REGISTRY` from `runner_v2/registry.py`, but `runner_v2/executor.py` imports `TestSpecV2` from `models/test_spec_v2.py`. If `runner_v2/__init__.py` imports both, Python may hit a partial-import state.
**Why it happens:** Cross-package circular references via `__init__.py` re-exports.
**How to avoid:** Keep `registry.py` depending ONLY on stdlib (`dataclasses`, no `harness_test.*` imports). Then `test_spec_v2.py` → `registry.py` is a one-way edge, and `runner_v2/executor.py` → (`models/test_spec_v2.py`, `registry.py`) is a DAG. Put the import of `ASSERTION_REGISTRY` at the top of `test_spec_v2.py` (not inside the validator function) — module-level imports are safer than late imports for this shape.
**Warning signs:** `ImportError: cannot import name 'X' from partially initialized module 'Y'` at test collection time.

### Pitfall 7: Pydantic `@field_validator` using `cls.model_fields["type"].default` at validation time
**What goes wrong:** `model_fields` is populated after class body execution, but `@field_validator` runs during instance validation — so it's safe. However, if tests subclass or dynamically create assertion classes, the `default` might be `PydanticUndefined`.
**Why it happens:** Misreading Pydantic v2 internals.
**How to avoid:** Verified: the `default` attribute on `Literal` fields IS set correctly in Pydantic v2.12.5 at class creation time. Alternative if anxious: hardcode the assertion tag in each subclass's `_validate_target` override. But the generic-base approach is cleaner.
**Warning signs:** Test `ImportsResolveAssertion(target=["hook"])` raises `KeyError` on the registry lookup because `cls.model_fields["type"].default` is not `"imports_resolve"`.

## Code Examples

### JSON Schema output (verified empirically 2026-04-04)

```python
# PYTHONPATH=src .venv/bin/python -c "..."
from harness_test.models.test_spec_v2 import TestSpecV2
import json
schema = TestSpecV2.model_json_schema(mode='validation')
# produces:
# {
#   "$defs": {
#     "EventsRecognizedAssertion": {
#       "additionalProperties": false,
#       "description": "Assert that all hook events are recognized ...",
#       "properties": {
#         "type": {"const": "events_recognized", "default": "events_recognized", ...},
#         "target": {"anyOf": [{"items": {"type": "string"}, "type": "array"}, {"type": "null"}], ...}
#       }, ...
#     }, ... (all 6 assertion classes)
#   },
#   "additionalProperties": false,
#   "properties": {
#     "version": {"const": "2.0", ...},
#     "phase": {"const": "static", ...},
#     "description": {"anyOf": [...]},
#     "assert": {
#       "items": {
#         "discriminator": {
#           "mapping": {"events_recognized": "#/$defs/EventsRecognizedAssertion", ...},
#           "propertyName": "type"
#         },
#         "oneOf": [{"$ref": "#/$defs/ImportsResolveAssertion"}, ...]
#       },
#       "type": "array"
#     }
#   },
#   "required": ["version", "phase", "assert"],
#   "type": "object"
# }
```

This is IDE-ready: VSCode's JSON Schema support understands `discriminator`, `oneOf`, `$defs`, and `additionalProperties: false`. The `const` keyword on `version` and `phase` enables VSCode autocomplete to suggest `"2.0"` and `"static"`.

**The docstrings on each assertion class become `description` fields in the schema** (verified in output above) — this is important context for D-22 ("docstrings on model fields become schema `description`s") and for Phase 5 (Documentation) which can render the schema with its descriptions.

### Adding the `schema` command (verified Typer 0.24.1)

```python
# src/harness_test/cli.py
import json as json_lib
from harness_test.models.test_spec_v2 import TestSpecV2


def schema() -> None:
    """Export the v2 JSON Schema for test specs to stdout.

    Usage: harness-test schema > schema.json
    """
    schema_dict = TestSpecV2.model_json_schema(mode="validation")
    print(json_lib.dumps(schema_dict, indent=2))


# src/harness_test/main.py
from harness_test.cli import init, report, run, schema
app.command()(schema)
```

### Adding target validation (verified against Pydantic 2.12.5)

```python
from pydantic import BaseModel, ConfigDict, field_validator

# Sketch — full implementation in Pattern 5 above.
class ImportsResolveAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["imports_resolve"] = "imports_resolve"
    target: list[str] | None = None

    @field_validator("target", mode="after")
    @classmethod
    def _validate_target(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return v
        if len(v) == 0:
            raise ValueError("target must not be empty — omit instead")
        allowed = frozenset({"claude_md"})  # from registry
        invalid = [t for t in v if t not in allowed]
        if invalid:
            raise ValueError(f"target values {invalid!r} not valid for 'imports_resolve'. Allowed: {sorted(allowed)}")
        return v
```

When this raises, Pydantic wraps it as:
```
{"type": "value_error", "loc": ("assert", 0, "imports_resolve", "target"), "msg": "Value error, target values ['memory'] not valid...", ...}
```

The existing `format_v2_errors()` + `format_loc()` in `spec_loader_v2/errors.py` strips the `imports_resolve` discriminator tag from the loc, so the user sees `assert[0].target` — no changes to Phase 3 formatter needed.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Pydantic v1 `schema()` method | Pydantic v2 `model_json_schema(mode=...)` with `validation`/`serialization` modes | Pydantic 2.0 (2023) | Distinguishes input vs output schemas; `mode="validation"` is correct for the `schema` command since v2 specs are inputs |
| JSON Schema `anyOf` for discriminated unions | `oneOf` + `discriminator` keyword (OpenAPI 3.0 extension) | Pydantic 2.0 | IDE autocomplete understands the discriminator and offers per-variant completions |
| Hand-rolled argparse CLIs | Typer with `app.command()(func)` pattern | Typer 0.x (2020+) | Already in use; docstring-driven help text |

**Not deprecated (still correct):**
- `@dataclass(frozen=True, slots=True)` — standard Python 3.10+, correct for immutable config tables
- `frozenset` for small static vocabularies — unchanged from Python 3.2
- `difflib.get_close_matches` for did-you-mean (Phase 3 uses this; Phase 4 inherits)

## Open Questions

1. **Which registry variant to ship — Option A (literal D-02) or Option B (audit-derived)?**
   - **What we know:** D-02 includes `skill-frontmatter` and `subagent-config`, which are class-level rule_ids never emitted as Finding.rule_id. They're inert but misleading.
   - **What's unclear:** Whether parse-error coverage gaps (`claude-md-parse-error`, `hook-parse-error`) should block this phase or be logged as debt.
   - **Recommendation:** **Option B** (audit-derived). Add `claude-md-parse-error` to `no_duplicate_rules`, add `hook-parse-error` to both `scripts_exist` and `events_recognized`, drop the 2 never-emitted ids. Planner should make the final call; both variants are correct for the phase's success criteria.

2. **How does `cli.run()` recover spec file paths from `load_all_specs()`?**
   - **What we know:** `load_all_specs()` returns `list[TestSuite | TestSpecV2]` with no paths. `StaticRunResult.spec_file` requires the path.
   - **What's unclear:** Whether to change `load_all_specs()` (touches Phase 3 surface) or re-implement the discovery loop in `cli.run()`.
   - **Recommendation:** **Re-implement the loop in `cli.run()`** — call `discover_test_specs(project_dir)`, then `for path in paths: spec = load_test_spec(path); ...`. Zero Phase 3 changes; ~5 lines of code. The current `load_all_specs()` is used by the behavioral path too; introducing a tuple-returning variant would require a parallel API.

3. **Does `run_rules_filtered()` go in `validator/__init__.py` or a new module?**
   - **What we know:** Currently `validator/__init__.py` exports `validate_all` (29 lines). Adding `run_rules_filtered` (~20 lines) keeps related helpers together.
   - **What's unclear:** Whether Phase 5+ will add more filtering primitives, warranting a dedicated `validator/runner.py` module.
   - **Recommendation:** **Add to `validator/__init__.py` for now.** The helper is small and topically coupled to `validate_all`. If Phase 5 introduces more filter variants, refactor then.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 | All phase code | ✓ | 3.12+ (per pyproject.toml) | — |
| pydantic | Schema export, models, validators | ✓ | 2.12.5 | — |
| typer | CLI command registration | ✓ | 0.24.1 | — |
| rich | Static results table rendering | ✓ | (14.x per pyproject) | — |
| pytest | Test framework | ✓ | 9.0+ (dev group) | — |
| ruff | Lint | ✓ | 0.15+ (dev group) | — |
| pyright | Type check | ✓ | 1.1+ (dev group) | — |

**Missing dependencies with no fallback:** None.
**Missing dependencies with fallback:** None.

All Phase 4 work uses Python stdlib + already-installed packages. No new installs, no new services, no new build steps.

## Sources

### Primary (HIGH confidence)
- `src/harness_test/validator/claude_md.py`, `hooks.py`, `skills.py`, `subagents.py`, `references.py` — Empirically audited rule_id literals via grep + manual inspection
- `src/harness_test/models/test_spec_v2.py` — Current `target` field definition (no validation)
- `src/harness_test/spec_loader_v2/errors.py` — Existing error formatter contract that absorbs Pydantic `ValueError` automatically
- `src/harness_test/cli.py` — Current `run()` and `_build_progress_table()` as templates
- `src/harness_test/main.py` — Typer registration pattern
- Empirical schema generation via `TestSpecV2.model_json_schema(mode='validation')` — verified output shape with `discriminator` + `oneOf` + `$defs` + `additionalProperties: false`
- Empirical Pydantic target-field probe — verified empty list and invalid value are currently accepted (validation missing)
- [Pydantic JSON Schema documentation](https://docs.pydantic.dev/latest/concepts/json_schema/) — `mode='validation'` vs `'serialization'` semantics
- [Pydantic Unions documentation](https://docs.pydantic.dev/latest/concepts/unions/) — Discriminated-union JSON Schema output with `discriminator` keyword

### Secondary (MEDIUM confidence)
- WebSearch verified Pydantic v2 JSON Schema mode flag behavior (sources above)

### Tertiary (LOW confidence)
- None — all recommendations grounded in code audit or official documentation.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries already installed and in use, versions empirically verified
- Architecture: HIGH — patterns lifted directly from existing `validator/__init__.py`, `spec_loader_v2/`, `cli.py`
- Rule_id audit: HIGH — full grep of `validator/*.py`, 16 emitted rule_ids enumerated with file:line
- JSON Schema output: HIGH — empirically generated and inspected
- `target` validation gap: HIGH — empirically probed, confirmed no validation exists
- Pitfalls: MEDIUM — drawn from code reading + common Pydantic/Typer traps, not from historical bug reports

**Research date:** 2026-04-04
**Valid until:** 2026-05-04 (stable codebase; re-verify if Pydantic or Typer major version changes)

Sources:
- [Pydantic JSON Schema documentation](https://docs.pydantic.dev/latest/concepts/json_schema/)
- [Pydantic Unions documentation (discriminated unions)](https://docs.pydantic.dev/latest/concepts/unions/)
- [Pydantic Fields documentation (field_validator)](https://docs.pydantic.dev/latest/concepts/fields/)
- [Pydantic v2 JSON Schema — parsing vs serialization (GitHub issue)](https://github.com/pydantic/pydantic/issues/5072)
