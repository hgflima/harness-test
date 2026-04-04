# Milestones

## v1.0 MVP (Shipped: 2026-04-04)

**Phases completed:** 2 phases, 7 plans, 14 tasks

**Key accomplishments:**

- Pydantic discriminated union for 6 harness component types, scanner/validator protocols, and Typer CLI skeleton with init and run subcommands
- All 6 harness scanners with YAML/JSON/markdown parsing, auth detection via shutil.which/env var, config.yaml writer, and working harness-test init command with Rich table output
- 5 static validators with rule registry, Rich table output, and `harness-test run --layer static` delivering zero-token validation across all harness component types
- Pydantic models for 6-type assertion union, test suite specs, and execution results, plus YAML spec loader with validation error context
- Agent SDK executor with 6-type assertion evaluator, result persistence, and sequential run_tests() orchestrator with callbacks
- CLI behavioral run with streaming progress, --failed reruns, and Rich report with per-component tables, token usage, cost, and coverage
- Wired Rich Live context manager into behavioral test runner for incremental pass/fail progress display

---
