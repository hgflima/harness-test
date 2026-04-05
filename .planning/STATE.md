---
gsd_state_version: 1.0
milestone: v2.0
milestone_name: DSL v2 — Static Phase
current_plan: 2
status: verifying
stopped_at: Completed 06-02-PLAN.md
last_updated: "2026-04-05T17:30:10.272Z"
last_activity: 2026-04-05
progress:
  total_phases: 4
  completed_phases: 3
  total_plans: 7
  completed_plans: 9
  percent: 89
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-04)

**Core value:** Product builders can test their Claude Code harness the same way developers test code: run a command, get a report, know what works and what doesn't.
**Current focus:** Phase 05 — documentation

## Current Position

Phase: 06 (generate-wizard) — EXECUTING
Current Plan: 2
Total Plans in Phase: 2
Status: Phase complete — ready for verification
Last activity: 2026-04-05

Progress: [███████████████░░░░░] 8/9 plans (89%)

## Performance Metrics

**Velocity:**

- Total plans completed: 8 (7 from v1.0 + 1 from v2.0 Phase 6)
- Average duration: ~4min
- Total execution time: ~44 min

| Phase | Plan | Duration | Tasks | Files |
|-------|------|----------|-------|-------|
| 06 | 01 | ~15min | 2 | 12 |
| Phase 06-generate-wizard P02 | 6 min | 3 tasks | 10 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
See milestone archive at .planning/milestones/v1.0-ROADMAP.md for full v1.0 decision history.

- v2.0 roadmap: 4 phases (coarse granularity), research's 7 phases compressed to 4 by merging models+spec-loading and bridge+CLI
- v2.0 roadmap: docs phase before wizard phase so documentation serves as wizard system prompt context
- [Phase 03]: soft_wrap=True on Rich Console keeps long file paths on one logical line (error formatter)
- [Phase 03]: Re-exported DISCRIMINATOR_TAGS and STATIC_ASSERTION_BY_TAG from harness_test.models so models + error formatter share a single source of truth
- [Phase 03]: Tests assert on specific Pydantic error type codes (extra_forbidden, literal_error, missing) rather than generic ValidationError so strict-validation regressions cannot hide
- [Phase 03]: Case-insensitive extension matching in load_test_spec (suffix.lower()) prevents .JSON vs .json silent misrouting
- [Phase 03]: D-06/D-07 wrong-extension guards stay co-located with each format parser (not centralized in dispatcher) to avoid double-parsing
- [Phase 03]: load_all_specs returns flat list[TestSuite | TestSpecV2] (mixed types) — callers isinstance-filter; matches existing CLI branch pattern
- [Phase 04]: Plan 04-01: Registry is stdlib-only (dataclasses) at base of import graph to avoid circular deps with test_spec_v2.py
- [Phase 04]: Plan 04-01: Option-B registry drops never-emitted class-level rule_ids; maps parse-error rules to assertions they block for fail-loud semantics
- [Phase 04]: Plan 04-01: Pydantic field_validator uses cls.model_fields['type'].default to look up discriminator tag for registry lookup
- [Phase 04]: Plan 04-02: Used PEP 562 __getattr__ lazy re-exports in runner_v2/__init__.py and models/__init__.py to break circular import between runner_v2.executor and models.test_spec_v2
- [Phase 04]: Plan 04-02: run_static_spec is sync (D-06) — static validation is CPU-bound, uses time.monotonic for duration
- [Phase 04]: Plan 04-02: FAIL finding details render AFTER table body as free-form indented lines to preserve table column alignment
- [Phase 04-static-execution-bridge-cli]: Plan 04-03: schema command uses bare print() not console.print() per CLAUDE.md convention (JSON pipe-safety)
- [Phase 04-static-execution-bridge-cli]: Plan 04-03: discover_test_specs + load_test_spec loop (not load_all_specs) preserves file paths for StaticRunResult.spec_file (Pitfall 4 workaround)
- [Phase 04-static-execution-bridge-cli]: Plan 04-03: run static --json now wraps {legacy, static_specs} per D-19 (breaking contract change vs v1)
- [Phase 05-documentation]: Plan 05-01: Alphabetical rule_id ordering within Fails-when bullets keeps doc diffs deterministic
- [Phase 05-documentation]: Plan 05-01: HTML comment dividers (<!-- divider -->) over horizontal rules between assertion sections — invisible in render, clean in source
- [Phase 05-documentation]: Plan 05-01: Structure-as-contract — docs/assertions.md structure enforced via parametrized pytest smoke test importing DISCRIMINATOR_TAGS so Phase 6 wizard consumption cannot silently regress
- [Phase 05-documentation]: Plan 05-02: docs/schema.json committed as derived artifact from TestSpecV2.model_json_schema(mode='validation') with byte-for-byte drift test enforcement via tests/test_schema_drift.py
- [Phase 05-documentation]: Plan 05-02: Drift test reproduces cli.py schema command byte-for-byte without importing from cli.py to avoid Typer init overhead at test collection
- [Phase 06-generate-wizard]: Plan 06-01: resolve_component() reuses scan_project() — no scanner duplication, path matching via .resolve() on BOTH sides (Pitfall 4)
- [Phase 06-generate-wizard]: Plan 06-01: call_agent_for_draft OMITS setting_sources — wizard uses Claude as JSON-writer, not harness runner
- [Phase 06-generate-wizard]: Plan 06-01: isinstance(block, TextBlock) preferred over hasattr(block, 'text') for pyright-clean SDK block narrowing
- [Phase 06-generate-wizard]: Plan 06-01: Agent emits {summary, spec} wrapping; validator extracts spec before TestSpecV2.model_validate_json
- [Phase 06-generate-wizard]: Plan 06-01: validate_or_retry accepts injected call_agent callable — enables testing without SDK mocking bleed-through
- [Phase 06-generate-wizard]: Dry-run short-circuits refine loop — emits JSON immediately after first successful agent call, skipping the interactive menu (aligns with non-interactive dry-run semantics)
- [Phase 06-generate-wizard]: All TestSpecV2 JSON serialization uses model_dump(by_alias=True) + json.dumps(indent=2) — the canonical path used 4 places (Pitfall 1 round-trip safety)
- [Phase 06-generate-wizard]: typer.testing.CliRunner() without kwargs for test compatibility — this project's typer version does not accept mix_stderr
- [Phase 06-generate-wizard]: _SPECIAL_STEMS dict at module level provides extensible CLAUDE/AGENTS basename → snake_case mapping for output path derivation
- [Phase 06-generate-wizard]: _VALID_COMPONENT_TYPES frozenset mirrors HarnessComponent discriminated union — closed vocabulary check in ask_target_types

### Pending Todos

None.

### Blockers/Concerns

- Agent SDK open bugs (#560 session leaks, #603 rate limit crashes) — affects Phase 6 wizard, mitigated by using `query()` not `ClaudeSDKClient`
- Exact `rule_id` strings in validators must be audited during Phase 4 planning — mismatch causes silent false passes

## Session Continuity

Last session: 2026-04-05T17:30:10.270Z
Stopped at: Completed 06-02-PLAN.md
Resume file: None
