# Roadmap: Harness Test

## Milestones

- ✅ **v1.0 MVP** — Phases 1-2 (shipped 2026-04-04)
- 🚧 **v2.0 DSL v2 — Static Phase** — Phases 3-6 (in progress)

## Phases

<details>
<summary>v1.0 MVP (Phases 1-2) — SHIPPED 2026-04-04</summary>

- [x] Phase 1: Foundation and Static Validation (3/3 plans) — completed 2026-04-03
- [x] Phase 2: Behavioral Testing and Reporting (4/4 plans) — completed 2026-04-03

</details>

### v2.0 DSL v2 — Static Phase

- [ ] **Phase 3: DSL v2 Models & Spec Loading** - Pydantic v2 models with strict validation, JSON spec parser, version-dispatched spec loader
- [x] **Phase 4: Static Execution Bridge & CLI** - Assertion-to-validator registry, run static with v2 specs, schema export command
- [x] **Phase 5: Documentation** - Assertion reference and JSON Schema documentation for humans and wizard context — completed 2026-04-05
- [x] **Phase 6: Generate Wizard** - Agent SDK-powered spec generation with dry-run and validation loop — completed 2026-04-05

## Phase Details

### Phase 3: DSL v2 Models & Spec Loading
**Goal**: Users can write JSON test specs with `version: "2.0"` and `phase: "static"` that are parsed, strictly validated, and loaded alongside existing v1 YAML specs
**Depends on**: Phase 2 (v1.0 complete)
**Requirements**: DSL-01, VAL-01, VAL-02, VAL-03
**Success Criteria** (what must be TRUE):
  1. User can write a JSON spec with `version: "2.0"`, `phase: "static"`, and `assert: [...]` that loads without error
  2. A JSON spec with an unknown field (e.g., `asert`) is rejected immediately with a clear error showing the field path and a "did you mean?" suggestion
  3. Validation errors display the field path, expected type, and received value in human-readable format
  4. Existing v1 YAML specs continue to load and run unchanged (218 tests still pass)
**Plans**: 2 plans
  - [x] 03-01-PLAN.md — v2 Pydantic models + Rich-themed validation error formatter
  - [x] 03-02-PLAN.md — v2 JSON loader + extension dispatcher + discovery extension

### Phase 4: Static Execution Bridge & CLI
**Goal**: Users can run `harness-test run static` with v2 JSON specs and see per-test pass/fail results, and export JSON Schema for IDE support
**Depends on**: Phase 3
**Requirements**: BRG-01, BRG-02, CLI-01, CLI-02
**Success Criteria** (what must be TRUE):
  1. All 6 static assertions (`imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`) execute correct v1 validators via the assertion registry
  2. User can filter assertions by component type using the `target` field and only matching components are validated
  3. `harness-test run static` with a v2 JSON spec displays per-test-case pass/fail results
  4. `harness-test schema` outputs the v2 JSON Schema to stdout
**Plans**: 3 plans
  - [x] 04-01-PLAN.md — Registry + run_rules_filtered helper + target field validators + audit test
  - [x] 04-02-PLAN.md — runner_v2 executor module + StaticAssertionResult/StaticRunResult models + Rich display renderer
  - [x] 04-03-PLAN.md — CLI integration: run static v2 dispatch + schema command registration

### Phase 5: Documentation
**Goal**: Complete assertion reference and schema documentation that serves both human readers and the generate wizard's system prompt
**Depends on**: Phase 4
**Requirements**: DOC-01, DOC-02
**Success Criteria** (what must be TRUE):
  1. Assertion reference doc exists with name, description, applicable component types, and JSON example for each of the 6 static assertions
  2. JSON Schema generated from Pydantic models is available as documentation and matches the actual model validation behavior
**Plans**: 2 plans
  - [x] 05-01-PLAN.md — docs/assertions.md per-assertion reference + structure smoke test (DOC-01)
  - [x] 05-02-PLAN.md — docs/schema.json + docs/schema.md + drift test + README doc link (DOC-02)

### Phase 6: Generate Wizard
**Goal**: Users can run `harness-test generate <harness-file>` to have Claude generate a valid v2 JSON test spec for any harness component
**Depends on**: Phase 3, Phase 5 (models for validation, docs for wizard context)
**Requirements**: WIZ-01, WIZ-02
**Success Criteria** (what must be TRUE):
  1. `harness-test generate <harness-file>` scans the target harness file, invokes Agent SDK with documentation context, and produces a valid v2 JSON spec
  2. `--dry-run` displays the proposed JSON spec to stdout without writing any file
  3. Generated specs pass v2 model validation before being written to disk
**Plans**: 2 plans
  - [x] 06-01-PLAN.md — Wizard foundation: component resolver, system-prompt builder, SDK wrapper, validation retry loop, GenerateSession
  - [x] 06-02-PLAN.md — Refine loop UI, output I/O (dry-run + file write + collision), CLI generate command + main.py registration
**UI hint**: yes

## Progress

**Execution Order:** Phases 3 -> 4 -> 5 -> 6

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Foundation and Static Validation | v1.0 | 3/3 | Complete | 2026-04-03 |
| 2. Behavioral Testing and Reporting | v1.0 | 4/4 | Complete | 2026-04-03 |
| 3. DSL v2 Models & Spec Loading | v2.0 | 2/2 | Complete | 2026-04-04 |
| 4. Static Execution Bridge & CLI | v2.0 | 3/3 | Complete | 2026-04-04 |
| 5. Documentation | v2.0 | 2/2 | Complete | 2026-04-05 |
| 6. Generate Wizard | v2.0 | 2/2 | Complete | 2026-04-05 |
