# Project Research Summary

**Project:** harness-test v2.0 — DSL v2 Static Phase
**Domain:** JSON-based test DSL with strict schema validation and LLM-assisted spec generation
**Researched:** 2026-04-04
**Confidence:** HIGH

## Executive Summary

The v2.0 milestone extends harness-test with a JSON-native test DSL (`version: "2.0"`) that introduces `phase: "static"` routing, strict schema validation via Pydantic `extra="forbid"`, and a `harness-test generate` wizard powered by the Agent SDK. The core insight across all research: this is almost entirely an integration and wiring problem, not a greenfield build. Zero new pip dependencies are required. The six static assertion types map directly to the five existing validators, the wizard reuses the Agent SDK already in use by the behavioral runner, and the new models are additive alongside — not replacing — the v1 YAML models. The entire implementation strategy is "bridge and filter, not rewrite."

The recommended approach is to build in strict dependency order: foundation models first, then the spec loader, then the DSL static execution bridge, then CLI routing, then the generate wizard, and finally documentation. The most critical architectural decision is treating validators as the execution engine and DSL assertions as the declarative interface — specifically, `dsl_static.py` calls `validate_all()` once and filters findings by rule ID rather than reimplementing validation logic. This preserves the existing validator code as the single source of truth. The generate wizard should use `query()` with `setting_sources=[]` rather than `ClaudeSDKClient`, keeping sessions stateless and avoiding the session isolation issues documented in SDK Issue #560.

The key risk is correctness during the backward-compat transition: the `layer` vs `phase` field rename, version routing, and `extra="forbid"` scope must all be handled precisely or existing v1 YAML specs will silently break. Research identified 10 concrete pitfalls — 7 of which must be addressed in Phase 1 (foundation models). The mitigation is an explicit version dispatcher function in `spec_loader.py` rather than a Pydantic discriminated union on the `version` field, combined with separate v1 and v2 model files that never merge. These decisions are low-cost to make correctly up front and high-cost to fix after shipping.

## Key Findings

### Recommended Stack

The v2.0 DSL Static Phase requires no new pip dependencies. Every capability needed is already available through the existing stack. Pydantic 2.12.5 provides `ConfigDict(strict=True, extra='forbid')` for tight validation, `Field(alias=...)` for the `assert` keyword collision, and `model_json_schema()` for schema export. Claude Agent SDK 0.1.55 provides the `query()` one-shot pattern for the generate wizard. The stdlib `json` module handles JSON file loading. The work is entirely in how these are used, not in adding new tools.

See [STACK.md](STACK.md) for the full stack analysis including the dependency rejection rationale.

**Core technologies:**
- `pydantic 2.12.5`: DSL v2 model validation — `ConfigDict(strict=True, extra="forbid")` for tight schema enforcement, discriminated unions for phase/assertion routing
- `claude-agent-sdk 0.1.55`: Generate wizard — `query()` one-shot pattern (not `ClaudeSDKClient`) for stateless spec generation
- `ruamel.yaml 0.19.1`: Backward compatibility — continues loading v1 YAML specs unchanged
- `json` (stdlib): v2 JSON spec parsing — standard `json.load()`, no new package
- `difflib.get_close_matches()` (stdlib): Typo-aware error messages — suggests correct assertion names on unknown field errors

**Critical version notes:**
- Pydantic `extra="forbid"` requires explicit setting on EVERY model in the hierarchy (does not inherit)
- `Field(alias="assert")` requires `populate_by_name=True` in `model_config` to avoid "extra field" errors on Python-side construction

### Expected Features

See [FEATURES.md](FEATURES.md) for full feature analysis with competitor comparison.

**Must have (table stakes for v2.0):**
- JSON spec parser with explicit version dispatcher — routes `"1.0"` to v1 models, `"2.0"` to v2 models, rejects unknown versions with a clear error
- Six static assertion types (`imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`) — bridge to existing validators via `ASSERTION_RULE_MAP`
- Assertion-to-validator registry (`dsl_static.py`) — maps assertion keywords to validator `rule_id` values; calls `validate_all()` once and filters findings
- Strict JSON validation with helpful errors — `extra="forbid"` + `difflib` typo suggestions + Pydantic field-path error formatting
- Unified spec loader — detects `.json` vs `.yaml/.yml` by extension, routes to correct parser; both formats coexist in `.harness-test/tests/`
- `target` field for component filtering — optional `Literal` field on static test cases to scope assertions to one component type
- `harness-test generate <harness-file>` — Agent SDK wizard using `query()` with harness-aware context; generates v2 JSON test specs; validates output before writing
- Assertion reference documentation — markdown reference for all 6 static assertions; dual-purpose as human docs and wizard system prompt context

**Should have (competitive differentiators, add in v2.x):**
- `harness-test schema` command — export Pydantic-derived JSON Schema for IDE autocompletion; low implementation cost, high DX value
- Template-based generate mode (zero tokens) — skeleton spec without Agent SDK call
- Dry-run generate with diff preview — `--dry-run` shows proposed spec without writing
- Progressive assertion syntax — string shorthand (`"imports_resolve"`) plus typed objects for future parameterized assertions

**Defer (v3+):**
- `phase: "trigger"` and `phase: "trace"` assertion types — requires LLM execution infrastructure not in scope
- Cross-phase test orchestration — cascading failure handling
- Conformance/compliance assertions — LLM-as-judge, statistical runs

**Anti-features (do not build):**
- Automatic v1-to-v2 migration command — v1 and v2 are semantically incompatible; `layer: "behavioral"` cannot auto-convert to `phase: "static"`
- YAML support for v2 DSL — JSON's unambiguous typing and LLM-generation reliability are architectural advantages; v1 YAML remains supported
- Natural language assertions in static phase — breaks the zero-token guarantee
- Runtime assertion plugins — unnecessary given `ValidationRule` protocol extensibility

### Architecture Approach

The v2.0 architecture is strictly additive: 3 new files (`models/test_spec_v2.py`, `runner/dsl_static.py`, `generator/wizard.py`), 1 new package (`generator/`), and 3 modified files (`spec_loader.py`, `cli.py`, `main.py`). The 5 validators, 6 scanners, all reporter logic, and all v1 models are completely unchanged. The key structural insight is the bridge pattern in `runner/dsl_static.py`: declarative assertion names are mapped to existing validator `rule_id` values via `ASSERTION_RULE_MAP`, and `validate_all()` is called once per suite with findings filtered per test case. This means `dsl_static.py` has read-only dependency on the validator layer — validators never gain spec awareness.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full component map, data flow diagrams, and build-order dependency graph.

**Major components:**

1. `models/test_spec_v2.py` (NEW) — `TestSuiteV2`, `TestCaseV2`, `TestConfigV2`, and 6 `StaticAssertion` discriminated union types; all with `ConfigDict(extra="forbid")`. Foundation for everything else.
2. `spec_loader.py` (MODIFIED) — explicit version dispatcher (`"1.0"` vs `"2.0"` via `raw_data.get("version")`), `load_json_spec()`, `discover_test_specs()` updated with `*.json` glob. Returns `TestSuite | TestSuiteV2`.
3. `runner/dsl_static.py` (NEW) — `ASSERTION_RULE_MAP` dict, `run_static_suite()` function; calls `validate_all()` once, filters `Finding` list by `rule_id` and optional `target`; returns `list[tuple[TestCaseV2, ValidationResult]]`.
4. `generator/` package (NEW) — `wizard.py` uses Agent SDK `query()` with `setting_sources=[]`, `max_turns=5`, `max_budget_usd=0.50`; validates generated JSON via `TestSuiteV2.model_validate()` before writing; retry on `ValidationError` (max 3).
5. `cli.py` (MODIFIED) — adds `generate` command, adds `isinstance()` routing in `run static` to dispatch v2 suites to `dsl_static.py`.

### Critical Pitfalls

See [PITFALLS.md](PITFALLS.md) for all 10 pitfalls with recovery strategies and a complete "Looks Done But Isn't" checklist.

1. **Version routing via Pydantic union** — Using `TestSuiteV1 | TestSuiteV2` discriminated on `version` produces nested, unreadable errors for unknown versions. Use an explicit `if version == "1.0" / elif version == "2.0" / else raise` dispatcher in `spec_loader.py` instead. Must address in Phase 1.

2. **`extra="forbid"` scope creep** — The setting does not inherit to nested models; every nested model needs it explicitly. Also, do NOT apply to v1 models — existing v1 YAML specs may have user-added metadata fields. Must address in Phase 1.

3. **`assert` Python keyword collision** — Use `Field(alias="assert")` with `populate_by_name=True` on `TestCaseV2`. Missing `populate_by_name=True` causes "extra field" errors when constructing models in Python code. Verify `model_dump(by_alias=True)` outputs `assert`, not `assertions`. Must address in Phase 1.

4. **Agent SDK session leaks in generate wizard** — `ClaudeSDKClient` has documented session isolation failures (Issue #560). Use `query()` for all wizard calls; pass context explicitly in the prompt rather than relying on session state. Set `max_turns=5` and `max_budget_usd=0.50`. Must address in Phase 3 (wizard), but architecture decision must be made in Phase 1.

5. **`phase` vs `layer` field rename breaks v1 behavioral specs** — The v1 runner checks `if test.layer != "behavioral": continue`. v2 specs use `phase`. The version dispatcher in `spec_loader.py` keeps v1 models with `layer` and v2 models with `phase` cleanly separated — but the runner must be audited to ensure it never receives `TestCaseV2` objects and tries to read `.layer`. Must address in Phase 1 (model design) + Phase 4 (CLI routing).

## Implications for Roadmap

Based on research, the architecture research file provides a validated 7-step dependency-ordered build sequence. The roadmap should map closely to this order. All 4 research files agree: get the models right first and everything else follows cleanly.

### Phase 1: Foundation Models

**Rationale:** `models/test_spec_v2.py` has no dependencies on existing code and everything else depends on it. Seven of the ten identified pitfalls must be addressed here (version routing, `extra="forbid"` scope, `assert` keyword alias, assertion union separation, backward compat, `phase` vs `layer` design, JSON format decision). Getting this wrong requires high-cost refactoring later; getting it right is a small effort now.
**Delivers:** `TestSuiteV2`, `TestCaseV2`, `TestConfigV2`, all 6 `StaticAssertion` models, `StaticAssertion` discriminated union. Unit tests with valid/invalid JSON fixtures.
**Addresses:** JSON spec parser (table stakes), strict schema rejection of unknown fields (table stakes), phase-based assertion namespace (differentiator)
**Avoids:** Pitfalls 1 (version routing), 2 (`extra="forbid"` scope), 3 (`assert` keyword), 6 (assertion union pollution), 10 (`phase` vs `layer`)

### Phase 2: Spec Loading

**Rationale:** Spec loader is the entry point for v2 specs. The critical design decision here is the explicit version dispatcher (not a Pydantic union). The return type change (`TestSuite | TestSuiteV2`) affects callers and must be handled with `isinstance()` at call sites. Backward compat with all 218 existing tests is the verification gate.
**Delivers:** `load_json_spec()`, updated `discover_test_specs()` with `*.json` glob, explicit version dispatcher, `_format_validation_errors()` extended for JSON context.
**Uses:** `TestSuiteV2` from Phase 1, `ruamel.yaml` (unchanged), stdlib `json`
**Avoids:** Pitfall 1 (version dispatcher is implemented here), Pitfall 9 (both `.json` and `.yaml` supported)

### Phase 3: Static Execution Bridge

**Rationale:** Depends on Phase 1 models and the existing validator infrastructure. This is the architectural heart of the DSL: `ASSERTION_RULE_MAP` and `run_static_suite()` must accurately map assertion names to validator `rule_id` values. Requires auditing all existing validator `rule_id` strings before writing the map.
**Delivers:** `runner/dsl_static.py` with complete `ASSERTION_RULE_MAP`, `run_static_suite()` that calls `validate_all()` once and returns per-test `(TestCaseV2, ValidationResult)` pairs. Integration tests verifying filtering behavior.
**Implements:** Assertion-to-validator bridge component
**Avoids:** Pitfall 7 (validator orphaning — bridge reuses existing validators, no duplicate logic)

### Phase 4: CLI Integration

**Rationale:** Depends on all three previous phases. The existing `run static` path (v1 validators) must continue working unchanged for projects without v2 specs. Add `isinstance()` routing in the `run` command to detect `TestSuiteV2` and dispatch to `run_static_suite()`. Add per-test pass/fail rendering.
**Delivers:** Updated `run static` command with v2 routing, per-test pass/fail table for v2 static results. End-to-end test: project with both v1 YAML and v2 JSON specs runs both correctly.
**Avoids:** Pitfall 10 (`phase` vs `layer` — runner audit confirms v2 objects never reach `layer`-checking code)

### Phase 5: Generate Wizard

**Rationale:** Only depends on `models/test_spec_v2.py` (for output validation) and the Agent SDK (already in the project). Independent of phases 2-4. Uses `query()` with `setting_sources=[]` (not `ClaudeSDKClient`, not `setting_sources=["project"]`), validation-then-write loop with max 3 retries on `ValidationError`, `max_turns=5`, `max_budget_usd=0.50`.
**Delivers:** `generator/` package — `wizard.py`, `templates.py` with assertion reference, `generate_spec()` orchestrator. `harness-test generate <harness-file>` command with `--dry-run` flag.
**Avoids:** Pitfall 4 (session leaks — `query()` not `ClaudeSDKClient`), Pitfall 5 (rate limit crashes — retry wrapper with exponential backoff), Pitfall 8 (doc drift — wizard injects `model_json_schema()` output, not prose docs)

### Phase 6: Command Registration

**Rationale:** Trivial wiring once `generator/` exists. Register `generate` on the Typer app in `main.py`, add `generate` function in `cli.py`. Kept separate to keep Phase 5 focused on the wizard logic.
**Delivers:** `harness-test generate` available as a top-level CLI command.

### Phase 7: Documentation

**Rationale:** Can start in parallel with Phases 5-6. Documentation must be generated FROM the Pydantic models (using `model_json_schema()` to extract assertion type names) to prevent documentation drift. The assertion reference doubles as the wizard's system prompt context.
**Delivers:** Assertion reference markdown (6 static assertions with examples), JSON spec format guide, generate command guide. Optional: CI check comparing doc assertion names against model `Literal` values.
**Avoids:** Pitfall 8 (documentation drift — schema-first generation)

### Phase Ordering Rationale

- Phases 1-4 are strictly ordered by code dependency: each phase's imports depend on the previous
- Phase 5 is independent of phases 2-4 (only depends on phase 1 models and Agent SDK); could run in parallel with phases 2-4 if two developers are available
- Phase 7 (docs) can start in parallel with phases 5-6 once phase 1 models are finalized (assertion type names are fixed at that point)
- The phased approach ensures the 218 existing tests can be run as a regression gate after each phase; backward compat is verifiable incrementally
- The generate wizard (phase 5) is naturally last among the core features because it generates specs that must be valid, so the parser and models must be complete first

### Research Flags

Phases needing closer attention during planning:

- **Phase 3 (Static Execution Bridge):** Requires auditing all existing validator `rule_id` strings to build `ASSERTION_RULE_MAP` accurately. The map must use the exact string values from `ClaudeMdValidator`, `HooksValidator`, `ReferencesValidator`, etc. A mismatch produces silent pass (no findings matched = test passes even when it should fail). Read validator source files before starting this phase.
- **Phase 5 (Generate Wizard):** Agent SDK behavior in `setting_sources=[]` mode needs verification — specifically that the wizard can `Read` the target harness file without loading it as its own instructions. The distinction between `setting_sources=["project"]` (loads CLAUDE.md as instructions) and `setting_sources=[]` (operates as clean agent) is critical for correct wizard behavior. Verify with a small prototype before full implementation.

Phases with standard, well-documented patterns (can skip research-phase):

- **Phase 1 (Foundation Models):** Pydantic `ConfigDict(extra="forbid")`, `Field(alias=...)`, and discriminated unions are all well-documented and already proven in the existing codebase (`test_spec.py` line 62-70 uses the same discriminated union pattern).
- **Phase 2 (Spec Loading):** Extension-based format dispatch is straightforward; the existing `_format_validation_errors()` pattern extends naturally to JSON.
- **Phase 4 (CLI Integration):** Standard Typer routing with `isinstance()` checks; no novel patterns.
- **Phase 6 (Command Registration):** Pure boilerplate Typer registration.
- **Phase 7 (Documentation):** `model_json_schema()` generation is a one-line call; markdown authoring has no technical risk.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | No new dependencies; all capabilities verified against official Pydantic 2.x and Agent SDK 0.1.55 docs with exact version compatibility confirmed; existing codebase already uses every pattern required |
| Features | HIGH | Feature boundaries are clear; table stakes derived from competitor analysis (promptfoo, DeepEval, Zerocode) plus DSL v2 design doc; anti-features have well-reasoned exclusions with documented risks |
| Architecture | HIGH | Based on direct codebase analysis (`src/harness_test/` read in full); build order derived from actual import dependencies; patterns consistent with existing codebase conventions; no speculative components |
| Pitfalls | HIGH | 10 pitfalls identified with verified sources; 3 from official SDK issue tracker (Issues #560, #603, #11043); 7 from direct codebase analysis; all have concrete prevention code and recovery strategies |

**Overall confidence:** HIGH

### Gaps to Address

- **Exact `rule_id` strings in existing validators:** `ARCHITECTURE.md` and `PITFALLS.md` both flag that `ASSERTION_RULE_MAP` must use the exact `rule_id` values from the validators. These must be confirmed by reading the actual validator source files during Phase 3 implementation. The mapping shown in research is illustrative — the real strings need verification before writing the map.

- **Agent SDK `setting_sources=[]` behavior:** The research recommends `setting_sources=[]` for the generate wizard but this is derived from reading the documentation. The actual behavior — specifically whether the wizard can still `Read` project files and whether it correctly ignores the project's CLAUDE.md as instructions — should be verified with a small prototype during Phase 5 planning.

- **Rate limit retry logic in current SDK version:** SDK Issue #603 (rate_limit_event crashes Python SDK) is documented as an open issue. Whether the installed version (0.1.55) has resolved this should be checked in the CHANGELOG before Phase 5 is considered complete without retry logic. If unresolved, the retry wrapper is non-optional.

## Sources

### Primary (HIGH confidence)

- `src/harness_test/` codebase (direct analysis) — existing architecture, `rule_id` patterns, v1 discriminated union implementation, validator structure
- `.harn/docs/insights/dsl-v2-all-phases.md` — project-internal DSL v2 design spec; field names, assertion vocabulary, phase taxonomy
- [Pydantic ConfigDict API](https://docs.pydantic.dev/latest/api/config/) — `strict`, `extra='forbid'`, `validate_default`, `populate_by_name` options
- [Pydantic Strict Mode docs](https://docs.pydantic.dev/latest/concepts/strict_mode/) — `model_validate` vs `model_validate_json` behavior, field-level overrides
- [Pydantic JSON Schema docs](https://docs.pydantic.dev/latest/concepts/json_schema/) — `model_json_schema()` output format
- [Claude Agent SDK Python reference](https://platform.claude.com/docs/en/agent-sdk/python) — `query()`, `ClaudeAgentOptions`, `setting_sources`, `max_turns`, `resume`
- [Pydantic issue #11043](https://github.com/pydantic/pydantic/issues/11043) — discriminated union error UX problem (explicit dispatcher rationale)
- [SDK Issue #560](https://github.com/anthropics/claude-agent-sdk-python/issues/560) — `ClaudeSDKClient` session isolation failure (use `query()` rationale)
- [SDK Issue #603](https://github.com/anthropics/claude-agent-sdk-python/issues/603) — `rate_limit_event` crashes Python SDK (retry wrapper rationale)
- `pyproject.toml` (direct read) — confirmed dependency versions: pydantic 2.12.5, claude-agent-sdk 0.1.55, ruamel.yaml 0.19.1, typer 0.24.1, rich 14.3.3

### Secondary (MEDIUM confidence)

- [promptfoo Assertions Reference](https://www.promptfoo.dev/docs/configuration/expected-outputs/) — competitor assertion syntax patterns; string shorthand + object forms
- [promptfoo Configuration docs](https://www.promptfoo.dev/docs/configuration/guide/) — YAML/JSON config structure for competitive analysis
- [DeepEval Test Cases docs](https://deepeval.com/docs/evaluation-test-cases) — Python-based alternative for competitive feature comparison
- [PostHog: LLM code generation at scale](https://posthog.com/blog/correct-llm-code-generation) — generate wizard output-first interaction pattern

### Tertiary (LOW confidence)

- [YAML to JSON CI migration pitfalls](https://dev.to/jsonviewertool/yaml-to-json-in-ci-pipelines-why-it-breaks-more-often-than-you-expect-3in2) — general YAML-to-JSON migration risks; specific applicability is low but the implicit typing risks are real
- [Documentation drift patterns](https://www.cinfinitysolutions.com/limitless-blog/version-drift-doc-chaos) — general documentation drift risk; the schema-first approach mitigates this entirely

---
*Research completed: 2026-04-04*
*Ready for roadmap: yes*
