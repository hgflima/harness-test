# Harness Test

## What This Is

A CLI testing framework for Claude Code harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md). Users install, scan their project, run zero-token static validation via two coexisting DSLs (v1 YAML + v2 JSON), behavioral tests via Agent SDK, and get structured reports with pass/fail results, assertion details, and token costs. v2.0 added a strict-validation JSON spec format with declarative assertions for the static phase, a `harness-test schema` command for IDE support, complete assertion documentation, and a `harness-test generate` wizard that uses the Agent SDK to author valid specs from any harness file.

## Core Value

Product builders can test their Claude Code harness the same way developers test code: run a command, get a report, know what works and what doesn't. Simplicity is the entire value proposition — if testing with this tool feels harder than testing manually, the product fails.

## Requirements

### Validated

- ✓ Init wizard: detect Claude connectivity, scan project for harness components, create config — v1.0
- ✓ Harness scanner: discover and parse CLAUDE.md, skills, hooks, subagents, AGENTS.md, memory files — v1.0
- ✓ Layer 1 — Static validation: syntax, structure, references, conflicts, duplicates (zero tokens) — v1.0
- ✓ Test spec format: YAML-based test definitions with setup/teardown, per-layer assertion types — v1.0
- ✓ Layer 2 — Behavioral testing: execute harness via Agent SDK with deterministic assertions — v1.0
- ✓ Test runner engine: orchestrate execution across layers, stream real-time progress — v1.0
- ✓ Report dashboard: coverage, tokens, cost metrics per component and per run — v1.0
- ✓ DSL v2 JSON spec format with `version: "2.0"`, `phase: "static"`, declarative assertions and strict `extra="forbid"` Pydantic validation — v2.0 (DSL-01)
- ✓ Validation errors display field path, expected type, received value, and "did you mean?" edit-distance suggestions — v2.0 (VAL-01, VAL-02, VAL-03)
- ✓ Assertion-to-validator registry bridging 6 static assertions to v1 validators with `target` field filtering — v2.0 (BRG-01, BRG-02)
- ✓ `harness-test run static` dispatches v2 JSON specs through runner_v2 with per-assertion pass/fail results — v2.0 (CLI-01)
- ✓ `harness-test schema` exports TestSpecV2 JSON Schema to stdout for IDE support — v2.0 (CLI-02)
- ✓ Documentation system: docs/assertions.md per-assertion reference + docs/schema.json + docs/schema.md + byte-for-byte drift test — v2.0 (DOC-01, DOC-02)
- ✓ `harness-test generate <harness-file>` wizard — Agent SDK spec generation with refine loop, $EDITOR escape, --dry-run, collision-safe write — v2.0 (WIZ-01, WIZ-02)

### Active

_(none — all v2.0 milestone requirements validated; next milestone requirements to be defined via `/gsd:new-milestone`)_

### Out of Scope

- Automatic v1→v2 migration — formats coexist by design; semantics differ between v1 layers and v2 phases
- YAML support for v2 DSL — JSON-only; strictness is a feature, not a bug
- GUI test builder — `harness-test generate` wizard substitutes; scope creep
- Runtime assertion plugins — existing validators cover 95% of static validation needs
- Inline comments in JSON — `description` fields serve the same purpose
- Natural language assertions — static phase is deterministic; LLM-judge comes with compliance phase
- Cross-phase assertion dependencies — phases run independently; users control order via CLI
- CI/CD integration — post-MVP, focus on interactive use first; exit codes and JSON output enable compatibility
- Watch mode — file-change re-runs deferred; token-expensive auto-reruns
- Cross-model comparison — harness is Claude Code-specific; other models don't load CLAUDE.md
- Version tracking across git commits — requires historical storage and diffing
- Community test library — requires user base first; ship with examples instead
- General-purpose AI testing — we test harness, not prompts or RAG
- Mobile or web UI — terminal-first
- Cloud dashboard / SaaS — 10x scope expansion; solo developer cannot sustain
- Red teaming / security scanning — separate discipline; dilutes harness testing focus
- HTML report export — terminal + JSON sufficient

## Context

Shipped v2.0 with ~11,772 Python LOC (src: 5,080 + tests: 6,692) and 570 LOC of documentation, built across 4 phases, 9 plans, ~20 tasks in 2 days.
Tech stack: Python 3.12+, Typer (CLI), Rich (output), Pydantic 2.x with discriminated unions (models), ruamel.yaml (v1 specs), Claude Agent SDK (behavioral executor + wizard).
421 tests passing (up from 218 at v1.0). 12/12 v2.0 requirements satisfied + 32/32 v1.0. All 9 cross-phase wirings confirmed, 5/5 E2E flows complete, milestone audit PASSED with no blocking gaps.
The v2 DSL ships as a peer to v1 YAML (not a replacement) — both coexist via extension-based dispatcher in spec_loader. No dedicated harness testing tool exists in the market — closest tools (promptfoo, DeepEval) test prompts, not agent configurations.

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
| Three testing layers | Progressive cost/fidelity trade-off; users choose what they need | ✓ Good — static + behavioral shipped v1; compliance/statistical deferred |
| YAML v1 + JSON v2 coexistence | Formats serve different needs (procedural vs declarative); extension-based dispatch | ✓ Good — both load side-by-side via spec_loader |
| Pydantic discriminated unions | Type-safe component and assertion handling across modules | ✓ Good — pattern carried from v1 components to v2 assertions |
| Pydantic `extra="forbid"` on v2 models | Strictness is a feature — rejects typos immediately | ✓ Good — paired with difflib "did you mean?" suggestions for recovery |
| Rich Live for streaming | Real-time progress display during behavioral test execution | ✓ Good — required 02-04 gap closure for proper wiring |
| raw print() for JSON output | Avoid Rich console formatting corrupting parsable JSON | ✓ Good — convention held through v2 schema command |
| Docs before wizard (Phase 5 → 6) | Documentation doubles as wizard system-prompt context | ✓ Good — verbatim loader means wizard sees exactly what humans see |
| Byte-for-byte drift test for schema | Committed docs/schema.json must match TestSpecV2.model_json_schema() | ✓ Good — CI-enforced single source of truth |
| PEP 562 lazy re-exports for v2 | Breaks circular import between runner_v2.executor and models.test_spec_v2 | ✓ Good — registry stays at base of import graph |
| Agent SDK `query()` over `ClaudeSDKClient` | Sidesteps open SDK bugs (#560 session leaks, #603 rate limits) | ✓ Good — wizard runs without session hygiene issues |
| Wizard OMITS `setting_sources` | Uses Claude as JSON-writer, not harness runner | ✓ Good — clean separation from behavioral executor |
| 3-attempt validation-retry loop | Pydantic errors fed back to agent as feedback | ✓ Good — recovers from LLM field-name drift |
| Dry-run short-circuits refine loop | Non-interactive semantics require immediate stdout emit | ✓ Good — scriptable generate path |
| Textual for TUI | Mature Python TUI framework, async-first, rich widget library | — Pending (future milestone) |
| CLI headless as fallback | 100% fidelity for AGENTS.md and memory-dependent tests | — Pending (future milestone) |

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
*Last updated: 2026-04-05 after v2.0 milestone (DSL v2 — Static Phase)*
