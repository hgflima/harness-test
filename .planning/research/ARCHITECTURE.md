# Architecture Research

**Domain:** CLI + TUI testing framework for Claude Code harness components
**Researched:** 2026-04-03
**Confidence:** HIGH

## Validation of Existing Architecture

The existing architecture document at `.harn/docs/architecture.md` is well-structured and makes sound decisions. This research validates most choices and flags a few areas worth refining.

**Validated decisions:**
- Three-layer testing model (static, behavioral, statistical) -- aligns with promptfoo's deterministic/model-graded assertion split and industry patterns for progressive cost/fidelity tradeoffs
- Agent SDK as primary executor with CLI headless fallback -- confirmed by SDK docs that `setting_sources` loads CLAUDE.md, skills, and hooks natively
- YAML test spec format with Pydantic validation -- standard practice, confirmed by promptfoo's `promptfooconfig.yaml` pattern
- Textual for TUI -- the dominant Python TUI framework in 2025-2026, actively maintained, supports multi-screen navigation via push/pop/modes
- Pipeline architecture (scanner -> validator -> generator -> runner -> reporter) -- matches pytest's collection-then-execution model and promptfoo's config-expand-execute-assert-report pipeline

**Challenged / refined decisions:**
- Import path: The architecture uses `from anthropic import ClaudeAgentOptions, query` but the actual SDK package is `claude-agent-sdk` with imports from `claude_agent_sdk`. This is a critical correction.
- Executor concurrency: The architecture mentions `--parallel <N>` but does not detail the concurrency control mechanism. Use `asyncio.Semaphore` for bounded concurrent execution -- essential for Layer 3 statistical runs.
- Screen architecture: The 6-screen design is ambitious for MVP. Textual's screen modes pattern could simplify this, but the document does not describe the navigation model.
- Missing: No event bus or message broker between components. The pipeline is described as linear, but runner-to-TUI communication needs real-time streaming.

---

## System Overview

```
+---------------------------------------------------------------+
|                      Presentation Layer                        |
|  +----------+  +-------------------------------------------+  |
|  | Typer    |  | Textual TUI                               |  |
|  | CLI      |  |  +--------+ +--------+ +-------+ +------+ |  |
|  | Commands |  |  |Init    | |Explorer| |Runner | |Report| |  |
|  +----+-----+  |  |Wizard  | |Screen  | |Screen | |Dash  | |  |
|       |         |  +--------+ +--------+ +-------+ +------+ |  |
|       |         +-------------------------------------------+  |
+-------+-------------------------------------------------------+
        |                    |
        v                    v
+---------------------------------------------------------------+
|                      Orchestration Layer                       |
|  +----------+  +-----------+  +-----------+  +-------------+  |
|  | Config   |  | Scanner   |  | Generator |  | Runner      |  |
|  | Manager  |  | Pipeline  |  | Pipeline  |  | Engine      |  |
|  +----------+  +-----------+  +-----------+  +------+------+  |
|                                                      |         |
+------------------------------------------------------+---------+
                                                       |
+------------------------------------------------------+---------+
|                      Execution Layer                           |
|  +-----------+  +-------------+  +-------------+               |
|  | Static    |  | Agent SDK   |  | CLI         |               |
|  | Executor  |  | Executor    |  | Headless    |               |
|  | (Layer 1) |  | (Layer 2/3) |  | Executor    |               |
|  +-----------+  +-------------+  +-------------+               |
+---------------------------------------------------------------+
                          |
+---------------------------------------------------------------+
|                      Evaluation Layer                          |
|  +--------------+  +-------------+  +-----------+              |
|  | Deterministic|  | LLM Judge   |  | Results   |              |
|  | Assertions   |  | (Semantic)  |  | Collector |              |
|  +--------------+  +-------------+  +-----------+              |
+---------------------------------------------------------------+
                                            |
+---------------------------------------------------------------+
|                      Storage Layer                             |
|  +-------------------+  +------------------+                   |
|  | YAML Test Specs   |  | JSON Results     |                  |
|  | (.harness-test/   |  | (.harness-test/  |                  |
|  |  tests/)          |  |  results/)       |                  |
|  +-------------------+  +------------------+                   |
+---------------------------------------------------------------+
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| CLI Commands | Parse arguments, dispatch to orchestration layer | Typer app with subcommands (init, generate, run, report) |
| TUI App | Interactive UI with screen navigation, real-time display | Textual App with push_screen/pop_screen and modes |
| Config Manager | Load/save `.harness-test/config.yaml`, merge defaults | Pydantic BaseModel + PyYAML loader |
| Scanner Pipeline | Discover and parse harness components from project | Per-component scanner classes returning typed models |
| Generator Pipeline | Static analysis + Claude-proposed test paths | Analyzer (deterministic) -> Proposer (Claude) -> Writer (YAML) |
| Runner Engine | Orchestrate test execution, dispatch to executors | Async engine with semaphore-bounded concurrency |
| Static Executor | Parse and validate harness files without LLM | Pure Python validation rules |
| Agent SDK Executor | Execute prompts via `claude_agent_sdk.query()` | Async generator consuming `Message` types |
| CLI Headless Executor | Execute prompts via `claude -p` subprocess | `asyncio.create_subprocess_exec` with JSON output parsing |
| Deterministic Assertions | Evaluate output_contains, regex, tool_called, etc. | Pure functions returning pass/fail + reason |
| LLM Judge | Evaluate semantic quality via Claude-as-judge | Agent SDK query with judge prompt, threshold comparison |
| Results Collector | Aggregate per-test results into run summary | Dataclass/Pydantic model accumulating results |
| Reporter | Format and display results | Rich/Textual rendering or JSON/HTML serialization |

---

## Recommended Project Structure

The existing structure in the architecture doc is well-organized. One refinement: add a `models/` package for shared Pydantic types that cross component boundaries.

```
src/
├── harness_test/
│   ├── __init__.py
│   ├── main.py              # Entry point, Typer app
│   ├── cli.py               # CLI command definitions
│   ├── config.py            # Config loading and validation
│   │
│   ├── models/              # Shared Pydantic models
│   │   ├── __init__.py
│   │   ├── spec.py          # TestSpec, TestCase, Assertion models
│   │   ├── result.py        # TestResult, RunResult, RunSummary
│   │   ├── component.py     # HarnessComponent, ScanResult
│   │   └── config.py        # ProjectConfig model
│   │
│   ├── scanner/             # Harness component discovery
│   │   ├── __init__.py
│   │   ├── base.py          # Scanner protocol
│   │   ├── claude_md.py     # CLAUDE.md rule extraction
│   │   ├── skills.py        # Skill YAML frontmatter parsing
│   │   ├── hooks.py         # settings.json hook parsing
│   │   ├── subagents.py     # Agent config parsing
│   │   ├── agents_md.py     # AGENTS.md parsing
│   │   └── memory.py        # Memory file scanning
│   │
│   ├── validator/           # Layer 1: Static validation
│   │   ├── __init__.py
│   │   ├── structural.py    # File existence, syntax checks
│   │   ├── conflicts.py     # Rule conflicts, duplicates
│   │   └── rules.py         # Validation rule registry
│   │
│   ├── generator/           # Test plan generation
│   │   ├── __init__.py
│   │   ├── analyzer.py      # Deterministic structure extraction
│   │   ├── proposer.py      # Claude-powered test proposals
│   │   └── writer.py        # YAML serialization
│   │
│   ├── runner/              # Test execution engine
│   │   ├── __init__.py
│   │   ├── engine.py        # Orchestrator with concurrency control
│   │   ├── executors/       # Executor implementations
│   │   │   ├── __init__.py
│   │   │   ├── base.py      # Executor protocol
│   │   │   ├── sdk.py       # Agent SDK executor
│   │   │   ├── cli.py       # CLI headless executor
│   │   │   └── static.py    # Static validation executor
│   │   ├── assertions.py    # Deterministic assertion evaluators
│   │   ├── judge.py         # LLM-as-judge semantic evaluator
│   │   └── collector.py     # Results aggregation
│   │
│   ├── reporter/            # Report generation
│   │   ├── __init__.py
│   │   ├── metrics.py       # Coverage, tokens, performance
│   │   └── formatter.py     # Terminal / JSON / HTML output
│   │
│   └── tui/                 # Textual TUI
│       ├── __init__.py
│       ├── app.py           # Main Textual App with modes
│       ├── theme.py         # Design tokens
│       ├── screens/         # One screen per major workflow
│       │   ├── __init__.py
│       │   ├── init_wizard.py
│       │   ├── explorer.py
│       │   ├── test_plan.py
│       │   ├── runner.py
│       │   ├── report.py
│       │   └── detail.py
│       └── widgets/         # Reusable UI components
│           ├── __init__.py
│           ├── header.py
│           ├── footer.py
│           ├── metric_card.py
│           ├── live_log.py
│           ├── results_table.py
│           ├── component_tree.py
│           ├── flow_diagram.py
│           ├── status_badge.py
│           ├── progress_bar.py
│           └── diff_view.py
```

### Structure Rationale

- **models/:** Extracted from the existing architecture to prevent circular imports. Scanner, runner, reporter, and TUI all need the same `TestResult` and `TestSpec` types. A shared models package is the clean boundary.
- **runner/executors/:** Promoted from flat files to a sub-package because the executor protocol + three implementations + potential future executors warrant encapsulation. Mirrors promptfoo's `src/providers/` pattern.
- **tui/screens/ and tui/widgets/:** Already in the existing architecture and correctly separated. Textual's pattern of screen classes + reusable widgets maps directly.

---

## Architectural Patterns

### Pattern 1: Protocol-Based Executor Dispatch

**What:** Define an `Executor` protocol that all executor implementations conform to, with the runner engine dispatching based on test spec configuration.

**When to use:** Any time the runner needs to execute a test. The engine selects the executor, the executor runs the prompt and returns a structured result.

**Trade-offs:** Clean separation and easy to add new executors. Slight overhead from abstraction, but negligible for a tool that waits on LLM calls.

**Example:**
```python
from typing import Protocol, runtime_checkable
from harness_test.models.spec import TestCase
from harness_test.models.result import ExecutionResult

@runtime_checkable
class Executor(Protocol):
    async def execute(self, test: TestCase) -> ExecutionResult:
        """Run a test case and return structured results."""
        ...

    def supports(self, test: TestCase) -> bool:
        """Whether this executor can handle the given test case."""
        ...
```

### Pattern 2: Async Semaphore-Bounded Concurrency

**What:** Use `asyncio.Semaphore` to limit concurrent LLM calls in the runner engine. Critical for Layer 3 statistical tests that run N iterations per test case.

**When to use:** Always, in the runner engine. Default concurrency of 1 (sequential) with `--parallel N` to increase.

**Trade-offs:** Prevents rate limiting and runaway costs. Makes token accounting accurate per-test. Adds minimal complexity to the event loop.

**Example:**
```python
import asyncio

class RunnerEngine:
    def __init__(self, concurrency: int = 1):
        self._semaphore = asyncio.Semaphore(concurrency)

    async def run_test(self, test: TestCase, executor: Executor) -> TestResult:
        async with self._semaphore:
            execution = await executor.execute(test)
            assertions = await self.evaluate_assertions(test, execution)
            return TestResult(execution=execution, assertions=assertions)

    async def run_suite(self, suite: TestSuite) -> list[TestResult]:
        tasks = [self.run_test(t, self.get_executor(t)) for t in suite.tests]
        return await asyncio.gather(*tasks)
```

### Pattern 3: Textual Screen Modes for Multi-Section Navigation

**What:** Use Textual's `MODES` system to organize screens into independent navigation stacks rather than a single flat stack.

**When to use:** The TUI has at least two distinct workflows (e.g., "setup" mode for init/explorer and "testing" mode for runner/report). Modes prevent accidental screen stack pollution.

**Trade-offs:** More structured than flat push/pop, but adds a mode-switching abstraction. Worth it for 6+ screens.

**Example:**
```python
from textual.app import App
from textual.screen import Screen

class HarnessTestApp(App):
    MODES = {
        "setup": "init_wizard",       # Init + explorer
        "testing": "runner",          # Runner + report
    }
    SCREENS = {
        "init_wizard": InitWizardScreen,
        "explorer": ExplorerScreen,
        "runner": RunnerScreen,
        "report": ReportScreen,
        "detail": DetailScreen,
    }
```

### Pattern 4: Event-Driven Runner-to-TUI Communication

**What:** Use Python's `asyncio.Queue` or Textual's message passing to stream real-time test results from the runner engine to the TUI. The runner pushes events (test started, assertion passed, test complete); the TUI consumes and renders them.

**When to use:** During `harness-test run` when the TUI runner screen needs live updates.

**Trade-offs:** Decouples runner logic from display logic. Queue-based approach is simple and avoids callback spaghetti. Textual's `post_message()` or `call_from_thread()` bridges async runner to UI thread.

**Example:**
```python
import asyncio
from dataclasses import dataclass

@dataclass
class RunEvent:
    """Events emitted by runner engine."""
    type: str  # "test_started", "assertion_result", "test_complete", "suite_complete"
    data: dict

class RunnerEngine:
    def __init__(self, event_queue: asyncio.Queue[RunEvent] | None = None):
        self._events = event_queue

    async def _emit(self, event: RunEvent):
        if self._events:
            await self._events.put(event)

    async def run_test(self, test: TestCase, executor: Executor) -> TestResult:
        await self._emit(RunEvent("test_started", {"name": test.name}))
        result = await executor.execute(test)
        await self._emit(RunEvent("test_complete", {"name": test.name, "passed": result.passed}))
        return result
```

### Pattern 5: Layered Assertion Evaluation

**What:** Separate deterministic assertions (pure functions, zero cost) from semantic assertions (LLM-as-judge, token cost). Evaluate deterministic first; if they fail, skip semantic (saves tokens). This mirrors promptfoo's split between deterministic and model-graded assertions.

**When to use:** Every test evaluation. Layer 2 uses only deterministic. Layer 3 adds semantic on top.

**Trade-offs:** Saves tokens by short-circuiting. Makes assertion costs predictable and controllable.

---

## Data Flow

### Init Flow

```
User runs `harness-test init`
    |
    v
CLI parses args -> Config Manager checks prerequisites
    |
    v
Scanner Pipeline discovers harness components in project:
    CLAUDE.md scanner -> Skills scanner -> Hooks scanner -> ...
    |
    v
ScanResult (list of discovered components with metadata)
    |
    v
Config Manager writes .harness-test/config.yaml
    |
    v
TUI Init Wizard (if interactive): displays scan results, user confirms
```

### Generate Flow

```
User runs `harness-test generate [component]`
    |
    v
CLI loads config.yaml -> Analyzer extracts structure from components
    |                     (rules from CLAUDE.md, skills definitions,
    |                      hook configurations, reference maps)
    v
Proposer sends extracted structure to Claude via Agent SDK
    |
    v
Claude returns proposed test scenarios (prompts + expected assertions)
    |
    v
TUI Test Plan screen: user reviews, selects, adjusts proposals
    |
    v
Writer serializes approved tests to .harness-test/tests/<name>.yaml
```

### Run Flow

```
User runs `harness-test run`
    |
    v
CLI loads test specs from .harness-test/tests/*.yaml
    |
    v
Runner Engine groups tests by layer (static first, then behavioral, then statistical)
    |
    +---> Layer 1 (Static): Static Executor validates files
    |         |
    |         v
    |     Deterministic assertions evaluate scan results
    |         |
    |         v
    |     Results collected (instant, zero tokens)
    |
    +---> Layer 2 (Behavioral): SDK/CLI Executor runs prompts
    |         |
    |         v
    |     Capture: response text, tool calls, token usage, duration
    |         |
    |         v
    |     Deterministic assertions evaluate captured output
    |         |
    |         v
    |     Results collected (per-test cost)
    |
    +---> Layer 3 (Statistical): SDK Executor runs N times per test
              |
              v
          For each of N runs: execute -> capture -> assert
              |
              v
          Aggregate: pass rates, confidence intervals, semantic scores
              |
              v
          LLM Judge evaluates semantic assertions (if configured)
              |
              v
          Results collected with statistical metadata
    |
    v
All results -> Collector -> .harness-test/results/<timestamp>.json
    |
    v
TUI Runner Screen: live events streamed via asyncio.Queue
```

### Report Flow

```
User runs `harness-test report`
    |
    v
CLI loads results from .harness-test/results/*.json
    |
    v
Metrics engine calculates:
    - Coverage: components with tests / total components
    - Pass rate: per layer, per component, overall
    - Token usage: per test, per suite, total
    - Duration: per test, per suite, total
    - Trends: diff against previous runs
    |
    v
Formatter renders to selected output:
    - Terminal (Rich/Textual) -> TUI Report Dashboard
    - JSON -> machine-readable export
    - HTML -> shareable report file
```

### Key Data Flows

1. **Config propagation:** `config.yaml` is loaded once and threaded through all operations. It carries discovered components, auth method, defaults. Pydantic model ensures validity at load time.
2. **Test spec lifecycle:** Created by generator, consumed by runner, referenced by reporter. The YAML spec is the single source of truth for what to test.
3. **Result persistence:** JSON files in `.harness-test/results/` with timestamps. Each file contains full run metadata (config snapshot, per-test results, aggregate stats). This enables cross-run comparison without a database.
4. **Runner-to-TUI streaming:** asyncio.Queue carries `RunEvent` objects from engine to TUI. The runner screen consumes events and updates widgets (live log, progress bar, status badges) in real time.

---

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1-20 tests | Sequential execution (default). Single JSON results file. No optimization needed. |
| 20-100 tests | Parallel execution with `--parallel 3-5`. Semaphore-bounded. Layer 1 runs first to catch issues before spending tokens. |
| 100+ tests | Layer 1 as gate: only run Layer 2/3 if static passes. Consider test suite partitioning. JSON results may need indexing or summary caching. |

### Scaling Priorities

1. **First bottleneck: LLM API latency.** Each behavioral test takes 5-30 seconds. At 50 tests, sequential execution takes 4-25 minutes. Solution: `--parallel` with semaphore. Rate limit detection via Agent SDK's `RateLimitEvent`.
2. **Second bottleneck: Layer 3 token cost.** Statistical tests with N=10 runs multiply cost 10x. Solution: Layer 1 gating, configurable N, cost budgets (`max_budget_usd` in ClaudeAgentOptions), and `cost_under` assertions to catch runaway tests.
3. **Third bottleneck: Results file size.** With many statistical runs, JSON files grow. Not a concern for MVP but consider chunked writes or summary-only mode for CI later.

---

## Anti-Patterns

### Anti-Pattern 1: God Engine

**What people do:** Put all orchestration logic (scanning, validation, execution, assertion, reporting) in a single engine class.
**Why it's wrong:** Violates single responsibility. Makes testing the tool itself painful. Scanner changes break reporter.
**Do this instead:** Each pipeline stage is its own module with clear input/output types. The CLI/TUI orchestrates by calling stages in sequence. Shared types live in `models/`.

### Anti-Pattern 2: Tight Coupling Between TUI and Runner

**What people do:** Have the TUI screen directly call executor methods and manage test lifecycle.
**Why it's wrong:** Makes the CLI mode impossible (headless). Makes testing the runner require a TUI instance.
**Do this instead:** Runner engine is fully independent. TUI and CLI both call the same engine API. Communication via event queue (TUI) or direct return (CLI).

### Anti-Pattern 3: Synchronous Executor Calls

**What people do:** Use `subprocess.run()` for CLI executor or synchronous HTTP for SDK.
**Why it's wrong:** Blocks the event loop, kills TUI responsiveness, prevents parallel execution.
**Do this instead:** Everything async. `asyncio.create_subprocess_exec()` for CLI. Agent SDK's `query()` is already async. Textual is async-native.

### Anti-Pattern 4: Untyped Test Spec Parsing

**What people do:** Load YAML into raw dicts and access keys directly throughout the codebase.
**Why it's wrong:** Typos in field names cause runtime errors deep in execution. No IDE completion. No validation at load time.
**Do this instead:** Pydantic models for every YAML structure. `TestSpec.model_validate(yaml.safe_load(f))` at load time. All downstream code works with typed models.

### Anti-Pattern 5: Mixing Assertion Evaluation with Execution

**What people do:** Check assertions inside the executor during execution.
**Why it's wrong:** Couples execution output capture with evaluation logic. Makes it impossible to re-evaluate assertions on cached results. Breaks the statistical aggregation pattern.
**Do this instead:** Executor returns `ExecutionResult` (raw output, tool calls, metadata). Assertions evaluate the `ExecutionResult` separately. Collector aggregates assertion results.

---

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Claude Agent SDK | `claude_agent_sdk.query()` async generator | Package: `pip install claude-agent-sdk`. Requires Python 3.10+. SDK bundles its own CLI. |
| Claude Code CLI | `asyncio.create_subprocess_exec("claude", "-p", ...)` | Fallback executor. Must be installed separately. JSON output via `--output-format json`. |
| Anthropic API (for judge) | Via Agent SDK with custom system prompt | LLM-as-judge uses same SDK, different prompt. Consider a cheaper/faster model for judging. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| CLI <-> Engine | Direct function calls | CLI parses args, calls engine methods, formats output |
| TUI <-> Engine | asyncio.Queue (events) + direct calls (commands) | TUI pushes commands, consumes events for live updates |
| Engine <-> Executors | Executor protocol, async dispatch | Engine selects executor, calls `execute()`, receives `ExecutionResult` |
| Engine <-> Assertions | Direct function calls | Engine passes `ExecutionResult` to assertion evaluators |
| Scanner <-> Models | Returns Pydantic models | Scanner populates typed `ScanResult` / `HarnessComponent` models |
| Generator <-> Agent SDK | `query()` with analysis prompt | Proposer sends extracted structure, receives test proposals |

---

## Build Order Implications

Based on dependency analysis, components should be built in this order:

### Phase 1: Foundation (no LLM dependency)
1. **models/** -- Shared Pydantic types. Everything depends on these.
2. **config.py** -- Config loading. Scanner and runner need it.
3. **scanner/** -- Component discovery. Generator and validator need it.
4. **validator/** (Layer 1 static) -- Can run immediately after scanning.
5. **CLI skeleton** -- `init` and basic `run --layer static` commands.

**Rationale:** This phase delivers value with zero token cost. Users get `harness-test init` (scan project) and `harness-test run --layer static` (validate configs). Foundation types are locked in before any LLM integration.

### Phase 2: Execution Core (LLM dependency)
1. **runner/executors/base.py** -- Executor protocol.
2. **runner/executors/sdk.py** -- Agent SDK executor (primary path).
3. **runner/assertions.py** -- Deterministic assertion evaluators.
4. **runner/engine.py** -- Orchestrator with concurrency control.
5. **runner/collector.py** -- Results aggregation.
6. **CLI `run` command** -- Full Layer 2 behavioral testing.

**Rationale:** This phase adds behavioral testing. The SDK executor is built first because it covers ~95% of use cases. CLI executor is deferred to Phase 3.

### Phase 3: Full Pipeline
1. **runner/executors/cli.py** -- CLI headless fallback executor.
2. **runner/judge.py** -- LLM-as-judge for semantic assertions.
3. **reporter/** -- Metrics and formatting.
4. **generator/** -- Analyzer, proposer, writer.
5. **CLI `generate` and `report` commands**.

**Rationale:** CLI executor, judge, and generator all depend on the core execution pipeline being stable. Reporter needs results to format. Generator is the most complex feature and benefits from understanding the test spec format through building earlier phases.

### Phase 4: TUI
1. **tui/app.py** -- Main app with screen modes.
2. **tui/widgets/** -- Reusable components.
3. **tui/screens/runner.py** -- Most important screen (live test execution).
4. **tui/screens/report.py** -- Results dashboard.
5. **tui/screens/init_wizard.py** -- Interactive init.
6. **tui/screens/explorer.py** -- Harness browser.
7. **tui/screens/test_plan.py** and **detail.py** -- Remaining screens.

**Rationale:** TUI is a presentation layer that wraps the already-working CLI. Build it last so the underlying engine is stable. Runner screen first because it provides the most value (live progress). Consider deferring explorer and test_plan screens if scope needs cutting.

### Dependency Graph

```
models/ ─────────────────────────> (everything depends on this)
    |
    v
config.py ──> scanner/ ──> validator/ ──> CLI init + run --layer static
                 |
                 v
         runner/engine.py ──> executors/sdk.py ──> assertions.py
                 |                                       |
                 v                                       v
         collector.py ──> CLI run (Layer 2) ──> reporter/
                 |
                 v
         executors/cli.py ──> judge.py ──> CLI run (Layer 3)
                 |
                 v
         generator/ ──> CLI generate
                 |
                 v
         tui/ ──> (wraps all of the above)
```

---

## SDK Import Correction

The existing architecture document uses incorrect imports:

```python
# INCORRECT (in architecture doc)
from anthropic import ClaudeAgentOptions, query

# CORRECT (verified from official SDK)
from claude_agent_sdk import query, ClaudeAgentOptions
```

The package is `claude-agent-sdk` (installed via `pip install claude-agent-sdk`), not part of the `anthropic` package. This is a critical correction for the implementation phase.

Additionally, key message types to import:
```python
from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    ToolResultBlock,
    RateLimitEvent,
)
```

---

## Sources

- [Anthropic Agent SDK Python reference](https://platform.claude.com/docs/en/agent-sdk/python) -- MEDIUM confidence (official docs)
- [Claude Agent SDK Python GitHub](https://github.com/anthropics/claude-agent-sdk-python) -- HIGH confidence (source of truth)
- [Textual screens guide](https://textual.textualize.io/guide/screens/) -- HIGH confidence (official docs)
- [Textual GitHub](https://github.com/Textualize/textual) -- HIGH confidence (official source)
- [Promptfoo architecture (DeepWiki)](https://deepwiki.com/promptfoo/promptfoo) -- MEDIUM confidence (third-party analysis of open source)
- [Promptfoo GitHub](https://github.com/promptfoo/promptfoo) -- HIGH confidence (official source)
- [pytest plugin architecture](https://docs.pytest.org/en/stable/how-to/writing_plugins.html) -- HIGH confidence (official docs)
- [Pydantic YAML validation patterns](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) -- HIGH confidence (official docs)
- [Python asyncio Semaphore docs](https://docs.python.org/3/library/asyncio-sync.html) -- HIGH confidence (stdlib docs)

---
*Architecture research for: CLI + TUI testing framework for Claude Code harness components*
*Researched: 2026-04-03*
