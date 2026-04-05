# Harness Test

## What This Is

A CLI testing framework for Claude Code harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md). Users install, scan their project, run zero-token static validation and behavioral tests via Agent SDK, and get structured reports with pass/fail results, assertion details, and token costs. Two testing layers shipped in v1.0 — static validation (zero tokens, 100% deterministic) and behavioral testing (per-test cost, Agent SDK executor).

## Core Value

Product builders can test their Claude Code harness the same way developers test code: run a command, get a report, know what works and what doesn't. Simplicity is the entire value proposition — if testing with this tool feels harder than testing manually, the product fails.

## Current Milestone: v2.0 DSL v2 — Static Phase

**Goal:** Nova DSL de testes em JSON com validação rigorosa, assertions declarativas para fase static, e wizard de geração assistida por Claude Agent SDK.

**Target features:**
- DSL v2 JSON spec parser com `phase: "static"` e assertions declarativas
- Validação tight do JSON (schema rigoroso, rejeição de campos desconhecidos)
- Migração dos validators v1 para funcionar sob a nova DSL JSON
- `harness-test generate <harness-file>` — wizard assistido por Claude Agent SDK
- Documentação completa (guia, referência, exemplos, docs para o agente)

## Requirements

### Validated

- ✓ Init wizard: detect Claude connectivity, scan project for harness components, create config — v1.0
- ✓ Harness scanner: discover and parse CLAUDE.md, skills, hooks, subagents, AGENTS.md, memory files — v1.0
- ✓ Layer 1 — Static validation: syntax, structure, references, conflicts, duplicates (zero tokens) — v1.0
- ✓ Test spec format: YAML-based test definitions with setup/teardown, per-layer assertion types — v1.0
- ✓ Layer 2 — Behavioral testing: execute harness via Agent SDK with deterministic assertions — v1.0
- ✓ Test runner engine: orchestrate execution across layers, stream real-time progress — v1.0
- ✓ Report dashboard: coverage, tokens, cost metrics per component and per run — v1.0
- ✓ DSL v2 JSON spec parser: formato `version: "2.0"`, campo `phase: "static"`, assertions declarativas — Phase 3
- ✓ Validação tight do JSON: schema rigoroso com mensagens de erro claras, rejeição de campos desconhecidos com "did you mean?" — Phase 3
- ✓ Migração dos validators v1 para funcionar sob a nova DSL JSON (assertion registry + `run static` dispatch + `schema` command) — Phase 4
- ✓ Documentação completa — assertion reference (docs/assertions.md), schema docs (docs/schema.json + docs/schema.md + drift test), README doc link — Phase 5
- ✓ `harness-test generate <harness-file>` — wizard assistido por Claude Agent SDK com refine loop, $EDITOR escape, --dry-run, collision handling — Phase 6

### Active
_(none — all v2.0 milestone requirements validated)_

### Out of Scope

- CI/CD integration — post-MVP, focus on interactive use first; exit codes and JSON output enable compatibility
- Watch mode — file-change re-runs deferred; token-expensive auto-reruns
- Cross-model comparison — harness is Claude Code-specific; other models don't load CLAUDE.md
- Version tracking across git commits — requires historical storage and diffing
- Community test library — requires user base first; ship with examples instead
- General-purpose AI testing — we test harness, not prompts or RAG
- Mobile or web UI — terminal-first
- Cloud dashboard / SaaS — 10x scope expansion; solo developer cannot sustain
- Red teaming / security scanning — separate discipline; dilutes harness testing focus
- HTML report export — terminal + JSON sufficient for v1

## Context

Shipped v1.0 with 6,291 LOC Python across 2 phases, 7 plans, 14 tasks in 1 day.
Tech stack: Python 3.12+, Typer (CLI), Rich (output), Pydantic 2.x (models), ruamel.yaml (specs), Claude Agent SDK (executor).
218 tests passing. 32/32 v1 requirements satisfied. All 4 E2E flows verified.
No dedicated harness testing tool exists in the market — closest tools (promptfoo, DeepEval) test prompts, not agent configurations.

## Constraints

- **Tech stack**: Python 3.12+ with Typer + Anthropic SDK — chosen for native SDK support
- **Auth**: Must support both Claude Code subscription (Pro/Max) and API key
- **Determinism**: Maximize deterministic execution; AI dependency only where unavoidable (test generation, semantic assertions)
- **Solo developer**: One person building everything — scope must stay razor-focused
- **Simplicity**: If the testing experience isn't dramatically simpler than manual testing, the tool has no reason to exist

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Agent SDK as primary executor | Loads harness natively via `setting_sources`, ~95% fidelity, full programmatic control | ✓ Good — works reliably for all v1 behavioral tests |
| Three testing layers | Progressive cost/fidelity trade-off; users choose what they need | ✓ Good — static + behavioral shipped; statistical deferred to v2 |
| YAML test spec format | Human-readable, easy to generate, familiar to devs | ✓ Good — clean Pydantic validation with helpful error messages |
| Pydantic discriminated unions | Type-safe component and assertion handling across modules | ✓ Good — consistent pattern across Phase 1 and Phase 2 |
| Rich Live for streaming | Real-time progress display during behavioral test execution | ✓ Good — required 02-04 gap closure for proper wiring |
| raw print() for JSON output | Avoid Rich console formatting corrupting parsable JSON | ✓ Good — JSON output remains clean for downstream consumption |
| Textual for TUI | Mature Python TUI framework, async-first, rich widget library | — Pending (v2) |
| CLI headless as fallback | 100% fidelity for AGENTS.md and memory-dependent tests | — Pending (v2) |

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
*Last updated: 2026-04-05 after Phase 6 completion (generate wizard — Agent SDK with refine loop + --dry-run)*
