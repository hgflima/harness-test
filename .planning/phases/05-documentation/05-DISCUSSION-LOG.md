# Phase 5: Documentation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-05
**Phase:** 05-documentation
**Mode:** discuss
**Areas discussed:** Doc location & structure, Assertion reference shape, Schema doc format, Wizard consumption format

---

## Doc Location & Structure

### Q1: Where should the Phase 5 docs live?

| Option | Description | Selected |
|--------|-------------|----------|
| New docs/ directory (Recommended) | Create docs/assertions.md + docs/schema.md. Canonical place for user-facing docs, keeps README.md lean, matches Python project convention. | ✓ |
| Root-level files | ASSERTIONS.md + SCHEMA.md at project root. More discoverable but clutters root. | |
| Inside agent_docs/ | Put docs next to architecture.md. Mixes user-facing + agent-facing docs. | |
| Expand README.md sections | Add sections to existing README. Single entry point but bloats README and complicates wizard consumption. | |

**User's choice:** New docs/ directory
**Notes:** Establishes a canonical home for user-facing docs without touching README or agent_docs.

### Q2: One combined file or separate files per doc type?

| Option | Description | Selected |
|--------|-------------|----------|
| Two files: assertions + schema (Recommended) | docs/assertions.md + docs/schema.md. Matches DOC-01 + DOC-02 cleanly. | ✓ |
| Single combined reference.md | One docs/reference.md with both sections. Simpler but couples two concerns. | |
| Per-assertion file + one schema file | docs/assertions/*.md ×6 + docs/schema.md. Granular but scatters 6 short entries. | |

**User's choice:** Two files: assertions + schema
**Notes:** One file per requirement — clean mapping from DOC-01 → assertions.md, DOC-02 → schema.md.

---

## Assertion Reference Shape

### Q1: What fields per assertion entry in docs/assertions.md?

| Option | Description | Selected |
|--------|-------------|----------|
| Name + description + types + example (DOC-01 minimum) | Exactly DOC-01 requires. Fastest to write. | |
| Add failure modes (Recommended) | Above + "What fails this assertion" with rule_ids. More context for users and wizard. | ✓ |
| Add failure modes + target filter examples | Above + per-assertion target examples. Most comprehensive. | |

**User's choice:** Add failure modes
**Notes:** Users learn what failures look like; wizard gets richer context. Target filter examples are handled in D-07 (at least one multi-type assertion shows target usage).

### Q2: Depth of JSON examples — per assertion or per spec?

| Option | Description | Selected |
|--------|-------------|----------|
| Minimal per-assertion snippets (Recommended) | Each section shows only that one assertion inline. Plus one complete spec example on the page. | ✓ |
| Full TestSpecV2 example per assertion | Every entry shows whole wrapping spec. Repetitive but standalone. | |
| Only one complete spec example | Single end-to-end example, sections reference by line number. Compact but harder to copy-paste. | |

**User's choice:** Minimal per-assertion snippets
**Notes:** Keeps per-assertion entries scannable; top-of-page complete spec shows the full contract once.

---

## Schema Doc Format

### Q1: Should docs/schema.json be committed to the repo alongside docs/schema.md?

| Option | Description | Selected |
|--------|-------------|----------|
| Commit schema.json + drift test (Recommended) | Generate from TestSpecV2.model_json_schema() and commit. Test fails on drift. IDE autocomplete + offline wizard artifact. | ✓ |
| No static file — docs/schema.md only | Just explain the harness-test schema command. Zero drift risk. | |
| Commit schema.json without drift test | Ship for convenience but rely on manual regen. Can silently drift. | |

**User's choice:** Commit schema.json + drift test
**Notes:** Drift test is mandatory (D-11). Enables $schema pointer for IDE support.

### Q2: How should docs/schema.md present the schema structure?

| Option | Description | Selected |
|--------|-------------|----------|
| Prose + field tables (Recommended) | Human walkthrough + markdown table per model with Field/Type/Required/Description columns. | ✓ |
| Embedded raw JSON Schema blocks | Show schema command output chunks with prose. Faithful but dense. | |
| Cheatsheet format | Compact one-line per field in a single table. Smallest footprint; less explanation. | |

**User's choice:** Prose + field tables
**Notes:** Humans skim easily, wizard can parse tables, matches README.md conventions.

---

## Wizard Consumption Format

### Q1: How should the Phase 6 wizard consume these docs?

| Option | Description | Selected |
|--------|-------------|----------|
| Load markdown files directly into system prompt (Recommended) | Wizard reads docs verbatim. Single source of truth; no parser. | ✓ |
| Extract to Python constants | Wizard parses markdown and builds ASSERTION_DOCS dict. Robust but adds parser maintenance. | |
| Hybrid: schema.json verbatim + Python summaries | schema.json raw + ASSERTION_SUMMARY Python constant. | |

**User's choice:** Load markdown files directly into system prompt
**Notes:** Keeps docs/*.md as single source of truth. Phase 6 just reads the files.

### Q2: Should docs/assertions.md be structured for reliable parsing, or free-form prose?

| Option | Description | Selected |
|--------|-------------|----------|
| Stable H2+H3 structure per assertion (Recommended) | Identical headings per section. Reliable wizard extraction + predictable human scanning. | ✓ |
| Free-form prose | Write naturally, let Claude figure it out at wizard time. | |

**User's choice:** Stable H2+H3 structure per assertion
**Notes:** D-05 locks the structure: Description / Applies to / Example / Fails when. Smoke test (D-15) enforces the invariant.

---

## Claude's Discretion

- Rich/markdown styling within tables and code fences
- Whether docs/schema.json is regenerated via a script or Makefile/nox target
- rule_id → plain-English mapping phrasing (stay close to validator docstrings)
- Number of assertions shown in the top-of-page complete spec example (2-3 vs all 6)
- Test file naming and layout under tests/
- Whether docs/schema.json includes a generated-from header comment

## Deferred Ideas

- Getting-started tutorial / "Write your first v2 spec"
- Examples gallery / cookbook
- Per-assertion v1 YAML → v2 JSON migration notes (explicitly Out of Scope in REQUIREMENTS)
- Auto-generate docs/assertions.md from registry (rejected — hand-written prose is clearer)
- harness-test docs CLI command
- Documentation for future phases (behavioral, statistical)
- IDE integration guide ($schema usage, VSCode config)
- Docs localization

## Reviewed Todos (not folded)
None — no pending todos matched this phase (`todo match-phase "5"` returned 0 results).
