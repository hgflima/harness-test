# Phase 2: Behavioral Testing and Reporting - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions captured in CONTEXT.md -- this log preserves the alternatives considered.

**Date:** 2026-04-03
**Phase:** 02-behavioral-testing-and-reporting
**Areas discussed:** Test spec organization, SDK execution model, Result persistence, Streaming progress, Report design
**Mode:** auto (all decisions auto-selected with recommended defaults)

---

## Test Spec Organization

| Option | Description | Selected |
|--------|-------------|----------|
| One file per component | Each harness component gets its own test spec file | ✓ |
| One file per suite | Group tests by concern, not component | |
| Single file | All tests in one file | |

**User's choice:** [auto] One file per component (recommended default)
**Notes:** Matches the mental model of "testing this component" and keeps files manageable.

| Option | Description | Selected |
|--------|-------------|----------|
| .harness-test/tests/ | Dedicated test directory inside config | ✓ |
| tests/harness/ | Inside project test directory | |

**User's choice:** [auto] .harness-test/tests/ (recommended default)
**Notes:** Co-located with config, clear ownership.

| Option | Description | Selected |
|--------|-------------|----------|
| Architecture doc format | Follow .harn/docs/architecture.md spec exactly | ✓ |
| Simplified format | Minimal YAML with fewer options | |

**User's choice:** [auto] Architecture doc format (recommended default)
**Notes:** Already well-designed with version, harness, config, tests array structure.

| Option | Description | Selected |
|--------|-------------|----------|
| Discriminated union on type | Same pattern as HarnessComponent | ✓ |
| String-based dispatch | Simple string matching | |

**User's choice:** [auto] Discriminated union on type (recommended default)
**Notes:** Consistency with Phase 1 patterns, Pydantic validation for free.

---

## SDK Execution Model

| Option | Description | Selected |
|--------|-------------|----------|
| One session per test | Fresh query() per test case | ✓ |
| Session reuse per suite | Share session across test suite | |

**User's choice:** [auto] One session per test (recommended default)
**Notes:** Guarantees isolation per BEHV-03.

| Option | Description | Selected |
|--------|-------------|----------|
| setting_sources=["project"] | Load CLAUDE.md, skills, hooks | ✓ |
| Full sources | Include user and local | |
| No sources | Isolated execution | |

**User's choice:** [auto] setting_sources=["project"] (recommended default)
**Notes:** Matches typical Claude Code behavior for the project under test.

| Option | Description | Selected |
|--------|-------------|----------|
| Defensive handling | Timeouts + retry + log warnings | ✓ |
| Fail fast | No retries, strict error propagation | |

**User's choice:** [auto] Defensive handling (recommended default)
**Notes:** Known SDK bugs (#560, #603, #337) require mitigation.

| Option | Description | Selected |
|--------|-------------|----------|
| Sequential | One test at a time, predictable | ✓ |
| Parallel | Concurrent execution for speed | |

**User's choice:** [auto] Sequential (recommended default)
**Notes:** Predictable behavior and clearer output for v1. Parallel deferred.

---

## Result Persistence

| Option | Description | Selected |
|--------|-------------|----------|
| .harness-test/results/ with timestamps | Timestamped JSON + latest.json | ✓ |
| In-memory only | No persistence, re-run always | |
| SQLite database | Structured storage | |

**User's choice:** [auto] .harness-test/results/ with timestamps (recommended default)
**Notes:** Simple, inspectable, enables --failed reruns.

| Option | Description | Selected |
|--------|-------------|----------|
| Read latest.json + filter | Filter failed tests from last run | ✓ |
| Track failures in config | Persist failure list separately | |

**User's choice:** [auto] Read latest.json + filter (recommended default)
**Notes:** No extra state management, latest.json is the single source of truth.

---

## Streaming Progress

| Option | Description | Selected |
|--------|-------------|----------|
| Rich Live per-test status | Spinner while running, badge on complete | ✓ |
| Simple print per test | One line per completed test | |
| Progress bar | Overall completion bar | |

**User's choice:** [auto] Rich Live per-test status (recommended default)
**Notes:** Responsive feel without complexity.

| Option | Description | Selected |
|--------|-------------|----------|
| Running: X/Y (Z passed, W failed) | Summary counter during execution | ✓ |
| Percentage only | Just progress percentage | |

**User's choice:** [auto] Running: X/Y (Z passed, W failed) (recommended default)
**Notes:** Concise, informative, follows quiet-by-default principle.

---

## Report Design

| Option | Description | Selected |
|--------|-------------|----------|
| Read latest.json | Report renders stored results, no re-run | ✓ |
| Re-run and report | Report always re-runs tests | |

**User's choice:** [auto] Read latest.json (recommended default)
**Notes:** Separation of concerns: run produces results, report renders them.

| Option | Description | Selected |
|--------|-------------|----------|
| Rich tables per component | Extends Phase 1 pattern | ✓ |
| Single flat table | All tests in one table | |
| Grouped by status | Failed first, then passed | |

**User's choice:** [auto] Rich tables per component (recommended default)
**Notes:** Consistent with Phase 1 validation output, natural grouping.

---

## Claude's Discretion

- Pydantic model field names and nesting
- Internal runner architecture
- Rich Live layout details
- Cost estimation formula
- Timeout handling (fail vs separate status)
- Error message wording

## Deferred Ideas

- Parallel execution (--parallel flag) -- post-v1 optimization
- CLI headless executor -- v2 when demand validated
- Layer 3 statistical evaluation -- v2
- Test generation wizard -- v2
- A/B harness comparison -- v2
