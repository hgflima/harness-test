# Milestones

## v2.0 DSL v2 — Static Phase (Shipped: 2026-04-05)

**Phases completed:** 4 phases, 9 plans, 22 tasks

**Key accomplishments:**

- Strict-validation v2 Pydantic models (TestSpecV2 + six StaticAssertion classes in a discriminated union) and a Rich-themed error formatter that strips discriminator tags and suggests field corrections via difflib.
- v2 JSON loader (load_test_spec_v2) with JSONDecodeError line/col surfacing and extension-based dispatcher in spec_loader.py that routes .yaml/.yml to v1 and .json to v2, with D-06/D-07 wrong-extension guards and mixed-format discovery.
- Registry mapping 6 static assertions to validator rule_ids with audit test, run_rules_filtered helper, and per-assertion target field validators wired through ASSERTION_REGISTRY
- run_static_spec wires ASSERTION_REGISTRY + run_rules_filtered into per-assertion Pydantic result models; render_static_results renders one table row per assertion with indented finding details beneath FAIL rows and optional verbose PASS expansion
- harness-test schema exports TestSpecV2 JSON Schema and run static partitions v1 YAML specs through validate_all while dispatching v2 JSON specs through run_static_spec with unified D-19 sections and D-20 exit codes
- Per-assertion reference doc (docs/assertions.md) covering all 6 static assertions with fixed H2+H3 structure, plus pytest smoke test protecting Phase 6 wizard's verbatim consumption contract.
- Committed JSON Schema artifact (`docs/schema.json`) generated from `TestSpecV2`, prose walkthrough (`docs/schema.md`) with per-model field tables, and CI-enforced byte-for-byte drift test protecting the single-source-of-truth invariant.
- Wizard foundation package with async SDK wrapper, 3-attempt validation-retry loop, verbatim docs-to-system-prompt loader, and component resolver — all testable without SDK mocking.
- End-to-end `harness-test generate` CLI command with interactive refine loop, $EDITOR escape hatch, dry-run stdout emit, and collision-safe file write — wires Plan 06-01 wizard foundation into a shipping Typer command.

---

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
