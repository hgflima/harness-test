# Pitfalls Research

**Domain:** AI agent harness testing framework (Claude Code)
**Researched:** 2026-04-03
**Confidence:** HIGH (informed by Anthropic's own eval guidance, Monte Carlo's production lessons, Claude Agent SDK docs, and community post-mortems)

## Critical Pitfalls

### Pitfall 1: The Complexity Trap -- Testing Tool Harder Than Manual Testing

**What goes wrong:**
The testing framework becomes more complex to configure and run than the manual testing workflow it replaces. Users must learn a YAML spec format, understand three testing layers, configure executors, write assertions, and interpret statistical results -- all before getting any value. The tool dies on the vine because nobody adopts it.

**Why it happens:**
Testing tools are meta-software: they test software that is itself non-deterministic and hard to reason about. Every layer of abstraction (YAML specs, assertion types, executor selection, judge configuration) adds cognitive load. The product brief explicitly identifies this as the critical risk: "if the testing experience isn't dramatically simpler than manual testing, the tool has no reason to exist." Research shows that if a tool takes one step to use, you reach 80% adoption; two steps gets 30%; three or more steps and adoption approaches zero.

**How to avoid:**
- Layer 1 (static validation) must work with zero configuration. Run `harness-test init && harness-test run --layer static` and get useful output in under 30 seconds.
- Every command must produce value on its own. `init` discovers and reports components. `run --layer static` finds real problems. Users should not need to write any YAML to get their first useful result.
- The `generate` wizard must produce runnable test specs, not templates that need manual editing.
- Measure "time to first useful result" as a hard constraint: if it exceeds 2 minutes, the feature is too complex.

**Warning signs:**
- README instructions exceed one screen of terminal commands before first result.
- Users need to read docs before running their first test.
- `harness-test init` asks more than 3 questions.
- Test spec YAML requires knowledge of assertion types before writing the first test.

**Phase to address:**
Phase 1 (Foundation). Static validation must be zero-config from day one. If the first phase does not deliver "run one command, get useful output," the product has already failed.

---

### Pitfall 2: Treating Non-Deterministic Output Like Deterministic Tests

**What goes wrong:**
Behavioral tests (Layer 2) produce flaky results because the framework applies deterministic pass/fail logic to inherently variable LLM output. A test checks `output_contains: "refactored the auth module"` but Claude says "updated the authentication layer" instead. The test fails. The developer reruns it, it passes. Trust in the framework evaporates. Anthropic's eval guide warns explicitly: "rigid grading penalizes equivalent but differently-formatted answers."

**Why it happens:**
Developers instinctively write tests the way they write unit tests -- exact string matching, specific output expectations, binary pass/fail. Traditional testing assumes deterministic behavior. LLMs do not comply. Temperature and sampling introduce controlled randomness. The same prompt produces different phrasing, structure, and even factual content across invocations.

**How to avoid:**
- Default assertion types must be tolerant: prefer `output_matches` (regex) over `output_contains` (exact substring). Prefer `tool_called` (behavioral) over output text matching.
- Provide "soft failure" semantics from the start. Monte Carlo learned this the hard way: scores below 0.5 fail, above 0.8 pass, 0.5-0.8 are "soft failures" that flag but don't block.
- Document the anti-pattern explicitly: "Do not write `output_contains: 'exact expected string'` for LLM output. Test behaviors (tool calls, structural patterns), not specific words."
- Layer 2 assertions should focus on what the agent DID (tool calls, file operations) not what it SAID (specific phrasing).
- Reserve text-matching assertions for structured output only (JSON fields, error codes, file paths).

**Warning signs:**
- Flaky test rate exceeds 15% on rerun without code changes.
- Users report "tests pass sometimes, fail sometimes."
- Most test failures are assertion mismatches on valid-but-different output.
- Users start adding many alternative strings to single assertions.

**Phase to address:**
Phase 2 (Behavioral Testing). The assertion design and default assertion strategy must encode these lessons from day one. Ship with a "behavioral-first" assertion library where `tool_called` and `output_matches` are primary, and exact string matching is explicitly discouraged in docs and warnings.

---

### Pitfall 3: Agent SDK Fidelity Gap Treated as a Bug Instead of Architecture

**What goes wrong:**
The Agent SDK loads ~95% of harness features but silently drops AGENTS.md, auto-memory files, and agent teams. Tests pass in the SDK executor but the harness fails in real Claude Code usage because the untested 5% is exactly where the user's critical behavior lives. Users blame the tool: "your tests said it worked, but it doesn't." This is the most dangerous pitfall because it erodes trust in a way that is invisible until production.

**Why it happens:**
The SDK documentation is explicit: "Auto memory (the `~/.claude/projects//memory/` directory) is a CLI-only feature and is never loaded by the SDK." Agent teams are CLI-only. AGENTS.md is not loaded. The architecture document acknowledges this gap with a dual-executor design, but if the fallback executor (CLI headless) is an afterthought, tests will silently cover only the SDK-loadable portion.

Additionally, known SDK bugs compound this: session context is not truly isolated between session IDs (GitHub issue #560), rate limit events crash the SDK with MessageParseError (#603), and hook field names are silently dropped due to Python name conversion (#337). These are not theoretical -- they are filed, open bugs.

**How to avoid:**
- The scanner must detect which harness components require CLI executor vs SDK executor. If a project uses AGENTS.md or memory files, the tool must warn and auto-select CLI executor for affected tests.
- Never silently use the SDK executor for components it cannot load. Make the fidelity gap visible in reports: "SDK executor: CLAUDE.md, skills, hooks [loaded]. AGENTS.md, memory [not loaded -- use CLI executor]."
- Pin the Agent SDK version in dependencies and test against specific releases. The SDK is in active development (currently ~v0.1.x) with breaking changes expected.
- Implement executor health checks: before running behavioral tests, verify that the SDK actually loaded the expected harness components.

**Warning signs:**
- Test coverage report shows 100% but real Claude Code behavior diverges.
- Users with AGENTS.md or memory files report false positives.
- Tests pass but `executor: sdk` was used for components that need `executor: cli`.
- SDK version updates silently change behavior.

**Phase to address:**
Phase 1 (Scanner/Init). The scanner must categorize components by required executor. Phase 2 (Behavioral Testing) must enforce executor selection based on component type. This is a cross-cutting concern that must be architecturally sound before any behavioral tests ship.

---

### Pitfall 4: LLM-as-Judge Evaluates Itself (Quis Custodiet Ipsos Custodes)

**What goes wrong:**
Layer 3 statistical evaluation uses Claude as both the test subject AND the judge. Claude generates output, then another Claude call evaluates that output. Both can hallucinate. Monte Carlo found that approximately 1 in 10 evaluations produce spurious results where the actual output is correct but the judge hallucinates a failure (or vice versa). The evaluation framework becomes a source of noise rather than signal, and users cannot distinguish real failures from judge failures.

**Why it happens:**
LLM-as-judge is the only scalable approach for semantic evaluation, but it introduces a recursive reliability problem. Research shows LLM judges are reliable for coarse binary decisions but unreliable on fine-grained scales. The hallucination echo chamber effect means if both the generator and evaluator are prone to errors, they can reinforce each other's mistakes.

**How to avoid:**
- Require every LLM judge to provide reasoning alongside its score. Monte Carlo's lesson #3: "Mandate explanations, not just scores."
- Implement automatic retry on judge disagreement. If the judge produces a different result on retry, flag the test as "unstable" rather than pass/fail.
- Use constrained judge prompts: binary pass/fail with explicit "Unknown" option rather than continuous scores. Anthropic recommends: "Give the LLM a way out, like providing an instruction to return 'Unknown' when it doesn't have enough information."
- Store all judge transcripts for human review. Anthropic's core lesson: "We do not take eval scores at face value until someone digs into the details."
- Separate the judge model from the test subject model where possible. If testing Claude Sonnet output, judge with Claude Haiku (cheaper) or a different model family entirely.

**Warning signs:**
- Statistical evaluation pass rates fluctuate more than 20% between runs with identical configuration.
- Judge reasoning contains hedging language or contradicts its own score.
- Users report "the test says it failed but when I look at the output, it's fine."
- Judge scores cluster near 0.5 (maximum uncertainty).

**Phase to address:**
Phase 3 (Statistical Evaluation). This is inherently a later-phase concern, but the judge architecture must be designed for debuggability from the start. Judge transcripts, retry logic, and confidence reporting are not optional features.

---

### Pitfall 5: Scope Explosion From Three Layers, Two Executors, and a TUI

**What goes wrong:**
The architecture defines three testing layers (static, behavioral, statistical), two executors (SDK, CLI), a YAML spec format, a test generator with static analysis and Claude-powered proposal, a multi-screen TUI (6 screens, 10+ custom widgets), and a full reporting pipeline. For a solo developer, this is 6-12 months of full-time work. The project ships nothing because everything is 80% done and nothing is 100% done.

**Why it happens:**
The architecture is comprehensive and well-designed, but it was designed for a team, not a solo developer. The feasibility study identifies "solo developer" as a constraint, but the architecture does not reflect this constraint. Every component has dependencies on other components (TUI needs results, results need runner, runner needs specs, specs need generator), creating a "nothing works until everything works" dependency chain.

**How to avoid:**
- Ship Layer 1 (static validation) as a standalone CLI command with zero dependencies on the TUI, YAML specs, or executors. This is the "pre-flight validator" identified as the highest-value first move.
- Defer the TUI entirely until after CLI-only workflows prove the core value. A Typer CLI with Rich output is sufficient for MVP. Textual TUI is a post-validation investment.
- Defer test generation (`harness-test generate`) until users manually write enough test specs to prove the format works. Generating tests for a format nobody has validated is premature optimization.
- Defer Layer 3 (statistical evaluation) until Layer 2 is battle-tested. Statistical evaluation is a 3x multiplier on complexity (N runs, judge infrastructure, confidence intervals) with unclear incremental value over simple behavioral tests.
- Define the absolute minimum viable path: `init` (scanner only) -> `run --layer static` (zero tokens) -> manually written Layer 2 specs -> `run` (behavioral). Everything else is post-MVP.

**Warning signs:**
- After 4 weeks, no single command produces end-to-end useful output.
- Working on TUI widgets before the runner works from CLI.
- Writing a test generator before having 10 manually written test specs.
- Implementing statistical evaluation before behavioral tests are stable.

**Phase to address:**
Phase 0 (Planning/Roadmap). The roadmap must enforce a strict dependency-ordered, shippable-increment approach. Each phase must produce a usable tool, not a partial tool that requires later phases to be useful. This is the single most important architectural decision for a solo developer.

---

### Pitfall 6: Testing the Configuration, Not the Behavior

**What goes wrong:**
The tool validates that harness files are syntactically correct and structurally sound (Layer 1), but users actually need to know whether their CLAUDE.md rules are followed, their skills activate, and their hooks fire. The tool becomes an expensive linter rather than a testing framework. Users get green checkmarks on structural validation and still have agents that ignore their instructions.

**Why it happens:**
Static validation is dramatically easier to build than behavioral testing. It is deterministic, fast, and cheap. The temptation is to make Layer 1 increasingly sophisticated (detect more structural issues, validate more file formats, check more references) while postponing the hard work of actually executing harness components. The ETH Zurich study found that developer-written context files improved performance by only 4% -- meaning even structurally perfect harness files may produce poor agent behavior.

**How to avoid:**
- Layer 1 is the entry point, not the destination. The roadmap must treat Layer 1 as "necessary but insufficient" and prioritize shipping Layer 2 behavioral testing as the core product.
- Frame Layer 1 explicitly as "pre-flight checks" in all user-facing copy. Static validation catches broken configurations. Behavioral testing validates that working configurations produce desired behavior.
- Track which user problems are caught by which layer. If Layer 1 catches 90% of reported issues, the product is a linter. If Layer 2 catches most issues, the product is a testing framework.
- Anthropic's eval guide is clear: "Grade outcomes, not paths." Static validation grades paths (file structure). Behavioral testing grades outcomes (agent behavior).

**Warning signs:**
- Layer 1 has 20+ validation rules but Layer 2 has fewer than 5 assertion types.
- User feedback focuses on "nice linter" rather than "testing framework."
- Development time ratio is >3:1 for static vs behavioral features.
- Most test specs in the wild use only `layer: static`.

**Phase to address:**
Phase 1 ships static validation. Phase 2 MUST ship behavioral testing and become the primary development focus. If Phase 2 is delayed or descoped, the product has lost its reason to exist.

---

### Pitfall 7: Eval Saturation -- Tests That Cannot Fail

**What goes wrong:**
Test suites achieve 100% pass rates and stay there. The framework provides no signal for improvement. Tests become checkbox exercises rather than quality gates. Anthropic explicitly warns about this: "An eval at 100% tracks regressions but provides no signal for improvement."

**Why it happens:**
Developers naturally write tests for scenarios they already know work. "Test that skill X activates when prompted about X" will pass 95%+ of the time because that is the easy case. The hard cases -- skill X activating when the prompt is ambiguous, skill X NOT activating when it shouldn't, rule compliance under conflicting instructions -- are harder to write and feel less rewarding because they fail more often.

**How to avoid:**
- The test generator must propose both positive and negative test cases. "Test that skill X activates" AND "Test that skill X does NOT activate for unrelated prompts." Anthropic: "Test both the cases where a behavior should occur and where it shouldn't."
- Report saturated tests explicitly: "3 tests have passed 100% of runs for 30+ days. Consider adding harder test cases or retiring these as regression guards."
- Provide a "challenge mode" that generates adversarial prompts designed to expose edge cases in the harness configuration.
- Default test templates should include at least one negative assertion per positive assertion.

**Warning signs:**
- All tests pass on first run and continue passing across all subsequent runs.
- Test suite never catches a real regression.
- Users report "I changed my CLAUDE.md and all tests still pass."
- Pass rates cluster at 95-100% with no variance.

**Phase to address:**
Phase 2 (Behavioral Testing) for assertion design. Phase 3 (Statistical Evaluation) for saturation detection. Test generation must encode this from the start.

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Hardcode Claude Sonnet as the only model | Simplifies executor logic | Locks out users on different models/plans; blocks cross-model comparison | MVP only, with model as a config parameter from the start |
| Shell out to `claude -p` via subprocess | Quick CLI executor implementation | Fragile parsing, no structured error handling, breaks on CLI updates | Never as the primary executor; acceptable as fallback with version pinning |
| Store results as flat JSON files | No database dependency | Slow trend analysis at scale, no query capability, disk bloat | MVP; migrate to SQLite when trend reporting ships |
| Skip YAML schema validation on test specs | Faster iteration on spec format | Cryptic errors when users write invalid specs, silent failures | Never -- Pydantic validation must ship from day one |
| Inline LLM judge prompts in code | Faster iteration | Cannot tune judge behavior without code changes, no A/B testing of judge prompts | First implementation only; externalize within the same phase |
| Build TUI before CLI is stable | Impressive demos | TUI bugs mask CLI bugs, doubles maintenance surface, blocks headless/CI use | Never -- CLI must be the primary interface, TUI is a view layer |

## Integration Gotchas

Common mistakes when connecting to external services.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Claude Agent SDK | Assuming `setting_sources` loads everything Claude Code CLI loads | Explicitly document what each source loads. AGENTS.md, auto-memory, and agent teams are CLI-only. Verify loaded components before testing. |
| Claude Agent SDK | Not handling rate limit events | SDK crashes with MessageParseError on rate limits (GitHub #603). Implement retry with exponential backoff and surface rate limit state to users. |
| Claude Agent SDK | Using one client for multiple test sessions | Session context leaks between session IDs in a single client (GitHub #560). Create fresh client instances per test run. |
| Claude CLI headless | Assuming stable output format across versions | CLI output format has changed between versions. Pin CLI version in config, validate output schema, and fail loudly on unexpected format. |
| Claude CLI headless | Sending large inputs via stdin | CLI returns empty output for inputs exceeding ~7000 characters (GitHub #7263). Chunk large inputs or use file-based input. |
| Claude CLI headless | Not using `--bare` for faster startup | Default startup loads hooks, skills, MCP servers, memory. For tests that provide their own context, `--bare` eliminates 2-5 seconds of startup overhead per test. |
| YAML parsing | Not quoting strings that look like booleans/numbers | YAML auto-converts `Yes`/`No` to booleans, version numbers to floats. Always quote string values in test specs and validate parsed types. |

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Running all Layer 2 tests sequentially | Tests take minutes for small suites | Design parallel execution from the start (but default to sequential for cost control) | >10 behavioral tests (~5-10 min total) |
| Full agent run for every assertion | Token costs scale linearly with assertions | Batch assertions per agent run (one prompt, multiple assertions on single output) | >5 tests per suite (~$1-5 per run) |
| Storing full agent transcripts in result JSON | Disk usage grows fast, results slow to load | Store transcripts separately, reference by ID in results | >50 test runs (~100MB+ of transcripts) |
| Statistical eval with high N by default | Token costs surprise users | Default N=5, not N=20. Show estimated cost before running. Require explicit `--runs` flag for higher N. | First-time users running `harness-test run` with Layer 3 specs |
| LLM judge call per assertion per run | Judge costs can exceed test costs | Batch judge evaluations, cache judge prompts, allow deterministic-only mode | Layer 3 with 10+ runs and 5+ semantic assertions |
| Rescanning harness on every command | Slow startup for large projects | Cache scanner results in `.harness-test/cache/`, invalidate on file change | Projects with 50+ harness components |

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Test specs with `setup: run` executing arbitrary shell commands | Malicious or accidental destructive commands during test setup/teardown | Sandbox setup/teardown commands. Warn on destructive operations (rm, git reset). Consider allowlist for setup commands. |
| API keys stored in `.harness-test/config.yaml` | Key exposure in version control | Never store API keys in config files. Use environment variable references only (`api_key_env: ANTHROPIC_API_KEY`). Validate `.gitignore` includes `.harness-test/` secrets. |
| Test prompts triggering real-world side effects | Agent modifies production files during behavioral tests | Default `permission_mode` to most restrictive. Run tests in isolated temp directories. Warn when `cwd` points to a real project directory. |
| Sharing test results containing full agent transcripts | Transcripts may contain sensitive project code, file contents, or credentials | Redact file contents from shareable reports. Separate detailed transcripts from summary reports. |
| CLI executor inheriting user's shell environment | Tests may behave differently based on user environment variables, shell aliases | Sanitize environment for CLI executor. Document which env vars affect behavior. |

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Requiring YAML authoring before first test | Users abandon tool before getting any value | Auto-generate first test spec from scanner output. `init` should produce a runnable static test suite automatically. |
| Showing pass/fail without explanation | Users cannot debug why a test failed or improve their harness | Every failure must include: what was expected, what was received, and a suggestion for how to fix the harness. |
| Reporting token costs only after execution | Users surprised by bills from statistical evaluation | Show estimated cost before running. Require confirmation for runs estimated above a threshold. |
| Using technical jargon in output ("assertion", "executor", "semantic threshold") | Non-expert harness engineers confused by framework concepts | User-facing language should be: "check" not "assertion", "how it runs" not "executor", "quality score" not "semantic threshold". |
| Statistical results without actionable interpretation | "Pass rate: 73%" means nothing without context | Report must say: "Skill X activates 73% of the time. This is below the 90% threshold. Try: adding trigger words to the skill description." |
| Long-running tests with no progress indication | Users think tool is frozen during behavioral/statistical tests | Stream results in real-time. Show per-test progress. Display running token count. |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **Scanner:** Often missing detection of parent-directory CLAUDE.md files, `.claude/rules/*.md` files, and nested skill directories -- verify with a multi-level project structure
- [ ] **Static validation:** Often missing cross-component validation (skill referencing a hook that does not exist, CLAUDE.md referencing a skill by wrong name) -- verify with intentionally broken cross-references
- [ ] **Behavioral testing:** Often missing teardown-on-failure (test crashes, teardown does not run, leftover files pollute next test) -- verify by forcing a test failure mid-execution
- [ ] **CLI executor:** Often missing timeout handling (agent loops forever, test never completes) -- verify with a prompt that triggers infinite tool loops
- [ ] **SDK executor:** Often missing verification that requested components actually loaded (setting_sources silently ignores missing directories) -- verify by pointing to nonexistent `.claude/` path
- [ ] **Test results:** Often missing persistence across runs (results only in memory, crash loses all data) -- verify by killing process mid-test-suite and checking partial results are saved
- [ ] **Report:** Often missing "no tests found" helpful guidance (empty report with no explanation) -- verify by running report on a project with no test specs
- [ ] **Judge:** Often missing handling of judge refusal or timeout (Claude declines to judge, test hangs) -- verify with a prompt that produces content the judge model might refuse to evaluate

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Complexity trap (tool too complex) | MEDIUM | Strip features back to `init` + `run --layer static`. Rebuild user trust with zero-config value. Reintroduce features one at a time with adoption metrics. |
| Flaky behavioral tests | LOW | Switch all text-matching assertions to behavioral assertions (tool_called, output_matches regex). Add soft failure mode. Rerun and calibrate thresholds. |
| SDK fidelity gap causing false positives | HIGH | Audit all test suites for component-executor mismatch. Add executor requirement metadata to scanner output. Force rescan and regenerate executor assignments. |
| LLM judge unreliability | MEDIUM | Add judge retry logic. Store all judge transcripts. Implement human-override for disputed results. Consider switching to deterministic-only mode for critical tests. |
| Scope explosion (nothing shippable) | HIGH | Emergency triage: identify the smallest shippable unit (likely static validation CLI). Cut everything else. Ship, get feedback, then decide what to build next. |
| Eval saturation (tests never fail) | LOW | Generate adversarial test cases. Add negative assertions. Review and retire always-passing tests. Introduce "challenge" difficulty level. |
| Testing config not behavior | MEDIUM | Shift development priority to Layer 2. Run user study: does the tool catch real harness problems? If not, it is a linter, not a testing framework. |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Complexity trap | Phase 1 (Foundation) | Time to first useful result < 2 minutes. Zero YAML authoring required for first value. |
| Non-deterministic test flakiness | Phase 2 (Behavioral Testing) | Flaky test rate < 15% on 3 consecutive reruns with identical configuration. |
| SDK fidelity gap | Phase 1 (Scanner) + Phase 2 (Executor) | Scanner correctly identifies CLI-required components. No false positives from executor mismatch in test suite. |
| LLM judge unreliability | Phase 3 (Statistical Eval) | Judge consistency > 80% on retry. All judge decisions include reasoning. Judge transcripts are stored and reviewable. |
| Scope explosion | Phase 0 (Planning) | Each phase produces a standalone usable tool. No phase depends on unshipped future phases for core value. |
| Testing config not behavior | Phase 2 (Behavioral Testing) | >50% of user-written tests use Layer 2 or Layer 3. Layer 1 is positioned as "pre-flight" not "the product." |
| Eval saturation | Phase 2 + Phase 3 | Test generator produces both positive and negative cases. Saturation warning appears for 100% pass-rate suites. |

## Sources

- [Anthropic -- Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) -- core eval pitfalls (rigid grading, ambiguous specs, saturation, transcript review)
- [Monte Carlo -- AI Agent Evaluation: 5 Lessons Learned The Hard Way](https://www.montecarlodata.com/blog-ai-agent-evaluation/) -- soft failures, judge retries, explanation requirements, localized testing
- [Anthropic Agent SDK -- Claude Code Features](https://platform.claude.com/docs/en/agent-sdk/claude-code-features) -- setting_sources behavior, CLI-only features, fidelity gap documentation
- [Claude Agent SDK Python Issues](https://github.com/anthropics/claude-agent-sdk-python/issues) -- session isolation (#560), rate limit crashes (#603), silent agent drops (#337)
- [Claude Code CLI Headless Issues](https://github.com/anthropics/claude-code/issues/7263) -- empty output on large stdin
- [Martin Fowler -- Eradicating Non-Determinism in Tests](https://martinfowler.com/articles/nonDeterminism.html) -- shared state, timing, flakiness
- [SitePoint -- Testing AI Agents: Deterministic Evaluation in a Non-Deterministic World](https://www.sitepoint.com/testing-ai-agents-deterministic-evaluation-in-a-non-deterministic-world/) -- behavioral bounds over deterministic correctness
- [Datagrid -- 4 Frameworks to Test Non-Deterministic AI Agent Behavior](https://datagrid.com/blog/4-frameworks-test-non-deterministic-ai-agents) -- simulation, adversarial, continuous eval, human-in-loop
- [Eugene Yan -- Evaluating the Effectiveness of LLM-Evaluators](https://eugeneyan.com/writing/llm-evaluators/) -- judge reliability, hallucination echo chambers
- [Hamel Husain -- LLM Evals: Everything You Need to Know](https://hamel.dev/blog/posts/evals-faq/) -- start with error analysis, domain expert judgment
- [Confident AI -- Multi-Turn LLM Evaluation in 2026](https://www.confident-ai.com/blog/multi-turn-llm-evaluation-in-2026) -- turn-independent evaluation anti-pattern
- [YAML: Probably Not So Great After All](https://www.arp242.net/yaml-config.html) -- YAML complexity, type coercion, developer experience issues
- [The YAML Document From Hell](https://ruudvanasseldonk.com/2023/01/11/the-yaml-document-from-hell) -- 63 multi-line string syntaxes, implicit type conversion
- [LangChain -- State of Agent Engineering](https://www.langchain.com/state-of-agent-engineering) -- 29.5% do no evaluation, 32% cite quality as top barrier
- [Code Simplicity -- What Makes a Great Developer Experience](https://www.codesimplicity.com/post/what-makes-a-great-developer-experience/) -- one-step adoption at 80%, two-step at 30%

---
*Pitfalls research for: AI agent harness testing framework (Claude Code)*
*Researched: 2026-04-03*
