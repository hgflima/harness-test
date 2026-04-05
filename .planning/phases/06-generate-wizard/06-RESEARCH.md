# Phase 6: Generate Wizard - Research

**Researched:** 2026-04-05
**Domain:** Interactive CLI + Agent SDK prompting + JSON round-trip validation
**Confidence:** HIGH

## Summary

The wizard is a thin orchestrator over four already-battle-tested capabilities in this codebase:

1. **Component resolution** via the existing `scan_project()` — no new scanner logic.
2. **Agent SDK invocation** via `claude_agent_sdk.query()` following the exact pattern already in `src/harness_test/runner/executor.py`, but with two critical changes required by CONTEXT.md: (a) a fresh `query()` call per refinement turn (no `ClaudeSDKClient`, mitigating SDK bugs #560/#603), and (b) `system_prompt` populated from the verbatim `docs/assertions.md` + `docs/schema.json` payload rather than `setting_sources=["project"]`.
3. **Validation retry** via `TestSpecV2.model_validate_json()` — a single Pydantic call whose `ValidationError` gets stringified and fed back to the agent as the next user message.
4. **CLI plumbing** via Typer, following the exact patterns in `src/harness_test/cli.py` (`--dry-run` mirrors `schema` command's `print() + json.dumps(indent=2)`, interactive output follows `run --json`/`run` bifurcation).

The phase has no new tech to learn. Its risk surface is (a) prompt engineering for reliable JSON extraction, (b) refine-loop state management, (c) test strategy for an agent-backed command, and (d) field-alias handling (`assert_` ↔ `"assert"`) to guarantee round-trippable output.

**Primary recommendation:** Build `src/harness_test/wizard/` as a **package** (not a single module) with clear boundaries between SDK invocation, prompt construction, validation loop, refine loop, and file I/O. Package structure maps directly to test organization and keeps prompt strings isolatable for golden-string testing.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Input Resolution**
- **D-01:** `<harness-file>` is a filesystem path to a specific harness component file (e.g., `skills/foo/SKILL.md`, `CLAUDE.md`, a hook script referenced from `settings.json`, `.claude/agents/foo.md`). Not a type keyword, not a "scan all" argument. One path → one spec.
- **D-02:** The wizard reuses `scan_project()` to identify the component and its `component_type`. It iterates the scanned components, matches the argument's resolved path against each `component.path`, and reads `component_type` from the matched `HarnessComponent`. Zero duplication with scanner logic; automatically inherits `parse_error` handling.
- **D-03:** If the resolved component is `agents_md` or `memory` (no registry rules today per Phase 4 D-24) → refuse with exit 2 and a clear message.
- **D-04:** If the argument resolves to no recognized harness component → fail fast with exit 2. Message lists expected targets.

**Interaction Model (Refine-Loop Wizard)**
- **D-05:** Flow shape is a refine loop, not one-shot: read target file → optionally scan project for related context → agent emits brief 2-3 sentence summary → agent shows draft spec → user refines in a loop until they accept.
- **D-06:** Default assertion scope: agent decides based on the docs, NOT deterministically filtered by the registry.
- **D-07:** Refine menu offers structured choices plus an `$EDITOR` escape hatch (Accept / Remove assertion / Add target filter / Regenerate with hint / Edit in $EDITOR).
- **D-08:** Refinement is unbounded until user accepts. Ctrl+C aborts without writing. No hard turn cap. Cost summary at the end; display cumulative cost per turn.
- **D-09:** Agent's "explains what it understands" step is a brief 2-3 sentence summary above the draft.
- **D-10:** Progress display during Agent SDK calls is a Rich spinner. After each call, print a one-line cost summary: `Tokens: X | Cost: $Y.ZZ`. No streaming text output — JSON-producing nature makes streaming noisy.
- **D-11:** On accept, the wizard shows the final spec with syntax highlighting and prompts `Write to <path>? [Y/n]`. `--yes` / `--force` flag skips the prompt. `--dry-run` bypasses the prompt entirely.
- **D-12:** Agent SDK session model is fresh `query()` per turn, rebuilding the full prompt each time (docs + original file + previous draft + user's latest feedback). No `ClaudeSDKClient` per STATE.md blocker.

**Validation Retry Loop (Success Criterion 3)**
- **D-13:** When a draft fails `TestSpecV2` Pydantic validation, the wizard auto-retries with the error as feedback. User never sees the failure unless all retries exhaust.
- **D-14:** 3 retry attempts before giving up.
- **D-15:** On retry exhaustion → print the last Pydantic error + the failing JSON + total tokens/cost, then `exit 1`.
- **D-16:** Retry budget resets per refinement turn.

**Output & Overwrite**
- **D-17:** Default output path: `.harness-test/tests/<basename>.json`, derived from the harness file's basename. Special case: `CLAUDE.md` → `.harness-test/tests/claude_md.json`.
- **D-18:** Users override the default path via `--output PATH` / `-o PATH` flag (Typer Option).
- **D-19:** On output-path collision, prompt: overwrite / rename / abort. `--force` flag skips the prompt. `--dry-run` never writes.
- **D-20:** `--dry-run` emits `json.dumps(spec.model_dump(by_alias=True), indent=2)` via raw `print()` to stdout (not `console.print()`). Matches CLAUDE.md convention and Phase 4 D-21 `schema` command pattern.

### Claude's Discretion
- Exact Typer `Option`/`Argument` plumbing for `--dry-run`, `--output`/`-o`, `--force`/`--yes` flags.
- Rich theme/styling for the JSON preview (follow `reporter/formatter.py` conventions).
- Prompt text wording and menu rendering for the refine loop (numbered list vs Rich `Prompt.ask` with choices).
- Test file organization under `tests/` (mirror `src/` per CLAUDE.md).
- JSON serialization details: key ordering, trailing newline, alias handling (`assert_` field needs `by_alias=True`).
- Temp-file strategy for `$EDITOR` integration (NamedTemporaryFile with `.json` suffix).
- Exact Agent SDK options to pass (`max_turns`, `permission_mode`, whether to reuse `setting_sources=["project"]` — wizard calls the agent as a model, not as a harness-loading test runner, so `setting_sources` likely omitted).
- Whether the wizard lives in `src/harness_test/wizard/` as a package or `src/harness_test/wizard.py` as a single module.

### Deferred Ideas (OUT OF SCOPE)
- Batch generation (`harness-test generate skills/*/SKILL.md`)
- v1 YAML spec generation
- Behavioral/statistical spec generation
- Non-interactive refinement (`--refine "narrow to skill"` flag)
- Cost budget cap per session (`--max-cost $0.10`)
- Spec diff view on overwrite collision
- Registry-deterministic assertion scope (rejected in D-06)
- Multi-file "generate from diff" mode
- Custom user-provided agent prompts/templates
- Schema version auto-selection (hardcoded to `version: "2.0"` + `phase: "static"`)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| WIZ-01 | `harness-test generate <harness-file>` scans the harness, uses Agent SDK + documentation as context, and guides the user to generate a valid JSON spec | D-01/D-02 (scan_project reuse) + Standard Stack §Agent SDK + Architecture §Refine Loop + Code Examples §System prompt construction |
| WIZ-02 | `--dry-run` shows the proposed JSON without writing to disk | D-20 (print + by_alias) + Code Examples §Dry-run output + Common Pitfalls §Alias round-trip |

**Success criteria mapping:**
- **SC-1** (`generate` scans file, invokes SDK with docs, produces valid v2 JSON): Architecture §Refine Loop + Code Examples §System prompt + Validation §Pydantic round-trip.
- **SC-2** (`--dry-run` displays JSON to stdout without writing): Code Examples §Dry-run output + Pitfall §Alias round-trip.
- **SC-3** (specs pass v2 validation before being written): Architecture §Validation Retry Loop + Code Examples §Retry harness + D-13/D-14/D-15 decisions.
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Actionable directives extracted from `./CLAUDE.md`:

| Directive | How Wizard Complies |
|-----------|---------------------|
| All data crosses module boundaries as Pydantic models, never raw dicts | Wizard parses agent JSON via `TestSpecV2.model_validate_json()`, not `json.loads`. Returns `TestSpecV2` at every boundary. |
| Exit codes: 0 = success, 1 = failures/errors, 2 = runtime/config errors | Success → 0; retry exhaustion / refined abort → 1; unknown file, agents_md/memory refusal, auth error → 2. |
| `--json` output uses Pydantic `model_dump_json()` via `print()` (not `console.print()`) | `--dry-run` uses `print(json.dumps(spec.model_dump(by_alias=True), indent=2))` (same convention, but `json.dumps` required because `model_dump_json` does not support `indent` + `by_alias` together in the current Pydantic API we need). |
| Python 3.12+, `uv` package manager, `ruff` linter/formatter, `pyright` type checker, `pytest` + `pytest-asyncio` tests | Wizard package structured for `pyright` strict mode; async SDK calls wrapped in `asyncio.run(...)` from sync CLI handler; tests placed under `tests/test_wizard/`. |
| Agent SDK `setting_sources=["project"]` for behavioral tests; SDK does NOT load AGENTS.md or memory | Wizard does **not** use `setting_sources=["project"]` — it calls the agent as a JSON-authoring model, not as a harness-loading test runner. Passes documentation via `system_prompt` instead. |
| Each harness component type has a matched scanner + validator pair | Wizard reuses existing scanners via `scan_project()`; does not add new scanners. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| claude-agent-sdk | 0.1.55 (pinned `>=0.1.55` in pyproject.toml) | Async `query()` for calling Claude as a JSON-authoring model | Already in use at `src/harness_test/runner/executor.py`. `query()` is stateless & bidirectional-free, matches D-12 "fresh session per turn". |
| pydantic | >=2.12 | `TestSpecV2.model_validate_json()` for per-turn validation; `model_dump(by_alias=True)` for round-trippable serialization | Project-wide dependency. `ValidationError` gives per-field path + expected/received for feedback to agent. |
| typer | >=0.24 | `generate` command registration, `--dry-run`/`--output`/`--force` flags | Project CLI framework. Matches existing `init`/`run`/`report`/`schema` command style in `cli.py`. |
| rich | >=14.0 | Spinner during SDK calls, syntax-highlighted JSON preview, `Prompt.ask` / `Confirm.ask` for interactive refine loop | Project UI library. `Live` + spinner patterns already exist in `cli.py`. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| asyncio (stdlib) | Python 3.12 | Wrap async `query()` calls in `asyncio.run(...)` from sync Typer handler | Every SDK call from the CLI layer (pattern already in `cli.py:352`). |
| json (stdlib) | Python 3.12 | `json.dumps(..., indent=2)` for `--dry-run` output; `json.loads` for agent-response parsing before handing to Pydantic | `--dry-run` must use stdlib `json` + `print()` per CLAUDE.md (pipe-safety, no ANSI). |
| tempfile (stdlib) | Python 3.12 | `NamedTemporaryFile(suffix=".json")` for `$EDITOR` escape hatch (D-07 option 5) | Only if refine-loop option 5 is implemented. |
| subprocess (stdlib) | Python 3.12 | Launch `$EDITOR` subprocess against the temp file | Only for `$EDITOR` integration. |
| re (stdlib) | Python 3.12 | Extract JSON object from agent's response (agent may wrap JSON in ```json ... ``` fences) | See Pitfall §Fenced JSON extraction. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `query()` (stateless, fresh per turn) | `ClaudeSDKClient` (stateful conversation) | Rejected by CONTEXT.md D-12 + STATE.md blocker — bugs #560 (session leaks) and #603 (rate-limit crashes) are open. Fresh `query()` is slightly more tokens per turn but resilient. |
| `json.dumps` for `--dry-run` | `TestSpecV2.model_dump_json(indent=2, by_alias=True)` | Both work. `model_dump_json` has native alias support and avoids the intermediate dict. Pick either — trade-off is minimal. Tests should assert the produced JSON round-trips through `TestSpecV2.model_validate_json`. |
| Rich `Prompt.ask(choices=[...])` | Raw `input()` + numbered menu | Rich's `Prompt.ask` gives per-choice validation, default-value display, and consistent styling with the rest of the CLI. |

**Installation:** No new dependencies required. All four core libraries are already in `pyproject.toml`.

**Version verification** (confirmed against installed environment via `uv pip show`):
- `claude-agent-sdk==0.1.55` installed locally (matches pyproject `>=0.1.55` floor)
- `pydantic>=2.12` (already in pyproject.toml)
- `typer>=0.24` (already in pyproject.toml)
- `rich>=14.0` (already in pyproject.toml)

Sources:
- [claude-agent-sdk on PyPI](https://pypi.org/project/claude-agent-sdk/) — Python SDK for Claude Code, Alpha, bundles Claude Code CLI.
- [anthropics/claude-agent-sdk-python GitHub Releases](https://github.com/anthropics/claude-agent-sdk-python/releases) — changelog/release notes.
- [Agent SDK Python docs](https://platform.claude.com/docs/en/agent-sdk/python) — `query()` vs `ClaudeSDKClient` guidance.

## Architecture Patterns

### Recommended Project Structure

Place the wizard as a **package** (not a single module). Package structure:

```
src/harness_test/wizard/
├── __init__.py         # Public API: generate_spec() entry point
├── resolver.py         # Component resolution: path -> HarnessComponent (D-01, D-02)
├── prompt.py           # System prompt construction from docs/* (D-13 Phase 5)
├── sdk_call.py         # async query() wrapper with Rich spinner + cost capture (D-10, D-12)
├── validate.py         # TestSpecV2 round-trip + Pydantic error -> feedback-string formatter (D-13)
├── refine.py           # Refine loop state machine + $EDITOR integration (D-07, D-08)
├── output.py           # Output path resolution + collision prompt + write (D-17, D-18, D-19, D-20)
└── session.py          # GenerateSession model: cumulative tokens/cost/turns (D-08, D-10)

tests/test_wizard/
├── __init__.py
├── test_resolver.py
├── test_prompt.py
├── test_sdk_call.py        # mocks claude_agent_sdk.query with AsyncMock
├── test_validate.py        # pure — no SDK mocking needed
├── test_refine.py          # mocks input + SDK call
├── test_output.py
├── test_session.py
└── test_integration.py     # end-to-end with fully mocked SDK, fake filesystem
```

**Rationale:**
- Single-responsibility modules give pyright precise boundaries and make golden-string testing of prompts feasible.
- Tests mirror `src/` structure (CLAUDE.md convention, already followed by `tests/test_runner/`, `tests/test_runner_v2/`, `tests/test_scanner/`, `tests/test_validator/`).
- Registry of wizard concerns matches the decisions in CONTEXT.md (one module per D-group).

### Pattern 1: Stateless Per-Turn `query()` Invocation (D-12)

**What:** Each refinement turn rebuilds the full prompt from scratch and calls `query()` anew. No session ID, no `continue_conversation`, no `ClaudeSDKClient`.

**When to use:** Always for this wizard (locked by D-12).

**Example:**
```python
# Source: src/harness_test/runner/executor.py pattern, adapted for JSON-authoring use
# Reference: https://github.com/anthropics/claude-agent-sdk-python (query() docstring)

import asyncio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    query,
)

async def call_agent_for_draft(
    system_prompt: str,
    user_message: str,
    cwd: str,
) -> tuple[str, dict, float]:
    """Call agent once, return (text_output, usage, cost_usd)."""
    options = ClaudeAgentOptions(
        cwd=cwd,
        system_prompt=system_prompt,
        permission_mode="default",  # wizard doesn't need tool writes
        max_turns=1,                # JSON-authoring is single-turn
        # NOTE: setting_sources deliberately OMITTED — wizard is not loading
        # the project's harness config; it's using Claude as a JSON writer.
    )

    text_parts: list[str] = []
    usage: dict = {}
    cost: float = 0.0

    async for message in query(prompt=user_message, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if hasattr(block, "text"):
                    text_parts.append(block.text)
        elif isinstance(message, ResultMessage):
            usage = message.usage or {}
            cost = message.total_cost_usd or 0.0

    return "".join(text_parts), usage, cost

# Sync wrapper for Typer handler:
def call_agent_sync(system_prompt: str, user_message: str, cwd: str):
    return asyncio.run(call_agent_for_draft(system_prompt, user_message, cwd))
```

### Pattern 2: System-Prompt Construction via Verbatim Docs Injection

**What:** Phase 5 D-13 mandates that `docs/assertions.md` + `docs/schema.json` are loaded **verbatim** into the system prompt — no parsers, no mirrors, no constants.

**When to use:** Wizard startup; build once per `generate` invocation.

**Example:**
```python
# Source: CONTEXT.md D-13, Phase 5 D-13/D-15
from pathlib import Path

def build_system_prompt(docs_root: Path) -> str:
    assertions_md = (docs_root / "assertions.md").read_text(encoding="utf-8")
    schema_json = (docs_root / "schema.json").read_text(encoding="utf-8")
    return f"""You are an assistant that authors harness-test v2 JSON specs.

The user will give you:
  (1) metadata about a single harness component (type + path + parsed fields)
  (2) the raw content of that component file

You must produce a valid v2 JSON spec (TestSpecV2) that asserts the most
appropriate static checks for that component. Output ONLY the JSON object,
nothing else. No markdown, no fences, no explanation.

The JSON object MUST:
- Have top-level fields: "version": "2.0", "phase": "static", "assert": [...]
- Contain 1 or more assertions from the 6 allowed types.
- Use the field key "assert" (not "assert_").
- Not contain any extra/unknown fields.

Reference documentation follows:

============================================================
docs/assertions.md
============================================================
{assertions_md}

============================================================
docs/schema.json
============================================================
{schema_json}
============================================================
"""
```

### Pattern 3: Validation Retry Loop with Feedback Injection (D-13, D-14, D-15, D-16)

**What:** After each agent call, try `TestSpecV2.model_validate_json(output)`. On `ValidationError`, format the error and call the agent again with "your last output failed validation: <error>. Fix it." Up to 3 attempts per refinement turn. Budget resets each refinement turn.

**When to use:** Every agent call, before returning a draft to the user.

**Example:**
```python
# Source: CONTEXT.md D-13, D-14, D-15
from pydantic import ValidationError
from harness_test.models.test_spec_v2 import TestSpecV2

def extract_json(text: str) -> str:
    """Handle fenced markdown output defensively."""
    text = text.strip()
    if text.startswith("```"):
        # strip ```json ... ``` or ``` ... ```
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text

def validate_or_retry(
    system_prompt: str,
    initial_user_message: str,
    call_agent: Callable[[str, str], tuple[str, dict, float]],
    max_attempts: int = 3,
) -> tuple[TestSpecV2, int, float]:
    """Attempt up to N validation retries; raise on exhaustion."""
    cumulative_cost = 0.0
    turn_count = 0
    message = initial_user_message
    last_error: str | None = None
    last_raw: str | None = None

    for attempt in range(max_attempts):
        raw, _usage, cost = call_agent(system_prompt, message)
        cumulative_cost += cost
        turn_count += 1
        last_raw = raw
        candidate_json = extract_json(raw)

        try:
            spec = TestSpecV2.model_validate_json(candidate_json)
            return spec, turn_count, cumulative_cost
        except ValidationError as e:
            last_error = _format_validation_error(e)
            # Feedback-injection retry message:
            message = (
                f"Your last output failed validation:\n{last_error}\n"
                f"Fix the error and emit ONLY the corrected JSON object."
            )

    # D-15: print error + last draft + costs, then exit 1
    raise WizardValidationExhausted(
        attempts=max_attempts,
        last_error=last_error or "unknown",
        last_raw=last_raw or "",
        cumulative_cost=cumulative_cost,
    )

def _format_validation_error(exc: ValidationError) -> str:
    """Format for the AGENT (not the user) — concise field-path + msg."""
    lines = []
    for err in exc.errors():
        loc = " -> ".join(str(x) for x in err["loc"])
        lines.append(f"  {loc}: {err['msg']} (got: {err.get('input')!r})")
    return "\n".join(lines)
```

### Pattern 4: Refine Loop State Machine (D-05, D-07, D-08)

**What:** After a successfully validated draft, show the draft + menu. On each user choice, either accept (exit loop), edit via $EDITOR (skip agent call, re-validate), or re-call agent with modification instructions (full retry loop).

**When to use:** After every successfully validated draft, until user accepts or Ctrl+Cs.

**Example:**
```python
# Source: CONTEXT.md D-07, D-08
from enum import StrEnum
from rich.prompt import Prompt

class RefineAction(StrEnum):
    ACCEPT = "1"
    REMOVE_ASSERTION = "2"
    ADD_TARGET = "3"
    REGEN_HINT = "4"
    EDIT_EDITOR = "5"

def refine_loop(initial_spec: TestSpecV2, ...) -> TestSpecV2 | None:
    """Returns accepted spec, or None on abort."""
    current = initial_spec
    while True:
        _render_draft_preview(current, console)
        choice = Prompt.ask(
            "Refine",
            choices=["1", "2", "3", "4", "5"],
            default="1",
        )
        if choice == RefineAction.ACCEPT:
            return current
        elif choice == RefineAction.EDIT_EDITOR:
            current = _edit_in_editor(current)  # validates on return
        else:
            # Options 2/3/4 → agent roundtrip with hint
            hint = _collect_hint(choice)
            current = _call_agent_with_refinement(
                system_prompt, previous=current, hint=hint
            )
```

### Anti-Patterns to Avoid

- **Using `ClaudeSDKClient` for conversation state** — blocked by STATE.md (bugs #560, #603). Use `query()` per turn, rebuild full context each time (D-12).
- **Using `setting_sources=["project"]`** — that flag loads the project's CLAUDE.md/AGENTS.md into the harness runtime, which is what `runner/executor.py` does for behavioral tests. The wizard is calling Claude *as a model*, not testing a harness; loading the project's harness would pollute the wizard's system prompt with the user's configuration. Omit `setting_sources` entirely.
- **Parsing `docs/assertions.md` in Python to extract structured data** — Phase 5 D-13 explicitly rejects this. Load verbatim into the system prompt.
- **Serializing the spec without `by_alias=True`** — `TestSpecV2.assert_` has `alias="assert"`. Without `by_alias=True` the JSON emits `"assert_"` and round-trip validation would fail. See Pitfall §Alias round-trip.
- **Using `print()` for Rich output** or `console.print()` for `--dry-run` output — CLAUDE.md convention enforces the split: `print()` for pipe-safe JSON, `console.print()` for interactive UI.
- **Hardcoding `version: "2.0"` / `phase: "static"` in the wizard's Python layer** — let the agent include them based on the system-prompt docs. If hardcoded, the wizard silently masks agent errors that would otherwise reveal prompt drift.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Component type detection from path | Custom regex/extension matching | `scan_project()` + path matching (D-02) | Scanner already handles CLAUDE.md vs SKILL.md vs hook scripts from settings.json vs subagent files vs AGENTS.md vs memory. Replicating this logic is ~400 LOC of duplicate code that drifts. |
| JSON extraction from LLM output | Custom token-level parsing | Strip fenced markdown (```json\n...\n```) then `TestSpecV2.model_validate_json()` | Pydantic gives richer error messages than stdlib `json.loads` + manual validation. Fence-stripping is a 10-line helper. |
| Pydantic error → human-readable string | Custom error formatter | Reuse `spec_loader_v2/errors.py:format_v2_errors` (or its pattern) | Already handles field paths, suggestions, and nested discriminated-union errors in the same style as the rest of the CLI. Wizard's retry-feedback and retry-exhausted messages should mirror this. |
| Progress spinner during async call | Manual carriage-return printing | Rich `Live` + `Spinner` (pattern in `cli.py:366` for behavioral tests) | Rich handles terminal redraws, cursor management, and is the project's established UI library. |
| Interactive choice prompt | Raw `input()` + validation | Rich `Prompt.ask(choices=[...])` / `Confirm.ask()` | Built-in choice validation, default-value rendering, consistent styling with rest of CLI. |
| Editor launch | Manual subprocess + tempfile | `click.edit()` (Typer bundles Click) or `tempfile.NamedTemporaryFile` + `subprocess.run([os.environ.get("EDITOR", "vi"), path])` | Typer is built on Click; `click.edit()` handles platform-specific editor discovery and has graceful fallback to `$EDITOR`/`$VISUAL`. Saves ~30 LOC and avoids reinventing POSIX editor conventions. |

**Key insight:** The wizard's novelty is the *refine loop orchestration* + *prompt engineering* — every other mechanical concern (scanning, validation, CLI plumbing, UI primitives, editor launch) is already solved in the codebase or in the stdlib. Keep the wizard small and delegate aggressively.

## Common Pitfalls

### Pitfall 1: Alias round-trip breakage (`assert_` ↔ `"assert"`)
**What goes wrong:** The wizard dumps a spec without `by_alias=True`, emits `"assert_"` in the JSON, and a subsequent `TestSpecV2.model_validate_json()` call on that same JSON fails (unless `populate_by_name=True` is both set AND the alias is also accepted, which it is per model config — but the *agent sees the wrong key in the schema*).
**Why it happens:** Pydantic field alias is a serialization-direction feature. `assert_` is the Python attribute; `"assert"` is the JSON key. `model_dump()` without `by_alias=True` emits the Python name.
**How to avoid:** ALWAYS use `model_dump(by_alias=True)` and `model_dump_json(by_alias=True)` when producing spec JSON for:
- `--dry-run` stdout output
- Writing to `.harness-test/tests/*.json`
- Showing the draft preview to the user
- Sending the "previous draft" to the agent on refinement turns
**Warning signs:** Any JSON output containing `"assert_"` instead of `"assert"`. Round-trip test (`validate_json(model_dump_json(spec, by_alias=True))`) passes — this is the canonical check.
**Verification:** Confirmed empirically — `TestSpecV2(...).model_dump(by_alias=True)` emits `"assert"`; without `by_alias` it emits `"assert_"`. Models use `populate_by_name=True` so re-parsing tolerates both keys, but the committed file should always use `"assert"`.

### Pitfall 2: Agent wrapping JSON in markdown fences
**What goes wrong:** Claude emits ```` ```json\n{...}\n``` ```` around the JSON even when instructed "output ONLY the JSON". `json.loads()` / `model_validate_json()` rejects the entire string.
**Why it happens:** LLMs default to markdown formatting for code unless aggressively steered. Even aggressive steering fails ~5-10% of the time.
**How to avoid:** Always run an `extract_json()` step that strips leading/trailing ```` ``` ```` fences before calling `model_validate_json()`. See Pattern 3 above for a 10-line defensive implementation.
**Warning signs:** `json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)` where the input starts with backticks.

### Pitfall 3: Agent emitting `"assert_"` because the system-prompt docs show `"assert"` but the Python class uses `assert_`
**What goes wrong:** If the system prompt includes Python model snippets, the agent might output `"assert_"`. If it only sees `docs/schema.json`, it correctly emits `"assert"` (the schema uses the alias).
**Why it happens:** The Python attribute name leaks to the agent if the wizard exposes it.
**How to avoid:** Inject only `docs/assertions.md` (hand-written, uses `"assert"`) and `docs/schema.json` (auto-generated with alias, uses `"assert"`). Do NOT inject Python source code or Pydantic model repr into the system prompt. Both docs are already validated for this by Phase 5 drift/structure tests.
**Warning signs:** Retry attempts all fail with `extra_forbidden` on `assert_` field. If this happens, audit the system prompt for Python-style field references.

### Pitfall 4: Path matching between argument and `HarnessComponent.path`
**What goes wrong:** User passes `./skills/foo/SKILL.md`; scanner stored `skills/foo/SKILL.md`. String comparison fails; wizard erroneously refuses with "not a recognized harness component".
**Why it happens:** `HarnessComponent.path` is a `pathlib.Path` but its canonical form depends on how the scanner constructed it (absolute vs relative, with or without `./`).
**How to avoid:** Call `.resolve()` on BOTH sides before comparing. Use `Path.samefile(other)` if both paths exist, else `resolve().__eq__(resolve())`. Account for the user passing an absolute path or a path with `../` segments.
**Warning signs:** "Not a recognized harness component" error for a file that obviously exists in the scanned list. First troubleshooting step should be printing resolved paths on both sides.

### Pitfall 5: Retry-feedback message bloat
**What goes wrong:** On each retry, the wizard re-sends the full `docs/assertions.md` + `docs/schema.json` + previous draft + error message. By attempt 3 the prompt is huge; cost per refinement turn can spike.
**Why it happens:** Fresh `query()` per turn (D-12) means no implicit context reuse — everything is re-sent.
**How to avoid:** The docs + original component file live in `system_prompt` (re-sent, but cheaper as system prompt on some models). The retry message's `user_message` should contain ONLY the error + "fix it" instruction, NOT the previous draft (the agent can re-author from scratch faster than correcting). Measure: with ~10KB docs + ~2KB component content + ~200B retry message, each retry is ~12KB × 3 attempts ≈ 36KB/turn. Acceptable for a bounded 3-attempt budget.
**Warning signs:** Per-turn cost >$0.10 for a typical SKILL.md generation. Audit what's being re-sent.

### Pitfall 6: Testing the wizard without mocking `claude_agent_sdk.query`
**What goes wrong:** Test suite makes real API calls during CI runs. Flakiness, cost, and rate-limits follow.
**Why it happens:** `query()` is an `async` iterator that yields SDK message types; it's not trivially mockable with `MagicMock`.
**How to avoid:** Follow the pattern from `tests/test_runner/test_runner_integration.py` — `unittest.mock.AsyncMock` + `@patch("harness_test.wizard.sdk_call.query", new_callable=AsyncMock)`. Mock returns an async generator yielding `AssistantMessage` + `ResultMessage` objects. Run `uv run pytest -v -x` locally to confirm no network calls during tests.
**Warning signs:** Tests fail with `CLIConnectionError` or `anthropic.APIError` in CI. Rate-limit errors from CI runs.

### Pitfall 7: Ctrl+C during SDK call leaving terminal in bad state
**What goes wrong:** Rich `Live` display + async task interrupted by SIGINT; terminal cursor left hidden or in middle of spinner frame.
**Why it happens:** `Live` is a context manager; exceptions (including `KeyboardInterrupt`) must propagate through `__exit__` to restore terminal state.
**How to avoid:** Always use `with Live(...) as live:` (not manual `live.start()/stop()`). Wrap the `asyncio.run(...)` call inside the `with` block. Let `KeyboardInterrupt` propagate — Typer's exit handler will emit a clean exit-1 code.
**Warning signs:** After Ctrl+C, terminal cursor missing, subsequent commands print without newlines, or prompt appears on same line as output. Re-test with the `with Live(...)` pattern.

### Pitfall 8: Output path collision silently overwriting user's existing spec
**What goes wrong:** User runs `generate` twice on the same component; second run overwrites the first without warning.
**Why it happens:** Default path (`.harness-test/tests/<basename>.json`) collides naturally for the common case.
**How to avoid:** D-19 mandates collision prompt: "File exists. [O]verwrite / [R]ename / [A]bort?" `--force` skips prompt. `--dry-run` never writes.
**Warning signs:** User complains "I lost my spec." Test case: generate twice, assert second run without `--force` prompts.

## Runtime State Inventory

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — wizard reads files and writes new JSON files. No database, no cache. | None |
| Live service config | `claude` CLI subscription auth (managed by claude-agent-sdk internally via bundled CLI) OR `ANTHROPIC_API_KEY` env var. Wizard reads `AuthConfig` from `load_config()`. | None — existing auth detection already in `config.py` handles both. Wizard fails fast with exit 2 if neither is available. |
| OS-registered state | None — wizard is a one-shot CLI command, no background processes, no scheduled tasks. | None |
| Secrets/env vars | `ANTHROPIC_API_KEY` (optional, used by SDK if subscription not available); `EDITOR` / `VISUAL` (read for $EDITOR option 5). | None — standard env var reads. |
| Build artifacts | None — wizard adds new source modules and tests, no generated artifacts. | None |

**Nothing found in category:** Stored data, OS-registered state, and build artifacts are genuinely empty — the wizard is a stateless command.

## Code Examples

Verified patterns from sources in this codebase:

### Example 1: Async SDK call from sync Typer handler
```python
# Source: src/harness_test/cli.py:352 (behavioral run path)
import asyncio

def generate_command(harness_file: Path, dry_run: bool, ...) -> None:
    # ... resolve component, build prompt ...
    spec = asyncio.run(
        _generate_via_agent(system_prompt, user_message, cwd=str(project_dir))
    )
    # ... handle spec ...
```

### Example 2: `--dry-run` stdout output (mirrors `schema` command)
```python
# Source: src/harness_test/cli.py:460-474 (schema command)
import json as json_lib

def _emit_dry_run(spec: TestSpecV2) -> None:
    # CLAUDE.md: JSON output uses print() not console.print()
    # CRITICAL: by_alias=True so "assert" emits (not "assert_")
    print(json_lib.dumps(spec.model_dump(by_alias=True), indent=2))
```

### Example 3: Rich Live + spinner during long-running call
```python
# Source: src/harness_test/cli.py:366-395 (behavioral _run_behavioral)
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text

def _call_with_spinner(message: str, async_call):
    spinner = Spinner("dots", text=Text(message))
    with Live(spinner, console=console, refresh_per_second=10, transient=True):
        result = asyncio.run(async_call)
    return result
```

### Example 4: Component resolution via scan_project
```python
# Source: CONTEXT.md D-01, D-02
from pathlib import Path
from harness_test.scanner import scan_project
from harness_test.models.component import HarnessComponent

def resolve_component(
    harness_file: Path, project_root: Path
) -> HarnessComponent:
    target = harness_file.resolve()
    components = scan_project(project_root)
    for component in components:
        if component.path.resolve() == target:
            return component
    # D-04: fail fast with exit 2
    raise FileNotFoundError(
        f"File {harness_file} is not a recognized harness component. "
        f"Expected: CLAUDE.md, SKILL.md, hook script from settings.json, "
        f"or .claude/agents/*.md"
    )
```

### Example 5: agents_md/memory refusal (D-03)
```python
# Source: CONTEXT.md D-03
REFUSED_TYPES = frozenset({"agents_md", "memory"})

def ensure_supported(component: HarnessComponent) -> None:
    if component.component_type in REFUSED_TYPES:
        # Exit code 2 per CLI convention
        raise SystemExit(
            f"No static assertions currently apply to "
            f"'{component.component_type}' components. "
            f"Pass a CLAUDE.md, SKILL.md, hook script, or subagent file."
        )
```

### Example 6: Mocking `query()` in tests (AsyncMock async iterator)
```python
# Source: tests/test_runner/test_runner_integration.py pattern
from unittest.mock import AsyncMock, patch
from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock

async def _fake_query_stream():
    yield AssistantMessage(content=[TextBlock(text='{"version":"2.0",...}')])
    yield ResultMessage(usage={"input_tokens": 100, "output_tokens": 50},
                        total_cost_usd=0.001, is_error=False)

@patch("harness_test.wizard.sdk_call.query")
def test_draft_validates(mock_query):
    mock_query.return_value = _fake_query_stream()
    spec = generate_spec(...)
    assert spec.version == "2.0"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `claude-code-sdk` (older package name) | `claude-agent-sdk` (current) | 2025-2026 Anthropic rebrand | Only `claude-agent-sdk` is maintained; older package is deprecated. Already using the correct one. |
| Tool-based structured output (LLM calls a tool to emit JSON) | `system_prompt` instruction + direct JSON output + stripping fences + Pydantic re-validation | n/a — this is the simple, SDK-native path | Works reliably with the 3-attempt retry budget. No need for custom tools; the wizard is a pure text-generation use case. |
| `ClaudeSDKClient` stateful conversation | Stateless `query()` per turn | STATE.md blocker (bugs #560, #603) | Slightly more tokens per turn; resilient to SDK session-state bugs. |

**Deprecated/outdated:**
- `claude-code-sdk` package — replaced by `claude-agent-sdk`.

## Open Questions

1. **Should the wizard pass `cwd=project_dir` to `ClaudeAgentOptions`?**
   - What we know: `runner/executor.py` passes `cwd=cwd` because it's running project-level harness tests. The wizard is *authoring JSON based on a component file* — it doesn't need project-relative file resolution at agent time.
   - What's unclear: Whether `cwd` affects anything when `setting_sources` is omitted.
   - Recommendation: Pass `cwd=str(project_dir)` anyway. It's harmless, makes the SDK's view of "where am I" consistent with the invoking shell, and is what the existing executor does. Cost: zero.

2. **Should `ClaudeAgentOptions.model` be specified?**
   - What we know: Default model is claude-sonnet family (set by SDK/CLI). `runner/executor.py` does not specify `model`.
   - What's unclear: Whether JSON-authoring benefits from a specific model tier (e.g., opus for reasoning, sonnet for speed).
   - Recommendation: Leave unset for v2.0; inherit the SDK default. Users with strong preferences can configure via `.harness-test/config.yaml` in a future milestone. Revisit if refinement turns exceed 5 on average.

3. **How verbose should the "brief 2-3 sentence summary" (D-09) be?**
   - What we know: D-09 says 2-3 sentences.
   - What's unclear: Whether this summary comes from a separate agent call or is prefixed to the JSON response (requires the agent to emit structured text + JSON).
   - Recommendation: Single agent call; ask the agent to emit `{"summary": "...", "spec": {...}}` wrapping. Wizard parses the outer dict, shows `summary`, validates `spec` as `TestSpecV2`. Alternative (planner's call): two separate calls. Single-call keeps token cost lower.

4. **What happens if the user's `docs/assertions.md` or `docs/schema.json` is missing or corrupt at wizard invocation time?**
   - What we know: Phase 5 shipped these files; invariant test protects their structure.
   - What's unclear: Whether the wizard should handle the missing-file case gracefully or fail loudly.
   - Recommendation: Fail loudly with exit 2 and the message "docs/assertions.md not found — run Phase 5 setup." The wizard depends on Phase 5 as a hard prerequisite (per ROADMAP §Phase 6 `Depends on: Phase 3, Phase 5`). Fail-fast aligns with CLI convention.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Runtime | Pinned to 3.12+ in pyproject.toml | 3.12 | — |
| claude-agent-sdk | SDK `query()` | Installed via uv sync | 0.1.55 | — |
| Claude Code CLI (subscription) OR `ANTHROPIC_API_KEY` | Agent auth | Detected via `detect_auth()` | — | Wizard fails with exit 2 if neither present; config.py handles detection |
| typer | CLI commands | Installed | >=0.24 | — |
| pydantic | Validation | Installed | >=2.12 | — |
| rich | Interactive UI | Installed | >=14.0 | — |
| `$EDITOR` / `$VISUAL` env var | D-07 option 5 ($EDITOR escape hatch) | Depends on user environment | — | Fall back to `vi`; if that's missing, the option 5 menu item can print "No editor available — set $EDITOR" and return to the refine menu |

**Missing dependencies with no fallback:** None — all runtime dependencies are in `pyproject.toml` and the subscription/API-key auth detection is already established and tested.

**Missing dependencies with fallback:** `$EDITOR` env var — fall back to `vi`, then print a message and skip.

## Validation Architecture

*(Skipped — `workflow.nyquist_validation` is `false` in `.planning/config.json`.)*

## Sources

### Primary (HIGH confidence)
- `src/harness_test/runner/executor.py` — existing `query()` + `ClaudeAgentOptions` pattern, lines 57-115. Verified by direct read.
- `src/harness_test/cli.py:460-474` — `schema` command implementation for `print()` + `json.dumps(..., indent=2)` pattern.
- `src/harness_test/cli.py:352, 366-395` — existing `asyncio.run()` + Rich `Live` patterns for sync-wrapping async SDK calls.
- `src/harness_test/models/test_spec_v2.py` — `TestSpecV2` Pydantic model; `assert_` aliased to `"assert"`. Verified empirically via `model_dump(by_alias=True)` roundtrip.
- `src/harness_test/scanner/__init__.py:45` — `scan_project()` entry point. Verified return type is `list[HarnessComponent]`.
- `src/harness_test/spec_loader_v2/loader.py` + `errors.py` — validation error formatting pattern to mirror for retry feedback.
- `tests/test_runner/test_runner_integration.py` — `AsyncMock` + `@patch` pattern for mocking SDK in tests.
- `docs/assertions.md` + `docs/schema.json` — Phase 5 artifacts the wizard loads verbatim.
- `.planning/phases/06-generate-wizard/06-CONTEXT.md` — all locked decisions and canonical refs.
- `.planning/phases/05-documentation/05-CONTEXT.md` — D-13 verbatim-docs-loading contract, D-15 structure invariant.
- `.planning/STATE.md` §Blockers — SDK #560/#603 mitigation ("use `query()` not `ClaudeSDKClient`").
- `.planning/REQUIREMENTS.md` — WIZ-01, WIZ-02 definitions.
- `pyproject.toml` — confirmed `claude-agent-sdk>=0.1.55`, `pydantic>=2.12`, `typer>=0.24`, `rich>=14.0`, Python 3.12+.
- `uv pip show claude-agent-sdk` — confirmed `Version: 0.1.55` installed in venv.
- Runtime inspection of `ClaudeAgentOptions` signature — confirmed `system_prompt`, `setting_sources`, `max_turns`, `permission_mode`, `cwd` fields.
- Runtime inspection of `claude_agent_sdk.query` signature — confirmed stateless, `AsyncIterator` return type, accepts `prompt: str` or `AsyncIterable[dict]`.

### Secondary (MEDIUM confidence)
- [claude-agent-sdk on PyPI](https://pypi.org/project/claude-agent-sdk/) — Python SDK for Claude Code, Alpha status, bundled Claude Code CLI.
- [anthropics/claude-agent-sdk-python GitHub Releases](https://github.com/anthropics/claude-agent-sdk-python/releases) — release history.
- [Agent SDK Python docs](https://platform.claude.com/docs/en/agent-sdk/python) — official docs for `query()` vs `ClaudeSDKClient` usage guidance.

### Tertiary (LOW confidence)
- None. All core claims are verified against installed source.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all libraries already in `pyproject.toml` and in active use across the codebase.
- Architecture: HIGH — all patterns have direct precedents in `runner/executor.py`, `runner_v2/executor.py`, `cli.py`.
- Pitfalls: HIGH for alias round-trip (verified empirically), component-path matching (general Python pitfall), SDK mocking (pattern in existing tests); MEDIUM for agent-fences and retry-bloat (depend on actual LLM behavior at runtime, mitigated by defensive helpers + bounded retry budget).
- Open questions: All four questions are planner-discretion tradeoffs, not blockers.

**Research date:** 2026-04-05
**Valid until:** 2026-05-05 (30 days — stack is stable; only claude-agent-sdk releases bear watching for breaking changes since it's Alpha status).
