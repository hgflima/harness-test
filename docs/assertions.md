# Assertion Reference

This reference documents every static assertion available in DSL v2 JSON test specs. Each assertion validates a specific aspect of your Claude Code harness (CLAUDE.md, skills, hooks, subagents). Use this page to look up assertion names, what they check, which component types they apply to, and what failures look like.

For the overall spec format (`version`, `phase`, `assert` list), see [schema.md](./schema.md).

## Complete Example

A full v2 JSON test spec using all 6 static assertions:

```json
{
  "version": "2.0",
  "phase": "static",
  "description": "Full harness lint",
  "assert": [
    { "type": "imports_resolve" },
    { "type": "no_duplicate_rules" },
    { "type": "frontmatter_valid", "target": ["skill"] },
    { "type": "scripts_exist" },
    { "type": "scripts_executable" },
    { "type": "events_recognized" }
  ]
}
```

## The `target` Filter

Every assertion accepts an optional `target: list[str]` field to restrict which component types it runs against. Rules:

- **Omit `target`** to run the assertion against all applicable component types (the "applies to" set for that assertion).
- **Specify `target`** as a non-empty list of `component_type` values to filter to a subset.
- Values must come from the assertion's "Applies to" list; invalid values are rejected at load time.

> **Note on `agents_md` and `memory`:** The registry currently has no static rules mapped to these component types. An assertion targeting `agents_md` or `memory` is a trivial pass today — no validation runs, no failures are produced. This is intentional: future phases will add rules for these types.

<!-- divider -->

## `imports_resolve`

### Description

Assert that all @file references resolve to existing files.

### Applies to

- `claude_md`

### Example

```json
{ "type": "imports_resolve" }
```

### Fails when

- `broken-import` — an `@file:` reference in CLAUDE.md points to a non-existent path

<!-- divider -->

## `no_duplicate_rules`

### Description

Assert that no duplicate rule IDs exist across components.

### Applies to

- `claude_md`

### Example

```json
{ "type": "no_duplicate_rules" }
```

### Fails when

- `claude-md-duplicate-rules` — the same rule text appears more than once across CLAUDE.md files
- `claude-md-parse-error` — CLAUDE.md cannot be parsed (structural/syntax failure)

<!-- divider -->

## `frontmatter_valid`

### Description

Assert that frontmatter parses and validates for all components.

### Applies to

- `skill`
- `subagent`

### Example

```json
{ "type": "frontmatter_valid", "target": ["skill"] }
```

To validate both skills and subagents, omit `target`:

```json
{ "type": "frontmatter_valid" }
```

### Fails when

- `skill-invalid-effort` — a skill's `effort` value is not one of the allowed options
- `skill-invalid-field-type` — a skill frontmatter field has the wrong type (e.g., string vs list)
- `skill-missing-description` — a skill's frontmatter is missing the required `description` field
- `skill-parse-error` — a SKILL.md file cannot be parsed (YAML/frontmatter failure)
- `subagent-missing-description` — a subagent's frontmatter is missing the required `description` field
- `subagent-missing-name` — a subagent's frontmatter is missing the required `name` field
- `subagent-parse-error` — a subagent `.md` file cannot be parsed (YAML/frontmatter failure)

<!-- divider -->

## `scripts_exist`

### Description

Assert that all script references point to existing files.

### Applies to

- `hook`

### Example

```json
{ "type": "scripts_exist" }
```

### Fails when

- `broken-hook-script` — a hook script reference resolves to a broken path
- `hook-missing-script` — a hook's configured script path does not exist
- `hook-parse-error` — a hook entry in `settings.json` cannot be parsed

<!-- divider -->

## `scripts_executable`

### Description

Assert that all script references are executable.

### Applies to

- `hook`

### Example

```json
{ "type": "scripts_executable" }
```

### Fails when

- `hook-not-executable` — a hook's script file exists but lacks execute permission

<!-- divider -->

## `events_recognized`

### Description

Assert that all hook events are recognized Claude Code event names.

### Applies to

- `hook`

### Example

```json
{ "type": "events_recognized" }
```

### Fails when

- `hook-parse-error` — a hook entry in `settings.json` cannot be parsed
- `hook-unknown-event` — a hook's `event_type` is not a recognized Claude Code event name
