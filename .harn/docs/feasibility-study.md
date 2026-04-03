# Feasibility Study — Harness Test

> **Type:** Feasibility Study
> **Date:** 2026-04-03
> **Version:** 1.0
> **Status:** Complete

---

## Executive Summary

**Is testing Claude Code harness components a real problem?** Yes — the evidence is strong, documented, and growing. Developers actively struggle with validating harness configurations (CLAUDE.md, skills, subagents, hooks, AGENTS.md), and no dedicated tool exists to address this holistically. The pain is concentrated among developers building multi-component harnesses, a segment that is expanding rapidly as "harness engineering" becomes a recognized discipline in 2026.

---

## 1. Problem Validation

### 1.1 Direct Developer Testimony

#### GitHub Issues (anthropics/claude-code)

The strongest signal comes from the Claude Code repository itself:

- **[Issue #668](https://github.com/anthropics/claude-code/issues/668):** "CLAUDE.md not being followed" — 14 comments, users reporting 50% of token spend goes to correcting rule violations. Closed as "completed" but users continued reporting the same problem.
- **[Issue #651](https://github.com/anthropics/claude-code/issues/651):** "CC should verify its own work against requirements and rules" — 8 comments requesting automated self-verification. Closed as "not planned."
- **[Issue #15443](https://github.com/anthropics/claude-code/issues/15443):** Claude reads CLAUDE.md, acknowledges the rules, then immediately violates them.
- **[Issue #21119](https://github.com/anthropics/claude-code/issues/21119):** "Claude repeatedly ignores CLAUDE.md instructions in favor of training data patterns."
- **[Issue #28158](https://github.com/anthropics/claude-code/issues/28158):** "CLAUDE.md Instructions Systematically Ignored" — users report 100% instruction non-compliance.
- **[Issue #41830](https://github.com/anthropics/claude-code/issues/41830):** One user accumulated 74 separate memory correction files, each representing a distinct incident of the model being corrected.
- **[Issue #22309](https://github.com/anthropics/claude-code/issues/22309):** Users discovered CLAUDE.md is injected with a "may or may not be relevant" disclaimer that gives the model permission to ignore it.

#### Hacker News Discussions

- **["Agents.md file isn't the problem. Your lack of Evals is"](https://news.ycombinator.com/item?id=47145438):**
  - "I don't even know what an eval is" — developer expressing fundamental confusion about how to test agent configurations.
  - A developer described reverting CLAUDE.md changes, resubmitting identical prompts, and eyeballing whether behavior improved — pure manual trial-and-error.
  - "How would I write evals for my project's agents file? Any good examples out there?" — direct request for tooling that doesn't exist.
  - "Non-falsifiable and non-deterministic results. All of this stuff is (at best) anecdotes and vibes being presented as science."

- **["How are people doing AI evals these days?"](https://news.ycombinator.com/item?id=47319587):**
  - Most teams evaluate "based on vibes."
  - "It's hard to measure outputs that aren't binary right or wrong."
  - The space is described as "heterogeneous and fast moving" with "no gold standard yet."

- **["AGENTS.md outperforms skills in our agent evals"](https://news.ycombinator.com/item?id=46809708):**
  - "About 5–10% of the time, it will not use the skill... the low failure rate is frustrating because it makes it tough to tell whether a prompt change actually improved anything."
  - Developers manually type "read marimo skill" because agents fail to invoke skills autonomously.
  - First-person statements ("I will follow AGENTS.md") achieved 3/3 success vs. second-person commands achieving 0/3 — showing how sensitive and unpredictable configuration is.

- **["Ask HN: How are you testing AI agents before shipping to production?"](https://news.ycombinator.com/item?id=47325105):**
  - Cites Gartner prediction that 40%+ of AI agent projects will fail by 2027.
  - Commenters describe cascading failures, context window poisoning, and the impossibility of testing natural language interfaces exhaustively.

#### Community Blog Posts

- **["Stop Adding New Claude Skills — Fix the Broken Ones First"](https://buildtolaunch.substack.com/p/claude-skills-not-working-fix):** Audited 214 community skills; **73% scored below 60/100**. Found 59 broken references, 20 unused skills, 30 duplicate definitions — all failing silently.
- **["Claude Skills Have Two Reliability Problems, Not One"](https://medium.com/@marc.bara.iniesta/claude-skills-have-two-reliability-problems-not-one-299401842ca8):** Rigorous 650-trial experiment showing default skill descriptions only achieve ~77% activation. Skills fail to activate or skip critical steps, and these failures are invisible.

### 1.2 Industry Survey Data

#### LangChain State of Agent Engineering (late 2025)

- **29.5% of organizations don't evaluate agents at all**; even among production teams, 22.8% skip evaluation.
- **32% cite quality as the #1 barrier to production** — encompassing accuracy, consistency, and policy adherence.
- 59.8% rely on human review; only 53.3% use LLM-as-judge.
- Only 52.4% run offline evals.

Source: [LangChain State of Agent Engineering](https://www.langchain.com/state-of-agent-engineering)

#### Stack Overflow 2025 Developer Survey

- 84% of developers use AI tools, but **only 33% trust AI output** (trust dropped from 2024 to 2025).

#### ETH Zurich Study

- Developer-written context files improved agent performance by **only 4%** on average.
- **LLM-generated context files actually worsened results by 3%.**
- Both increased costs by over 20%.
- Conclusion: developers create instructions without feedback loops, mixing useful guidance with actively misleading directives.

Source: [Tessl blog on Anthropic evals](https://tessl.io/blog/anthropic-brings-evals-to-skill-creator-heres-why-thats-a-big-deal)

### 1.3 Industry Authority Acknowledgment

- **[Martin Fowler — Harness Engineering](https://martinfowler.com/articles/harness-engineering.html):** Calls behavioral verification "the elephant in the room" — no adequate solution exists for functional correctness assurance of agent configurations.
- **[Anthropic — Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents):** Acknowledges that agent behavior varies between runs, mistakes compound across turns, and static evaluations penalize creative solutions eval designers didn't anticipate.

---

## 2. Competitive Landscape

### 2.1 General-Purpose LLM Eval Tools

| Tool | Stars | Focus | Gap for Harness Testing |
|------|-------|-------|------------------------|
| [Promptfoo](https://github.com/promptfoo/promptfoo) | ~13.2k | Prompt eval, red-teaming (acquired by OpenAI, March 2026) | Tests prompt→response pairs, not agent workflows. No concept of tool calls or multi-turn loops. |
| [DeepEval](https://github.com/confident-ai/deepeval) | ~4k+ | Pytest-like LLM unit testing | Generic — no agent harness awareness. Single-response level. |
| [Braintrust](https://www.braintrust.dev) | SaaS | Dataset upload, model comparison | Logging/scoring platform. No agent simulation capability. |
| [LangSmith](https://smith.langchain.com) | SaaS | Tracing, debugging, evaluation | LangChain ecosystem only. Cannot instrument Claude Code. |
| [Ragas](https://docs.ragas.io) | ~7k+ | RAG evaluation | RAG-specific, irrelevant to harness testing. |

### 2.2 Agent Testing Frameworks

| Tool | Stars | Focus | Gap for Harness Testing |
|------|-------|-------|------------------------|
| AutoGen Eval (Microsoft) | Part of ~40k | Multi-agent conversation evaluation | AutoGen-specific. Different execution model. |
| [AgentBench](https://github.com/THUDM/AgentBench) | ~2.5k | Academic benchmark for LLM-as-agent | Fixed task set, not extensible to custom configs. |
| [SWE-bench](https://github.com/princeton-nlp/SWE-bench) | ~3.5k | Coding agent capability benchmark | Tests agent capability, not configuration impact. |
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | ~2k | AI safety evaluation (UK Gov) | Most adaptable, but designed for safety, not config testing. |

### 2.3 Claude Code Specific

- **Anthropic's skill-creator evals (March 2026):** Built-in evals, benchmarks, and A/B testing using 4 sub-agents. Addresses skill quality testing but has gaps: no CI/CD integration, no cloud-scale evaluation, no cross-model comparison, no version-pinned results.
- **[MLflow skill evaluation](https://mlflow.org/blog/evaluating-skills-mlflow):** Runs Claude Code headlessly with trace-based judges. Sophisticated but requires significant setup. Initial pass rates typically 40–60%.
- **[caliber-ai](https://github.com/caliber-ai-org/ai-setup):** Provides `caliber score` to evaluate config quality without LLM calls, purely by cross-referencing config files against project filesystem.
- **Custom eval scripts (community):** Developers building two-tier eval systems (e.g., promptfoo for quality + custom Python for trigger precision) because no single tool handles both.

### 2.4 Gap Analysis

| Capability | Covered by Existing Tools? |
|---|---|
| Test individual prompt quality | Yes (promptfoo, DeepEval) |
| Test RAG pipeline quality | Yes (Ragas) |
| Test LangChain agent traces | Yes (LangSmith) |
| Benchmark coding agent capability | Yes (SWE-bench) |
| **Test CLAUDE.md rule compliance** | **No** |
| **Test skill loading/activation behavior** | **No** |
| **Test subagent delegation** | **No** |
| **Test hook configurations** | **No** |
| **A/B compare harness configurations** | **No** |
| **Regression test harness changes** | **No** |
| **Validate harness file syntax/structure** | **No** |
| **Measure harness config impact on task performance** | **No** |

---

## 3. Current Developer Workarounds

Ranked by prevalence:

1. **Manual testing through conversation:** Dominant approach. Users prompt the agent, observe whether it follows rules, correct it, repeat. One user estimated 50% of their token spend goes to this supervision loop.

2. **Brute-force CLAUDE.md iteration:** Increasingly verbose instructions (some exceeding 10KB), ALL-CAPS emphasis, repeated rules. Works unreliably. When CLAUDE.md exceeds ~300 lines, compliance degrades further.

3. **Hooks as deterministic enforcement:** Moving critical rules into hooks (PreToolUse, PostToolUse) that run scripts deterministically. Addresses enforcement but not testing.

4. **Ad-hoc audit scripts:** Scanning for broken references, orphan files, and duplicate definitions. Catches structural problems but not behavioral ones.

5. **BQ (Behavior Quality) Testing:** [Framework by Kent Chen](https://kentchendev.medium.com/working-with-claude-code-testing-ai-agent-behavior-a-practical-guide-to-bq-testing-601dbbdd53cd) that tests agent actions rather than outputs, using assertions + labels + LLM judge layers.

---

## 4. Market Timing

### Evidence That Timing Is Right

- **"Harness engineering" emerged as a named discipline in 2026.** Covered by [Martin Fowler](https://martinfowler.com/articles/harness-engineering.html), [OpenAI](https://openai.com/index/harness-engineering/), [LangChain](https://blog.langchain.com/improving-deep-agents-with-harness-engineering/), and has an [awesome-harness-engineering](https://github.com/walkinglabs/awesome-harness-engineering) GitHub repo.
- **"2025 Was Agents. 2026 Is Agent Harnesses."** — [Aakash Gupta on Medium](https://aakashgupta.medium.com/2025-was-agents-2026-is-agent-harnesses-heres-why-that-changes-everything-073e9877655e)
- **[HumanLayer](https://www.humanlayer.dev/blog/skill-issue-harness-engineering-for-coding-agents):** "It's not a model problem. It's a configuration problem."
- **LangChain demonstrated** that changing only the harness (same model) improved benchmark scores from outside Top 30 to Top 5.
- **Stripe** runs 1,000+ merged PRs/week from agents — harness quality at this scale is critical.
- **[testRigor](https://testrigor.com/blog/why-devops-needs-a-promptops-layer/)** argues prompts should be treated as operational assets — governed, versioned, tested, and monitored — like infrastructure-as-code.

### Growth Trajectory

The addressable audience is expanding rapidly but is currently modest. Most developers use Claude Code at ~30% capacity (basic chat-based code generation with default settings). The subset building multi-component harnesses is growing but still a minority. As adoption deepens, the pain scales linearly.

---

## 5. Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|:---:|:---:|------------|
| **Anthropic builds this themselves** | High | Critical | Ship fast, focus on gaps Anthropic's built-in evals don't cover (holistic harness testing, CI/CD integration, cross-model comparison). Build community moat. |
| **Promptfoo/OpenAI expands into agent eval** | Medium | High | Differentiate on Claude Code-native understanding vs. generic prompt eval. |
| **Audience is still niche** | Medium | Medium | Start with the power users who feel the pain most. Grow with the market. |
| **Non-determinism makes testing expensive** | Medium | Medium | Offer tiered testing: structural validation (zero tokens) → behavioral dry-runs (low cost) → full statistical eval (pay-per-run). |
| **Fast-moving target** | Medium | Low | Design for extensibility. The harness primitives (skills, rules, subagents) are stable even as models change. |

---

## 6. Conclusions

### The Problem Is Real

- Developers actively complain about inability to test harness configurations.
- 73% of community skills are broken. Skills fail to activate 23% of the time.
- 29.5% of teams do zero evaluation. Most rely on "vibes."
- The pain is documented across GitHub, Hacker News, Reddit, blog posts, and industry surveys.

### The Gap Is Genuine

- Existing eval tools test the model, not the configuration.
- No tool understands Claude Code's harness primitives as an integrated system.
- The gap is structural (a new category), not incremental (a better version of existing tools).
- The closest analogy is infrastructure-as-code testing (like Terratest for Terraform).

### The Timing Is Favorable

- "Harness engineering" went from nonexistent to its own discipline in ~6 months.
- The market is growing but pre-competitive — no established player owns this space yet.
- Anthropic's own solution (skill-creator evals) validates the problem but is limited in scope.

### The Risks Are Manageable

- The biggest risk is Anthropic expanding their built-in evals to cover the full harness.
- Mitigation: ship fast, build community, focus on the integration layer that platform owners typically underinvest in.

### Highest-Value First Move

A **pre-flight validator** that catches broken configurations before tokens are spent — structural integrity checking, skill activation testing, CLAUDE.md conflict detection, and behavioral dry-runs. This delivers immediate value at zero or near-zero token cost, differentiating from eval tools that require expensive LLM calls.

---

## Sources

### GitHub Issues
- [#668 — CLAUDE.md not followed](https://github.com/anthropics/claude-code/issues/668)
- [#651 — Self-verification request](https://github.com/anthropics/claude-code/issues/651)
- [#15443 — Explicit instructions ignored](https://github.com/anthropics/claude-code/issues/15443)
- [#21119 — Training data overrides CLAUDE.md](https://github.com/anthropics/claude-code/issues/21119)
- [#28158 — Systematic instruction ignoring](https://github.com/anthropics/claude-code/issues/28158)
- [#41830 — Opus ignores rules and memory](https://github.com/anthropics/claude-code/issues/41830)
- [#22309 — CLAUDE.md disclaimer undermines directives](https://github.com/anthropics/claude-code/issues/22309)

### Hacker News
- [Agents.md isn't the problem. Your lack of Evals is](https://news.ycombinator.com/item?id=47145438)
- [How are people doing AI evals these days?](https://news.ycombinator.com/item?id=47319587)
- [AGENTS.md outperforms skills in our agent evals](https://news.ycombinator.com/item?id=46809708)
- [How are you testing AI agents before shipping?](https://news.ycombinator.com/item?id=47325105)
- [AI agents: Less capability, more reliability](https://news.ycombinator.com/item?id=43535653)
- [AI agent benchmarks are broken](https://news.ycombinator.com/item?id=44531697)

### Blog Posts & Articles
- [Martin Fowler — Harness Engineering](https://martinfowler.com/articles/harness-engineering.html)
- [Anthropic — Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [Stop Adding New Claude Skills — Fix the Broken Ones First](https://buildtolaunch.substack.com/p/claude-skills-not-working-fix)
- [Claude Skills Have Two Reliability Problems](https://medium.com/@marc.bara.iniesta/claude-skills-have-two-reliability-problems-not-one-299401842ca8)
- [2025 Was Agents. 2026 Is Agent Harnesses](https://aakashgupta.medium.com/2025-was-agents-2026-is-agent-harnesses-heres-why-that-changes-everything-073e9877655e)
- [HumanLayer — Skill Issue: Harness Engineering](https://www.humanlayer.dev/blog/skill-issue-harness-engineering-for-coding-agents)
- [Tessl — Anthropic Brings Evals to Skill Creator](https://tessl.io/blog/anthropic-brings-evals-to-skill-creator-heres-why-thats-a-big-deal)
- [testRigor — Why DevOps Needs a PromptOps Layer](https://testrigor.com/blog/why-devops-needs-a-promptops-layer/)
- [Harness Engineering — Louis Bouchard](https://www.louisbouchard.ai/harness-engineering/)
- [Harness Engineering Complete Guide — NxCode](https://www.nxcode.io/resources/news/harness-engineering-complete-guide-ai-agent-codex-2026)
- [BQ Testing Guide — Kent Chen](https://kentchendev.medium.com/working-with-claude-code-testing-ai-agent-behavior-a-practical-guide-to-bq-testing-601dbbdd53cd)
- [Testing Claude Code Skills with MLflow](https://mlflow.org/blog/evaluating-skills-mlflow)
- [Everything Claude Code — BigHatGroup](https://www.bighatgroup.com/blog/everything-claude-code-ai-agent-harness-guide/)

### Surveys & Research
- [LangChain State of Agent Engineering](https://www.langchain.com/state-of-agent-engineering)
- [Stack Overflow 2025 Developer Survey](https://survey.stackoverflow.co/2025/)

### Tools Referenced
- [Promptfoo](https://github.com/promptfoo/promptfoo)
- [DeepEval](https://github.com/confident-ai/deepeval)
- [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai)
- [caliber-ai](https://github.com/caliber-ai-org/ai-setup)
- [awesome-harness-engineering](https://github.com/walkinglabs/awesome-harness-engineering)
