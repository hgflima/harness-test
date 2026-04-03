# Roadmap: Harness Test

## Overview

Harness Test ships in two phases. Phase 1 delivers a zero-token pre-flight validator: users install, init, scan their project, and get static validation findings without spending a single API token. Phase 2 delivers the core product: behavioral testing via Agent SDK with deterministic assertions, real-time streaming, full CLI commands, and structured reporting. Each phase is a standalone usable tool.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundation and Static Validation** - Project scaffolding, harness scanner, static validators, and `harness-test init` + `run --layer static` delivering zero-token value
- [ ] **Phase 2: Behavioral Testing and Reporting** - Test spec format, Agent SDK executor, deterministic assertions, full CLI commands, and structured test reports

## Phase Details

### Phase 1: Foundation and Static Validation
**Goal**: Users can install harness-test, auto-discover all harness components in their project, and run zero-token static validation that catches structural problems, broken references, and conflicts
**Depends on**: Nothing (first phase)
**Requirements**: INIT-01, INIT-02, INIT-03, INIT-04, SCAN-01, SCAN-02, SCAN-03, SCAN-04, SCAN-05, SCAN-06, STAT-01, STAT-02, STAT-03, STAT-04, STAT-05, STAT-06, CLI-01
**Success Criteria** (what must be TRUE):
  1. User can run `harness-test init` and see all discovered harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md) listed with their types and locations
  2. User can run `harness-test run --layer static` and receive actionable findings (duplicates, broken references, invalid structure) at zero token cost
  3. Tool detects and configures auth method (subscription or API key) during init without manual configuration
  4. Each discovered component is categorized by required executor (SDK vs CLI) so downstream phases know execution constraints
  5. Static validation completes in under 30 seconds on a typical project with clear pass/fail output per component
**Plans**: 3 plans

Plans:
- [x] 01-01-PLAN.md -- Project scaffolding, Pydantic models, scanner/validator protocols, CLI skeleton
- [x] 01-02-PLAN.md -- All 6 scanners, scan_project() orchestrator, auth detection, config writer, harness-test init command
- [x] 01-03-PLAN.md -- All validators, validate_all() orchestrator, Rich output, harness-test run --layer static command

### Phase 2: Behavioral Testing and Reporting
**Goal**: Users can write YAML test specs, execute behavioral tests against their harness via Agent SDK, and get structured reports showing pass/fail results, assertion details, and token costs
**Depends on**: Phase 1
**Requirements**: SPEC-01, SPEC-02, SPEC-03, BEHV-01, BEHV-02, BEHV-03, BEHV-04, BEHV-05, CLI-02, CLI-03, CLI-04, REPT-01, REPT-02, REPT-03, REPT-04
**Success Criteria** (what must be TRUE):
  1. User can write a YAML test spec with prompts, assertions, and setup/teardown and get clear validation errors if the spec is malformed
  2. User can run `harness-test run` and see real-time streaming pass/fail progress per test case as tests execute against their actual harness via Agent SDK
  3. User can run `harness-test report` and see per-component pass/fail breakdown with assertion details for failures, token usage, and estimated cost
  4. User can run `harness-test run --failed` to re-run only previously failed tests without re-running the entire suite
  5. Test results export to both terminal summary and JSON format for downstream consumption
**Plans**: 4 plans

Plans:
- [x] 02-01-PLAN.md -- Pydantic models for test specs and results, YAML spec loader with validation
- [x] 02-02-PLAN.md -- Agent SDK executor, assertion evaluators, result collector, run_tests() orchestrator
- [x] 02-03-PLAN.md -- Reporter module, CLI run command extension with streaming/--failed, report command
- [x] 02-04-PLAN.md -- Gap closure: wire Rich Live streaming progress into behavioral run (BEHV-05)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation and Static Validation | 3/3 | Complete | 2026-04-03 |
| 2. Behavioral Testing and Reporting | 3/4 | Gap closure | - |
