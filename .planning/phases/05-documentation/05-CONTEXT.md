# Phase 5: Documentation - Context

**Gathered:** 2026-04-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Ship the assertion reference doc and schema documentation that satisfy DOC-01 and DOC-02. Dual audience: (1) humans writing v2 JSON test specs and (2) the Phase 6 generate wizard's system prompt. Scope covers: `docs/assertions.md` (one entry per static assertion), `docs/schema.md` (prose walkthrough of the v2 contract), and a committed `docs/schema.json` artifact generated from `TestSpecV2`. Out of scope: the wizard itself (Phase 6), user guide / getting-started narrative beyond README.md, v1 YAML docs, cross-model documentation.

**Carrying forward from earlier phases** (locked decisions):
- **Phase 3 D-13 / D-14** — 6 static assertion names are fixed: `imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`. Phase is `Literal["static"]` only.
- **Phase 3 D-19 / D-20** — v2 spec shape is `version`, `phase`, optional `description`, `assert: list[StaticAssertion]`. No `harness` field.
- **Phase 4 D-02 / D-23 / D-24** — `target` accepts closed set of `component_type` literals. Today `claude_md`, `skill`, `hook`, `subagent` have rules; `agents_md` and `memory` assertions would pass trivially. Document this explicitly in the assertion reference.
- **Phase 4 D-21 / D-22** — `harness-test schema` already emits `TestSpecV2.model_json_schema()` to stdout via raw `print()`. Pydantic field docstrings become schema `description`s.

</domain>

<decisions>
## Implementation Decisions

### Documentation Location & Structure
- **D-01:** Create a new top-level `docs/` directory. Ship two files: `docs/assertions.md` (DOC-01) and `docs/schema.md` (DOC-02). Canonical user-facing doc home; keeps README.md lean and gives the wizard a stable path to load from.
- **D-02:** No per-assertion files, no combined reference. Two files, matching the two requirements cleanly.
- **D-03:** Also ship `docs/schema.json` — committed artifact generated from `TestSpecV2.model_json_schema(mode='validation')`. Lives next to `docs/schema.md`. Enables `$schema` pointer for IDE autocomplete in user spec files and gives the wizard an offline artifact that doesn't require calling the CLI.

### Assertion Reference Shape (`docs/assertions.md`)
- **D-04:** Every assertion entry carries these fields: **name**, **one-line description**, **applies to** (component_types from registry), **JSON example** (minimal snippet), and **fails when** (the underlying validator rule_ids from `runner_v2/registry.py`). "Fails when" teaches users what failures look like and gives the wizard richer context than DOC-01's bare minimum.
- **D-05:** Stable H2+H3 structure — every assertion is an H2 section with identical H3 subsections in this order: `### Description` / `### Applies to` / `### Example` / `### Fails when`. Phase 6 wizard relies on this predictable shape for reliable extraction; humans get predictable scanning.
- **D-06:** JSON examples are **minimal per-assertion snippets** — each assertion shows only itself inline, e.g. `{"type": "imports_resolve"}` or `{"type": "frontmatter_valid", "target": ["skill"]}`. Plus **one complete `TestSpecV2` example** near the top of the page showing the full wrapping contract (version/phase/assert). Users copy-paste the top example and the per-assertion snippets.
- **D-07:** For each assertion, include at least one example that demonstrates the `target` filter when the registry defines more than one `component_type` for it (currently only `frontmatter_valid` covers multiple: `skill`, `subagent`). Keep other assertions' examples without `target` to model the "absence means all applicable" pattern.
- **D-08:** Document the `agents_md` / `memory` trivial-pass edge case (Phase 4 D-24) explicitly as a short note near the Applies-to tables — users targeting those types today get empty results.

### Schema Documentation (`docs/schema.md` + `docs/schema.json`)
- **D-09:** `docs/schema.md` uses **prose + per-model field tables** format. Walk the reader through the v2 contract top-down: `TestSpecV2` first, then the discriminated union mechanism, then each of the 6 assertion classes. Each model gets its own markdown table with columns: `Field | Type | Required | Description`.
- **D-10:** `docs/schema.json` is generated from `TestSpecV2.model_json_schema(mode='validation')` — identical to `harness-test schema` output. Commit the pretty-printed file (stable newline-terminated JSON).
- **D-11:** **Drift test is mandatory** — add a test in `tests/test_schema_drift.py` that regenerates the schema from `TestSpecV2` and `assert` it matches the committed `docs/schema.json` byte-for-byte (after normalization). Fails CI on drift; a regeneration script or `nox` task makes updates trivial.
- **D-12:** `docs/schema.md` references `docs/schema.json` as the canonical machine-readable artifact, and references `harness-test schema` as the runtime equivalent. Both paths produce identical output by construction (D-11 enforces this).

### Wizard Consumption Format (Phase 6 integration)
- **D-13:** Phase 6 wizard loads `docs/assertions.md` and `docs/schema.json` **verbatim** into the Agent SDK system prompt. No markdown parser, no Python constants mirror. Single source of truth stays in the docs; the wizard and humans see identical content.
- **D-14:** Phase 5 does NOT ship the wizard loader helper — that's Phase 6 scope. Phase 5's obligation is to keep the files parseable/loadable: stable H2+H3 structure (D-05), bounded file sizes, and a JSON Schema artifact that round-trips cleanly.
- **D-15:** Phase 5 validates wizard-readiness via one smoke test: load `docs/assertions.md` as a string, assert all 6 assertion names appear as H2 headings and each section contains the four mandated H3 subsections. Cheap invariant that protects Phase 6.

### Claude's Discretion
- Exact Rich/markdown styling inside tables and code fences (follow README.md conventions).
- Whether `docs/schema.json` is checked in via a small helper script (`scripts/regen-schema.py`) or committed directly with a Makefile/nox task.
- Specific rule_id → plain-English mapping for "Fails when" bullets (stay close to validator docstrings).
- Whether the "complete TestSpecV2 example" at the top of `docs/assertions.md` shows 2-3 assertions or all 6.
- Test file naming/layout under `tests/` (mirror src structure per CLAUDE.md).
- Whether to add a top-of-file `<!-- generated from ... -->` comment in `docs/schema.json`.

### Folded Todos
No todos folded — `todo match-phase "5"` returned 0 matches.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project planning
- `.planning/REQUIREMENTS.md` §v2.0 Requirements — DOC-01, DOC-02 definitions
- `.planning/REQUIREMENTS.md` §Out of Scope — "Natural language assertions", "Cross-phase assertion dependencies" (keep docs scope tight)
- `.planning/ROADMAP.md` §Phase 5 — goal + success criteria, plus Phase 6 dependency chain
- `.planning/ROADMAP.md` §Phase 6 — confirms wizard reads docs as system prompt context
- `.planning/PROJECT.md` §Current Milestone — milestone context and solo-developer constraint
- `.planning/phases/03-dsl-v2-models-spec-loading/03-CONTEXT.md` — Phase 3 decisions on assertion names, phase literal, v2 spec shape
- `.planning/phases/04-static-execution-bridge-cli/04-CONTEXT.md` — Phase 4 decisions on registry, target validation, schema command

### v2 models + registry to document
- `src/harness_test/models/test_spec_v2.py` — `TestSpecV2`, 6 `*Assertion` classes, `STATIC_ASSERTION_BY_TAG`, field docstrings that schema descriptions come from
- `src/harness_test/runner_v2/registry.py` — `ASSERTION_REGISTRY` = source of truth for `component_types` + `rule_ids` per assertion (drives "Applies to" + "Fails when" content)
- `src/harness_test/models/component.py` — `component_type` Literal values (closed set used in `target`)

### v1 validator rule_ids referenced in "Fails when"
- `src/harness_test/validator/claude_md.py` — `broken-import`, `claude-md-duplicate-rules`, `claude-md-parse-error`
- `src/harness_test/validator/references.py` — `broken-import`, `broken-hook-script`
- `src/harness_test/validator/hooks.py` — `hook-missing-script`, `hook-not-executable`, `hook-unknown-event`, `hook-parse-error`
- `src/harness_test/validator/skills.py` — `skill-parse-error`, `skill-missing-description`, `skill-invalid-field-type`, `skill-invalid-effort`
- `src/harness_test/validator/subagents.py` — `subagent-parse-error`, `subagent-missing-name`, `subagent-missing-description`

### Schema command implementation (round-trip reference)
- `src/harness_test/cli.py` §`schema` command — Phase 4 D-21/D-22 implementation using `print()` and `model_json_schema(mode='validation')`

### Existing docs to align with
- `README.md` — formatting conventions (tables, code fences, badge styling) that `docs/*.md` should mirror
- `agent_docs/architecture.md` — existing long-form markdown doc in the repo; structure reference

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`ASSERTION_REGISTRY`** (`src/harness_test/runner_v2/registry.py`) — already maps each assertion to `component_types` + `rule_ids`. Drives the "Applies to" and "Fails when" content in `docs/assertions.md` directly. Docs generation can import this frozen mapping rather than duplicating strings.
- **`TestSpecV2.model_json_schema()`** (`src/harness_test/models/test_spec_v2.py`) — Pydantic v2 auto-generates the JSON Schema. `docs/schema.json` is a literal dump of this, keeping single source of truth.
- **Pydantic field docstrings** — already exist on assertion classes (e.g., "Assert that all @file references resolve to existing files"). Schema descriptions propagate from here; `docs/schema.md` tables can quote them verbatim.
- **`STATIC_ASSERTION_BY_TAG` + `DISCRIMINATOR_TAGS`** (`models/test_spec_v2.py`) — enumerates the 6 assertion tags for doc-page invariant tests (D-15) and for driving any regen script.
- **`harness-test schema` CLI** (`cli.py`, Phase 4) — emits identical output to `docs/schema.json` via `print()`. Drift test (D-11) can shell out to this OR call the model directly.

### Established Patterns
- Pydantic models everywhere (CLAUDE.md convention) — docs describe Pydantic models as they exist, not redefined shapes.
- Tests mirror `src/` structure (CLAUDE.md) — `tests/test_schema_drift.py` lives at `tests/` root since docs are project-level.
- README.md tables + fenced code blocks — proven patterns to reuse for `docs/*.md` consistency.
- No existing `docs/` directory — Phase 5 creates the convention. Future docs land here.

### Integration Points
- `tests/` — new `test_schema_drift.py` + a small doc-structure test for `docs/assertions.md`.
- `pyproject.toml` — may need a `docs/` inclusion if the package publishes docs. For now docs are project-level, not packaged.
- `README.md` §Getting Started — add a "Documentation" link pointing to `docs/assertions.md` and `docs/schema.md`. Minor touch, not a rewrite.
- `docs/schema.json` — IDE consumers can reference it via `$schema` pointer in their JSON spec files (nice-to-have documentation tip).

### Constraints From Existing Code
- 270+ passing tests must stay green. Docs don't touch runtime code; only new test files are added.
- `runner_v2/registry.py` must not import from `harness_test.*` (per Phase 4 research Pitfall 6). Doc-generation scripts importing the registry are fine since they live outside runtime import chains.
- Pydantic v2 schema output is stable but not hand-editable — `docs/schema.json` is a derived artifact, drift test enforces that it stays derived.

</code_context>

<specifics>
## Specific Ideas

- **`docs/assertions.md` section template per assertion:**
  ```markdown
  ## `imports_resolve`

  ### Description
  Assert that all @file references in CLAUDE.md resolve to existing files.

  ### Applies to
  - `claude_md`

  ### Example
  ```json
  { "type": "imports_resolve" }
  ```

  ### Fails when
  - `broken-import` — an `@file:` reference points to a non-existent path
  ```

- **Top-of-page complete spec example in `docs/assertions.md`:**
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

- **Schema drift test sketch:**
  ```python
  def test_schema_json_matches_model():
      from harness_test.models.test_spec_v2 import TestSpecV2
      import json
      live = json.dumps(TestSpecV2.model_json_schema(mode="validation"), indent=2, sort_keys=True) + "\n"
      committed = Path("docs/schema.json").read_text()
      assert live == committed, "docs/schema.json is stale — run scripts/regen-schema.py"
  ```

- **Doc-structure smoke test sketch:**
  ```python
  def test_assertions_doc_has_all_six_sections():
      content = Path("docs/assertions.md").read_text()
      for tag in DISCRIMINATOR_TAGS:
          assert f"## `{tag}`" in content
          # Each assertion section contains the four mandated H3 subsections
  ```

- `docs/schema.md` structure sketch: Intro → `TestSpecV2` table → Discriminated union note → 6 assertion tables (one per class, identical columns).

</specifics>

<deferred>
## Deferred Ideas

- **Getting-started tutorial / "Write your first v2 spec" guide** — separate user-onboarding content; README.md already covers quick-start for static + behavioral. Revisit if users ask for a longer walkthrough.
- **Examples gallery / cookbook** (multiple real-world spec patterns) — useful for adoption but out of DOC-01/DOC-02 scope. Add to backlog.
- **Per-assertion migration notes from v1 YAML → v2 JSON** — users bring existing v1 specs; explaining "how to rewrite your YAML as v2 JSON" is genuinely useful but explicitly Out of Scope per REQUIREMENTS.md ("Automatic v1→v2 migration").
- **Auto-generate `docs/assertions.md` from registry + model docstrings** — tempting, but hand-written prose is clearer for humans and easier to iterate on. Drift test covers `schema.json` only; assertions.md stays hand-curated with a structure invariant test.
- **CLI command `harness-test docs` to render docs inline** — could ship later; `docs/*.md` on GitHub covers discoverability.
- **Documenting future phases' vocabulary** (`phase: "behavioral"`, `phase: "statistical"`) — deferred to their respective milestones (DSL-F01).
- **IDE integration guide** ($schema usage, VSCode config) — separate doc, add to backlog.
- **Localization of docs** — English-only for v2.0.

### Reviewed Todos (not folded)
None — no pending todos matched this phase.

</deferred>

---

*Phase: 05-documentation*
*Context gathered: 2026-04-05*
