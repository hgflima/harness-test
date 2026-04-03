# Project Research Summary

**Project:** Harness Test
**Domain:** CLI + TUI testing framework for Claude Code harness components
**Researched:** 2026-04-03
**Confidence:** HIGH

## Executive Summary

Harness Test is a first-mover tool in a newly named discipline: "harness engineering" for Claude Code. No existing tool tests CLAUDE.md rule compliance, skill activation, hook firing, subagent delegation, and AGENTS.md behavior as an integrated system. The closest competitors (promptfoo, DeepEval) target prompt evaluation, not agent configuration testing. The recommended approach is a three-layer testing model (static validation at zero cost, behavioral testing via Agent SDK, statistical evaluation with N-run aggregation) delivered through a Typer CLI with an optional Textual TUI. The stack is well-established, all primary dependencies are actively maintained, and the Claude Agent SDK provides the native harness loading needed to execute tests at ~95% real-world fidelity.

The single most important architectural decision is build order. The architecture defines a rich system (scanner, validator, generator, runner, reporter, TUI, six screens, ten widgets), but this is a solo-developer project. Research shows that three or more setup steps drops adoption to near zero, and that tools die from scope explosion before they ever ship. The strict dependency-ordered build path must gate each phase behind a shippable, standalone deliverable: static validation first (zero tokens, immediate value), then behavioral testing (the actual core product), then statistical evaluation and the TUI as post-validation investments.

The primary risks are the Agent SDK fidelity gap (AGENTS.md and memory files are CLI-only, silently uncovered), LLM judge unreliability in Layer 3, and the temptation to over-invest in Layer 1 static validation at the expense of Layer 2 behavioral testing. All three risks are tractable if addressed architecturally from the start: the scanner must categorize components by required executor, Layer 1 must be positioned as "pre-flight check" not "the product," and behavioral testing must ship and become the development focus before any TUI or statistical work begins.

## Key Findings

### Recommended Stack

The stack is mature and tightly integrated. Python 3.12+ is required by the Claude Agent SDK (>=3.10 minimum, 3.12 recommended for TaskGroup and ExceptionGroup improvements). The `claude-agent-sdk` package is the central technology — it provides the `query()` async iterator with `setting_sources=["project"]` that loads CLAUDE.md, skills, and hooks natively, enabling ~95% fidelity to real Claude Code execution without building a custom tool loop. All other dependencies are standard, well-maintained choices for 2025-2026 Python development. The critical correction from research: imports come from `claude_agent_sdk` (not `anthropic`), and the deprecated `claude-code-sdk` package must never be used.

**Core technologies:**
- `claude-agent-sdk >=0.1.55`: Primary test executor — provides native harness loading via `setting_sources`, async `query()`, full tool execution, bounded by `max_turns` and `max_budget_usd`
- `Typer >=0.24`: CLI framework — type-hint driven, auto-generates help, zero boilerplate for subcommands; wraps Click internally
- `Textual >=8.0`: TUI framework — production-stable, async-first, CSS-like styling, built-in `app.run_test()` for TUI testing; deferred to Phase 4
- `Pydantic >=2.12`: Data validation — discriminated unions for assertion type dispatch, Rust-powered core, excellent error messages for invalid test specs
- `ruamel.yaml >=0.19`: YAML parsing — YAML 1.2 compliant, preserves comments on round-trip (critical when `generate` writes specs users then hand-edit)
- `anyio >=4.13`: Async concurrency — use `TaskGroup` for parallel test execution, `CapacityLimiter` for rate-limit-aware concurrency
- `scipy >=1.14`: Statistical computations (Layer 3 only) — `scipy.stats.t.interval()` for confidence intervals, Wilson score for small N
- `uv >=0.11`: Package manager — 10-100x faster than pip, reproducible builds via `uv.lock`, standard for new Python projects in 2026

### Expected Features

The competitive landscape is clear: no existing tool tests the full Claude Code harness as an integrated system. Every competitor covers a narrow slice (cclint = CLAUDE.md structure, cc-plugin-eval = plugin triggering, caliber-ai = config quality scoring, promptfoo = prompt evaluation). Harness Test occupies the empty space between them.

**Must have (table stakes) — v1:**
- Harness component discovery — users expect auto-detection of CLAUDE.md, skills, hooks, subagents, AGENTS.md
- Static validation (Layer 1) — zero-token pre-flight checks catch broken references, duplicates, structural problems; users expect parity with free linting tools
- CLI interface — `init`, `scan`, `validate`, `run`, `report` subcommands; every tool in this space is CLI-first
- YAML test spec format — promptfoo established the standard; developers expect declarative test definitions
- Behavioral testing (Layer 2) via Agent SDK — the core product value; programmatic harness execution with deterministic assertions
- Deterministic assertions — string match, contains, regex, tool call detection, file existence; baseline expectation
- Real-time test progress — streaming pass/fail per test; no spinner that resolves minutes later
- Test report with pass/fail breakdown — terminal summary + JSON export; a test tool without structured reports is not a test tool
- Token cost tracking — per-test and per-run; developers need to know what testing costs before committing to regular use
- Init wizard — first-run setup with component scan; every tool in this space has one

**Should have (competitive) — v1.x post-validation:**
- Semantic assertions (LLM-as-judge) — 53.3% of teams use LLM judges; needed when deterministic assertions are insufficient
- Statistical evaluation (Layer 3) — N-run pass rates with confidence intervals; differentiator for non-deterministic harness behavior
- Test generation wizard — static analysis + Claude-powered test proposals; no existing tool generates tests across the full harness
- TUI interface — genuinely novel in this space; every competitor uses web viewers or cloud dashboards
- Rerun failed tests — `--failed` flag; expected once test suites grow beyond a handful of tests
- Coverage mapping — "what am I not testing?"; no existing tool maps harness component test coverage
- CLI headless fallback executor — needed for AGENTS.md and memory-dependent tests that SDK cannot cover

**Defer (v2+):**
- A/B harness comparison — requires stable test suites before comparison is meaningful
- CI/CD integration — GitHub Actions, JUnit XML; defer until interactive value is proven
- HTML report export — shareable reports; defer until collaboration demand emerges
- Watch mode — file-change re-runs; only viable for Layer 1; token cost risk for Layer 2+

**Anti-features (deliberately excluded):**
- General-purpose prompt evaluation — promptfoo owns this; competing here is a losing strategy
- Cloud dashboard / SaaS platform — 10x scope expansion; single developer cannot build this
- Cross-model comparison — harness is Claude Code-specific; other models don't load CLAUDE.md
- Red teaming / security scanning — separate discipline; dilutes harness testing focus

### Architecture Approach

The architecture is a clean five-layer pipeline: Presentation (Typer CLI + Textual TUI) -> Orchestration (Config Manager, Scanner, Generator, Runner Engine) -> Execution (Static Executor, Agent SDK Executor, CLI Headless Executor) -> Evaluation (Deterministic Assertions, LLM Judge, Results Collector) -> Storage (YAML test specs, JSON results). A shared `models/` package with Pydantic types prevents circular imports across the pipeline. The key pattern is Protocol-based executor dispatch: the runner engine selects executors via a typed `Executor` protocol, making it trivial to add future executor types. Event-driven runner-to-TUI communication uses `asyncio.Queue[RunEvent]` for live progress streaming without coupling the runner to the display layer.

**Major components:**
1. **models/** — Shared Pydantic types (TestSpec, TestCase, Assertion, ExecutionResult, TestResult, RunSummary, HarnessComponent); everything depends on these; must be built first
2. **scanner/** — Per-component parsers (CLAUDE.md, skills, hooks, subagents, AGENTS.md, memory); must also categorize each component by required executor (SDK vs CLI); foundation for all other modules
3. **validator/** — Layer 1 static validation rules (structural, conflict detection, cross-component reference validation); delivers zero-token immediate value
4. **runner/** — Orchestration engine with `asyncio.Semaphore` concurrency control, Protocol-based executor dispatch, layered assertion evaluation (deterministic first, semantic second)
5. **reporter/** — Metrics engine (coverage, pass rates, token usage) + formatter (terminal/JSON output)
6. **generator/** — Analyzer (deterministic structure extraction) + Proposer (Claude-powered test proposals) + Writer (YAML serialization); deferred to Phase 3
7. **tui/** — Textual app with screen modes; wraps all CLI functionality; deferred to Phase 4

### Critical Pitfalls

1. **Complexity trap (tool harder to use than manual testing)** — Layer 1 must work with zero configuration; `harness-test init && harness-test run --layer static` must produce useful output in under 30 seconds; measure "time to first useful result" as a hard constraint; if it exceeds 2 minutes, the feature is too complex

2. **Scope explosion (nothing shippable)** — Each roadmap phase must produce a standalone usable tool; TUI deferred entirely until CLI proves value; test generator deferred until users manually write enough specs to validate the format; Layer 3 deferred until Layer 2 is battle-tested; the absolute minimum viable path is: `init` -> `run --layer static` -> manually written Layer 2 specs -> `run`

3. **Agent SDK fidelity gap (false positives for SDK-unsupported components)** — The scanner must detect which components require CLI executor (AGENTS.md, memory files) vs SDK executor; never silently use SDK for components it cannot load; make the gap visible in reports; three known open SDK bugs require mitigation: session context leaks (#560), rate limit crashes (#603), silent hook drops (#337)

4. **Non-deterministic test flakiness** — Default assertions must be tolerant (regex over exact string, `tool_called` over text matching); provide soft-failure semantics (pass/uncertain/fail) rather than binary pass/fail; document the anti-pattern explicitly; reserve exact text matching for structured output only (JSON fields, file paths, error codes)

5. **Testing configuration not behavior** — Layer 1 is positioned as "pre-flight check" not the product; Layer 2 behavioral testing must ship and become the primary development focus in Phase 2; if development time ratio is >3:1 for static vs behavioral features, the product has become an expensive linter

## Implications for Roadmap

Based on the combined research, four phases are recommended. Each phase is a standalone usable tool. No phase depends on unshipped future phases for its core value.

### Phase 1: Foundation (Static Value at Zero Cost)
**Rationale:** Architecture research identifies `models/`, `config.py`, `scanner/`, and `validator/` as the zero-LLM-dependency foundation. PITFALLS.md identifies static validation as "the highest-value first move" and names scope explosion as the #1 risk. FEATURES.md confirms that harness discovery + static validation are the table-stakes features users assume exist. Building these first locks in shared types before any LLM integration and delivers a usable "pre-flight validator" with zero API key required.
**Delivers:** `harness-test init` (scan project, create config) + `harness-test run --layer static` (zero-token validation with actionable findings)
**Addresses:** Harness component discovery, static validation (Layer 1), CLI interface (skeleton), init wizard, token cost tracking baseline
**Avoids:** Complexity trap (zero-config entry point), SDK fidelity gap (scanner categorizes components by executor requirement from day one)
**Research flag:** Standard patterns — well-documented Python CLI tooling; no phase research needed

### Phase 2: Behavioral Testing (The Core Product)
**Rationale:** FEATURES.md calls behavioral testing "the core value." PITFALLS.md warns explicitly that if Layer 2 is delayed or descoped, "the product has lost its reason to exist." Architecture research designates this as Phase 2 because it depends on the shared models and scanner from Phase 1 but can ship before the TUI or generator. The Agent SDK executor covers ~95% of use cases and is the primary path; CLI headless fallback is deferred to Phase 3 (triggered by user demand for AGENTS.md testing).
**Delivers:** `harness-test run` with Layer 2 behavioral testing — real test execution against the harness with deterministic assertions, real-time streaming progress, test report (terminal + JSON)
**Uses:** `claude-agent-sdk` with `setting_sources=["project"]`, `asyncio.Semaphore` for concurrency, Pydantic models for test spec validation
**Implements:** Executor protocol, Agent SDK executor, Runner engine, Deterministic assertions, Results collector, Reporter
**Avoids:** Non-deterministic flakiness (behavioral-first assertion design from day one), Testing config not behavior (Layer 2 becomes primary development focus)
**Research flag:** Needs deeper research — Agent SDK has open bugs (#560, #603, #337); need to verify mitigation strategies before implementation

### Phase 3: Full Pipeline (Generator, Judge, CLI Fallback)
**Rationale:** These three capabilities (test generation, LLM-as-judge, CLI headless executor) are all post-validation investments that depend on the Layer 2 infrastructure being stable. FEATURES.md classifies them as P2 "add after validation." Architecture research defers them to Phase 3 precisely because the generator needs to understand the test spec format through building earlier phases, the judge depends on the execution pipeline, and the CLI executor is triggered by specific user-reported gaps (AGENTS.md testing). Layer 3 statistical evaluation ships here as an extension of the runner.
**Delivers:** `harness-test generate` (test generation wizard), semantic assertions (LLM-as-judge), CLI headless fallback for AGENTS.md tests, `harness-test run --layer statistical` (N-run with confidence intervals)
**Uses:** Claude-powered test proposals via Agent SDK, `scipy.stats` for confidence intervals, `asyncio.create_subprocess_exec` for CLI headless
**Implements:** Generator pipeline (analyzer + proposer + writer), LLM Judge with transcript storage and retry logic, CLI headless executor, Layer 3 runner orchestration
**Avoids:** LLM judge unreliability (transcript storage, retry logic, binary pass/fail with explicit Unknown option are non-negotiable), Eval saturation (generator must produce both positive and negative test cases)
**Research flag:** Needs deeper research — LLM-as-judge prompt design and retry architecture for this specific domain are niche; statistical confidence interval approach for pass rates needs validation

### Phase 4: TUI (Terminal-Native Experience)
**Rationale:** FEATURES.md classifies the TUI as a P2 differentiator that "enhances but does not gate anything." PITFALLS.md explicitly warns against building TUI before the CLI is stable. The architecture wraps the already-working CLI with a Textual presentation layer. The TUI is the most complex single component (6 screens, 10+ widgets) and has the least urgency for delivering core value. Trigger for building: users asking for "a better way to see results" or "explore my harness."
**Delivers:** Textual TUI with screen modes for init wizard, harness explorer, test plan editor, live runner view, report dashboard, detail drill-down
**Uses:** Textual >=8.0, `asyncio.Queue[RunEvent]` for runner-to-TUI event streaming, Textual MODES system for multi-section navigation
**Implements:** `tui/app.py` with modes, runner screen first (highest value), report screen, then remaining screens
**Avoids:** Tight coupling between TUI and runner (event queue pattern maintains independence), Synchronous executor calls (everything async, Textual is async-native)
**Research flag:** Standard patterns — Textual is well-documented; TUI screen architecture is established; no phase research needed

### Phase Ordering Rationale

- **Dependency order:** `models/` -> `scanner/` -> `validator/` -> `runner/` -> `reporter/` -> `generator/` -> `tui/`. Each phase consumes outputs of the previous. No phase requires unbuilt infrastructure.
- **Value delivery order:** Phase 1 delivers zero-token value (no API key required). Phase 2 delivers the core product. Phases 3 and 4 add depth and polish. Users get value at every phase transition.
- **Pitfall mitigation order:** The complexity trap and scope explosion risks (Pitfalls 1 and 5) are the highest-severity, earliest-phase risks. Addressing them in Phase 1 planning prevents cascading failures in later phases.
- **Solo developer constraint:** The TUI is the most impressive feature and the most complex. It goes last because it is the least essential and the most risky to build prematurely.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 2:** Claude Agent SDK open bugs (#560, #603, #337) require verified mitigation strategies; executor health check implementation needs validation against actual SDK behavior
- **Phase 3:** LLM-as-judge prompt engineering for harness evaluation is a niche application with sparse documentation; Wilson score interval implementation for small N needs validation; CLI headless executor output parsing is version-sensitive

Phases with standard patterns (skip research-phase):
- **Phase 1:** Python CLI tooling with Typer + Pydantic is extremely well-documented; YAML parsing with ruamel.yaml is standard
- **Phase 4:** Textual TUI development patterns are well-documented; the screen/widget architecture is a direct application of official Textual patterns

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All packages verified via PyPI; SDK API surface verified via official docs and GitHub source; version compatibility confirmed; one critical correction (import path) already identified and documented |
| Features | HIGH | Competitor analysis is thorough (12 tools analyzed); LangChain State of Agent Engineering provides quantitative backing; feature gaps are specific and verifiable; MVP definition is grounded in dependency analysis |
| Architecture | HIGH | Build order validated by dependency graph; protocol patterns are well-established; Textual screen modes pattern is from official docs; one critical import correction found in existing architecture doc |
| Pitfalls | HIGH | Sources include Anthropic's own eval guidance, Monte Carlo production post-mortems, and specific open GitHub issues with numbers; not theoretical — all pitfalls are field-validated |

**Overall confidence:** HIGH

### Gaps to Address

- **SDK bug workarounds:** Three open bugs (#560 session leaks, #603 rate limit crashes, #337 hook drops) need concrete mitigation code before Phase 2 implementation begins. Verify current bug status and any available workarounds in the SDK changelog.
- **Auth detection logic:** The init wizard must detect whether the user has a Claude Code subscription vs API key. The exact SDK behavior for subscription auth detection is documented but not battle-tested in this context.
- **CLI headless version pinning:** The headless executor requires pinned CLI version and output format validation. The exact `--output-format json` schema for the current CLI version needs verification before Phase 3 implementation.
- **Layer 3 default N:** Research recommends N=5 as the default for statistical evaluation, but the right number depends on observed variance in harness behavior. Consider exposing N as a configurable parameter from day one rather than hardcoding.

## Sources

### Primary (HIGH confidence)
- [PyPI: claude-agent-sdk 0.1.55](https://pypi.org/project/claude-agent-sdk/) — version, Python requirement
- [Claude Agent SDK Python reference](https://platform.claude.com/docs/en/agent-sdk/python) — full API surface, `setting_sources`, `ClaudeAgentOptions`, `query()` signature
- [Claude Agent SDK Python GitHub](https://github.com/anthropics/claude-agent-sdk-python) — source of truth, open bug list
- [PyPI: Textual 8.2.1](https://pypi.org/project/textual/) — version, Python requirement
- [PyPI: Typer 0.24.1](https://pypi.org/project/typer/) — version
- [PyPI: Pydantic 2.12.5](https://pypi.org/project/pydantic/) — version
- [PyPI: ruff 0.15.9](https://pypi.org/project/ruff/) — version
- [PyPI: uv 0.11.3](https://pypi.org/project/uv/) — version
- [Textual screens guide](https://textual.textualize.io/guide/screens/) — screen modes, navigation patterns
- [Anthropic -- Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) — eval pitfalls, grading strategies
- [Python asyncio Semaphore docs](https://docs.python.org/3/library/asyncio-sync.html) — concurrency control patterns

### Secondary (MEDIUM confidence)
- [LangChain State of Agent Engineering](https://www.langchain.com/state-of-agent-engineering) — 29.5% do zero evaluation; 53.3% use LLM-as-judge (survey data, methodology not fully disclosed)
- [Monte Carlo -- AI Agent Evaluation: 5 Lessons Learned](https://www.montecarlodata.com/blog-ai-agent-evaluation/) — soft failures, judge retry, explanation requirements (production post-mortem, specific to their use case)
- [Promptfoo architecture (DeepWiki)](https://deepwiki.com/promptfoo/promptfoo) — pipeline pattern comparison (third-party analysis)
- [Eugene Yan -- Evaluating the Effectiveness of LLM-Evaluators](https://eugeneyan.com/writing/llm-evaluators/) — judge reliability benchmarks

### Tertiary (LOW confidence)
- [Code Simplicity -- Developer Experience adoption curves](https://www.codesimplicity.com/post/what-makes-a-great-developer-experience/) — 80%/30%/near-zero adoption rates for 1/2/3+ step tools (single source, general claim)
- [ETH Zurich study on developer context files](https://arxiv.org) — 4% performance improvement from CLAUDE.md (referenced in PROJECT.md; specific citation not verified)

---
*Research completed: 2026-04-03*
*Ready for roadmap: yes*
