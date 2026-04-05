# DSL v2 JSON Schema

This document describes the v2 JSON test spec contract model-by-model. For the full machine-readable schema, see [`schema.json`](./schema.json) or run `harness-test schema`. For per-assertion reference (what each assertion checks and when it fails), see [`assertions.md`](./assertions.md).

## Canonical artifacts

The v2 contract has three equivalent forms, all generated from the same Pydantic models in `src/harness_test/models/test_spec_v2.py`:

| Artifact | Purpose | Stays in sync via |
|----------|---------|-------------------|
| `TestSpecV2` (Pydantic model) | Source of truth; enforces validation at load time | — |
| `docs/schema.json` | Committed JSON Schema artifact for IDE autocomplete and offline consumption | `tests/test_schema_drift.py` (byte-for-byte drift test) |
| `harness-test schema` | Runtime JSON Schema export to stdout | Same code path as `docs/schema.json` |

All three produce identical JSON Schema output. Drift is caught by the test suite, so you can trust any of them.

## `TestSpecV2` — the top-level spec

A v2 test spec is a single JSON object with four fields:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `version` | `"2.0"` (literal) | yes | DSL version; must be the string `"2.0"` |
| `phase` | `"static"` (literal) | yes | Test phase; currently only `"static"` is supported |
| `description` | `string \| null` | no | Free-form human-readable description of the spec |
| `assert` | `list[StaticAssertion]` | yes | List of assertions to evaluate (discriminated union on `type`) |

All unknown fields are rejected at load time (`extra="forbid"` on every model, per VAL-01). The `assert_` Python attribute on the model is exposed as `assert` in JSON via Pydantic's `Field(alias="assert")` — the JSON key is always `assert`.

Minimal example:

```json
{
  "version": "2.0",
  "phase": "static",
  "assert": [
    { "type": "imports_resolve" }
  ]
}
```

## `StaticAssertion` — the discriminated union

The `assert` list contains one or more `StaticAssertion` entries. `StaticAssertion` is a **discriminated union** on the `type` field (Pydantic `Field(discriminator="type")`). The discriminator makes Pydantic reject unknown `type` values at load time with a clear error identifying the expected set.

There are exactly 6 assertion classes, one per `type` value:

- `ImportsResolveAssertion` — `type: "imports_resolve"`
- `NoDuplicateRulesAssertion` — `type: "no_duplicate_rules"`
- `FrontmatterValidAssertion` — `type: "frontmatter_valid"`
- `ScriptsExistAssertion` — `type: "scripts_exist"`
- `ScriptsExecutableAssertion` — `type: "scripts_executable"`
- `EventsRecognizedAssertion` — `type: "events_recognized"`

See [`assertions.md`](./assertions.md) for the description, applicable component types, and failure rule_ids for each assertion.

## Per-assertion shape

All 6 assertion classes share the same two fields — only the `type` literal differs.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | literal string | yes | The assertion tag (discriminator); one of the 6 fixed values listed above |
| `target` | `list[str] \| null` | no | Optional filter restricting the assertion to a subset of component types; omit for "all applicable" |

The `target` field accepts `component_type` literal values from the closed set:

`"claude_md"`, `"skill"`, `"hook"`, `"subagent"`, `"agents_md"`, `"memory"`

Values outside an assertion's applicable set are rejected at load time. An empty list `[]` is rejected — omit the field instead to mean "all applicable".

## Individual assertion classes

Each assertion class inherits the shape above. The `type` literal is fixed per class.

### `ImportsResolveAssertion`

> Assert that all @file references resolve to existing files.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `"imports_resolve"` | yes | Discriminator literal |
| `target` | `list[str] \| null` | no | Restrict to subset of applicable types (see [`assertions.md`](./assertions.md)) |

### `NoDuplicateRulesAssertion`

> Assert that no duplicate rule IDs exist across components.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `"no_duplicate_rules"` | yes | Discriminator literal |
| `target` | `list[str] \| null` | no | Restrict to subset of applicable types (see [`assertions.md`](./assertions.md)) |

### `FrontmatterValidAssertion`

> Assert that frontmatter parses and validates for all components.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `"frontmatter_valid"` | yes | Discriminator literal |
| `target` | `list[str] \| null` | no | Restrict to subset of applicable types (see [`assertions.md`](./assertions.md)) |

### `ScriptsExistAssertion`

> Assert that all script references point to existing files.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `"scripts_exist"` | yes | Discriminator literal |
| `target` | `list[str] \| null` | no | Restrict to subset of applicable types (see [`assertions.md`](./assertions.md)) |

### `ScriptsExecutableAssertion`

> Assert that all script references are executable.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `"scripts_executable"` | yes | Discriminator literal |
| `target` | `list[str] \| null` | no | Restrict to subset of applicable types (see [`assertions.md`](./assertions.md)) |

### `EventsRecognizedAssertion`

> Assert that all hook events are recognized Claude Code event names.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `"events_recognized"` | yes | Discriminator literal |
| `target` | `list[str] \| null` | no | Restrict to subset of applicable types (see [`assertions.md`](./assertions.md)) |

## Regenerating `schema.json`

`docs/schema.json` is a derived artifact. To regenerate it after modifying `TestSpecV2`:

```bash
uv run harness-test schema > docs/schema.json
```

The drift test `tests/test_schema_drift.py` fails CI if `docs/schema.json` ever drifts from the live model output.
