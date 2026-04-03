# Harness Test

## What This Is

A CLI + TUI testing framework for Claude Code harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md). Product builders write test plans, execute harness components programmatically, and get structured reports on coverage, cost, and performance. Three testing layers — static validation (zero tokens), behavioral testing (per-test cost), and statistical evaluation (multi-run) — give progressive confidence at progressive cost.

## Core Value

Product builders can test their Claude Code harness the same way developers test code: run a command, get a report, know what works and what doesn't. Simplicity is the entire value proposition — if testing with this tool feels harder than testing manually, the product fails.

## Requirements

### Validated

- [x] Test spec format: YAML-based test definitions with setup/teardown, per-layer assertion types — Validated in Phase 02
- [x] Layer 2 — Behavioral testing: execute harness via Agent SDK (primary) or CLI headless (fallback) with deterministic assertions — Validated in Phase 02
- [x] Test runner engine: orchestrate execution across layers, stream real-time progress — Validated in Phase 02
- [x] Report dashboard: coverage, tokens, performance metrics, trends, comparison between runs — Validated in Phase 02 (CLI report command)

### Active

- [ ] Init wizard: detect Claude connectivity (subscription or API key), scan project for harness components, create config
- [ ] Harness scanner: discover and parse CLAUDE.md, skills, hooks, subagents, AGENTS.md, memory files
- [ ] Layer 1 — Static validation: syntax, structure, references, conflicts, duplicates (zero tokens, 100% deterministic)
- [ ] Layer 3 — Statistical evaluation: N-run execution with pass rates, LLM-as-judge semantic assertions, confidence intervals
- [ ] Test generation wizard: static analysis + Claude-powered test path proposals via TUI
- [ ] TUI interface: Textual-based terminal UI with screens for init, explorer, test plan, runner, report, detail

### Out of Scope

- CI/CD integration — post-MVP, focus on interactive use first
- Watch mode — file-change re-runs deferred
- Cross-model comparison — same tests against different models deferred
- Version tracking across git commits — deferred
- Community test library — requires user base first
- General-purpose AI testing — we test harness, not prompts or RAG
- Mobile or web UI — terminal-first

## Context

- **Market timing:** "Harness engineering" emerged as a named discipline in 2026. No dedicated tool exists for holistic harness testing. Closest tools (promptfoo, DeepEval) test prompts, not agent configurations.
- **Pain evidence:** 73% of community skills score below 60/100. 29.5% of organizations do zero agent evaluation. Developers spend ~50% of token budgets manually verifying rule compliance. ETH Zurich found developer-written context files improve performance by only 4%.
- **Competitive gap:** No existing tool tests CLAUDE.md rule compliance, skill activation behavior, subagent delegation, hook configurations, or provides A/B harness comparison.
- **Stack:** Python 3.12+, Typer (CLI), Textual 3.x (TUI), Claude Agent SDK (primary executor), CLI headless fallback, YAML test specs, Pydantic 2.x validation.
- **Architecture:** Three-layer testing (static → behavioral → statistical), two executors (Agent SDK primary, CLI headless fallback), scanner/validator/generator/runner/reporter pipeline.

## Constraints

- **Tech stack**: Python 3.12+ with Typer + Textual + Anthropic SDK — chosen for native SDK support and TUI ecosystem
- **Auth**: Must support both Claude Code subscription (Pro/Max) and API key
- **Determinism**: Maximize deterministic execution; AI dependency only where unavoidable (test generation, semantic assertions)
- **Solo developer**: One person building everything — scope must stay razor-focused
- **Simplicity**: If the testing experience isn't dramatically simpler than manual testing, the tool has no reason to exist

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Agent SDK as primary executor | Loads harness natively via `setting_sources`, ~95% fidelity, full programmatic control | — Pending |
| CLI headless as fallback | 100% fidelity for AGENTS.md and memory-dependent tests | — Pending |
| Three testing layers | Progressive cost/fidelity trade-off; users choose what they need | — Pending |
| YAML test spec format | Human-readable, easy to generate, familiar to devs | — Pending |
| Textual for TUI | Mature Python TUI framework, async-first, rich widget library | — Pending |
| Hybrid test generation | Static analysis extracts structure; Claude proposes intelligent test paths | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-03 after Phase 02 completion — behavioral testing and reporting validated*
