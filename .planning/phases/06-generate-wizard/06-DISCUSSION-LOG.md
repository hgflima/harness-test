# Phase 6: Generate Wizard - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in 06-CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-05
**Phase:** 06-generate-wizard
**Areas discussed:** Input resolution, Interaction model, Validation retry loop, Output & overwrite

---

## Input Resolution

### Q1: What does `<harness-file>` accept as argument?

| Option | Description | Selected |
|--------|-------------|----------|
| File path only (Recommended) | User passes a path to a specific harness file; wizard infers component_type. | ✓ |
| Path OR component type name | Accept path OR keyword like `skill`/`hooks`. | |
| Scan all, generate one spec | Ignore arg, generate project-wide spec. | |

**User's choice:** File path only
**Notes:** Simplest mental model. Aligns with ROADMAP wording.

### Q2: How does the wizard identify the component_type from the file path?

| Option | Description | Selected |
|--------|-------------|----------|
| Reuse scan_project() + path match (Recommended) | Call `scan_project()`, match path against scanned components, read `component_type`. | ✓ |
| Filename heuristics | `SKILL.md` → skill, `CLAUDE.md` → claude_md, etc. | |
| Ask the user | Prompt for component_type. | |

**User's choice:** Reuse scan_project() + path match
**Notes:** Zero duplication with scanner logic. Inherits parse_error handling.

### Q3: What happens when the file maps to `agents_md` or `memory` (types with no registry rules today)?

| Option | Description | Selected |
|--------|-------------|----------|
| Refuse with clear error (Recommended) | Exit 2 with message steering user to claude_md/skill/hook/subagent. | ✓ |
| Generate anyway (empty assertions) | Produce spec with no assertions; meaningless output. | |
| Warn but generate | Print warning, still generate. | |

**User's choice:** Refuse with clear error
**Notes:** Saves users from generating trivial-pass specs.

### Q4: What if the argument doesn't resolve to any recognized harness component?

| Option | Description | Selected |
|--------|-------------|----------|
| Fail fast with exit 2 (Recommended) | Clear error listing expected types. | ✓ |
| Let the agent try anyway | Pass file to SDK, hope for the best. | |
| Suggest nearest match | `difflib.get_close_matches` against scanned components. | |

**User's choice:** Fail fast with exit 2
**Notes:** Matches existing CLI exit-code convention (2 = config error).

---

## Interaction Model

### Q1: What's the overall flow shape?

| Option | Description | Selected |
|--------|-------------|----------|
| One-shot generate (Recommended) | scan → agent → validate → show → write. No conversation. | |
| Single clarifier + generate | One targeted question, then one-shot. | |
| Multi-turn conversation | Agent asks clarifying questions interactively. | |
| Generate → refine loop | Draft → user feedback → regenerate until accepted. | |

**User's choice:** Refine-loop wizard (free-text response)
**Notes:** User specified the exact sequence:
> agent scan the harness → agent scan the project if necessary → explica o que ele entende como necessario para esse harness e mostra o draft → refine loop até o ok do usuário

### Q2: What assertions does the generated spec include by default?

| Option | Description | Selected |
|--------|-------------|----------|
| Only registry-matching (focused) (Recommended) | Filter by component_type; include only applicable assertions. | |
| Agent decides based on docs | Pass docs + component to agent; let it pick. | ✓ |
| All 6 assertions with targets | Emit all 6, use `target` to filter irrelevant ones. | |

**User's choice:** Agent decides based on docs
**Notes:** Lets the agent reason about user intent from actual component content.

### Q3: What does the user see while the agent is running?

| Option | Description | Selected |
|--------|-------------|----------|
| Spinner + cost summary after (Recommended) | Rich spinner during call; token/cost summary on completion. | ✓ |
| Stream text output live | Rich Live with agent messages. | |
| Silent until complete | No output during generation. | |

**User's choice:** Spinner + cost summary after
**Notes:** Matches existing Phase 2 behavioral-test pattern.

### Q4: Does the user confirm BEFORE the spec is written to disk?

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, show + prompt to write (Recommended) | Syntax-highlighted preview, then Y/n prompt. `--yes`/`--force` to skip. | ✓ |
| Write directly, no prompt | Validate → write → print path. | |
| Always --dry-run by default | Force user to pass `--write` explicitly. | |

**User's choice:** Yes, show + prompt to write
**Notes:** Safe default; scriptable via `--force`.

### Q5: In the refine loop, how does the user interact with the draft?

| Option | Description | Selected |
|--------|-------------|----------|
| Free-text feedback (Recommended) | Natural language refinements → agent regenerates. | |
| Structured choices | Menu of refinement actions (remove/add target/regenerate). | ✓ |
| Edit-in-place | Open draft in `$EDITOR`. | ✓ |

**User's choice:** Structured choices + edit-in-place (as an option)
**Notes:** Menu items: 1) Accept 2) Remove assertion 3) Add target filter 4) Regenerate with hint 5) Edit in $EDITOR.

### Q6: What bounds the conversation length?

| Option | Description | Selected |
|--------|-------------|----------|
| Unbounded until user accepts (Recommended) | Keep iterating; Ctrl+C aborts. | ✓ |
| Hard cap (e.g., 5 turns) | Force accept/abort after N. | |
| Soft warning at N turns | Prompt user to continue after N. | |

**User's choice:** Unbounded until user accepts
**Notes:** Cost summary totals the whole session.

### Q7: How detailed is the agent's "explains what it understands" step?

| Option | Description | Selected |
|--------|-------------|----------|
| Brief summary above draft (Recommended) | 2–3 sentences before JSON. | ✓ |
| Per-assertion rationale | Explain each assertion inclusion. | |
| Just show the draft | No explanation. | |

**User's choice:** Brief summary above draft
**Notes:** Sets context without overwhelming.

### Q8: How does the Agent SDK carry state across refinement turns?

| Option | Description | Selected |
|--------|-------------|----------|
| Fresh query() per turn, rebuild prompt (Recommended) | Stateless mechanism, rebuild context every turn. | ✓ |
| ClaudeSDKClient with persistent session | Keep session open. | |
| Conversation history in prompt | Fresh query() + embedded Q&A history. | |

**User's choice:** Fresh query() per turn, rebuild prompt
**Notes:** Avoids Agent SDK bugs #560/#603 per STATE.md blocker.

---

## Validation Retry Loop

### Q1: When the agent's generated JSON fails v2 Pydantic validation, what happens?

| Option | Description | Selected |
|--------|-------------|----------|
| Auto-retry with error feedback (Recommended) | Feed Pydantic error to agent, retry N times. | ✓ |
| Fail fast, surface error | First failure → print → exit 1. | |
| Ask user to intervene | Show error, prompt for action. | |

**User's choice:** Auto-retry with error feedback
**Notes:** Success criterion 3 met invisibly.

### Q2: How many auto-retry attempts before giving up?

| Option | Description | Selected |
|--------|-------------|----------|
| 3 attempts (Recommended) | Standard budget; typically fixes on attempt 2. | ✓ |
| 2 attempts | One retry only. | |
| 5 attempts | More forgiving. | |

**User's choice:** 3 attempts
**Notes:** Bounded cost ceiling (~3× first-attempt tokens worst case).

### Q3: What happens when all retries exhaust?

| Option | Description | Selected |
|--------|-------------|----------|
| Print last error + draft, exit 1 (Recommended) | Show Pydantic error + failing JSON + tokens spent. | ✓ |
| Drop into refine loop | Offer bad draft via refine menu. | |
| Write it anyway with warning | Would violate success criterion 3. | |

**User's choice:** Print last error + draft, exit 1
**Notes:** User can copy-paste the draft, edit manually, or re-run.

### Q4: Does the retry budget RESET when the user refines the draft?

| Option | Description | Selected |
|--------|-------------|----------|
| Reset per refinement (Recommended) | Each user turn has its own 3-attempt budget. | ✓ |
| Shared global budget | Single N across whole command. | |

**User's choice:** Reset per refinement
**Notes:** Separates agent correction from user iteration.

---

## Output & Overwrite

### Q1: What's the default output path for the generated spec?

| Option | Description | Selected |
|--------|-------------|----------|
| .harness-test/tests/<basename>.json (Recommended) | Derive from harness file basename. | ✓ |
| .harness-test/tests/<component-type>-<name>.json | Include type prefix. | |
| Prompt user for path | Always ask. | |

**User's choice:** .harness-test/tests/<basename>.json
**Notes:** Matches Phase 3 D-01/D-02.

### Q2: How does the user override the default path?

| Option | Description | Selected |
|--------|-------------|----------|
| `--output PATH` / `-o PATH` flag (Recommended) | Standard CLI convention. | ✓ |
| Positional second argument | Compact but less discoverable. | |
| Interactive prompt only on collision | Override mechanism hidden. | |

**User's choice:** `--output PATH` / `-o PATH` flag
**Notes:** Matches existing `--project-dir`/`-d` flag style.

### Q3: What happens when the output path already exists?

| Option | Description | Selected |
|--------|-------------|----------|
| Prompt: overwrite/rename/abort (Recommended) | Interactive; `--force` skips prompt. | ✓ |
| Refuse and exit 1 | Require `--force` or `--output`. | |
| Overwrite silently | Surprising, risky. | |

**User's choice:** Prompt: overwrite/rename/abort
**Notes:** Safe interactive default + scriptable via `--force`.

### Q4: What exactly does `--dry-run` output?

| Option | Description | Selected |
|--------|-------------|----------|
| JSON to stdout via raw print() (Recommended) | Pipe-ready; matches CLAUDE.md convention. | ✓ |
| JSON + explanation to stderr | Mixes concerns. | |
| Rich-rendered preview | Breaks pipe usage. | |

**User's choice:** JSON to stdout via raw print()
**Notes:** Matches Phase 4 D-21 `schema` command pattern.

---

## Claude's Discretion

- Typer Option/Argument plumbing for `--dry-run`, `--output`/`-o`, `--force`/`--yes` flags
- Rich theme/styling for JSON preview
- Prompt text wording and menu rendering for refine loop
- Test file organization under `tests/`
- JSON serialization details (`by_alias=True` is a hard requirement; other formatting is discretionary)
- Temp-file strategy for `$EDITOR` integration
- Exact Agent SDK options (`max_turns`, `permission_mode`, whether to pass `setting_sources`)
- Wizard module shape (`wizard/` package vs `wizard.py` module)

## Deferred Ideas

- Batch generation (multiple files at once)
- v1 YAML spec generation (out of scope per REQUIREMENTS.md)
- Behavioral spec generation (phase: "static" only in v2.0)
- Non-interactive refinement flags
- Cost budget cap per session
- Spec diff view on overwrite collision
- Registry-deterministic assertion scope (rejected in D-06)
- Multi-file "generate from diff" mode
- Custom user-provided agent prompts / templates
- Schema version auto-selection
