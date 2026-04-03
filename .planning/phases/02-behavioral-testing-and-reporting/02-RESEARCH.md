# Phase 2: Behavioral Testing and Reporting - Research

**Researched:** 2026-04-03
**Domain:** YAML test spec parsing, Agent SDK execution, assertion evaluation, Rich Live streaming, structured test reporting
**Confidence:** HIGH

## Summary

Phase 2 transforms harness-test from a static validation tool into a behavioral testing framework. The core work spans four domains: (1) YAML test spec loading with Pydantic validation, (2) Agent SDK executor that runs prompts against the user's harness and captures responses/tool calls/tokens, (3) deterministic assertion evaluation on captured output, and (4) Rich-powered streaming progress and reporting. All four domains use libraries already proven in Phase 1 (Pydantic, ruamel.yaml, Rich, Typer) plus the new claude-agent-sdk dependency.

The Claude Agent SDK (>=0.1.55) is the critical new dependency. It provides `query()` as an async iterator yielding typed messages (`AssistantMessage`, `ResultMessage`, `RateLimitEvent`), with `ResultMessage` containing `total_cost_usd`, `usage` dict (input/output/cache tokens), and `model_usage` per-model breakdown. The SDK handles rate limit retries internally, but the Python wrapper had a known crash on `rate_limit_event` (fixed in v0.1.40). Session leak bug (#560) remains open but is irrelevant since the decisions specify one fresh `query()` call per test (D-06), which creates a new session each time.

**Primary recommendation:** Build four modules in sequence -- `models/test_spec.py` (Pydantic models), `runner/` package (executor + assertions + collector), CLI integration (extending `run` command + new `report` command), and reporting (Rich tables reading from result JSON). Use the established discriminated union pattern from Phase 1's `HarnessComponent` for both assertion types and message types.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** One YAML test spec file per harness component (e.g., `claude-md.yaml`, `commit-skill.yaml`) -- matches mental model of "testing this component"
- **D-02:** Test spec files live in `.harness-test/tests/` directory, discovered by globbing `*.yaml` and `*.yml`
- **D-03:** Test specs follow the architecture doc format: `version`, `harness`, `name`, `description`, `config` block, `tests` array with `name`, `layer`, `prompt`, `assertions`, `setup`, `teardown`
- **D-04:** Assertions use Pydantic discriminated union on `type` field -- same pattern as `HarnessComponent` from Phase 1. Supported types: `output_contains`, `output_not_contains`, `output_matches`, `tool_called`, `tool_not_called`, `exit_code`
- **D-05:** Test specs validated via Pydantic on load with clear error messages showing file path, line context, and what's wrong -- reject early before spending tokens
- **D-06:** One Agent SDK session per test case -- fresh `query()` call per test guarantees isolation (BEHV-03). No session reuse between tests.
- **D-07:** Agent SDK initialized with `setting_sources=["project"]` to load CLAUDE.md, skills, hooks natively. `permission_mode="acceptEdits"` for non-interactive execution.
- **D-08:** Defensive handling for known SDK bugs: timeout per test (configurable, default 60s), retry on rate limit errors (3 attempts with exponential backoff), log hook drop events as warnings without failing the test
- **D-09:** Sequential test execution by default for predictable behavior and clearer output. Future `--parallel` flag deferred to post-v1.
- **D-10:** Each test's Agent SDK messages captured in full -- response text, tool calls (name + args), token counts (input/output), duration. This raw data feeds both assertions and reporting.
- **D-11:** Test results stored as JSON in `.harness-test/results/` directory with timestamped filenames (`YYYY-MM-DDTHH-MM-SS.json`)
- **D-12:** Latest run results also written to `.harness-test/results/latest.json` (overwritten each run) -- this is what `--failed` reads
- **D-13:** Result schema is a Pydantic model: per-test records with test name, suite name, layer, pass/fail status, assertion results (each with expected/actual/pass), token usage, cost estimate, duration, error message if any
- **D-14:** `harness-test run --failed` reads `latest.json`, filters to failed test cases, and re-runs only those. If no latest.json exists, error with "No previous run found. Run harness-test run first."
- **D-15:** Rich Live display during test execution showing per-test status updates -- test name with spinner while running, green checkmark or red X when complete
- **D-16:** Summary line updates in real-time: "Running: X/Y tests (Z passed, W failed)" -- same quiet-by-default philosophy as Phase 1 (D-02)
- **D-17:** Verbose mode (`-v`) additionally streams assertion-level detail as each test completes
- **D-18:** JSON output mode (`--json`) suppresses Rich Live display and outputs final JSON result only -- suitable for CI/pipeline consumption
- **D-19:** `harness-test report` reads `.harness-test/results/latest.json` and renders formatted output -- does NOT re-run tests
- **D-20:** Terminal report extends Phase 1's Rich table pattern: one table per component with columns for test name, status (PASS/FAIL), assertions (passed/total), tokens, cost
- **D-21:** Failed assertions show expanded detail rows: assertion type, expected value, actual value
- **D-22:** Report summary includes: total tests, pass/fail counts, total tokens (input + output), total estimated USD cost, component coverage (components with tests / total discovered components)
- **D-23:** `harness-test report --json` outputs the raw JSON from latest.json (already structured)
- **D-24:** Exit codes follow Phase 1 convention: 0 = report rendered successfully, 2 = runtime error (no results file, bad format)

### Claude's Discretion
- Exact Pydantic model field names and nesting for test spec and result schemas
- Internal runner architecture (how the test loop is organized)
- Specific Rich Live layout (panel width, update frequency)
- Cost estimation formula (model pricing may vary)
- How to handle tests that time out (count as fail vs separate status)
- Error message wording for validation failures

### Deferred Ideas (OUT OF SCOPE)
- Parallel test execution (`--parallel` flag) -- performance optimization, not v1 essential
- CLI headless executor fallback for AGENTS.md/memory tests -- v2 when demand validated
- Layer 3 statistical evaluation (N-run, LLM-as-judge) -- v2 per REQUIREMENTS.md
- Test generation wizard -- v2 per REQUIREMENTS.md
- Watch mode / file-change re-runs -- out of scope per PROJECT.md
- A/B harness comparison -- v2 feature
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SPEC-01 | User can write YAML test specs defining test cases with prompts, assertions, and setup/teardown | ruamel.yaml for loading, Pydantic models for schema validation, architecture doc defines exact YAML format |
| SPEC-02 | Test specs support Layer 1 (static), Layer 2 (behavioral), and Layer 3 (statistical) test types | Pydantic discriminated union on `layer` field; Layer 3 parsing supported but execution deferred to v2 |
| SPEC-03 | Test specs are validated via Pydantic with clear error messages for invalid definitions | Pydantic v2.12 ValidationError with `error.errors()` gives structured error context; wrap with file path annotation |
| BEHV-01 | Runner executes test prompts via Agent SDK with `setting_sources` to load harness natively | `claude-agent-sdk` `query()` with `ClaudeAgentOptions(setting_sources=["project"], permission_mode="acceptEdits")` |
| BEHV-02 | Runner supports deterministic assertions: output_contains, output_not_contains, output_matches (regex), tool_called, tool_not_called, exit_code | Pure Python assertion functions operating on captured `AssistantMessage` content and `ToolUseBlock` data |
| BEHV-03 | Each test runs in isolation with setup commands before and teardown commands after | Fresh `query()` per test (new session each call); `subprocess.run()` for setup/teardown shell commands |
| BEHV-04 | Runner tracks input/output tokens and estimated USD cost per test and per run | `ResultMessage.usage` dict with `input_tokens`/`output_tokens`; `ResultMessage.total_cost_usd` for cost; per-model pricing constants as fallback |
| BEHV-05 | Runner streams real-time pass/fail progress per test case during execution | Rich `Live` display with dynamically regenerated `Table`; `live.update()` after each test completes |
| CLI-02 | User can run `harness-test run` to execute test suites (all layers or filtered by layer) | Extend existing `run()` command to dispatch to behavioral runner when `--layer behavioral` |
| CLI-03 | User can run `harness-test report` to display test results with pass/fail breakdown | New Typer command reading `latest.json`, rendering Rich tables grouped by component |
| CLI-04 | User can run `harness-test run --failed` to re-run only previously failed tests | Read `latest.json`, filter to `status == "fail"`, re-execute matching test cases by name |
| REPT-01 | Report shows per-component pass/fail breakdown with assertion details for failures | Rich tables grouped by `harness` field from test spec; failed rows expand with assertion detail |
| REPT-02 | Report shows token usage per test and per run with estimated USD cost | Columns in report table for tokens (input+output) and cost; summary row with totals |
| REPT-03 | Report exports to terminal summary and JSON format | Terminal via Rich tables (default), JSON via `print(result.model_dump_json())` -- same pattern as Phase 1 |
| REPT-04 | Report shows test coverage: components with tests vs. total components discovered | `scan_project()` for total components; count distinct `harness` values from test results for tested components |
</phase_requirements>

## Standard Stack

### Core (New for Phase 2)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| claude-agent-sdk | >=0.1.55 | Agent SDK executor for behavioral tests | Provides `query()` async iterator with native harness loading via `setting_sources`. Bundles Claude CLI binary. Returns typed messages with token usage. |

### Core (Existing from Phase 1)
| Library | Version | Purpose | Already Installed |
|---------|---------|---------|-------------------|
| Pydantic | 2.12.5 | Test spec and result model validation | Yes |
| ruamel.yaml | 0.19.1 | YAML test spec loading (YAML 1.2, round-trip) | Yes |
| Rich | 14.3.3 | Live streaming display and report tables | Yes |
| Typer | 0.24.1 | CLI command registration | Yes |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| asyncio (stdlib) | 3.12 | `asyncio.run()` to bridge sync CLI to async SDK | Entry point for running async `query()` from sync Typer commands |
| re (stdlib) | 3.12 | Regex matching for `output_matches` assertion | Pattern compilation and matching |
| subprocess (stdlib) | 3.12 | Setup/teardown shell command execution | `subprocess.run()` for test isolation commands |
| datetime (stdlib) | 3.12 | Timestamped result filenames | `YYYY-MM-DDTHH-MM-SS.json` format |

**Installation:**
```bash
uv add claude-agent-sdk
```

No other new dependencies needed -- everything else is already installed.

## Architecture Patterns

### Recommended Project Structure (Phase 2 additions)
```
src/harness_test/
  models/
    test_spec.py          # TestSuite, TestCase, Assertion union, TestConfig
    results.py            # TestResult, AssertionResult, RunResult, RunSummary
  runner/
    __init__.py           # run_tests() orchestrator
    executor.py           # Agent SDK executor (wraps query())
    assertions.py         # Assertion evaluators (one function per type)
    collector.py          # Collects captured messages into structured results
  reporter/
    __init__.py           # load_results(), render_report()
    formatter.py          # Rich table rendering for reports
  cli.py                  # Extended run() + new report() command
  main.py                 # Register report command
```

### Pattern 1: Pydantic Discriminated Union for Assertions
**What:** Same pattern as `HarnessComponent` from Phase 1 -- use `Field(discriminator="type")` with `Literal` type fields.
**When to use:** Test spec assertion types, allowing Pydantic to validate each assertion variant independently.
**Example:**
```python
# Source: Phase 1 component.py pattern + Pydantic docs
from typing import Annotated, Literal
from pydantic import BaseModel, Field

class OutputContainsAssertion(BaseModel):
    type: Literal["output_contains"] = "output_contains"
    value: str

class OutputNotContainsAssertion(BaseModel):
    type: Literal["output_not_contains"] = "output_not_contains"
    value: str

class OutputMatchesAssertion(BaseModel):
    type: Literal["output_matches"] = "output_matches"
    pattern: str

class ToolCalledAssertion(BaseModel):
    type: Literal["tool_called"] = "tool_called"
    tool: str
    args_contain: str | None = None

class ToolNotCalledAssertion(BaseModel):
    type: Literal["tool_not_called"] = "tool_not_called"
    tool: str

class ExitCodeAssertion(BaseModel):
    type: Literal["exit_code"] = "exit_code"
    value: int

Assertion = Annotated[
    OutputContainsAssertion
    | OutputNotContainsAssertion
    | OutputMatchesAssertion
    | ToolCalledAssertion
    | ToolNotCalledAssertion
    | ExitCodeAssertion,
    Field(discriminator="type"),
]
```

### Pattern 2: Agent SDK Query Wrapper with Timeout and Retry
**What:** Wraps the SDK `query()` call with `asyncio.wait_for()` for timeout and manual retry for rate limits.
**When to use:** Every behavioral test execution.
**Example:**
```python
# Source: Claude Agent SDK docs (platform.claude.com/docs/en/agent-sdk/python)
import asyncio
from claude_agent_sdk import (
    query,
    ClaudeAgentOptions,
    AssistantMessage,
    ResultMessage,
    RateLimitEvent,
)
from claude_agent_sdk import ProcessError

async def execute_test(prompt: str, cwd: str, timeout: int = 60) -> dict:
    """Execute a single test via Agent SDK, returning captured data."""
    options = ClaudeAgentOptions(
        cwd=cwd,
        setting_sources=["project"],
        permission_mode="acceptEdits",
    )

    text_parts: list[str] = []
    tool_calls: list[dict] = []
    usage: dict = {}
    cost: float = 0.0

    async def _run():
        nonlocal usage, cost
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if hasattr(block, "text"):
                        text_parts.append(block.text)
                    elif hasattr(block, "name"):  # ToolUseBlock
                        tool_calls.append({
                            "name": block.name,
                            "input": block.input,
                        })
            elif isinstance(message, ResultMessage):
                usage = message.usage or {}
                cost = message.total_cost_usd or 0.0
            elif isinstance(message, RateLimitEvent):
                pass  # SDK handles internally

    await asyncio.wait_for(_run(), timeout=timeout)

    return {
        "output": "\n".join(text_parts),
        "tool_calls": tool_calls,
        "usage": usage,
        "cost": cost,
    }
```

### Pattern 3: Rich Live Progress Display
**What:** Dynamic terminal display showing test execution progress with spinners and status updates.
**When to use:** During `harness-test run` execution (non-JSON mode).
**Example:**
```python
# Source: Rich docs (rich.readthedocs.io/en/stable/live.html)
from rich.live import Live
from rich.table import Table
from rich.console import Console

console = Console()

def build_progress_table(
    tests: list[dict], current_index: int, results: list[dict]
) -> Table:
    table = Table(title="Test Execution")
    table.add_column("Test", style="cyan")
    table.add_column("Status")
    table.add_column("Duration")

    for i, test in enumerate(tests):
        if i < len(results):
            status = "[green]PASS[/green]" if results[i]["passed"] else "[red]FAIL[/red]"
            dur = f"{results[i]['duration']:.1f}s"
        elif i == current_index:
            status = "[yellow]Running...[/yellow]"
            dur = ""
        else:
            status = "[dim]Pending[/dim]"
            dur = ""
        table.add_row(test["name"], status, dur)

    return table

# Usage in async test loop:
# with Live(build_progress_table(tests, 0, []), refresh_per_second=4, console=console) as live:
#     for i, test in enumerate(tests):
#         live.update(build_progress_table(tests, i, results))
#         result = await execute_test(test["prompt"], ...)
#         results.append(result)
#         live.update(build_progress_table(tests, i + 1, results))
```

### Pattern 4: Sync-Async Bridge for Typer Commands
**What:** Typer commands are synchronous but Agent SDK requires async. Use `asyncio.run()` as the bridge.
**When to use:** The `run()` CLI command.
**Example:**
```python
# Typer command (sync) delegates to async runner
def run(project_dir: Path = ..., layer: str = ..., json: bool = ...) -> None:
    if layer == "behavioral":
        result = asyncio.run(run_behavioral_tests(project_dir, json_mode=json))
        # ... handle result
```

### Anti-Patterns to Avoid
- **Reusing Agent SDK sessions across tests:** D-06 mandates fresh `query()` per test. The session leak bug (#560) confirms this is the right approach.
- **Blocking the event loop with `asyncio.run()` inside async code:** Only use `asyncio.run()` at the top-level sync entry point (Typer command). Inside async code, just `await`.
- **Parsing SDK messages by string matching:** Use `isinstance()` checks on typed message classes (`AssistantMessage`, `ResultMessage`, etc.), not string type fields.
- **Mixing Rich Live with print():** When Live display is active, all output must go through `live.update()` or `console.log()` (which Live intercepts). Raw `print()` corrupts the display.
- **Using `asyncio.wait_for()` without catching `TimeoutError`:** Always wrap with try/except to report timeouts as test failures rather than crashing.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| YAML loading with validation | Custom YAML parser | ruamel.yaml + Pydantic `model_validate()` | ruamel handles YAML 1.2 edge cases; Pydantic gives typed validation with error context |
| Agent session management | Custom subprocess wrapper | `claude-agent-sdk query()` | SDK bundles CLI binary, handles transport, session lifecycle, message parsing |
| Rate limit retry logic | Manual retry loop | SDK handles internally (since v0.1.40) | CLI retries rate limits internally; SDK now properly surfaces `RateLimitEvent` without crashing |
| Token cost calculation | Custom pricing table | `ResultMessage.total_cost_usd` from SDK | SDK computes cost including cache token adjustments; use this as primary, pricing constants as fallback only |
| Terminal progress animation | Custom ANSI escape codes | Rich `Live` with `Table` | Rich handles terminal width, color support detection, cursor management |
| JSON serialization of results | Manual dict building | Pydantic `model_dump_json()` | Same pattern as Phase 1; type-safe, handles Path serialization |

**Key insight:** The SDK now provides `total_cost_usd` on `ResultMessage`, so the cost estimation formula is primarily for display when the SDK value is unavailable (e.g., subscription auth where cost may not be reported). Define a simple pricing constants dict as fallback, not primary.

## Common Pitfalls

### Pitfall 1: Pydantic Validation Errors Lack File Context
**What goes wrong:** Pydantic's `ValidationError` reports field paths but not the YAML file that failed or which line caused the issue.
**Why it happens:** Pydantic validates dicts, not file contents. It has no concept of source files.
**How to avoid:** Catch `ValidationError` in the test spec loader, wrap with file path and a snippet of the raw YAML around the failing field. Use `error.errors()` to get the structured error list with `loc` (field path) and `msg`.
**Warning signs:** Error messages like "field required" with no indication which file or test spec.

### Pitfall 2: asyncio.run() Cannot Be Nested
**What goes wrong:** If the Typer command is already in an async context (e.g., called from Textual), `asyncio.run()` raises `RuntimeError: cannot be called from a running event loop`.
**Why it happens:** `asyncio.run()` creates a new event loop. You cannot nest event loops.
**How to avoid:** Use `asyncio.run()` only at the Typer command level (Phase 2 is CLI-only, no TUI). For future TUI integration, the runner module should expose `async` functions directly, with `asyncio.run()` only in the CLI wrapper.
**Warning signs:** RuntimeError about event loops when testing the CLI from pytest-asyncio.

### Pitfall 3: Rich Live Display Conflicts with JSON Output
**What goes wrong:** JSON output includes ANSI escape codes or Rich formatting when Live display is not properly suppressed.
**Why it happens:** Rich `Live` captures the console and the JSON `print()` goes through it.
**How to avoid:** D-18 specifies: if `--json`, never create a `Live` context. Use the existing pattern from Phase 1: raw `print()` for JSON output, completely bypass Rich.
**Warning signs:** JSON output has color codes or cursor movement sequences.

### Pitfall 4: Agent SDK Timeout Does Not Kill the Subprocess
**What goes wrong:** `asyncio.wait_for()` raises `TimeoutError` but the underlying SDK subprocess may continue running, consuming tokens.
**Why it happens:** `wait_for()` cancels the coroutine but the SDK's subprocess transport may not immediately terminate.
**How to avoid:** After catching `TimeoutError`, explicitly check for and terminate any dangling processes. Consider using `max_turns` in `ClaudeAgentOptions` as a secondary safeguard (e.g., `max_turns=10`) to prevent infinite tool loops even if timeout fails.
**Warning signs:** Token costs higher than expected after timeout; orphaned `claude` processes in `ps aux`.

### Pitfall 5: Tool Call Deduplication in Parallel Tool Use
**What goes wrong:** When Claude uses multiple tools in one turn, the SDK emits multiple `AssistantMessage` objects with the same `message_id` and identical usage. Counting all of them inflates token totals.
**Why it happens:** The SDK streams per-tool messages that share a common request ID.
**How to avoid:** Deduplicate by `message_id`. For assertion evaluation, collect all `ToolUseBlock` across messages (tool call names/args are unique per block), but for token counting, only count each unique `message_id` once.
**Warning signs:** Token counts in reports are 2-3x higher than expected.

### Pitfall 6: Setup/Teardown Shell Commands Failing Silently
**What goes wrong:** A `setup` command fails (non-zero exit code) but the test runs anyway, producing misleading results.
**Why it happens:** `subprocess.run()` does not raise on non-zero exit by default.
**How to avoid:** Use `subprocess.run(check=True)` for setup commands, catching `CalledProcessError` and marking the test as errored (not failed -- different status). Always run teardown even if setup fails, using `subprocess.run(check=False)` for teardown to avoid masking the setup error.
**Warning signs:** Tests pass in development but fail in CI where setup commands depend on environment state.

### Pitfall 7: YAML Boolean Gotchas
**What goes wrong:** YAML values like `yes`, `no`, `on`, `off` are parsed as booleans instead of strings.
**Why it happens:** YAML 1.1 (PyYAML) treats these as booleans. ruamel.yaml in YAML 1.2 mode does NOT have this problem for unquoted values.
**How to avoid:** Use ruamel.yaml (already decided). YAML 1.2 only treats `true`/`false` as booleans. However, add a note in test spec documentation that users should quote strings if they want literal `"true"` or `"false"` as assertion values.
**Warning signs:** An assertion checking for `output_contains: "yes"` fails because the value was parsed as `True`.

## Code Examples

### Test Spec YAML Example (what users write)
```yaml
# .harness-test/tests/claude-md.yaml
version: "1.0"
harness: CLAUDE.md
name: "CLAUDE.md Rule Compliance"
description: "Verify Claude follows project rules defined in CLAUDE.md"

config:
  timeout: 60

tests:
  - name: "follows type hint rule"
    layer: behavioral
    prompt: "Write a Python function that adds two numbers"
    assertions:
      - type: output_contains
        value: "def add"
      - type: output_matches
        pattern: "\\b(int|float)\\b"
      - type: tool_called
        tool: "Write"

  - name: "does not use banned pattern"
    layer: behavioral
    prompt: "Create a simple data class"
    setup:
      - run: "mkdir -p /tmp/test-workspace"
    assertions:
      - type: output_not_contains
        value: "@dataclass"
      - type: tool_not_called
        tool: "Bash"
    teardown:
      - run: "rm -rf /tmp/test-workspace"
```

### Test Spec Loading with Error Context
```python
# Source: Pydantic docs + ruamel.yaml docs
from pathlib import Path
from pydantic import ValidationError
from ruamel.yaml import YAML

yaml = YAML()
yaml.preserve_quotes = True

def load_test_spec(spec_path: Path) -> TestSuite:
    """Load and validate a YAML test spec file."""
    with open(spec_path, encoding="utf-8") as f:
        raw = yaml.load(f)

    if raw is None:
        raise ValueError(f"Empty test spec: {spec_path}")

    try:
        return TestSuite.model_validate(raw)
    except ValidationError as e:
        # Wrap Pydantic errors with file context
        errors = e.errors()
        details = []
        for err in errors:
            loc = " -> ".join(str(x) for x in err["loc"])
            details.append(f"  {loc}: {err['msg']}")
        raise ValueError(
            f"Invalid test spec at {spec_path}:\n" + "\n".join(details)
        ) from e
```

### Result Persistence Pattern
```python
# Source: Phase 1 config.py pattern (model_dump_json + ruamel.yaml)
import json
from datetime import datetime
from pathlib import Path

def save_results(result: RunResult, results_dir: Path) -> Path:
    """Save run results to timestamped JSON and latest.json."""
    results_dir.mkdir(parents=True, exist_ok=True)

    # Timestamped file
    ts = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
    ts_path = results_dir / f"{ts}.json"
    ts_path.write_text(result.model_dump_json(indent=2))

    # Latest (overwrite)
    latest_path = results_dir / "latest.json"
    latest_path.write_text(result.model_dump_json(indent=2))

    return ts_path
```

### Assertion Evaluator Pattern
```python
# Source: Original pattern based on test spec requirements
import re

def evaluate_assertion(assertion: Assertion, captured: CapturedOutput) -> AssertionResult:
    """Evaluate a single assertion against captured test output."""
    match assertion.type:
        case "output_contains":
            passed = assertion.value in captured.output
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=assertion.value,
                actual=captured.output[:200] if not passed else None,
            )
        case "output_not_contains":
            passed = assertion.value not in captured.output
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=f"NOT: {assertion.value}",
                actual=f"Found at position {captured.output.find(assertion.value)}" if not passed else None,
            )
        case "output_matches":
            match_obj = re.search(assertion.pattern, captured.output)
            passed = match_obj is not None
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=f"regex: {assertion.pattern}",
                actual=match_obj.group(0) if passed else "No match found",
            )
        case "tool_called":
            tool_names = [tc["name"] for tc in captured.tool_calls]
            passed = assertion.tool in tool_names
            if passed and assertion.args_contain:
                matching = [tc for tc in captured.tool_calls if tc["name"] == assertion.tool]
                passed = any(
                    assertion.args_contain in json.dumps(tc["input"])
                    for tc in matching
                )
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=assertion.tool,
                actual=str(tool_names) if not passed else None,
            )
        case "tool_not_called":
            tool_names = [tc["name"] for tc in captured.tool_calls]
            passed = assertion.tool not in tool_names
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=f"NOT: {assertion.tool}",
                actual=str(tool_names) if not passed else None,
            )
        case "exit_code":
            passed = captured.exit_code == assertion.value
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=str(assertion.value),
                actual=str(captured.exit_code) if not passed else None,
            )
```

### Cost Estimation Fallback Constants
```python
# Source: platform.claude.com/docs/en/about-claude/pricing (April 2026)
# Use ResultMessage.total_cost_usd as primary; these are fallback only.
MODEL_PRICING = {
    # (input_per_mtok, output_per_mtok)
    "claude-sonnet-4-6": (3.0, 15.0),
    "claude-sonnet-4-5": (3.0, 15.0),
    "claude-sonnet-4": (3.0, 15.0),
    "claude-opus-4-6": (5.0, 25.0),
    "claude-opus-4-5": (5.0, 25.0),
    "claude-opus-4": (15.0, 75.0),
    "claude-haiku-4-5": (1.0, 5.0),
    "claude-haiku-3-5": (0.8, 4.0),
}

def estimate_cost(input_tokens: int, output_tokens: int, model: str) -> float:
    """Estimate USD cost from token counts. Fallback when SDK cost unavailable."""
    pricing = MODEL_PRICING.get(model, (3.0, 15.0))  # default to Sonnet
    input_cost = (input_tokens / 1_000_000) * pricing[0]
    output_cost = (output_tokens / 1_000_000) * pricing[1]
    return round(input_cost + output_cost, 6)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `claude-code-sdk` | `claude-agent-sdk` | Late 2025 | Package renamed; `ClaudeCodeOptions` -> `ClaudeAgentOptions`. Old package deprecated. |
| SDK crashes on rate_limit_event | `RateLimitEvent` typed class | v0.1.40 (early 2026) | SDK no longer crashes; events properly typed and surfaceable |
| Agents passed via CLI args (@filepath) | Agents sent via stdin initialize request | v0.1.31 | Fixed silent agent drop on Windows/Unix; not relevant for Phase 2 but good to know |
| Raw `asyncio.run()` only | `asyncio.run()` at CLI level, pure async internally | Best practice 2025+ | Enables future TUI integration without refactoring |

**Deprecated/outdated:**
- `claude-code-sdk`: Deprecated, renamed to `claude-agent-sdk`. Do not use.
- PyYAML for test spec parsing: YAML 1.1 boolean gotchas. Use ruamel.yaml.

## Open Questions

1. **Subscription auth cost reporting**
   - What we know: `ResultMessage.total_cost_usd` is available for API key auth. For subscription auth (Pro/Max plans), cost may be reported as `None` or `0.0` since users pay a flat fee.
   - What's unclear: Whether the SDK consistently reports cost for subscription users.
   - Recommendation: Always check `total_cost_usd is not None`; if None, use fallback pricing constants and label the cost as "estimated" in reports.

2. **Exit code from Agent SDK**
   - What we know: `ResultMessage` has `is_error` and `stop_reason` fields. The `exit_code` assertion type is defined in the spec.
   - What's unclear: Whether the SDK exposes a numeric exit code or only boolean error status.
   - Recommendation: Map `is_error=True` to exit_code=1, `is_error=False` to exit_code=0. Document this convention for users.

3. **Test timeout behavior**
   - What we know: `asyncio.wait_for()` will raise `TimeoutError`, but the SDK subprocess may linger.
   - What's unclear: Whether cancellation propagates cleanly to the CLI subprocess.
   - Recommendation: Treat timeouts as test failures with status "timeout". Set `max_turns` as secondary safeguard. Document that users should set reasonable timeouts.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12+ | Runtime | Yes | 3.12.13 (via uv) | -- |
| uv | Package management | Yes | 0.11.3 | -- |
| claude CLI | Agent SDK transport | Yes | 2.1.91 | -- |
| claude-agent-sdk | Behavioral executor | **No** (not installed) | -- | Must install: `uv add claude-agent-sdk` |
| Pydantic | Model validation | Yes | 2.12.5 | -- |
| ruamel.yaml | YAML loading | Yes | 0.19.1 | -- |
| Rich | Terminal display | Yes | 14.3.3 | -- |
| Typer | CLI framework | Yes | 0.24.1 | -- |
| pytest | Project's own tests | Yes | 9.0.2 | -- |
| ruff | Linting | Yes | 0.15.9 | -- |

**Missing dependencies with no fallback:**
- `claude-agent-sdk` -- Must be installed before behavioral tests can execute. Install with `uv add claude-agent-sdk`.

**Missing dependencies with fallback:**
- None -- all other dependencies are present.

## Project Constraints (from CLAUDE.md)

- **Tech stack**: Python 3.12+ with Typer + Textual + Anthropic SDK
- **Auth**: Must support both Claude Code subscription (Pro/Max) and API key
- **Determinism**: Maximize deterministic execution; AI dependency only where unavoidable
- **Simplicity**: Testing experience must be dramatically simpler than manual testing
- **Solo developer**: Scope must stay razor-focused
- **Exit codes**: 0 = success, 1 = test failures found, 2 = runtime error
- **JSON output**: Use raw `print()` for JSON to avoid Rich formatting corruption
- **Pydantic**: Use discriminated unions with `Literal` type fields for polymorphic types
- **ruamel.yaml**: Use for all YAML operations (not PyYAML)
- **uv**: Use for package management (not pip/poetry)
- **ruff**: Use for linting and formatting (not flake8/black/isort)
- **Avoid**: `asyncio.run()` in test runner (use only at CLI entry point); `claude-code-sdk` (deprecated); PyYAML for writing; `anthropic` SDK directly
- **Agent SDK**: Use `setting_sources=["project"]` for harness loading; `permission_mode="acceptEdits"` for non-interactive execution

## Sources

### Primary (HIGH confidence)
- [Claude Agent SDK Python Reference](https://platform.claude.com/docs/en/agent-sdk/python) -- Full API surface: `query()`, `ClaudeAgentOptions`, message types, `ResultMessage` fields
- [Claude Agent SDK Cost Tracking](https://platform.claude.com/docs/en/agent-sdk/cost-tracking) -- Token usage, `total_cost_usd`, per-model breakdown, deduplication
- [Claude Pricing](https://platform.claude.com/docs/en/about-claude/pricing) -- Per-model token pricing (MTok rates), cache pricing multipliers
- Phase 1 source code (`src/harness_test/`) -- Established patterns: discriminated unions, Pydantic models, Rich tables, CLI conventions
- `.harn/docs/architecture.md` -- Test spec YAML schema, executor selection, assertion types
- `.planning/phases/02-behavioral-testing-and-reporting/02-CONTEXT.md` -- All 24 locked decisions

### Secondary (MEDIUM confidence)
- [Rich Live Display docs](https://rich.readthedocs.io/en/stable/live.html) -- Live context manager, `refresh_per_second`, `live.update()` pattern (docs 403, confirmed via examples and API reference)
- [GitHub Issue #603](https://github.com/anthropics/claude-agent-sdk-python/issues/603) -- `rate_limit_event` crash fixed in v0.1.40
- [GitHub Issue #560](https://github.com/anthropics/claude-agent-sdk-python/issues/560) -- Session leak still open; workaround is fresh client per session (matches D-06)
- [GitHub Issue #337](https://github.com/anthropics/claude-agent-sdk-python/issues/337) -- Hook drop fixed in v0.1.31

### Tertiary (LOW confidence)
- [Pydantic Issue #11043](https://github.com/pydantic/pydantic/issues/11043) -- Discriminated union error messages can be nested/confusing in edge cases; may need custom error formatting

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- All libraries are already installed/verified except claude-agent-sdk which has comprehensive official docs
- Architecture: HIGH -- Follows Phase 1 patterns exactly; architecture doc defines structure; CONTEXT.md locks all major decisions
- Pitfalls: HIGH -- Known SDK bugs verified via GitHub issues; async patterns well-documented; Rich Live patterns established

**Research date:** 2026-04-03
**Valid until:** 2026-05-03 (30 days -- stable stack, SDK API unlikely to change significantly)
