# Phase 4: Static Execution Bridge & CLI - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-04
**Phase:** 04-static-execution-bridge-cli
**Mode:** auto (recommended defaults applied, no user interaction)
**Areas discussed:** Assertion Registry, Static Execution Flow, target Filter Semantics, Result Model & Display, CLI Integration, Component Type Vocabulary

---

## Assertion Registry Design (BRG-01)

| Option | Description | Selected |
|--------|-------------|----------|
| Explicit mapping table | Dict literal mapping assertion name → (component_types, rule_ids). Static, reviewable, auditable. | ✓ (recommended) |
| Function-based registry | Each assertion is a callable that wraps `validate_all()` subset. | |
| Class-per-assertion | Each assertion becomes a new validator class duplicating logic. | |

**Auto-selected:** Explicit mapping table (recommended default).
**Rationale:** Directly addresses STATE.md concern about mismatched `rule_id` strings causing silent false passes. Easy to grep, easy to audit, easy to add a test that freezes the mapping. Function/class alternatives add indirection without benefit at this scale (only 6 assertions).

---

## Static Execution Flow (BRG-01)

| Option | Description | Selected |
|--------|-------------|----------|
| New `runner_v2/` module | Parallel to existing `runner/`, dedicated static executor. | ✓ (recommended) |
| Extend `validate_all()` | Add v2-aware branches inside existing validator orchestrator. | |
| Transform v2 → virtual v1 suite | Convert JSON spec to a fake `TestSuite` and reuse v1 runner. | |

**Auto-selected:** New `runner_v2/` module (recommended default).
**Rationale:** Mirrors the `spec_loader_v2/` pattern from Phase 3 (D-15 — "v2 lives in new module, v1 stays frozen"). Clean separation, zero risk to 270 passing tests, no overloading of existing v1 components.

---

## target Filter Semantics (BRG-02)

| Option | Description | Selected |
|--------|-------------|----------|
| `target: None` = all applicable; `target: ["hook"]` = filter by component_type | Absence means all, list is strict filter. | ✓ (recommended) |
| `target: ["all"]` sentinel | Explicit sentinel for "all types". | |
| `target: ["./specific-file.md"]` path filter | Target individual files, not types. | |

**Auto-selected:** `target: None` = all applicable; list filters by component_type.
**Rationale:** Matches Phase 3 D-17/D-20 (`target: list[str] | None = None` already on each assertion class, filters by component_type). No new sentinel vocabulary needed. Path-level targeting is out of scope — would require per-component matching logic beyond the phase goal.

---

## Result Model & Display Granularity (CLI-01)

| Option | Description | Selected |
|--------|-------------|----------|
| Per-assertion per spec (one row per assertion) | Spec with 3 asserts → 3 rows. Most granular. | ✓ (recommended) |
| Per-spec file (one row per JSON file) | Aggregate pass/fail at spec level. Less detail. | |
| Per-component-assertion pair | One row per (component × assertion) — very verbose. | |

**Auto-selected:** Per-assertion per spec (recommended default).
**Rationale:** Matches "per-test-case pass/fail results" in success criteria #3 most naturally — a v2 "test case" is naturally an assertion. Provides enough granularity to debug failures without exploding to per-component rows.

---

## CLI Integration — Mixed v1/v2 Runs (CLI-01)

| Option | Description | Selected |
|--------|-------------|----------|
| Partition specs at `run static`, separate sections in output | Use `load_all_specs()` from Phase 3, split by type, render each path's results in its own section. | ✓ (recommended) |
| Force users to run v1 and v2 separately | `run static --legacy` vs `run static --v2`. | |
| Merge into a single unified table | Flatten v1 findings into fake assertion rows. | |

**Auto-selected:** Partition specs, separate sections (recommended default).
**Rationale:** `load_all_specs()` already returns mixed types (D-in Phase 3). Users shouldn't have to know which specs are v1 vs v2. Separate sections keep the mental model simple and avoid pretending v1 validation has the same shape as v2 assertions.

---

## JSON Schema Export (CLI-02)

| Option | Description | Selected |
|--------|-------------|----------|
| Pydantic `model_json_schema()` to stdout via raw `print()` | Default Pydantic schema, single unified document. | ✓ (recommended) |
| Custom schema with added examples/descriptions | Hand-tune schema for better IDE hints. | |
| Split schema (one per assertion type) | Multiple output files. | |

**Auto-selected:** Pydantic `model_json_schema()` via `print()` (recommended default).
**Rationale:** Pydantic's built-in generator is canonical and always in sync with the models. Per CLAUDE.md convention, JSON output uses raw `print()` to avoid Rich formatting corruption. Examples/prose belong in Phase 5 (Documentation). Single document is pipe-friendly (`harness-test schema > schema.json`).

---

## Exit Codes

| Option | Description | Selected |
|--------|-------------|----------|
| 0 / 1 / 2 matching v1 convention | 0 pass, 1 any failure, 2 config/runtime error. | ✓ (recommended) |
| Distinct codes per failure mode | 3 for config, 4 for spec load, etc. | |

**Auto-selected:** 0 / 1 / 2 (recommended default).
**Rationale:** CLAUDE.md explicitly states this convention. Consistent with v1 behavior. CI scripts and IDE integrations rely on simple codes.

---

## Auto-Resolved

All decisions were auto-resolved via recommended defaults. No user corrections applied.

## Claude's Discretion

- Module name (`runner_v2` vs `executor_v2` vs `static_runner`)
- Rich theme/colors for static results table
- `AssertionSpec` implementation (dataclass vs NamedTuple vs Pydantic)
- Test file organization granularity

## Deferred Ideas

Captured in CONTEXT.md `<deferred>` section:
- Behavioral/statistical assertion execution (future milestones)
- User-defined/plugin assertions
- File-level `target` values
- Prettified schema with examples (Phase 5)
- Spec-name filtering flag
- Progress UI during static execution
- `"all"` or `"*"` sentinels for target
