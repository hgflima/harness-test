# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — MVP

**Shipped:** 2026-04-04
**Phases:** 2 | **Plans:** 7 | **Tasks:** 14

### What Was Built
- Zero-token static validation: 6 scanners + 5 validators covering all harness component types
- Behavioral testing via Agent SDK: 6-type assertion evaluator with deterministic pass/fail
- Full CLI: `init` (auto-discovery + auth detection), `run` (static + behavioral with streaming), `report` (Rich tables + JSON)
- YAML test spec format with Pydantic validation and clear error messages
- 218 tests passing, 32/32 requirements satisfied

### What Worked
- Two-phase structure with clear scope boundaries — Phase 1 delivered standalone value before Phase 2 was built
- Pydantic discriminated union pattern carried consistently from components to assertions to specs
- Coarse granularity planning (2-3 tasks per plan) kept plans focused and execution fast
- Gap closure plan (02-04) caught the streaming wiring issue before milestone completion
- Milestone audit identified only minor tech debt (SUMMARY frontmatter gaps, unused imports)

### What Was Inefficient
- SUMMARY frontmatter `requirements-completed` field was not populated in 4 of 7 plans — caught only at audit
- Phase 2 verification initially found a gap (BEHV-05 streaming) requiring an additional plan (02-04)
- Two unused imports survived to audit (ruff F401) — lint should have caught earlier

### Patterns Established
- Scanner/validator paired pattern: each harness type gets a matched scanner + validator
- `print()` for JSON, `console.print()` for Rich — avoids formatting corruption
- `asyncio.run()` bridge for async SDK calls in synchronous CLI context
- `live.console.print()` inside Rich Live blocks to prevent display corruption

### Key Lessons
1. Populate SUMMARY frontmatter fields immediately after plan execution, not retroactively — audit catches gaps but it's wasted verification effort
2. Streaming/progress display wiring should be part of the initial plan, not a gap closure — it's a core UX concern
3. Lint before verification, not after — catches trivial issues (unused imports) before they waste audit time

### Cost Observations
- Model mix: primarily opus (quality profile), sonnet for parallel research/exploration agents
- Sessions: ~7 plans across ~4 sessions
- Notable: entire v1.0 shipped in a single day — coarse granularity and yolo mode enabled rapid execution

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Phases | Plans | Key Change |
|-----------|--------|-------|------------|
| v1.0 | 2 | 7 | First milestone — established scanner/validator pattern and coarse planning |

### Cumulative Quality

| Milestone | Tests | Requirements | Tech Debt Items |
|-----------|-------|-------------|-----------------|
| v1.0 | 218 | 32/32 | 5 (all Info/Low) |

### Top Lessons (Verified Across Milestones)

1. Populate all SUMMARY metadata fields immediately — retroactive filling wastes audit time
2. Include UX concerns (streaming, progress) in initial plans, not gap closures
