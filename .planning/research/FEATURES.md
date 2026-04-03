# Feature Research

**Domain:** AI agent harness testing (Claude Code configuration testing)
**Researched:** 2026-04-03
**Confidence:** HIGH

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = product feels incomplete.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Harness component discovery** | Every testing tool auto-detects what to test. Users will not manually enumerate CLAUDE.md, skills, hooks, subagents, AGENTS.md. caliber-ai already does this with `caliber score`. | LOW | Scan `.claude/`, project root for CLAUDE.md/AGENTS.md, parse settings.json for hooks. Pydantic models for each component type. |
| **Static validation (zero tokens)** | cclint already validates CLAUDE.md structure. claude-config-doctor detects semantic conflicts. caliber-ai scores config quality deterministically. Users expect at least parity with free linting tools. | MEDIUM | Syntax checking, broken reference detection, duplicate rule detection, hook config validation, skill frontmatter validation. Must cover all component types, not just CLAUDE.md. |
| **CLI interface** | Every tool in this space (promptfoo, DeepEval, caliber-ai, cc-plugin-eval) is CLI-first. `harness-test run` must work without the TUI. | LOW | Typer-based CLI with init, scan, validate, generate, run, report subcommands. |
| **YAML test spec format** | promptfoo set the standard: YAML configs define test cases, assertions, and expected outputs. cc-plugin-eval uses YAML/JSON configs. Developers expect declarative test definitions. | MEDIUM | Test spec schema with setup/teardown, per-layer assertions, component targeting. Pydantic validation of specs. |
| **Deterministic assertions** | Every eval framework supports exact match, contains, regex, JSON schema validation. promptfoo has 30+ assertion types. DeepEval integrates with pytest. This is baseline. | LOW | String equality, contains, regex match, JSON path assertions, file existence checks, tool call detection. |
| **Semantic assertions (LLM-as-judge)** | 53.3% of teams use LLM-as-judge per LangChain survey. promptfoo has `llm-rubric`. DeepEval has G-Eval. MLflow uses LLM judges for trace evaluation. Expected for behavioral testing. | MEDIUM | LLM-as-judge with configurable rubrics. Keep it simple: pass/fail with rationale. Use Claude as the judge model. |
| **Real-time test progress** | pytest, promptfoo, and every modern test runner streams pass/fail as tests execute. Users will not accept a spinner that resolves minutes later. | LOW | Stream results per test case. Show running/pass/fail/skip counts. Works in both CLI and TUI modes. |
| **Test report with pass/fail breakdown** | promptfoo produces HTML reports. DeepEval integrates with Confident AI dashboard. cc-plugin-eval outputs JSON/YAML/JUnit. A test tool without structured reports is not a test tool. | MEDIUM | Per-component pass/fail, assertion details for failures, expected vs. actual output. Export to JSON, terminal summary. |
| **Token cost tracking** | MLflow traces token usage per session. Anthropic's skill-creator shows per-test token and timing metrics. cc-plugin-eval has configurable cost budgets. Developers need to know what testing costs. | LOW | Track input/output tokens per test, aggregate per run. Show estimated USD cost. Alert on budget thresholds. |
| **Init wizard** | promptfoo has `promptfoo init`. caliber-ai has `caliber setup`. cc-plugin-eval has `eval init`. First-run setup is expected. | LOW | Detect Claude connectivity (subscription vs. API key), scan for harness components, create default config. |
| **Rerun failed tests** | pytest has `--lf` (last failed). Every test runner supports selective reruns. After fixing a harness component, users will not re-run the entire suite. | LOW | Track failed test IDs, `harness-test run --failed` reruns only those. |

### Differentiators (Competitive Advantage)

Features that set the product apart. Not required by existing tools, but create the value proposition.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Three-layer testing model (static / behavioral / statistical)** | No existing tool offers progressive cost/fidelity trade-offs. cclint does static only. cc-plugin-eval does behavioral only. promptfoo does statistical only. Harness Test is the only tool that provides all three as a unified pipeline where users choose their confidence level. | HIGH | Layer 1 = zero tokens (static validation). Layer 2 = per-test cost (Agent SDK execution with deterministic assertions). Layer 3 = N-run execution with pass rates and confidence intervals. Each layer builds on the previous. |
| **Holistic harness awareness** | cc-plugin-eval tests plugin triggering. cclint validates CLAUDE.md structure. caliber-ai scores config quality. None of them understand the harness as an integrated system: how CLAUDE.md rules interact with skill activation, how subagent delegation works alongside hooks, how AGENTS.md instructions affect multi-agent behavior. This is the core differentiator. | HIGH | Unified component model that understands relationships: CLAUDE.md rules that reference skills, hooks that gate tool usage skills depend on, subagent delegation chains. Cross-component conflict detection. |
| **Test generation wizard** | Anthropic's skill-creator generates evals for skills only. No tool generates tests across the full harness. Static analysis extracts structure, Claude proposes intelligent test paths including edge cases. | HIGH | Two-stage: (1) static analysis extracts components, rules, triggers, references; (2) Claude generates test scenarios targeting activation, compliance, delegation, and conflict. TUI-guided review. |
| **Harness-native execution via Agent SDK** | cc-plugin-eval uses Agent SDK but only for plugin triggering. MLflow traces headless CLI sessions. No tool uses `setting_sources` to load the full harness programmatically and test it as a unit. | MEDIUM | Use `claude-agent-sdk` with `setting_sources=["project"]` to load CLAUDE.md, skills, hooks natively. Programmatic control over allowed tools, system prompts. ~95% fidelity to real Claude Code. |
| **TUI interface** | No AI eval tool has a TUI. promptfoo has a web viewer. DeepEval has a cloud dashboard. Inspect AI has a web-based viewer. For a terminal-native developer tool, a Textual TUI is a genuine differentiator: browse components, review test plans, watch execution, drill into reports -- all without leaving the terminal. | HIGH | Textual 3.x with screens for init, explorer (component tree), test plan editor, runner (live progress), report dashboard, detail drill-down. |
| **A/B harness comparison** | Anthropic's skill-creator has A/B testing for skill versions. No tool compares full harness configurations side-by-side. Change your CLAUDE.md, run the same tests, see if compliance improved. | MEDIUM | Run same test suite against two harness configurations. Diff report showing per-test delta. Statistical significance for N-run comparisons. |
| **Coverage mapping** | No existing tool maps which harness components have test coverage. cclint finds broken references but does not track behavioral coverage. This is the "what am I missing?" feature. | MEDIUM | Map components (rules, skills, hooks, subagents) to tests that exercise them. Show uncovered components. Suggest tests for gaps. |
| **CLI headless fallback executor** | Agent SDK cannot fully replicate AGENTS.md behavior or memory-dependent tests. The headless CLI (`claude -p`) provides 100% fidelity as a fallback. No eval tool offers dual execution paths. | MEDIUM | Use `claude -p` with `--output-format json` for tests requiring full Claude Code environment. Auto-select executor based on test requirements. |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good but create problems. Deliberately excluded.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| **General-purpose prompt evaluation** | "Can I also test my prompts?" Natural extension request. | Turns the product into another promptfoo. Violates focus grid: we test harness, not prompts. promptfoo (now OpenAI) and DeepEval own this space. Competing here is a losing strategy for a solo developer. | Test how harness configuration affects prompt outcomes. The harness is the variable, not the prompt. |
| **CI/CD integration (at launch)** | "I want this in my pipeline." Common request from power users. | Massive scope expansion: GitHub Actions, GitLab CI, Jenkins, exit codes, JUnit XML output, Docker images. Premature for a tool that needs to prove interactive value first. | Design for CI/CD compatibility (structured output, exit codes, non-interactive mode) but do not build CI/CD-specific integrations at launch. Add when users demand it. |
| **Watch mode / file-change re-runs** | "Re-run tests when I save CLAUDE.md." Developer ergonomics request. | Adds complexity (file watchers, debouncing, partial reruns) for a workflow that is token-expensive. Unlike code tests that run in milliseconds, behavioral tests cost money per execution. Auto-rerunning on save would drain budgets. | Provide fast `harness-test run --failed` for targeted reruns. Static validation (Layer 1) could eventually support watch mode since it is zero-cost. |
| **Cross-model comparison** | "Test my harness against Sonnet vs. Opus." Seems like a natural eval feature. | The harness is Claude Code-specific. Testing against GPT or Gemini is meaningless because they do not load CLAUDE.md. Even cross-Claude-model comparison is fraught: harness behavior varies by model in ways that are the model's problem, not the harness's. | Focus on harness quality. If users need model comparison, point them to promptfoo or Inspect AI which are designed for it. |
| **Cloud dashboard / SaaS platform** | "I want to share results with my team." Collaboration request. | Building a SaaS platform is a 10x scope expansion. DeepEval has Confident AI. Braintrust exists. Solo developer building a cloud platform is a recipe for abandonment. | Export reports to JSON/HTML. Terminal-shareable summary. If collaboration demand emerges, consider simple file-based sharing before building infrastructure. |
| **Community test library** | "Share test templates for common harness patterns." Network effect request. | Requires user base, curation, versioning, quality control. Building community infrastructure before having a community is premature. | Ship with example test specs for common patterns (CLAUDE.md compliance, skill activation, hook validation). Expand organically. |
| **Version tracking across git commits** | "Show me how my harness quality changed over time." Git integration request. | Requires git integration, storage of historical results, diffing logic, timeline visualization. Significant complexity for a feature that only matters once users are running tests regularly. | Store run results with timestamps. Manual comparison between runs. Add git-aware features in v2+ when the tool is established. |
| **Red teaming / security scanning** | "Test my harness for prompt injection." Security-adjacent request. | promptfoo and DeepEval both have red teaming. This is a separate discipline from config testing. Adding security scanning dilutes the harness testing focus. | If hooks are the security layer, test that hooks fire correctly (which is harness testing). Do not test the model's vulnerability to attacks. |
| **Real-time production monitoring** | BQ Testing mentions production monitoring. "Watch agent behavior drift." | Production monitoring requires always-on infrastructure, alerting systems, data pipelines. Completely different product category. | Harness Test is pre-deployment validation. Run before shipping, not during. |

## Feature Dependencies

```
[Init Wizard]
    +--requires--> [Harness Component Discovery]
    +--requires--> [Auth Detection (subscription vs. API key)]

[Static Validation (Layer 1)]
    +--requires--> [Harness Component Discovery]
    +--requires--> [Component Parsers (CLAUDE.md, skills, hooks, subagents, AGENTS.md)]

[Behavioral Testing (Layer 2)]
    +--requires--> [Agent SDK Executor]
    +--requires--> [YAML Test Spec Format]
    +--requires--> [Deterministic Assertions]
    +--requires--> [Token Cost Tracking]

[Statistical Evaluation (Layer 3)]
    +--requires--> [Behavioral Testing (Layer 2)]
    +--requires--> [Semantic Assertions (LLM-as-judge)]
    +--requires--> [N-run Orchestration]

[Test Generation Wizard]
    +--requires--> [Harness Component Discovery]
    +--requires--> [Static Validation (Layer 1)] -- uses parsed structure
    +--requires--> [YAML Test Spec Format] -- generates specs in this format

[A/B Harness Comparison]
    +--requires--> [Behavioral Testing (Layer 2)] -- minimum
    +--enhances--> [Statistical Evaluation (Layer 3)] -- ideally

[Coverage Mapping]
    +--requires--> [Harness Component Discovery]
    +--requires--> [YAML Test Spec Format]
    +--enhances--> [Test Report]

[TUI Interface]
    +--requires--> [CLI Interface] -- TUI wraps CLI functionality
    +--enhances--> [Test Generation Wizard] -- interactive review
    +--enhances--> [Test Report] -- visual dashboard
    +--enhances--> [Real-time Test Progress] -- live runner view

[CLI Headless Fallback]
    +--enhances--> [Behavioral Testing (Layer 2)]
    +--independent-of--> [Agent SDK Executor] -- alternative path

[Rerun Failed Tests]
    +--requires--> [Test Report] -- needs failure tracking
```

### Dependency Notes

- **Static Validation requires Component Parsers:** Each harness component type (CLAUDE.md, skills, hooks, subagents, AGENTS.md) needs its own parser. This is the foundation everything else builds on.
- **Layer 2 requires Layer 1:** Behavioral testing should not run if static validation catches structural problems. Fail fast before spending tokens.
- **Layer 3 requires Layer 2:** Statistical evaluation is just Layer 2 run N times with aggregation. The behavioral test infrastructure must exist first.
- **Test Generation requires both Discovery and Static Validation:** Generation uses parsed component structure to propose intelligent test paths. Without understanding the harness structure, generation is just generic.
- **TUI enhances but does not gate anything:** Every feature must work in CLI mode. TUI is a presentation layer, not a dependency. This prevents TUI bugs from blocking core functionality.
- **A/B Comparison enhances Layer 3:** A/B testing is most valuable with statistical significance from N-run comparisons, but can provide basic value with single-run Layer 2 comparisons.

## MVP Definition

### Launch With (v1)

Minimum viable product -- what is needed to validate the concept.

- [ ] **Init wizard** -- Detects connectivity, scans harness, creates config. Users need a zero-friction entry point.
- [ ] **Harness component discovery** -- Foundation for everything. Without scanning, there is no testing.
- [ ] **Static validation (Layer 1)** -- Immediate value at zero token cost. Catches 73% of community skill problems (broken refs, duplicates, missing fields). This is the "pre-flight check" the feasibility study identified as the highest-value first move.
- [ ] **YAML test spec format** -- Users need a way to define behavioral tests, even if test generation comes later.
- [ ] **Behavioral testing (Layer 2) via Agent SDK** -- The core value: programmatic execution of harness with deterministic assertions. Validates CLAUDE.md rule compliance, skill activation, hook firing.
- [ ] **Deterministic assertions** -- String match, contains, regex, tool call detection, file existence. The minimum for behavioral testing to work.
- [ ] **CLI interface** -- init, scan, validate, run, report subcommands. Non-interactive mode for all operations.
- [ ] **Test report with pass/fail breakdown** -- Terminal summary + JSON export. Users must see what passed, what failed, and why.
- [ ] **Token cost tracking** -- Per-test and per-run token/cost tracking. Users need to know what testing costs before they commit to regular use.
- [ ] **Real-time test progress** -- Stream pass/fail per test case during execution.

### Add After Validation (v1.x)

Features to add once core is working and users confirm value.

- [ ] **Semantic assertions (LLM-as-judge)** -- Add when users report that deterministic assertions are insufficient for complex behavioral checks. Trigger: users asking "how do I test if the output is semantically correct?"
- [ ] **Statistical evaluation (Layer 3)** -- Add when users want confidence intervals for non-deterministic harness behavior. Trigger: users running the same test multiple times manually and asking for aggregate metrics.
- [ ] **Test generation wizard** -- Add when users struggle to write test specs manually. Trigger: users asking for example tests or complaining about boilerplate. Start with static-analysis-based generation, add Claude-powered generation later.
- [ ] **TUI interface** -- Add when CLI users want richer interaction for browsing components, reviewing test plans, and exploring reports. Trigger: users asking for "a better way to see results" or "explore my harness."
- [ ] **Rerun failed tests** -- Add when test suites grow beyond a handful of tests. Trigger: users complaining about re-running everything after fixing one component.
- [ ] **Coverage mapping** -- Add when users ask "what am I not testing?" Trigger: users with comprehensive test suites wanting to find gaps.
- [ ] **CLI headless fallback executor** -- Add when users report Agent SDK gaps with AGENTS.md or memory-dependent tests. Trigger: specific test cases that cannot reproduce real Claude Code behavior via SDK.

### Future Consideration (v2+)

Features to defer until product-market fit is established.

- [ ] **A/B harness comparison** -- Requires both a stable test suite and a use case of comparing configurations. Defer until users are iterating on harness versions.
- [ ] **CI/CD integration** -- GitHub Actions, exit codes, JUnit XML. Defer until users are running tests regularly enough to want automation.
- [ ] **Watch mode (Layer 1 only)** -- File-change triggers for zero-cost static validation. Only viable for Layer 1.
- [ ] **HTML report export** -- Rich shareable reports. Defer until collaboration demand emerges.
- [ ] **Cross-component interaction testing** -- Test how CLAUDE.md rules interact with skill activation, hook configurations, and subagent delegation as a system. This is the "holistic" vision but requires deep component modeling.

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Harness component discovery | HIGH | LOW | P1 |
| Static validation (Layer 1) | HIGH | MEDIUM | P1 |
| CLI interface | HIGH | LOW | P1 |
| Init wizard | HIGH | LOW | P1 |
| YAML test spec format | HIGH | MEDIUM | P1 |
| Behavioral testing (Layer 2) | HIGH | HIGH | P1 |
| Deterministic assertions | HIGH | LOW | P1 |
| Real-time test progress | MEDIUM | LOW | P1 |
| Test report (pass/fail) | HIGH | MEDIUM | P1 |
| Token cost tracking | MEDIUM | LOW | P1 |
| Semantic assertions (LLM-as-judge) | MEDIUM | MEDIUM | P2 |
| Statistical evaluation (Layer 3) | MEDIUM | MEDIUM | P2 |
| Test generation wizard | HIGH | HIGH | P2 |
| TUI interface | MEDIUM | HIGH | P2 |
| Rerun failed tests | MEDIUM | LOW | P2 |
| Coverage mapping | MEDIUM | MEDIUM | P2 |
| CLI headless fallback executor | LOW | MEDIUM | P2 |
| A/B harness comparison | MEDIUM | MEDIUM | P3 |
| CI/CD integration | MEDIUM | MEDIUM | P3 |
| Watch mode (Layer 1) | LOW | LOW | P3 |
| HTML report export | LOW | LOW | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when triggered by user demand
- P3: Nice to have, future consideration

## Competitor Feature Analysis

| Feature | promptfoo | DeepEval | cc-plugin-eval | cclint | caliber-ai | Anthropic Skill Creator | **Harness Test** |
|---------|-----------|----------|----------------|--------|------------|------------------------|-----------------|
| Static config validation | No | No | Stage 1 (parse only) | Yes (CLAUDE.md, settings) | Yes (scoring) | No | **Yes (all components)** |
| YAML test config | Yes | No (Python) | Yes | N/A | N/A | No (natural language) | **Yes** |
| Deterministic assertions | Yes (30+ types) | Yes (pytest) | Yes (programmatic detection) | Yes (lint rules) | Yes (scoring rules) | No | **Yes** |
| LLM-as-judge | Yes (llm-rubric) | Yes (G-Eval, 50+ metrics) | Yes (fallback) | No | No | Yes (Grader agent) | **Yes** |
| Agent SDK execution | No | No | Yes | No | No | Yes (Executor agent) | **Yes** |
| CLI headless execution | Yes (coding agent eval) | No | No | No | No | No | **Yes (fallback)** |
| Multi-run statistical eval | Yes (--repeat) | Yes | No | No | No | Yes (Benchmarker) | **Yes (Layer 3)** |
| A/B comparison | Yes (model comparison) | Yes | No | No | No | Yes (Comparator agent) | **Yes (harness comparison)** |
| Token cost tracking | Yes | Limited | Yes (budget caps) | No | No | Yes (per-test) | **Yes** |
| Skill activation testing | No | No | Yes | No | No | Yes | **Yes** |
| CLAUDE.md compliance testing | No | No | No | Structure only | Quality scoring | No | **Yes (behavioral)** |
| Hook config testing | No | No | Yes (detection) | Schema only | No | No | **Yes** |
| Subagent delegation testing | No | No | Yes (detection) | No | No | No | **Yes** |
| Cross-component analysis | No | No | No | No | No | No | **Yes** |
| TUI interface | No (web viewer) | No (cloud dashboard) | No | No | No | No (chat-based) | **Yes** |
| Test generation | No | Yes (synthetic data) | Yes (scenario gen) | No | No | No | **Yes** |
| Coverage mapping | No | No | No | No | No | No | **Yes** |
| CI/CD integration | Yes | Yes | No | Yes | No | No | **Deferred** |

### Competitive Position Summary

The feature analysis reveals three clear advantages:

1. **Breadth of harness awareness:** No existing tool tests all Claude Code harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md) as an integrated system. cc-plugin-eval comes closest but focuses on plugin triggering, not rule compliance or cross-component interactions.

2. **Progressive testing layers:** No tool offers the static-to-behavioral-to-statistical pipeline. Users get immediate value from zero-cost static validation, then progressively invest tokens for deeper confidence.

3. **Terminal-native experience:** Every competitor uses web interfaces or cloud dashboards. A Textual TUI is genuinely novel for this space and aligns with the Claude Code developer's terminal-centric workflow.

The primary risk is cc-plugin-eval expanding its scope. Its 4-stage pipeline (parse, generate, execute, evaluate) is architecturally similar. The defense is holistic harness awareness and the three-layer model -- cc-plugin-eval tests whether components trigger; Harness Test tests whether the harness works.

## Sources

### Tools Analyzed
- [promptfoo](https://github.com/promptfoo/promptfoo) -- Prompt eval, red-teaming. Acquired by OpenAI March 2026.
- [DeepEval](https://github.com/confident-ai/deepeval) -- Pytest-like LLM unit testing. 50+ metrics.
- [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) -- UK Gov AI safety evaluation. 100+ built-in evals.
- [cc-plugin-eval](https://github.com/sjnims/cc-plugin-eval) -- 4-stage Claude Code plugin triggering eval.
- [cclint](https://github.com/carlrannaberg/cclint) -- CLAUDE.md and Claude Code project linter.
- [cclint (felixgeelhaar)](https://github.com/felixgeelhaar/cclint) -- CLAUDE.md context file linter.
- [claude-config-doctor](https://github.com/tyabu12/claude-config-doctor) -- Semantic conflict detection across Claude Code config.
- [caliber-ai](https://github.com/caliber-ai-org/ai-setup) -- Deterministic config quality scoring.
- [Anthropic Skill Creator 2.0](https://claude.com/blog/improving-skill-creator-test-measure-and-refine-agent-skills) -- Built-in eval, benchmark, A/B testing for skills.
- [MLflow Claude Code evaluation](https://mlflow.org/blog/evaluating-skills-mlflow) -- Trace-based skill evaluation with LLM judges.
- [BQ Testing](https://kentchendev.medium.com/working-with-claude-code-testing-ai-agent-behavior-a-practical-guide-to-bq-testing-601dbbdd53cd) -- Behavioral quality testing framework.
- [claude-eval (bkper)](https://github.com/bkper/claude-eval) -- LLM-as-judge evaluation tool for Claude Code.

### Platform Documentation
- [Claude Agent SDK (Python)](https://platform.claude.com/docs/en/agent-sdk/python) -- setting_sources, programmatic execution.
- [Claude Code Headless Mode](https://code.claude.com/docs/en/headless) -- --print flag, automation, output formats.
- [promptfoo Assertions](https://www.promptfoo.dev/docs/configuration/expected-outputs/) -- 30+ assertion types reference.
- [promptfoo Coding Agent Eval](https://www.promptfoo.dev/docs/guides/evaluate-coding-agents/) -- Agent-specific evaluation guide.

### Industry Research
- [LangChain State of Agent Engineering](https://www.langchain.com/state-of-agent-engineering) -- 29.5% do zero evaluation; 53.3% use LLM-as-judge.
- [Anthropic Demystifying Evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) -- Agent eval challenges.
- [Top 5 AI Agent Eval Tools After Promptfoo's Exit](https://dev.to/nebulagg/top-5-ai-agent-eval-tools-after-promptfoos-exit-576i) -- Post-acquisition landscape.
- [Braintrust Promptfoo Alternatives 2026](https://www.braintrust.dev/articles/best-promptfoo-alternatives-2026) -- Competitive landscape.
- [Building Evals from Zero to Consistency](https://www.k9security.io/posts/2026/04/building-evals-for-an-ai-agent-from-zero-to-consistency-testing/) -- Practical eval building guide.

---
*Feature research for: Claude Code harness testing*
*Researched: 2026-04-03*
