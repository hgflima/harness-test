# Phase 3: DSL v2 Models & Spec Loading - Context

**Gathered:** 2026-04-04
**Status:** Ready for planning

<domain>
## Phase Boundary

Users can write JSON test specs with `version: "2.0"` and `phase: "static"` that are parsed, strictly validated, and loaded alongside existing v1 YAML specs. Scope covers: new Pydantic v2 models in a separate module, version-dispatched spec loader, strict validation (`extra="forbid"`), and human-readable error output with "did you mean?" suggestions for unknown fields. Executing the assertions and wiring them to v1 validators is Phase 4.

</domain>

<decisions>
## Implementation Decisions

### Spec Organization
- **D-01:** v2 JSON specs coexist with v1 YAML specs in the same directory (`.harness-test/tests/`). No subdirectories by version.
- **D-02:** File extension alone differentiates versions — `my-test.yaml` (v1) and `my-test.json` (v2). No version suffix in filename.
- **D-03:** Discovery is flat (non-recursive) — `glob("*.json")` + `glob("*.yaml")` / `glob("*.yml")` at the tests directory root.
- **D-04:** `discover_test_specs()` returns a unified list of both formats. Dispatch happens in the loader, not in discovery.

### Version Dispatch
- **D-05:** Extension decides parser; `version` field in JSON confirms it. `.json` → v2 parser, `.yaml/.yml` → v1 parser. Post-parse, v2 validates `version: "2.0"`.
- **D-06:** JSON spec with `version: "1.0"` → hard error: `JSON specs require version: "2.0". Found "1.0". v1 uses YAML.`
- **D-07:** YAML spec with `version: "2.0"` → hard error: `v2 specs must be .json`. Aligns with REQUIREMENTS Out-of-Scope "YAML support for v2 DSL".
- **D-08:** Missing `version` or `phase` in JSON → standard Pydantic validation error (required field missing). Formatter shows field path, expected type, received value.

### Error Style (VAL-02, VAL-03)
- **D-09:** Error format follows ruff/mypy style: `file:line path → error: message | expected: X | received: Y | hint: did you mean "Z"?`. Dense, terminal-friendly, familiar to Python devs.
- **D-10:** Colors via Rich (errors red, hints yellow/blue, paths gray). Respects `NO_COLOR` env var. Consistent with existing CLI formatter/Live usage.
- **D-11:** "Did you mean?" uses `difflib.get_close_matches` from stdlib (cutoff 0.6, top 1-3 matches). No external fuzzy-matching dependency.
- **D-12:** "Did you mean?" applies ONLY to unknown field names (triggered by Pydantic `extra="forbid"`). Not to enum values, phase names, or version strings in Phase 3 scope — VAL-03 explicitly says "unknown fields".

### Extensibility
- **D-13:** Assertion types are hardcoded as a closed Literal union with the 6 known names: `imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`. YAGNI — Phase 4 ships the registry, no runtime registration needed.
- **D-14:** Phase field is `Literal["static"]` only. Other phases (behavioral, statistical) will extend this literal in future milestones (DSL-F01). Phase 3 rejects anything other than `"static"`.
- **D-15:** v2 models live in a new module `src/harness_test/models/test_spec_v2.py`. v1 `test_spec.py` stays untouched. Zero risk to the 218 passing tests.
- **D-16:** v2 assertion union uses the same discriminated-union pattern as v1 — `Annotated[StaticAssertion1 | StaticAssertion2 | ..., Field(discriminator="type")]`. Consistent with `HarnessComponent` and v1 `Assertion`.
- **D-17:** Each static assertion class carries `target: list[str] | None = None` from Phase 3 onward. Shape is ready for BRG-02 (Phase 4) without forcing Phase 3 to implement the filter logic.
- **D-18:** Static assertion classes carry only `type` + `target`. No extra parameters — the 6 static assertions are boolean calls against v1 validators, no tuning needed.
- **D-19:** v2 `TestCase` is simple: `version`, `phase`, `description` (optional), `assert: list[StaticAssertion]`. One JSON file = one set of assertions (no nested tests list like v1 `TestSuite`).
- **D-20:** v2 has no `harness` field. Static validation runs against the whole project; `target` filters by `component_type` (Phase 4).

### Claude's Discretion
- Exact Pydantic config plumbing for `extra="forbid"` (ConfigDict vs model-level config)
- Internal helper structure for error formatting (single formatter fn vs small class)
- Rich style tokens/theme details for colored output
- Test file naming in `tests/test_spec_loader_v2.py` or similar

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project planning
- `.planning/REQUIREMENTS.md` §v2.0 Requirements — DSL-01, VAL-01, VAL-02, VAL-03 definitions for Phase 3
- `.planning/REQUIREMENTS.md` §Out of Scope — "YAML support for v2 DSL" constraint (drives D-07)
- `.planning/ROADMAP.md` §Phase 3 — goal, success criteria, depends-on chain
- `.planning/PROJECT.md` §Current Milestone — milestone context and constraints

### Existing v1 code patterns (to mirror for v2)
- `src/harness_test/models/test_spec.py` — v1 `TestSuite`, `TestCase`, discriminated `Assertion` union pattern to replicate
- `src/harness_test/models/component.py` — canonical discriminated-union pattern (`HarnessComponent`) v2 follows
- `src/harness_test/spec_loader.py` — existing YAML loader and `_format_validation_errors()` helper to extend for v2
- `src/harness_test/models/__init__.py` — package re-exports (v2 models should be added here)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Discriminated union pattern** (`models/component.py`, `models/test_spec.py`): `Annotated[A | B | C, Field(discriminator="field")]` — v2 assertion union reuses this exact shape.
- **`_format_validation_errors()`** (`spec_loader.py:89`): converts Pydantic `ValidationError` to multi-line output with field paths. v2 error formatter can extend or wrap this with Rich styling and "did you mean?" suffixes.
- **`discover_test_specs()`** (`spec_loader.py:48`): existing flat-glob discovery. Extend to include `*.json` alongside `*.yaml/*.yml`.
- **Rich console usage** (already in `reporter/`, `cli.py`): established pattern for colored terminal output.
- **`difflib.get_close_matches`**: Python stdlib, no new dependency.

### Established Patterns
- All data crosses module boundaries as Pydantic models (per CLAUDE.md) — v2 models follow the same rule.
- YAML parsing uses `ruamel.yaml` (not PyYAML); JSON will use stdlib `json` module.
- Exit codes: 0 success / 1 failures / 2 runtime-or-config error — version dispatch failures are config errors (exit 2).
- Pydantic v2 is already in use — `extra="forbid"` via `model_config = ConfigDict(extra="forbid")`.

### Integration Points
- `src/harness_test/spec_loader.py` — `load_test_spec()` becomes a dispatcher that routes by extension to v1 or v2 loaders.
- `src/harness_test/models/__init__.py` — add v2 exports (TestSpecV2, StaticAssertion union, individual assertion classes).
- `tests/test_spec_loader.py` — existing 218-test suite must stay green; v2 tests go in a new file.
- `src/harness_test/cli.py` — currently calls `load_all_specs()`; no change needed because v2 is additive.

### Constraints From Existing Code
- v1 `TestSuite` has `version: str = "1.0"` default — v2 dispatch cannot rely on the default; must validate `version == "2.0"` explicitly.
- The 218 existing tests exercise v1 parsing — any change to shared discovery or loader paths must remain backward-compatible.

</code_context>

<specifics>
## Specific Ideas

- Error format preview the user selected:
  ```
  spec.json:12:tests[0].assert[2].type
    error: invalid value
    expected: one of [imports_resolve, no_duplicate_rules, ...]
    received: 'import_resolve'
    hint: did you mean 'imports_resolve'?
  ```
- The 6 static assertion names are fixed by REQUIREMENTS (BRG-01): `imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`.
- v2 JSON specs should read like a thin declarative contract — minimal fields, strict validation, no procedural steps.

</specifics>

<deferred>
## Deferred Ideas

- **"Did you mean?" for enum values** (e.g., `import_resolve` → `imports_resolve`) — out of scope for VAL-03 (field-name-only). Revisit in Phase 5/docs phase if needed.
- **Runtime-registered assertion types** — deferred to DSL-F01 (future milestone). Phase 3 hardcodes the 6 known assertions.
- **Backward-compat v1 YAML → v2 JSON migration tool** — explicitly Out of Scope per REQUIREMENTS.md.
- **Shared base classes between v1 and v2** — considered and rejected (D-15). v1 stays frozen; v2 stands alone.
- **Color themes / customization for error output** — Rich defaults are fine for v2.0; revisit only if users ask.
- **Recursive spec discovery** — flat discovery keeps the mental model simple; revisit if users request nested organization.

</deferred>

---

*Phase: 03-dsl-v2-models-spec-loading*
*Context gathered: 2026-04-04*
