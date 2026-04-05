# Requirements: Harness Test

**Defined:** 2026-04-04
**Core Value:** Product builders can test their Claude Code harness the same way developers test code: run a command, get a report, know what works and what doesn't.

## v2.0 Requirements

Requirements for DSL v2 — Static Phase milestone. Each maps to roadmap phases.

### DSL Parser

- [x] **DSL-01**: User can write test specs in JSON with `version: "2.0"`, `phase: "static"`, and declarative `assert: [...]` list that the parser validates and loads

### Validation

- [x] **VAL-01**: Parser rejects unknown fields in JSON spec with immediate error (Pydantic `extra="forbid"` on all models)
- [x] **VAL-02**: Validation errors show field path, expected type, and received value in human-readable format
- [x] **VAL-03**: Unknown fields suggest corrections via edit distance ("Unknown 'asert' — did you mean 'assert'?")

### Bridge (Assertion → Validator)

- [x] **BRG-01**: The 6 static assertions (`imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`) execute corresponding v1 validators via registry
- [x] **BRG-02**: User can filter assertions by component type via `target` field (hooks, skills, etc.)

### CLI

- [x] **CLI-01**: `harness-test run static` executes JSON v2 test specs and displays per-test-case pass/fail results
- [x] **CLI-02**: `harness-test schema` exports the v2 models JSON Schema to stdout

### Generate Wizard

- [x] **WIZ-01**: `harness-test generate <harness-file>` scans the harness, uses Agent SDK + documentation as context, and guides the user to generate a valid JSON spec
- [x] **WIZ-02**: `--dry-run` shows the proposed JSON without writing to disk

### Documentation

- [x] **DOC-01**: Assertion reference doc with name, description, applicable component types, and JSON example for each static assertion
- [x] **DOC-02**: JSON Schema generated from Pydantic models serves as documentation and wizard context

## Future Requirements (v2.1+)

### DSL Parser

- **DSL-F01**: Phased assertion namespace — each phase has its own assertion vocabulary validated at parse time

### Compatibility

- **COMPAT-F01**: Backward-compat v1 YAML specs running side-by-side with v2 JSON specs

## Out of Scope

| Feature | Reason |
|---------|--------|
| Automatic v1→v2 migration | Formats coexist by design; semantics differ between v1 layers and v2 phases |
| YAML support for v2 DSL | JSON-only; strictness is a feature, not a bug |
| GUI test builder | Generate wizard substitutes; scope creep |
| Runtime assertion plugins | Existing validators cover 95% of static validation needs |
| Inline comments in JSON | `description` fields serve the same purpose |
| Natural language assertions | Static phase is deterministic; LLM-judge comes with compliance phase |
| Cross-phase assertion dependencies | Phases run independently; users control order via CLI |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| DSL-01 | Phase 3 | Complete |
| VAL-01 | Phase 3 | Complete |
| VAL-02 | Phase 3 | Complete |
| VAL-03 | Phase 3 | Complete |
| BRG-01 | Phase 4 | Complete |
| BRG-02 | Phase 4 | Complete |
| CLI-01 | Phase 4 | Complete |
| CLI-02 | Phase 4 | Complete |
| WIZ-01 | Phase 6 | Complete |
| WIZ-02 | Phase 6 | Complete |
| DOC-01 | Phase 5 | Complete |
| DOC-02 | Phase 5 | Complete |

**Coverage:**
- v2.0 requirements: 12 total
- Mapped to phases: 12
- Unmapped: 0

---
*Requirements defined: 2026-04-04*
*Last updated: 2026-04-04 after roadmap creation*
