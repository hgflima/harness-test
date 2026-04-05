# Phase 6: Generate Wizard - Context

**Gathered:** 2026-04-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Users can run `harness-test generate <harness-file>` to have Claude generate a valid v2 JSON test spec for a specific harness component. The wizard (a) reads the target harness file, (b) scans the project if needed for related context, (c) calls the Agent SDK with `docs/assertions.md` + `docs/schema.json` as system-prompt context, (d) shows a brief explanation plus a draft spec, (e) enters a refine loop until the user accepts, (f) validates the draft against v2 Pydantic models (auto-retrying on failure), and (g) writes the spec to `.harness-test/tests/` (or stdout when `--dry-run`). Scope is bounded to generation UX, validation loop, and file I/O — behavioral/statistical generation, batch mode, and v1 YAML generation are explicitly out of scope.

**Carrying forward from earlier phases** (locked decisions):
- **Phase 3 D-01 / D-02** — v2 specs live in `.harness-test/tests/` with `.json` extension.
- **Phase 3 D-15** — v2 work lives in new modules; v1 code stays frozen.
- **Phase 4 D-21 / D-22** — JSON output uses raw `print()` (CLAUDE.md convention), not `console.print()`.
- **Phase 4 D-24** — `agents_md` and `memory` component types have no registry rules today; assertions against them trivially pass.
- **Phase 5 D-13** — Wizard loads `docs/assertions.md` + `docs/schema.json` **verbatim** into the Agent SDK system prompt (no parsers, no mirror constants).
- **Phase 5 D-15** — `docs/assertions.md` H2+H3 structure is protected by a test invariant, so verbatim loading is safe.
- **STATE.md Blockers** — Use Agent SDK `query()` only, not `ClaudeSDKClient`, to avoid bugs #560 (session leaks) and #603 (rate-limit crashes).

</domain>

<decisions>
## Implementation Decisions

### Input Resolution
- **D-01:** `<harness-file>` is a **filesystem path** to a specific harness component file (e.g., `skills/foo/SKILL.md`, `CLAUDE.md`, a hook script referenced from `settings.json`, `.claude/agents/foo.md`). Not a type keyword, not a "scan all" argument. One path → one spec.
- **D-02:** The wizard **reuses `scan_project()`** to identify the component and its `component_type`. It iterates the scanned components, matches the argument's resolved path against each `component.path`, and reads `component_type` from the matched `HarnessComponent`. Zero duplication with scanner logic; automatically inherits `parse_error` handling.
- **D-03:** If the resolved component is `agents_md` or `memory` (types with no registry rules today per Phase 4 D-24) → **refuse with exit 2** and a clear message: "No static assertions currently apply to `agents_md` / `memory` components. Pass a CLAUDE.md, SKILL.md, hook script, or subagent file." Prevents users from generating trivially-passing specs that test nothing.
- **D-04:** If the argument resolves to **no recognized harness component** → **fail fast with exit 2**. Message lists expected targets ("Expected: CLAUDE.md, SKILL.md, hook script from settings.json, or `.claude/agents/*.md`"). Matches existing CLI exit-code convention (2 = config/runtime error).

### Interaction Model (Refine-Loop Wizard)
- **D-05:** Flow shape is a **refine loop**, not one-shot:
  1. Wizard reads the target harness file.
  2. Scans the project if needed to pull context about related components (e.g., when generating for a hook, read `settings.json`; for CLAUDE.md, optionally read its `@file:` references).
  3. Agent emits a **brief summary** (2–3 sentences) explaining what it understood about the component and why it picked its assertions.
  4. Agent shows the draft spec (JSON).
  5. User refines in a loop until they accept.
- **D-06:** Default assertion scope: **agent decides based on the docs**, not deterministically filtered by the registry. The agent receives `docs/assertions.md` + `docs/schema.json` + component metadata + the component file content, and picks the assertions + `target` values that fit. Matches the "wizard" spirit of WIZ-01 ("guides the user to generate a valid JSON spec") and lets the agent reason about the user's intent from the component's actual content.
- **D-07:** The refine menu offers **structured choices plus an `$EDITOR` escape hatch**:
  ```
  1) Accept
  2) Remove an assertion
  3) Add target filter to an assertion
  4) Regenerate with a hint (free-text)
  5) Edit in $EDITOR
  [1]:
  ```
  Structured actions cover the common refinements; option 5 opens the current draft in `$EDITOR` for power users who want direct JSON edits. After any refinement (options 2–5), re-run validation; after 2–4, re-call the agent with the updated context.
- **D-08:** Refinement is **unbounded until the user accepts**. Users hit Enter (or pick "1) Accept") to commit; Ctrl+C aborts without writing. No hard turn cap. Cost summary at the end totals the whole session (Plan checker caveat: display cumulative cost per turn too so users can self-regulate).
- **D-09:** Agent's "explains what it understands" step is a **brief 2–3 sentence summary** above the draft. Example: "This is a skill (`SKILL.md`). Frontmatter failures are the most common skill issue, so I included `frontmatter_valid` targeting skills. No scripts referenced, so I skipped `scripts_exist`." Sets context without overwhelming the user.
- **D-10:** Progress display during Agent SDK calls is a **Rich spinner** ("Generating spec…", "Regenerating…", "Retrying after validation error…"). After each call, print a one-line cost summary like Phase 2 behavioral tests: `Tokens: X | Cost: $Y.ZZ`. No streaming text output — the JSON-producing nature makes streaming noisy.
- **D-11:** On accept, the wizard **shows the final spec with syntax highlighting** and prompts `Write to <path>? [Y/n]`. `--yes` / `--force` flag skips the prompt (scripting path). `--dry-run` bypasses the prompt entirely and emits to stdout.
- **D-12:** Agent SDK session model is **fresh `query()` per turn**, rebuilding the full prompt each time (docs + original file + previous draft + user's latest feedback). No `ClaudeSDKClient` per STATE.md blocker. Slightly more tokens per turn, but avoids #560/#603 and keeps the wizard resilient to SDK session-state bugs.

### Validation Retry Loop (Success Criterion 3)
- **D-13:** When a draft fails `TestSpecV2` Pydantic validation, the wizard **auto-retries with the error as feedback**: "Your last output failed validation: `<formatted Pydantic error>`. Fix the error and emit the corrected JSON." User never sees the failure unless all retries exhaust — the success criterion (specs pass validation before being written) is met invisibly.
- **D-14:** **3 retry attempts** before giving up. Industry-standard budget; agent typically fixes on attempt 2. Worst case ~3× the first-attempt token cost.
- **D-15:** On retry exhaustion → **print the last Pydantic error + the failing JSON + total tokens/cost**, then `exit 1`. User can copy-paste the draft, edit manually, or re-run. Matches CLI exit-code convention.
- **D-16:** Retry budget **resets per refinement turn**. Each user-driven refinement turn gets its own fresh 3-attempt budget. Separates agent-driven correction (bug fix) from user-driven iteration (scope change). Keeps reasoning local to each turn.

### Output & Overwrite
- **D-17:** Default output path: **`.harness-test/tests/<basename>.json`**, derived from the harness file's basename (stem + `.json`). Examples: `skills/foo/SKILL.md` → `.harness-test/tests/foo.json`; `.claude/agents/reviewer.md` → `.harness-test/tests/reviewer.json`; `CLAUDE.md` → `.harness-test/tests/claude_md.json` (special case where basename would collide with v1 naming — use component_type). Tests directory is created if missing.
- **D-18:** Users override the default path via **`--output PATH` / `-o PATH`** flag (Typer Option). Matches the existing `--project-dir`/`-d` flag style in `cli.py`. Absent → derive from basename (D-17); present → write there.
- **D-19:** On output-path collision, the wizard **prompts: overwrite / rename / abort**. `--force` flag skips the prompt and overwrites silently (scripting path). `--dry-run` never writes, so collision prompting is bypassed. Safe interactive default + explicit scriptable override.
- **D-20:** `--dry-run` emits `json.dumps(spec.model_dump(by_alias=True), indent=2)` via **raw `print()`** to stdout (not `console.print()`). Matches CLAUDE.md convention and Phase 4 D-21 `schema` command pattern. Pipe-ready: `harness-test generate skills/foo/SKILL.md --dry-run > test.json`. The accept prompt (D-11) is skipped in dry-run.

### Claude's Discretion
- Exact Typer `Option`/`Argument` plumbing for `--dry-run`, `--output`/`-o`, `--force`/`--yes` flags.
- Rich theme/styling for the JSON preview (follow `reporter/formatter.py` conventions).
- Prompt text wording and menu rendering for the refine loop (numbered list vs Rich `Prompt.ask` with choices).
- Test file organization under `tests/` (mirror `src/` per CLAUDE.md — likely `tests/test_wizard.py` and `tests/wizard/` if the wizard becomes a package).
- JSON serialization details: key ordering, trailing newline, alias handling (`assert_` field needs `by_alias=True`).
- Temp-file strategy for `$EDITOR` integration (NamedTemporaryFile with `.json` suffix so editors enable JSON highlighting).
- Exact Agent SDK options to pass (`max_turns`, `permission_mode`, whether to reuse `setting_sources=["project"]` — wizard calls the agent *as a model*, not *as a harness-loading test runner*, so `setting_sources` likely omitted).
- Whether the wizard lives in `src/harness_test/wizard/` as a package or `src/harness_test/wizard.py` as a single module.

### Folded Todos
No todos folded — `todo match-phase "6"` returned 0 matches.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project planning
- `.planning/REQUIREMENTS.md` §v2.0 Requirements — WIZ-01, WIZ-02 definitions and acceptance criteria
- `.planning/REQUIREMENTS.md` §Out of Scope — "Natural language assertions", "Runtime assertion plugins", "Automatic v1→v2 migration" (keep wizard scope tight)
- `.planning/ROADMAP.md` §Phase 6 — goal, success criteria, depends-on Phase 3 + Phase 5
- `.planning/PROJECT.md` §Key Decisions — "Agent SDK as primary executor" row confirms SDK for this phase
- `.planning/PROJECT.md` §Current Milestone — solo-developer + simplicity constraints
- `.planning/STATE.md` §Blockers/Concerns — Agent SDK #560/#603 mitigation ("use `query()` not `ClaudeSDKClient`")
- `.planning/phases/03-dsl-v2-models-spec-loading/03-CONTEXT.md` — v2 spec shape (`version`/`phase`/`description`/`assert`), file extension dispatch, strict validation
- `.planning/phases/04-static-execution-bridge-cli/04-CONTEXT.md` — `ASSERTION_REGISTRY` mapping (component_types ↔ rule_ids), `target` validation, `schema` command pattern
- `.planning/phases/05-documentation/05-CONTEXT.md` — docs loaded verbatim into system prompt, H2+H3 structure invariant, schema.json round-trip

### Documentation the wizard loads as system-prompt context (Phase 5 D-13)
- `docs/assertions.md` — 6 static assertions with Description / Applies to / Example / Fails when sections; top-of-file complete `TestSpecV2` example
- `docs/schema.json` — JSON Schema derived from `TestSpecV2.model_json_schema(mode='validation')`; drift-tested
- `docs/schema.md` — prose walkthrough of the v2 contract, per-model field tables

### v2 models + registry the wizard's output must conform to
- `src/harness_test/models/test_spec_v2.py` — `TestSpecV2`, 6 `*Assertion` classes, `STATIC_ASSERTION_BY_TAG`, `DISCRIMINATOR_TAGS`, `assert_` field with `alias="assert"`
- `src/harness_test/runner_v2/registry.py` — `ASSERTION_REGISTRY` (canonical mapping of `component_types` per assertion)
- `src/harness_test/models/component.py` — `HarnessComponent` discriminated union, `component_type` Literal set (closed vocabulary), `ExecutorType`

### Existing code the wizard reuses / mirrors
- `src/harness_test/scanner/__init__.py` — `scan_project()` entry point used for component resolution (D-02)
- `src/harness_test/runner/executor.py` — `query()` + `ClaudeAgentOptions` pattern to mirror (fresh call per turn, async → sync wrapping in CLI layer)
- `src/harness_test/config.py` — `AuthConfig`, `detect_auth()`, `load_config()` for auth reuse
- `src/harness_test/cli.py` §`schema` command — Phase 4 D-21/D-22 `print()` + `json_lib.dumps(..., indent=2)` reference (wizard `--dry-run` mirrors this)
- `src/harness_test/cli.py` §`_build_progress_table()` — Rich Live spinner pattern reference
- `src/harness_test/main.py` — Typer app registration point for the new `generate` command

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`scan_project()`** (`scanner/__init__.py:45`) — already returns `list[HarnessComponent]` with `component_type` + `path` + `parse_error`. Wizard calls it once, matches argument path against components, reads `component_type`. Gracefully handles scanner failures per D-08 of Phase 1.
- **`HarnessComponent` discriminated union** (`models/component.py:86`) — closed vocabulary for `component_type` (`claude_md`, `skill`, `hook`, `subagent`, `agents_md`, `memory`). Wizard uses this to drive the agents_md/memory refusal (D-03).
- **`TestSpecV2.model_validate_json()`** (`models/test_spec_v2.py:209`) — validation entry point for the retry loop (D-13). Raises `pydantic.ValidationError` with rich error details including field path.
- **`claude_agent_sdk.query()`** (used in `runner/executor.py:57-115`) — existing async SDK call pattern with `ClaudeAgentOptions`, message iteration (AssistantMessage / ResultMessage), usage + cost capture. Wizard mirrors this pattern.
- **`AuthConfig` + `detect_auth()`** (`config.py:28`) — already handles subscription + api_key. Wizard reads from `load_config()` instead of re-detecting.
- **`json.dumps(..., indent=2)` + `print()`** (`cli.py:474` in `schema` command) — established convention for JSON-on-stdout output. `--dry-run` mirrors this exactly.
- **Rich `Live` + spinner patterns** (`cli.py:366` in behavioral path) — established streaming/progress UI primitives. Wizard's "Generating spec..." spinner reuses these.

### Established Patterns
- Pydantic at all module boundaries (CLAUDE.md) — agent output parsed via `TestSpecV2.model_validate_json()`, never raw dicts.
- Exit codes `0 / 1 / 2` (CLAUDE.md) — 0 success, 1 failure (retries exhausted, user abort with non-zero meaning), 2 config error (unknown file, agents_md/memory refusal).
- `print()` for JSON stdout, `console.print()` for Rich UI (CLAUDE.md convention).
- New modules for v2 work (Phase 3 D-15) — wizard lives in a new package/module, not grafted onto `runner/`.
- Async SDK in sync CLI handler via `asyncio.run(...)` (see `cli.py:352`) — wizard wraps the same way.
- `setting_sources=["project"]` is used for behavioral tests to **load the harness under test**. The wizard is NOT testing the harness behaviorally; it's calling the agent *as a model* to author JSON. Whether to pass `setting_sources` is a Claude's Discretion call during planning.

### Integration Points
- `src/harness_test/cli.py` — add new `generate()` Typer command function (parallel to `run`, `init`, `report`, `schema`). Wires argument + flags, calls the wizard module, handles exit codes.
- `src/harness_test/main.py` — register `generate` via `app.command()(generate)` (single-line addition).
- `src/harness_test/wizard/` (or `wizard.py`) — new module: component resolution, agent invocation, refine loop, validation retry, file I/O.
- `src/harness_test/models/__init__.py` — possible re-export if new wizard-specific models are introduced (e.g., `GenerateSession` for tracking cumulative cost).
- `tests/` — new `tests/test_wizard.py` (or `tests/wizard/`) with: mocked SDK for generation logic, validation retry integration, refine-loop state, edge cases (agents_md refusal, unknown file, $EDITOR failure).

### Constraints From Existing Code
- **Agent SDK bugs #560/#603**: STATE.md mandates `query()` not `ClaudeSDKClient`. Fresh session per turn (D-12) is the mitigation.
- **Docs are loaded verbatim**: Phase 5 D-15 invariant test protects the structure. Wizard can safely read `docs/assertions.md` + `docs/schema.json` at runtime and inject them into the system prompt.
- **Existing 270+ passing tests must stay green**: wizard is additive; it touches `cli.py` to register a new command and creates new modules/tests. Does not modify `runner/`, `runner_v2/`, `validator/`, `spec_loader*`, or v2 models.
- **Field alias handling**: `TestSpecV2.assert_` has `alias="assert"`. Serialization must use `by_alias=True` so the JSON emits `"assert": [...]`, not `"assert_": [...]`. Critical for round-trip validity (agent must see `"assert"` in the schema, and output must produce `"assert"` too).
- **`docs/schema.json` already captures `"assert"` via alias** — drift test (Phase 5 D-11) enforces this. Wizard's output alignment with the schema is guaranteed by construction.

</code_context>

<specifics>
## Specific Ideas

- **Refine menu sketch:**
  ```
  Draft:
  { "version": "2.0", "phase": "static", "assert": [...] }

  Refine:
    1) Accept
    2) Remove an assertion
    3) Add target filter
    4) Regenerate with a hint
    5) Edit in $EDITOR
  [1]: _
  ```

- **Agent explanation sketch** (D-09):
  > This is a **skill** (`SKILL.md`). Frontmatter failures (`skill-missing-description`, `skill-invalid-effort`) are the most common skill issue, so I included `frontmatter_valid` targeting `skill`. The skill has no hook references, so I skipped `scripts_exist`/`scripts_executable`.

- **Dry-run invocation:** `harness-test generate skills/foo/SKILL.md --dry-run > generated.json`

- **Default invocation:** `harness-test generate skills/foo/SKILL.md` →
  ```
  Draft: { ... }
  Refine: [1] Accept
  Write to .harness-test/tests/foo.json? [Y/n] Y
  Written: .harness-test/tests/foo.json
  Tokens: 4321 | Cost: $0.0213 | Turns: 2
  ```

- **Agents_md refusal error sketch** (D-03):
  > No static assertions currently apply to `memory` components. Pass a CLAUDE.md, SKILL.md, hook script, or subagent file. (Rules for `memory` are planned for a future milestone.)

- **Unknown-file error sketch** (D-04):
  > File `docs/notes.md` is not a recognized harness component. Expected: CLAUDE.md, SKILL.md, hook script from settings.json, or `.claude/agents/*.md`.

- **Retry-exhausted error sketch** (D-15):
  ```
  Validation failed after 3 attempts. Last error:
    assert -> 0 -> type: invalid value (expected one of [imports_resolve, ...], got 'import_resolve')
  Last draft:
  { ... failing JSON ... }
  Tokens: 8742 | Cost: $0.0437
  ```

- **`docs/assertions.md` + `docs/schema.json` loading** — read at wizard start, concatenate with a minimal shaping preamble into the system prompt. Structure: `<docs>`, `<component_info>`, `<component_content>`, `<instructions>`.

</specifics>

<deferred>
## Deferred Ideas

- **Batch generation** (`harness-test generate skills/*/SKILL.md`) — scope creep; common case is per-component. Add to backlog if users request.
- **v1 YAML spec generation** — v1 is frozen (Phase 3 D-15). Explicitly out of scope per REQUIREMENTS.md (Out of Scope: "Automatic v1→v2 migration").
- **Behavioral spec generation** — `phase: "static"` only in v2.0. Behavioral/statistical belongs to future milestones (DSL-F01 in REQUIREMENTS.md).
- **Non-interactive refinement** (`--refine "narrow to skill"` flag) — use refine loop + $EDITOR for v1; CLI-driven refinements add flag surface area.
- **Cost budget cap per session** (`--max-cost $0.10`) — users can Ctrl+C; cumulative cost per turn gives self-regulation. Revisit if users ask.
- **Spec diff view on overwrite collision** (show what changed before overwrite) — nice-to-have; prompt/rename/abort is enough for v1.
- **Registry-deterministic assertion scope** — considered and rejected in D-06. Agent chooses from docs; registry is available to the agent via `docs/schema.json` descriptions.
- **Multi-file "generate from diff" mode** (scan git-changed components, generate specs for each) — depends on batch + git integration; defer to post-v2.0 CI features.
- **Custom user-provided agent prompts / templates** — post-v2.0. Current docs-verbatim approach is the single source of truth.
- **Schema version auto-selection** — hardcoded to `version: "2.0"` + `phase: "static"` for this milestone.

### Reviewed Todos (not folded)
None — no pending todos matched this phase.

</deferred>

---

*Phase: 06-generate-wizard*
*Context gathered: 2026-04-05*
