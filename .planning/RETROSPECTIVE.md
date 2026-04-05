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

## Milestone: v2.0 — DSL v2 Static Phase

**Shipped:** 2026-04-05
**Phases:** 4 | **Plans:** 9 | **Tasks:** 22

### What Was Built
- DSL v2 JSON spec format with strict Pydantic validation (`extra="forbid"`) and Rich-themed error formatter with "did you mean?" suggestions
- Extension-based spec dispatcher — v1 YAML and v2 JSON coexist side-by-side via spec_loader
- Assertion-to-validator registry bridging 6 static assertions to v1 validators with `target` field filtering
- `harness-test run static` v2 path with per-assertion results; `harness-test schema` command for IDE integration
- Documentation system: docs/assertions.md + docs/schema.json + docs/schema.md + byte-for-byte drift test
- `harness-test generate` wizard: Agent SDK + 3-attempt validation retry + refine loop + $EDITOR escape + --dry-run + collision-safe writes
- 421 tests passing (up from 218). 12/12 v2.0 requirements satisfied. Audit PASSED with 0 blocking gaps.

### What Worked
- Docs-before-wizard ordering (Phase 5 → 6) — wizard loads docs/assertions.md verbatim as system prompt; single source of truth across humans and LLM
- PEP 562 lazy re-exports solved circular import between runner_v2.executor and models.test_spec_v2 cleanly
- `AskUserQuestion` + yolo mode let phases chain without blocking; granular auto-approvals at non-judgment gates
- Integration checker caught all 9 cross-phase wirings before audit — no surprises at milestone boundary
- v2 DSL shipped as peer to v1 (not replacement) — extension dispatch avoided migration tax
- Pydantic discriminated union pattern carried from v1 assertions to v2 StaticAssertion classes — familiar tooling

### What Was Inefficient
- CLI-level vs runner-level KeyboardInterrupt exit-code divergence (2 vs 1) — narrow edge case but caught only at UAT
- `pythonpath = ["src"]` missing from pyproject.toml `[tool.pytest.ini_options]` meant `PYTHONPATH=src` needed manually for `uv run pytest` — dev ergonomics gap
- Stale `docs/schema 2.json` artifact accumulated from earlier experiments (untracked duplicate, safe to delete)
- Phase 6 needed live-API UAT separately from automated tests — human verification queue adds latency

### Patterns Established
- **Extension-based dispatch** for multi-format spec loading (`.yaml`/`.yml` → v1, `.json` → v2) with per-parser wrong-extension guards
- **Registry at base of import graph** (stdlib-only) — breaks circular deps cleanly when models reference registry constants
- **Verbatim docs as LLM context** — structure smoke test protects the consumption contract from silent regression
- **Byte-for-byte drift test** for committed schema artifacts vs generated output (single source of truth enforcement)
- **Agent SDK `query()` over `ClaudeSDKClient`** — sidesteps known session leak bugs
- **3-attempt validation-retry loop** with Pydantic errors fed back to agent — recovers from LLM field-name drift
- **Dry-run short-circuits interactive loops** — non-interactive semantics require immediate stdout emit

### Key Lessons
1. Order documentation phases *before* LLM-consumer phases — documentation doubles as system prompt, eliminating sync costs
2. Lazy re-exports (PEP 562) are a legitimate architectural tool for breaking circular imports without refactoring
3. Commit generated artifacts (schema.json) only if paired with a byte-for-byte drift test — otherwise they rot silently
4. When SDK has known bugs, pick the stateless API (`query()`) over the stateful one — session hygiene bugs compound
5. Integration checker + cross-phase wiring audit catches more than unit tests ever will at milestone scale

### Cost Observations
- Model mix: opus (quality profile) for planning + verification, sonnet for parallel research/wiring exploration
- Sessions: ~9 plans across ~6 sessions over 2 days
- Notable: audit passed first pass — preparation (integration checker, verifier per phase) paid off

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Phases | Plans | Key Change |
|-----------|--------|-------|------------|
| v1.0 | 2 | 7 | First milestone — established scanner/validator pattern and coarse planning |
| v2.0 | 4 | 9 | Added documentation-as-LLM-context pattern, integration checker, phase audit gate |

### Cumulative Quality

| Milestone | Tests | Requirements | Tech Debt Items |
|-----------|-------|-------------|-----------------|
| v1.0 | 218 | 32/32 | 5 (all Info/Low) |
| v2.0 | 421 | 12/12 | 5 (all Info, non-blocking) |

### Top Lessons (Verified Across Milestones)

1. Populate all SUMMARY metadata fields immediately — retroactive filling wastes audit time
2. Include UX concerns (streaming, progress) in initial plans, not gap closures
3. Order documentation phases before LLM-consumer phases — docs double as system prompt context
4. Integration checker + per-phase verifier catches wiring gaps that unit tests miss
