# Architecture — Harness Test

> **Type:** Architecture Document
> **Date:** 2026-04-03
> **Version:** 1.0
> **Status:** Approved

---

## Overview

Harness Test is a CLI + TUI tool for testing Claude Code harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md). It provides three layers of testing — from zero-cost static validation to statistical evaluation — with full programmatic control over execution and reporting.

---

## Stack

| Layer | Technology | Reason |
|-------|-----------|--------|
| Language | Python 3.12+ | Anthropic SDK native, Textual framework, strong CLI ecosystem |
| CLI Framework | Typer | Type-safe, auto-generated help, modern Python CLI |
| TUI Framework | Textual 3.x | Rich TUI for terminal, async-first, well-documented |
| LLM Execution | Claude Agent SDK (`anthropic`) | Programmatic agent control with native harness loading via `setting_sources` |
| LLM Fallback | Claude Code CLI (`claude -p`) | Full-fidelity execution for AGENTS.md and memory-dependent tests |
| Test Spec Format | YAML | Familiar, easy to generate, human-readable |
| Data Validation | Pydantic 2.x | Type-safe config and test spec parsing |
| Output Formatting | Rich | Rich text rendering (Textual dependency) |

---

## Test Layers

Harness Test provides three distinct testing layers, each with different trade-offs:

### Layer 1: Static Validation (zero tokens, 100% deterministic)

**Purpose:** Catch broken configurations before spending any tokens.

**What it validates:**
- CLAUDE.md / AGENTS.md: syntax, structure, rule conflicts, duplicate rules
- Skills: valid YAML frontmatter, required fields, file references exist, no duplicates
- Hooks: scripts exist, are executable, event names are valid
- Subagents: configuration completeness, dependency resolution
- Cross-component: broken references between components, orphan files

**Execution:** Pure Python parsing and validation — no LLM involved.

**Analogy:** ESLint for harness. Runs in milliseconds.

### Layer 2: Behavioral Testing (token cost per test, semi-deterministic)

**Purpose:** Verify that harness components produce expected behavior when executed.

**What it tests:**
- Skill activation: does skill X activate when invoked?
- Rule compliance: does Claude follow CLAUDE.md rule Y?
- Hook execution: does hook Z fire on expected events?
- Tool usage: does the agent call expected tools?

**Execution:** Agent SDK (primary) or CLI headless (fallback). Single run per test case with deterministic assertions on output.

**Assertions:** `output_contains`, `output_matches` (regex), `tool_called`, `tool_not_called`, `output_not_contains`, `exit_code`.

**Analogy:** Integration tests. Concrete pass/fail per assertion.

### Layer 3: Statistical Evaluation (high token cost, probabilistic)

**Purpose:** Measure reliability and quality across multiple runs.

**What it evaluates:**
- Pass rates: what percentage of runs satisfy each assertion?
- Semantic quality: is the output meaningful and correct? (LLM-as-judge)
- A/B comparison: which harness version performs better?
- Confidence: statistical confidence intervals on pass rates

**Execution:** N runs (configurable, default 5-20) using Agent SDK for speed. Combines deterministic assertions with LLM-as-judge for semantic assertions.

**Assertions:** All Layer 2 assertions + `semantic` (LLM judge with threshold), `pass_rate` (minimum percentage).

**Analogy:** Load testing / chaos engineering for harness.

---

## Execution Architecture

### Executors

| Executor | Role | Harness Loading | Use Case |
|----------|------|----------------|----------|
| **Agent SDK** | Primary | `setting_sources=["user", "project", "local"]` loads CLAUDE.md, skills, hooks | Default for Layer 2 and 3 tests. ~95% harness fidelity. Best instrumentation. |
| **CLI Headless** | Fallback | `claude -p --output-format json` loads full harness | For AGENTS.md and memory-dependent tests. 100% fidelity. Less instrumentation. |
| **Static** | Layer 1 | N/A (no LLM) | All Layer 1 tests. Instantaneous. |

### Agent SDK Executor

The primary executor uses the Claude Agent SDK with native harness loading:

```python
from anthropic import ClaudeAgentOptions, query

async for message in query(
    prompt="<test prompt>",
    options=ClaudeAgentOptions(
        cwd="/path/to/project",
        setting_sources=["user", "project", "local"],
        allowed_tools=["Read", "Edit", "Bash", "Grep", "Glob", "Skill", ...],
        model="<configurable>",
        permission_mode="acceptEdits",
    ),
):
    # Capture: response text, tool calls, token usage, duration
```

**What it loads natively:**
- CLAUDE.md / .claude/CLAUDE.md (project rules)
- .claude/rules/*.md (organized rules)
- Parent/child CLAUDE.md files
- Skills (.claude/skills/\*/SKILL.md)
- Hooks (filesystem hooks from .claude/settings.json)

**What it does NOT load:**
- AGENTS.md (CLI-only feature)
- Memory files (.claude/projects/\*/memory/) (CLI-only feature)

### CLI Headless Executor

Fallback for full-fidelity testing:

```bash
claude -p "<test prompt>" --output-format json --max-turns <N>
```

Captures JSON output including response text, tool calls, and metadata.

### Executor Selection

Test specs declare their executor explicitly. Default is `sdk`:

```yaml
tests:
  - name: "test with SDK"
    executor: sdk        # Agent SDK (default)
  
  - name: "test with CLI"
    executor: cli        # CLI headless (for AGENTS.md/memory)
  
  - name: "static check"
    layer: static        # Always uses static executor
```

---

## Test Spec Format (YAML)

### Schema

```yaml
# .harness-test/tests/<component-name>.yaml
version: "1.0"
harness: <path to harness component>   # e.g., skills/commit.md, CLAUDE.md
name: "<human-readable test suite name>"
description: "<optional description>"

config:
  model: "claude-sonnet-4-6"           # Override model (optional)
  max_turns: 5                          # Max conversation turns (optional)
  timeout: 60                           # Seconds per test (optional)

tests:
  # --- Layer 1: Static Validation ---
  - name: "<test name>"
    layer: static
    assertions:
      - type: valid_yaml                # YAML frontmatter is valid
      - type: has_fields                # Required fields exist
        fields: [name, description]
      - type: file_exists               # Referenced file exists
        path: "<relative path>"
      - type: no_duplicates             # No duplicate definitions
      - type: no_conflicts              # No conflicting rules

  # --- Layer 2: Behavioral Testing ---
  - name: "<test name>"
    layer: behavioral
    executor: sdk                       # sdk (default) | cli
    prompt: "<prompt to send>"
    setup:                              # Optional: prepare test state
      - run: "<shell command>"
    assertions:
      - type: output_contains
        value: "<expected substring>"
      - type: output_not_contains
        value: "<unexpected substring>"
      - type: output_matches
        pattern: "<regex pattern>"
      - type: tool_called
        tool: "<tool name>"
        args_contain: "<optional arg substring>"
      - type: tool_not_called
        tool: "<tool name>"
      - type: exit_code
        value: 0
    teardown:                           # Optional: clean up
      - run: "<shell command>"

  # --- Layer 3: Statistical Evaluation ---
  - name: "<test name>"
    layer: statistical
    executor: sdk
    runs: 10                            # Number of executions
    prompt: "<prompt to send>"
    setup:
      - run: "<shell command>"
    assertions:
      - type: pass_rate                 # Deterministic assertion with threshold
        assertion: "output_contains: '<value>'"
        min_rate: 0.95
      - type: semantic                  # LLM-as-judge
        judge_prompt: "<question for the judge>"
        threshold: 0.8                  # Minimum pass rate
      - type: cost_under                # Token cost constraint
        max_tokens: 5000
    teardown:
      - run: "<shell command>"
```

### Test Isolation

Each test runs in isolation:

1. `setup` commands execute before the test
2. Test prompt runs via the selected executor
3. Assertions evaluate against captured output
4. `teardown` commands execute after the test (even on failure)

For Layer 3 (statistical), setup/teardown run once per individual run.

---

## CLI Commands

### `harness-test init`

Initializes the testing environment for a project.

**Flow:**
1. Check Claude Code is installed (`which claude`)
2. Detect authentication method:
   - Active Claude Code subscription (Pro/Max) → use via Agent SDK
   - API key → prompt user or read from environment
3. Scan project directory for harness components
4. Create `.harness-test/` directory with config

**Output:** `.harness-test/config.yaml`

```yaml
# .harness-test/config.yaml
version: "1.0"
auth:
  method: subscription | api_key
  api_key_env: ANTHROPIC_API_KEY       # If using API key
project:
  root: /path/to/project
  components:
    claude_md:
      - CLAUDE.md
      - .claude/CLAUDE.md
    rules:
      - .claude/rules/code-style.md
    skills:
      - .claude/skills/commit/SKILL.md
      - .claude/skills/review/SKILL.md
    hooks:
      source: .claude/settings.json
      count: 3
    subagents:
      - .claude/agents/reviewer.md
    agents_md: null                     # Not found
defaults:
  model: claude-sonnet-4-6
  executor: sdk
  timeout: 60
```

### `harness-test generate [component]`

Generates test specs via interactive TUI wizard.

**Flow:**
1. Load scanned components from config
2. **Static analysis** (deterministic): extract rules from CLAUDE.md, parse skill definitions, enumerate hooks, map references
3. **Claude analysis** (hybrid): send extracted structure to Claude to propose intelligent test paths, prompts, and assertions
4. **TUI wizard**: present proposed test paths as flowchart/mindmap, user selects and adjusts
5. Write YAML test specs to `.harness-test/tests/`

**Generator Architecture:**
- `analyzer.py`: Deterministic static analysis — parses files, extracts structure
- `proposer.py`: Claude-powered — takes parsed structure, proposes test scenarios with prompts and assertions
- `writer.py`: Serializes approved test plan to YAML

### `harness-test run [options]`

Executes test suites.

**Options:**
- `--layer static|behavioral|statistical` — run only specific layer
- `--failed` — re-run only previously failed tests
- `--suite <name>` — run specific test suite
- `--parallel <N>` — concurrent test execution (default: 1)

**Flow:**
1. Load test specs from `.harness-test/tests/`
2. Execute Layer 1 (static) — instant results
3. Execute Layer 2 (behavioral) — sequential or parallel
4. Execute Layer 3 (statistical) — N runs per test
5. Stream results to TUI live log (pass/fail in real-time)
6. Save results to `.harness-test/results/<timestamp>.json`

### `harness-test report [options]`

Displays test results dashboard.

**Options:**
- `--format terminal|json|html` — output format (default: terminal)
- `--compare <result-a> <result-b>` — compare two runs

**Metrics:**
- Test coverage: components with tests / total components
- Pass rate: passed / total (per layer, per component)
- Token usage: per test, per suite, total
- Duration: per test, per suite, total
- Trends: comparison with previous runs (if available)

---

## Project Structure

```
harness-test/
├── pyproject.toml
├── src/
│   └── harness_test/
│       ├── __init__.py
│       ├── main.py                     # Entry point
│       ├── cli.py                      # Typer CLI definitions
│       ├── config.py                   # Config model + .harness-test/config.yaml
│       │
│       ├── scanner/                    # Harness component discovery
│       │   ├── __init__.py
│       │   ├── base.py                 # Base scanner protocol
│       │   ├── claude_md.py            # CLAUDE.md parser (rule extraction)
│       │   ├── agents_md.py            # AGENTS.md parser
│       │   ├── skills.py               # Skill file parser (YAML frontmatter)
│       │   ├── hooks.py                # settings.json hook parser
│       │   ├── subagents.py            # .claude/agents/ parser
│       │   └── memory.py              # .claude/memory/ scanner
│       │
│       ├── validator/                  # Layer 1: Static validation
│       │   ├── __init__.py
│       │   ├── structural.py           # File existence, syntax, references
│       │   ├── conflicts.py            # Rule conflicts, duplicates
│       │   └── rules.py               # Validation rules registry
│       │
│       ├── generator/                  # Test plan generation
│       │   ├── __init__.py
│       │   ├── analyzer.py             # Static analysis (deterministic)
│       │   ├── proposer.py             # Claude-powered test path proposals
│       │   └── writer.py              # YAML test spec serializer
│       │
│       ├── runner/                     # Test execution engine
│       │   ├── __init__.py
│       │   ├── engine.py               # Orchestrator (loads specs, dispatches)
│       │   ├── executor_sdk.py         # Agent SDK executor (primary)
│       │   ├── executor_cli.py         # CLI headless executor (fallback)
│       │   ├── executor_static.py      # Static executor (Layer 1)
│       │   ├── assertions.py           # Deterministic assertion evaluators
│       │   ├── judge.py               # LLM-as-judge (semantic assertions)
│       │   └── collector.py           # Results aggregation
│       │
│       ├── reporter/                   # Report generation
│       │   ├── __init__.py
│       │   ├── metrics.py             # Coverage, tokens, performance calcs
│       │   └── formatter.py           # Terminal / JSON / HTML output
│       │
│       └── tui/                        # Textual TUI
│           ├── __init__.py
│           ├── app.py                  # Main Textual App
│           ├── theme.py               # Design tokens → Textual theme
│           ├── screens/
│           │   ├── __init__.py
│           │   ├── init_wizard.py      # SCR-01: Init wizard
│           │   ├── explorer.py         # SCR-02: Harness explorer
│           │   ├── test_plan.py        # SCR-03: Test plan viewer
│           │   ├── runner.py           # SCR-04: Test runner
│           │   ├── report.py           # SCR-05: Report dashboard
│           │   └── detail.py          # SCR-06: Test detail
│           └── widgets/
│               ├── __init__.py
│               ├── header.py           # AppHeader
│               ├── footer.py           # AppFooter
│               ├── metric_card.py      # MetricCard / MetricDigits
│               ├── live_log.py         # LiveLog (auto-scroll pass/fail)
│               ├── results_table.py    # ResultsTable with status
│               ├── component_tree.py   # ComponentTree navigation
│               ├── flow_diagram.py     # FlowDiagram (test paths)
│               ├── status_badge.py     # StatusBadge
│               ├── progress_bar.py     # TestProgressBar
│               └── diff_view.py       # DiffView (expected vs actual)
│
├── tests/                              # Harness Test's own tests
│   ├── conftest.py
│   ├── test_scanner/
│   ├── test_validator/
│   ├── test_generator/
│   ├── test_runner/
│   └── test_reporter/
│
└── examples/                           # Example harness + test specs
    ├── sample-harness/
    │   ├── CLAUDE.md
    │   └── .claude/skills/example/SKILL.md
    └── sample-tests/
        └── skill-example.yaml
```

---

## Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                        harness-test init                        │
│                                                                 │
│  Project Dir ──▶ Scanner ──▶ Component Registry ──▶ config.yaml │
└─────────────────────────────────────┬───────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                      harness-test generate                      │
│                                                                 │
│  config.yaml ──▶ Analyzer ──▶ Proposer (Claude) ──▶ TUI Wizard │
│                                                          │      │
│                                            YAML Test Specs ◀────┘
└─────────────────────────────────────┬───────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                        harness-test run                         │
│                                                                 │
│  Test Specs ──▶ Engine ──┬──▶ Static Executor (Layer 1)         │
│                          ├──▶ SDK Executor (Layer 2/3 default)  │
│                          └──▶ CLI Executor (Layer 2/3 fallback) │
│                                       │                         │
│                              Assertions + Judge                 │
│                                       │                         │
│                                  Collector                      │
│                                       │                         │
│                               results/<ts>.json                 │
└─────────────────────────────────────┬───────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                      harness-test report                        │
│                                                                 │
│  results/*.json ──▶ Metrics ──▶ Formatter ──▶ TUI Dashboard     │
│                                          └──▶ JSON / HTML       │
└─────────────────────────────────────────────────────────────────┘
```

---

## Dependencies

```toml
[project]
name = "harness-test"
requires-python = ">=3.12"
dependencies = [
    "typer>=0.12",              # CLI framework
    "textual>=3.0",             # TUI framework
    "anthropic>=1.0",           # Claude Agent SDK
    "pyyaml>=6.0",              # YAML parsing (test specs)
    "pydantic>=2.0",            # Data validation (config, specs, results)
    "rich>=13.0",               # Rich text (Textual dependency)
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "ruff>=0.5",
]

[project.scripts]
harness-test = "harness_test.main:app"
```

---

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Primary executor | Agent SDK with `setting_sources` | Loads harness natively (~95% fidelity), full programmatic control over outputs and tool calls |
| Fallback executor | CLI headless (`claude -p`) | 100% fidelity for AGENTS.md and memory-dependent scenarios |
| Test spec format | YAML | Human-readable, easy to generate via wizard, familiar to devs |
| Test generation | Hybrid (static + Claude) | Static analysis extracts structure deterministically; Claude proposes intelligent test paths and prompts |
| 3 layers | Static → Behavioral → Statistical | Progressive cost/fidelity trade-off; users choose what they need |
| TUI framework | Textual | Mature Python TUI, async-first, rich widget library |
| LLM judge | Optional per assertion | Users choose: deterministic-only (cheap) or semantic (expressive) |
| Test isolation | setup/teardown per test | Clean state between tests; prevents cascade failures |

---

## Harness Component Coverage

| Component | Scanner | Layer 1 (Static) | Layer 2 (Behavioral) | Layer 3 (Statistical) |
|-----------|---------|-------------------|---------------------|----------------------|
| CLAUDE.md | Parse rules, sections | Syntax, conflicts, duplicates | Rule compliance via SDK | Compliance rate over N runs |
| Skills | Parse YAML + content | Frontmatter, references, fields | Activation + output via SDK | Activation rate + quality |
| Hooks | Parse settings.json | Script exists, executable, valid events | Execute hook scripts directly | N/A (deterministic) |
| Subagents | Parse agent configs | Config completeness, deps | Delegation behavior via SDK | Delegation rate |
| AGENTS.md | Parse markdown | Syntax, structure | Behavior via CLI (fallback) | Behavior rate via CLI |
| Memory | Scan memory dir | File structure, format | Impact on behavior via CLI | Impact rate via CLI |

---

## Future Considerations (Post-MVP)

- **CI/CD integration**: `harness-test run --ci` with exit codes and machine-readable output
- **Watch mode**: `harness-test watch` re-runs affected tests on harness file changes
- **Cross-model comparison**: Run same tests against different models, compare results
- **Version tracking**: Track harness performance across git commits
- **Community test library**: Shareable test specs for common harness patterns
