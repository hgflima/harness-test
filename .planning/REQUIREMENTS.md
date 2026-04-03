# Requirements: Harness Test

**Defined:** 2026-04-03
**Core Value:** Product builders can test their Claude Code harness the same way developers test code: run a command, get a report, know what works and what doesn't.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Initialization

- [x] **INIT-01**: User can install and run `harness-test init` to set up testing in their project
- [x] **INIT-02**: Tool detects Claude connectivity (active subscription or API key) and configures auth
- [x] **INIT-03**: Tool auto-discovers all harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md, memory) in the project directory
- [x] **INIT-04**: Tool creates `.harness-test/config.yaml` with discovered components and default settings

### Scanner

- [x] **SCAN-01**: Scanner parses CLAUDE.md / .claude/CLAUDE.md and extracts rules, sections, and structure
- [x] **SCAN-02**: Scanner parses skill files (.claude/skills/*/SKILL.md) including YAML frontmatter and content
- [x] **SCAN-03**: Scanner parses hooks from .claude/settings.json (script paths, event types)
- [x] **SCAN-04**: Scanner parses subagent configurations from .claude/agents/*.md
- [x] **SCAN-05**: Scanner parses AGENTS.md if present
- [x] **SCAN-06**: Scanner categorizes each component by required executor (SDK vs CLI) based on capability detection

### Static Validation (Layer 1)

- [x] **STAT-01**: Validator checks CLAUDE.md syntax, structure, and detects duplicate/conflicting rules
- [x] **STAT-02**: Validator checks skill frontmatter for required fields and valid YAML
- [x] **STAT-03**: Validator checks that all file references across components resolve to existing files
- [x] **STAT-04**: Validator checks hook scripts exist and are executable, event names are valid
- [x] **STAT-05**: Validator detects cross-component broken references (e.g., skill referencing non-existent rule)
- [x] **STAT-06**: User can run `harness-test run --layer static` and get actionable findings at zero token cost

### Test Spec

- [x] **SPEC-01**: User can write YAML test specs defining test cases with prompts, assertions, and setup/teardown
- [x] **SPEC-02**: Test specs support Layer 1 (static), Layer 2 (behavioral), and Layer 3 (statistical) test types
- [x] **SPEC-03**: Test specs are validated via Pydantic with clear error messages for invalid definitions

### Behavioral Testing (Layer 2)

- [x] **BEHV-01**: Runner executes test prompts via Agent SDK with `setting_sources` to load harness natively
- [x] **BEHV-02**: Runner supports deterministic assertions: output_contains, output_not_contains, output_matches (regex), tool_called, tool_not_called, exit_code
- [x] **BEHV-03**: Each test runs in isolation with setup commands before and teardown commands after
- [x] **BEHV-04**: Runner tracks input/output tokens and estimated USD cost per test and per run
- [x] **BEHV-05**: Runner streams real-time pass/fail progress per test case during execution

### CLI Interface

- [x] **CLI-01**: User can run `harness-test init` to initialize testing environment
- [x] **CLI-02**: User can run `harness-test run` to execute test suites (all layers or filtered by layer)
- [x] **CLI-03**: User can run `harness-test report` to display test results with pass/fail breakdown
- [x] **CLI-04**: User can run `harness-test run --failed` to re-run only previously failed tests

### Reporting

- [x] **REPT-01**: Report shows per-component pass/fail breakdown with assertion details for failures
- [x] **REPT-02**: Report shows token usage per test and per run with estimated USD cost
- [x] **REPT-03**: Report exports to terminal summary and JSON format
- [x] **REPT-04**: Report shows test coverage: components with tests vs. total components discovered

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Statistical Evaluation (Layer 3)

- **EVAL-01**: Runner executes N runs per test case and aggregates pass rates with confidence intervals
- **EVAL-02**: Semantic assertions via LLM-as-judge with configurable rubrics and pass/fail threshold
- **EVAL-03**: Layer 3 results include cost_under assertion for token budget constraints

### Test Generation

- **GENR-01**: Static analyzer extracts component structure (rules, triggers, references) deterministically
- **GENR-02**: Claude-powered proposer generates test scenarios with prompts and assertions from parsed structure
- **GENR-03**: Writer serializes approved test plans to YAML test spec format

### CLI Headless Executor

- **EXEC-01**: Fallback executor runs tests via `claude -p --output-format json` for AGENTS.md and memory-dependent tests
- **EXEC-02**: Test spec can declare `executor: cli` to force CLI headless execution

### TUI Interface

- **TUI-01**: Textual-based TUI with screens for init wizard, harness explorer, test runner, report dashboard
- **TUI-02**: Live runner view with real-time pass/fail streaming
- **TUI-03**: Report dashboard with drill-down into individual test details

### Advanced Features

- **ADV-01**: A/B harness comparison — run same test suite against two harness configurations with diff report
- **ADV-02**: Coverage mapping showing which harness components have test coverage and suggesting gaps

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| General-purpose prompt evaluation | promptfoo/DeepEval own this space; we test harness, not prompts |
| CI/CD integration | Defer until interactive value is proven; design for compatibility (exit codes, JSON) but don't build GH Actions/GitLab/Jenkins |
| Cloud dashboard / SaaS | 10x scope expansion; solo developer cannot sustain |
| Cross-model comparison | Harness is Claude Code-specific; other models don't load CLAUDE.md |
| Watch mode / file-change re-runs | Token-expensive auto-reruns; static layer could eventually support this |
| Red teaming / security scanning | Separate discipline; dilutes harness testing focus |
| Community test library | Requires user base first; ship with examples instead |
| Version tracking across git commits | Requires historical storage and diffing; defer to v2+ |
| Real-time production monitoring | Different product category; we are pre-deployment validation |
| HTML report export | Defer until collaboration demand; terminal + JSON sufficient for v1 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| INIT-01 | Phase 1 | Complete |
| INIT-02 | Phase 1 | Complete |
| INIT-03 | Phase 1 | Complete |
| INIT-04 | Phase 1 | Complete |
| SCAN-01 | Phase 1 | Complete |
| SCAN-02 | Phase 1 | Complete |
| SCAN-03 | Phase 1 | Complete |
| SCAN-04 | Phase 1 | Complete |
| SCAN-05 | Phase 1 | Complete |
| SCAN-06 | Phase 1 | Complete |
| STAT-01 | Phase 1 | Complete |
| STAT-02 | Phase 1 | Complete |
| STAT-03 | Phase 1 | Complete |
| STAT-04 | Phase 1 | Complete |
| STAT-05 | Phase 1 | Complete |
| STAT-06 | Phase 1 | Complete |
| SPEC-01 | Phase 2 | Complete |
| SPEC-02 | Phase 2 | Complete |
| SPEC-03 | Phase 2 | Complete |
| BEHV-01 | Phase 2 | Complete |
| BEHV-02 | Phase 2 | Complete |
| BEHV-03 | Phase 2 | Complete |
| BEHV-04 | Phase 2 | Complete |
| BEHV-05 | Phase 2 | Complete |
| CLI-01 | Phase 1 | Complete |
| CLI-02 | Phase 2 | Complete |
| CLI-03 | Phase 2 | Complete |
| CLI-04 | Phase 2 | Complete |
| REPT-01 | Phase 2 | Complete |
| REPT-02 | Phase 2 | Complete |
| REPT-03 | Phase 2 | Complete |
| REPT-04 | Phase 2 | Complete |

**Coverage:**
- v1 requirements: 32 total
- Mapped to phases: 32
- Unmapped: 0

---
*Requirements defined: 2026-04-03*
*Last updated: 2026-04-03 after initial definition*
