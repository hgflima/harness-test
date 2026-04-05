---
status: testing
phase: 04-static-execution-bridge-cli
source: [04-01-SUMMARY.md, 04-02-SUMMARY.md, 04-03-SUMMARY.md]
started: 2026-04-05T00:00:00Z
updated: 2026-04-05T00:00:00Z
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

number: 1
name: schema command outputs JSON Schema to stdout
expected: |
  Running `uv run harness-test schema` prints a valid JSON Schema document to stdout (starts with `{`, contains `"$defs"`, `"type": "object"`), exits with code 0, and emits no Rich ANSI codes (clean pipeable output).
awaiting: user response

## Tests

### 1. schema command outputs JSON Schema to stdout
expected: Running `uv run harness-test schema` prints a valid JSON Schema document to stdout (starts with `{`, contains `"$defs"`, `"type": "object"`), exits with code 0, and emits no Rich ANSI codes (clean pipeable output).
result: [pending]

### 2. schema command --help text
expected: Running `uv run harness-test schema --help` prints Typer usage text for the schema command and exits 0. No positional arguments should be accepted.
result: [pending]

### 3. schema command pipes cleanly to file and jq
expected: Running `uv run harness-test schema > /tmp/ht-schema.json && jq '."$defs" | keys | length' /tmp/ht-schema.json` produces `/tmp/ht-schema.json` that jq parses without errors and reports 6 entries in `$defs` (one per v2 assertion class). Additional checks — `jq '.properties.version.const' /tmp/ht-schema.json` returns `"2.0"` and `jq '.properties.phase.const'` returns `"static"`.
result: [pending]

### 4. run static with v2 JSON spec dispatches through bridge
expected: With a v2 JSON spec file (version 2.0, phase "static") in a test project's `.harness-test/specs/`, running `uv run harness-test run static --project-dir <path>` prints a "Static specs" section (in addition to "Legacy validation"). The Static specs table shows columns `Spec | Assertion | Target | Status | Checked | Findings` with one row per assertion in the spec.
result: [pending]

### 5. Two-section output when both v1 YAML and v2 JSON specs exist
expected: With both a v1 YAML spec and a v2 JSON spec present in the same project, `uv run harness-test run static` displays two clearly-separated sections in order: "Legacy validation" first (v1 table), then "Static specs" (v2 table). Both sections render their own results independently.
result: [pending]

### 6. Failing v2 assertion shows FAIL row with indented findings
expected: When a v2 spec assertion fails (e.g., targets a component that has a validator violation), the Static specs table row shows red `FAIL` status and below the table you see indented detail rows in the format `file: message (rule_id)` listing each finding produced by the assertion.
result: [pending]

### 7. Exit code 1 when a v2 assertion fails
expected: With a v2 spec that has at least one failing assertion, `uv run harness-test run static; echo $?` prints `1` (distinct from 0 for all-pass and 2 for config/load errors). A passing-only run prints `0`.
result: [pending]

### 8. Malformed v2 JSON spec exits with code 2
expected: A v2 spec file containing invalid JSON (e.g., trailing comma, unclosed brace) causes `uv run harness-test run static` to print a clear red error message identifying the malformed file and exit with code 2 (not 1). The loader's `ValueError` is surfaced in the output.
result: [pending]

### 9. v2 spec with invalid target exits with code 2 naming allowed set
expected: A v2 spec with `target: ["invalid_type"]` on an assertion causes `uv run harness-test run static` to print a Pydantic validation error that names both the invalid value (`invalid_type`) and the allowed set of component_types (e.g., `claude_md`, `skill`, `subagent`, `hook`, `agents_md`). Exit code is 2.
result: [pending]

### 10. --json output follows new combined contract
expected: Running `uv run harness-test run static --json` emits a single JSON document to stdout (no Rich markup) with top-level keys `legacy` (containing `findings`, `components_checked`, etc.) and `static_specs` (an array, one entry per v2 spec with `spec_file`, `assertion_results`, `passed`, `duration_seconds`). Piping through `jq` parses cleanly.
result: [pending]

## Summary

total: 10
passed: 0
issues: 0
pending: 10
skipped: 0

## Gaps

[none yet]
