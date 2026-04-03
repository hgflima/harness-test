# Phase 1: Foundation and Static Validation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-03
**Phase:** 01-Foundation and Static Validation
**Mode:** auto (all recommended defaults selected)
**Areas discussed:** CLI command design, Scanner coverage, Validation output, Project config

---

## CLI Command Design

| Option | Description | Selected |
|--------|-------------|----------|
| Table + --json | Table for humans by default, --json flag for programmatic | ✓ |
| JSON only | Machine-readable by default | |
| Rich panels | Rich-formatted panels with colors | |

**User's choice:** [auto] Table + --json (recommended default)

| Option | Description | Selected |
|--------|-------------|----------|
| Quiet + -v | Results only, verbose via flag | ✓ |
| Verbose default | Show everything by default | |

**User's choice:** [auto] Quiet + -v (recommended default)

| Option | Description | Selected |
|--------|-------------|----------|
| POSIX/GNU | Short flags for common, long for all | ✓ |
| Long only | Only long flags for clarity | |

**User's choice:** [auto] POSIX/GNU (recommended default)

---

## Scanner Coverage

| Option | Description | Selected |
|--------|-------------|----------|
| Full parsers for all 6 | CLAUDE.md, skills, hooks, subagents, AGENTS.md, memory | ✓ |
| Core 3 only | CLAUDE.md, skills, hooks (defer others) | |

**User's choice:** [auto] Full parsers for all 6 (recommended default)

| Option | Description | Selected |
|--------|-------------|----------|
| Standard + config override | Scan standard locations, allow config override | ✓ |
| Explicit paths only | Only scan paths listed in config | |

**User's choice:** [auto] Standard + config override (recommended default)

---

## Validation Output

| Option | Description | Selected |
|--------|-------------|----------|
| Error/Warning/Info | Three severity levels | ✓ |
| Pass/Fail only | Binary results | |

**User's choice:** [auto] Error/Warning/Info (recommended default)

| Option | Description | Selected |
|--------|-------------|----------|
| By component, then severity | Group results by component first | ✓ |
| By severity, then component | Group all errors first, then warnings | |

**User's choice:** [auto] By component, then severity (recommended default)

| Option | Description | Selected |
|--------|-------------|----------|
| 0=pass, 1=errors, 2=runtime | Standard exit code convention | ✓ |
| 0=pass, 1=any issues | Binary exit codes | |

**User's choice:** [auto] 0=pass, 1=errors, 2=runtime (recommended default)

---

## Project Config

| Option | Description | Selected |
|--------|-------------|----------|
| Auto-detect + minimal manual | Detect everything possible | ✓ |
| Manual config required | User specifies all paths | |

**User's choice:** [auto] Auto-detect + minimal manual (recommended default)

---

## Claude's Discretion

- Pydantic model field names and nesting
- Scanner internal architecture
- Validation rule registry pattern
- Test file organization
- Rich terminal formatting

## Deferred Ideas

None — all decisions within phase scope.
