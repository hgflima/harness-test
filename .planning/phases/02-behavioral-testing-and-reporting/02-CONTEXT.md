# Phase 2: Behavioral Testing and Reporting - Context

**Gathered:** 2026-04-03 (auto mode)
**Status:** Ready for planning

<domain>
## Phase Boundary

YAML test spec format with Pydantic validation, Agent SDK executor with deterministic assertions, full CLI commands (`run`, `report`, `run --failed`), and structured test reports with pass/fail breakdown, assertion details, token usage, and cost estimates. Layer 3 (statistical) and test generation are deferred to v2.

</domain>

<decisions>
## Implementation Decisions

### Test Spec Organization
- **D-01:** One YAML test spec file per harness component (e.g., `claude-md.yaml`, `commit-skill.yaml`) — matches mental model of "testing this component"
- **D-02:** Test spec files live in `.harness-test/tests/` directory, discovered by globbing `*.yaml` and `*.yml`
- **D-03:** Test specs follow the architecture doc format: `version`, `harness`, `name`, `description`, `config` block, `tests` array with `name`, `layer`, `prompt`, `assertions`, `setup`, `teardown`
- **D-04:** Assertions use Pydantic discriminated union on `type` field — same pattern as `HarnessComponent` from Phase 1. Supported types: `output_contains`, `output_not_contains`, `output_matches`, `tool_called`, `tool_not_called`, `exit_code`
- **D-05:** Test specs validated via Pydantic on load with clear error messages showing file path, line context, and what's wrong — reject early before spending tokens

### SDK Execution Model
- **D-06:** One Agent SDK session per test case — fresh `query()` call per test guarantees isolation (BEHV-03). No session reuse between tests.
- **D-07:** Agent SDK initialized with `setting_sources=["project"]` to load CLAUDE.md, skills, hooks natively. `permission_mode="acceptEdits"` for non-interactive execution.
- **D-08:** Defensive handling for known SDK bugs: timeout per test (configurable, default 60s), retry on rate limit errors (3 attempts with exponential backoff), log hook drop events as warnings without failing the test
- **D-09:** Sequential test execution by default for predictable behavior and clearer output. Future `--parallel` flag deferred to post-v1.
- **D-10:** Each test's Agent SDK messages captured in full — response text, tool calls (name + args), token counts (input/output), duration. This raw data feeds both assertions and reporting.

### Result Persistence
- **D-11:** Test results stored as JSON in `.harness-test/results/` directory with timestamped filenames (`YYYY-MM-DDTHH-MM-SS.json`)
- **D-12:** Latest run results also written to `.harness-test/results/latest.json` (overwritten each run) — this is what `--failed` reads
- **D-13:** Result schema is a Pydantic model: per-test records with test name, suite name, layer, pass/fail status, assertion results (each with expected/actual/pass), token usage, cost estimate, duration, error message if any
- **D-14:** `harness-test run --failed` reads `latest.json`, filters to failed test cases, and re-runs only those. If no latest.json exists, error with "No previous run found. Run harness-test run first."

### Streaming Progress
- **D-15:** Rich Live display during test execution showing per-test status updates — test name with spinner while running, green checkmark or red X when complete
- **D-16:** Summary line updates in real-time: "Running: X/Y tests (Z passed, W failed)" — same quiet-by-default philosophy as Phase 1 (D-02)
- **D-17:** Verbose mode (`-v`) additionally streams assertion-level detail as each test completes
- **D-18:** JSON output mode (`--json`) suppresses Rich Live display and outputs final JSON result only — suitable for CI/pipeline consumption

### Report Design
- **D-19:** `harness-test report` reads `.harness-test/results/latest.json` and renders formatted output — does NOT re-run tests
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture and Spec Format
- `.harn/docs/architecture.md` — Full architecture doc with test spec YAML schema, executor selection, assertion types, test layer definitions
- `.planning/research/STACK.md` — Verified stack with claude-agent-sdk 0.1.55 API surface, ClaudeAgentOptions, query() signature

### Requirements
- `.planning/REQUIREMENTS.md` — Phase 2 requirements: SPEC-01-03, BEHV-01-05, CLI-02-04, REPT-01-04
- `.planning/PROJECT.md` — Project constraints, key decisions, tech stack

### Prior Phase Context
- `.planning/phases/01-foundation-and-static-validation/01-CONTEXT.md` — Phase 1 decisions on CLI conventions, output formats, exit codes, scanner/validator patterns

### Existing Source Code
- `src/harness_test/models/component.py` — HarnessComponent discriminated union pattern to follow for assertions
- `src/harness_test/models/config.py` — ProjectConfig Pydantic model to extend for test defaults
- `src/harness_test/models/validation.py` — Finding/ValidationResult models — report format reference
- `src/harness_test/cli.py` — Existing CLI commands (init, run) to extend with report command and behavioral layer

### Known Issues
- STATE.md notes Agent SDK bugs: #560 (session leaks), #603 (rate limit crashes), #337 (hook drops) — mitigation strategies required

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `HarnessComponent` discriminated union on `component_type` field (`models/component.py`) — same pattern for assertion type dispatch
- `ValidationResult` / `Finding` models (`models/validation.py`) — template for test result models
- `render_validation_table()` in `cli.py` — Rich table rendering pattern to extend for test reports
- `scan_project()` in `scanner/__init__.py` — component discovery used by report for coverage calculation
- `ProjectConfig` / `DefaultsConfig` (`models/config.py`) — already has `model`, `executor`, `timeout` defaults for test execution
- `console = Console()` pattern in `cli.py` — shared Rich console for all output

### Established Patterns
- Pydantic `BaseModel` for all data structures with `.model_dump_json()` for JSON serialization
- Discriminated unions with `Literal` type field for polymorphic dispatch
- Typer standalone functions registered as commands via `app.command()` in `main.py`
- Raw `print()` for JSON output to avoid Rich formatting corruption
- Exit code convention: 0 = success, 1 = validation errors, 2 = runtime errors

### Integration Points
- `cli.py:run()` already has `layer` parameter — needs to dispatch to behavioral runner when `--layer behavioral`
- `models/config.py:DefaultsConfig` already has `model`, `executor`, `timeout` — test specs can use these as defaults
- `scanner/` provides component list — report uses this for coverage calculation
- `.harness-test/config.yaml` already exists from `init` — test runner reads auth config from here

</code_context>

<specifics>
## Specific Ideas

- Follow the test spec YAML schema defined in `.harn/docs/architecture.md` — it's already detailed and consistent with the project vision
- Assertions should feel like pytest assertions — clear expected/actual on failure
- Streaming progress should feel responsive — user sees each test complete as it happens, not a batch dump at the end
- Token costs should use simple per-model pricing constants (can be updated later)
- The tool should work in CI pipelines: exit codes, JSON output, no interactive prompts (from Phase 1 context)

</specifics>

<deferred>
## Deferred Ideas

- Parallel test execution (`--parallel` flag) — performance optimization, not v1 essential
- CLI headless executor fallback for AGENTS.md/memory tests — v2 when demand validated
- Layer 3 statistical evaluation (N-run, LLM-as-judge) — v2 per REQUIREMENTS.md
- Test generation wizard — v2 per REQUIREMENTS.md
- Watch mode / file-change re-runs — out of scope per PROJECT.md
- A/B harness comparison — v2 feature

None -- discussion stayed within phase scope

</deferred>

---

*Phase: 02-behavioral-testing-and-reporting*
*Context gathered: 2026-04-03*
