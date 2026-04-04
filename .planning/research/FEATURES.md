# Feature Research

**Domain:** JSON test DSL v2, schema-driven validation, and LLM-assisted test generation for Claude Code harness testing
**Researched:** 2026-04-04
**Confidence:** HIGH

## Feature Landscape

This research covers features for the v2.0 milestone: DSL v2 JSON spec with `phase: "static"`, tight JSON validation, validator migration, `harness-test generate` wizard via Agent SDK, and documentation. The existing v1 infrastructure (6 component scanners, 5 validators, YAML spec loader, behavioral runner, Rich reporter) is assumed as the foundation.

### Table Stakes (Users Expect These)

Features users assume exist when a testing tool introduces a new DSL format. Missing these means the DSL feels broken or unusable.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **JSON spec parser with version discrimination** | promptfoo supports both YAML and JSON configs transparently. DeepEval uses Python objects. Any tool that introduces a new format version must parse it cleanly and reject the old format with a helpful message, not a stack trace. | MEDIUM | Pydantic v2 discriminated union on `version` field: `"1.0"` routes to v1 YAML models, `"2.0"` routes to v2 JSON models. Use `model_validate()` with `strict=True` to catch type coercion issues. Existing `spec_loader.py` needs a parallel `json_spec_loader.py` or unified loader that detects format. |
| **Declarative assertions in `assert:` list** | promptfoo uses an `assert:` array with typed assertion objects. Zerocode uses declarative validators in JSON/YAML. Every test DSL uses declarative assertions -- imperative code in test definitions is an anti-pattern in this space. The DSL v2 design doc already specifies this shape. | LOW | Map each assertion keyword (`imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`) to existing validator logic. Assertions are strings or objects, validated via Pydantic discriminated union on the assertion type. |
| **Strict schema rejection of unknown fields** | JSON Schema best practice: unknown fields in test specs indicate typos or version mismatches. Pydantic `model_config = ConfigDict(extra="forbid")` rejects them. promptfoo silently ignores unknown fields and this is a known complaint. Being strict is expected in a testing tool that validates other configs. | LOW | Add `model_config = ConfigDict(extra="forbid")` to all v2 Pydantic models. This is 1 line per model. Combine with custom error formatting to show "unknown field 'asert' -- did you mean 'assert'?" |
| **Human-readable validation error messages** | When a JSON spec is malformed, users need to know exactly where and why. Pydantic v2 validation errors include field paths, types, and descriptions. The existing `_format_validation_errors()` in `spec_loader.py` already does this for YAML specs. JSON specs need the same treatment plus JSON-specific context (line numbers if possible, field path in dot notation). | LOW | Extend existing `_format_validation_errors()` pattern. Pydantic errors include `loc` (field path), `msg` (error message), and `type` (error type). Format as: `tests[0].assert[2]: Unknown assertion type 'import_resolve'. Valid types: imports_resolve, no_duplicate_rules, ...` |
| **`phase: "static"` field routing to validators** | The DSL v2 design doc defines `phase` as the routing field (replacing v1's `layer`). Users write `phase: "static"` and expect the runner to execute static validators, not spin up Agent SDK. This is the fundamental contract of the phased testing model. | MEDIUM | New `phase` field on TestCase model (`Literal["static", "trigger", "trace", "conformance", "compliance"]`). The runner dispatches: `phase: "static"` runs validators synchronously (zero tokens), other phases defer to Agent SDK. Only `static` phase ships in this milestone; others raise "not yet supported." |
| **`target` field for component filtering** | The DSL v2 design doc shows `target: hooks` to scope assertions to a component type. Without this, every static test runs all assertions against all components, which is noisy and hard to debug. promptfoo supports `provider`-level filtering; component-level filtering is the harness-test equivalent. | LOW | Optional `target` field on TestCase: `Literal["claude_md", "skills", "hooks", "subagents", "agents_md", "memory"] | None`. When set, only components of that type are validated. When `None`, all components are checked. Maps directly to existing `component_type` discriminator in `HarnessComponent`. |
| **JSON file discovery alongside YAML** | The existing `discover_test_specs()` finds `*.yaml` and `*.yml` in `.harness-test/tests/`. Adding JSON support means also discovering `*.json` files. Users should not need to configure which format they use -- the tool detects it. | LOW | Add `*.json` glob to `discover_test_specs()`. Route to JSON parser based on file extension. Both formats coexist -- a project can mix v1 YAML and v2 JSON specs. |
| **Backward compatibility with v1 YAML specs** | Users who already have v1 YAML specs must not be forced to migrate immediately. The tool should run both v1 YAML and v2 JSON specs in the same suite. This is backward compatibility 101: additive changes, never breaking. | MEDIUM | Unified `load_test_spec()` that detects format by extension (`.yaml`/`.yml` vs `.json`) and version field (`"1.0"` vs `"2.0"`). Both produce normalized internal models that the runner consumes. v1 specs continue to work exactly as before. |
| **`harness-test generate <harness-file>` command** | promptfoo has `promptfoo init` that scaffolds configs. DeepEval generates synthetic test data. Anthropic's Skill Creator generates evals for skills. When a tool introduces a DSL, providing a generator that helps users write their first spec is table stakes. Writing JSON by hand is error-prone. | HIGH | New Typer subcommand. Takes a harness file path (e.g., `CLAUDE.md`), scans it, and generates a v2 JSON test spec. Two modes: (1) template-based (zero tokens, produces skeleton with TODOs), (2) Agent SDK-assisted (uses Claude to generate intelligent assertions based on scanned content). |
| **Documentation: assertion reference** | Every testing tool documents its assertion types. promptfoo has a full assertion reference page. DeepEval documents every metric. Users cannot write test specs if they do not know what assertions exist. | MEDIUM | Reference doc listing every static assertion: name, description, which component types it applies to, example usage in JSON. Must be both human-readable (markdown) and agent-readable (structured for the generate wizard to reference). |

### Differentiators (Competitive Advantage)

Features that set harness-test's DSL v2 apart from alternatives. These are not expected but create genuine value.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Assertion-to-validator bridging** | No existing tool maps declarative assertions to existing validation infrastructure. promptfoo assertions run standalone functions. In harness-test, `imports_resolve` in the DSL routes to the existing `ReferencesValidator` logic that already works in v1. Users get the validator quality they already trust, now in a declarative DSL. | MEDIUM | Create an assertion-to-validator registry that maps assertion keywords to validator methods. `imports_resolve` calls `ReferencesValidator.check()`, filtered to the relevant component. This reuses 100% of v1 validator code with zero duplication. |
| **Typo-aware error messages with field-distance suggestions** | promptfoo silently ignores unknown assertion types. JSON Schema validators report "additional property not allowed." Harness-test can use Levenshtein distance to suggest corrections: `Unknown assertion 'import_resolve' -- did you mean 'imports_resolve'?` This is a small touch that dramatically improves DX. | LOW | Compute edit distance between unknown field/assertion names and known valid names. If distance <= 2, suggest the closest match. Python's `difflib.get_close_matches()` does this in one line. Apply to both field names and assertion type values. |
| **Agent SDK generate wizard with harness-aware context** | Anthropic's Skill Creator generates evals but only for skills. The generate wizard scans the full harness (CLAUDE.md rules, skill triggers, hook events, subagent configs) and provides this context to Claude via the Agent SDK's `ClaudeSDKClient`. Claude generates test specs that are structurally valid (because the wizard provides the JSON schema as context) and semantically meaningful (because it understands the harness content). | HIGH | Use `ClaudeSDKClient` with: (1) system prompt including the assertion reference docs and JSON schema, (2) scanned harness content as user context, (3) `Write` tool allowed so Claude writes the spec file directly, (4) `permission_mode="acceptEdits"` for non-interactive generation. Stream progress via Rich Live display. |
| **Schema-as-documentation generation** | Pydantic v2's `model_json_schema()` generates JSON Schema from models. This schema serves dual purposes: (1) IDE autocompletion for users editing JSON specs, (2) context for the generate wizard so Claude knows exactly what fields are valid. One source of truth (Pydantic models) produces validation, schema, and documentation. | LOW | Add `harness-test schema` command that outputs the JSON Schema for v2 test specs. Users point their editor at it for autocompletion. The generate wizard includes it in the system prompt. Schema updates automatically when models change -- zero maintenance. |
| **Phased assertion namespace** | The DSL v2 design doc defines different assertion types per phase: static has `imports_resolve`, trigger has `skill_triggered`, trace has `tool_sequence`, etc. Each phase has its own assertion vocabulary. This prevents cross-phase confusion (no using `tool_called` in a static test) and enables phase-specific validation. | MEDIUM | Pydantic discriminated union per phase. Static assertions and trigger assertions are different union types. The `phase` field on TestCase determines which assertion union validates the `assert` list. Invalid combinations (e.g., `phase: "static"` with `skill_triggered`) fail at parse time, not runtime. |
| **Progressive complexity: string shorthand vs object assertions** | The DSL v2 design shows simple assertions as bare strings (`imports_resolve`) and complex ones as objects (`tool_called: { tool: "Read", args_contain: "auth.py" }`). This mirrors promptfoo's dual syntax (string shorthand vs. full object). It lowers the barrier for simple cases while enabling power-user complexity. | MEDIUM | Use Pydantic's union validation: `Assertion = str | AssertionObject`. Bare strings are validated against a known set of simple assertion names. Objects are validated against typed assertion models. Parser normalizes both to the same internal representation. |
| **Dry-run generate with diff preview** | The generate wizard can show what it would write before writing. `harness-test generate CLAUDE.md --dry-run` outputs the proposed JSON spec to stdout without creating a file. Users review, then re-run without `--dry-run` to write. This builds trust in AI-generated content. | LOW | When `--dry-run` is set, capture the Agent SDK's Write tool output and display it via Rich syntax highlighting instead of writing to disk. Use `permission_mode="plan"` or a custom `can_use_tool` callback that intercepts Write calls. |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good for a DSL v2 but create problems when implemented.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| **Automatic v1-to-v2 migration command** | "Convert my YAML specs to JSON automatically." Natural ask when introducing a new format. | v1 and v2 are not structurally equivalent. v1 uses `layer: "behavioral"` with `prompt` and `assertions`; v2 uses `phase: "static"` with `assert` (list of keywords). Auto-migration would produce invalid semantics: a behavioral test cannot become a static test. The formats coexist by design. | Support both formats side-by-side. v1 YAML specs continue to work for behavioral tests. v2 JSON specs are for the new phase-based DSL. Migration is manual and intentional because the semantics change. |
| **YAML support for v2 DSL** | "I prefer YAML, let me write v2 specs in YAML too." Familiarity request. | Maintaining two formats doubles the parser surface, test matrix, and documentation. YAML's implicit typing (unquoted `yes` becomes boolean, `1.0` becomes float) causes subtle bugs in assertion definitions. JSON's strictness is a feature for a test DSL. The DSL v2 design doc already chose JSON. | JSON only for v2. YAML remains supported for v1 backward compatibility. If users strongly prefer YAML, they can use a YAML-to-JSON pre-processor, but the canonical format is JSON. |
| **GUI test builder / visual editor** | "Let me click to add assertions." DX improvement request. | Building a GUI is scope creep. Textual TUI is already planned for v2+ but is a separate concern from the DSL. A GUI builder couples the DSL to a specific interface. | The generate wizard IS the builder. Users describe what they want to test in natural language, Claude generates the JSON spec. This is better than a GUI because it understands harness semantics, not just form fields. |
| **Runtime assertion plugins** | "Let me write custom assertion types in Python." Extensibility request. | Plugin systems add maintenance burden, security concerns (arbitrary code execution), and documentation complexity. The existing validator architecture (Protocol-based rules) already supports extensibility for developers who modify the source. For users, the built-in assertions should cover 95% of static validation needs. | Ship comprehensive built-in assertions. If a user needs a custom assertion, they can add a validator class following the `ValidationRule` protocol. This is developer extensibility, not user-facing plugin installation. |
| **Inline comments in JSON specs** | "JSON does not support comments, I need them for documentation." Developer ergonomics request. | Adding comment support requires a non-standard JSON parser (JSON5, JSONC). This breaks tooling expectations: editors, linters, and formatters expect standard JSON. The `description` field on test cases and suites serves the same purpose. | Use `description` fields at suite and test case levels for documentation. Use `name` fields for readable test identification. If comments are truly needed, consider JSON5 support in v2.1, not v2.0. |
| **Cross-phase assertion dependencies** | "If static fails, skip trigger tests." Sounds like smart test orchestration. | Adds inter-test coupling that makes debugging harder. If a user wants static-first ordering, they should run `harness-test run static` before `harness-test run trigger`. The runner should not silently skip tests based on other test outcomes without explicit configuration. | Run phases independently. Users control execution order via CLI commands. Add a `--fail-fast-phase` flag in v2.1 if users request cascading phase execution. |
| **Natural language assertions** | "Assert that the output is professional and helpful." LLM-judge territory. | Natural language assertions for static phase make no sense -- static validation is deterministic. For behavioral phases (trigger, trace, conformance, compliance), LLM-as-judge assertions are appropriate, but those phases are out of scope for this milestone. Mixing LLM-dependent assertions into the static phase breaks the zero-token promise. | Static phase assertions are deterministic keywords only. LLM-as-judge assertions ship with compliance phase in a future milestone. The `judge` block in the DSL v2 design doc is correctly scoped to `phase: "compliance"` only. |

## Feature Dependencies

```
[JSON Spec Parser v2]
    +--requires--> [Pydantic v2 Models with extra="forbid"]
    +--requires--> [Static Assertion Types (discriminated union)]
    +--requires--> [Phase-based TestCase model]

[Static Assertion Types]
    +--requires--> [Assertion-to-Validator Registry]
    +--requires--> [Existing v1 Validators (unchanged)]

[Assertion-to-Validator Registry]
    +--bridges--> [ReferencesValidator] (imports_resolve)
    +--bridges--> [ClaudeMdValidator] (no_duplicate_rules)
    +--bridges--> [SkillsValidator] (frontmatter_valid)
    +--bridges--> [HooksValidator] (scripts_exist, scripts_executable, events_recognized)

[Phase-based TestCase model]
    +--replaces--> [v1 TestCase.layer field]
    +--routes-to--> [Static runner (validators)] when phase="static"
    +--routes-to--> [Behavioral runner (Agent SDK)] when phase="trigger"|"trace"|"conformance"|"compliance"

[Unified Spec Loader]
    +--requires--> [JSON Spec Parser v2]
    +--requires--> [Existing YAML Spec Loader (unchanged)]
    +--requires--> [Version/format detection logic]

[Generate Wizard Command]
    +--requires--> [JSON Spec Parser v2] (to validate generated output)
    +--requires--> [Harness Scanner] (existing, to scan target file)
    +--requires--> [Agent SDK ClaudeSDKClient]
    +--requires--> [Assertion Reference Documentation]
    +--requires--> [JSON Schema from Pydantic models]

[Schema Export Command]
    +--requires--> [Pydantic v2 Models with extra="forbid"]
    +--uses--> [model_json_schema()] from Pydantic

[Documentation]
    +--requires--> [Static Assertion Types] (to document them)
    +--requires--> [JSON Spec Parser v2] (to show valid spec format)
    +--feeds--> [Generate Wizard] (as system prompt context)
```

### Dependency Notes

- **Assertion-to-Validator Registry bridges new DSL to old validators:** This is the critical architectural piece. It maps declarative assertion keywords in JSON specs to existing validator `check()` methods. Without this bridge, every assertion needs a new implementation, defeating the purpose of reuse.
- **Phase-based routing is the dispatch mechanism:** The `phase` field on TestCase determines whether the test runs through the static pipeline (validators) or behavioral pipeline (Agent SDK). This is a routing concern, not a validation concern. The runner's dispatch logic changes; validators and executors do not.
- **Generate wizard depends on everything else being stable:** The wizard generates JSON specs, so the spec format must be finalized first. It references assertion documentation, so assertions must be documented first. It validates its own output, so the parser must work first. This is naturally the last feature to build.
- **Documentation feeds the wizard:** The assertion reference docs serve double duty: human-readable reference AND context for the Agent SDK's system prompt in the generate wizard. Write docs once, use them for both humans and Claude.
- **Schema export is a low-cost high-value side effect:** Since all v2 models are Pydantic, `model_json_schema()` generates a JSON Schema for free. This enables IDE autocompletion and feeds the wizard. Minimal implementation cost for significant DX improvement.

## MVP Definition

### Launch With (v2.0 Static Phase)

The minimum set of features that makes DSL v2 usable for static testing.

- [ ] **JSON spec parser v2** -- Parse `version: "2.0"` JSON files with `phase: "static"` routing. Pydantic models with `extra="forbid"`, discriminated union on phase and assertion type. This is the foundation.
- [ ] **Static assertion types** -- 6 assertion keywords mapping to existing validators: `imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`. No new validation logic needed; bridge to existing validators.
- [ ] **Assertion-to-validator registry** -- Maps assertion keywords to validator `check()` methods. Enables the JSON DSL to invoke existing v1 validator infrastructure without duplication.
- [ ] **Tight JSON validation with helpful errors** -- `extra="forbid"` on all models, typo-aware error messages with `difflib.get_close_matches()` suggestions, formatted error paths.
- [ ] **Unified spec loader** -- Detects file format (`.json` vs `.yaml`/`.yml`) and version (`"1.0"` vs `"2.0"`). Routes to appropriate parser. Both formats coexist in the same `.harness-test/tests/` directory.
- [ ] **`target` field for component filtering** -- Optional field on static test cases to scope assertions to a single component type.
- [ ] **`harness-test generate <harness-file>`** -- CLI command using Agent SDK `ClaudeSDKClient` to generate v2 JSON test specs from scanned harness content. Includes `--dry-run` for preview.
- [ ] **Assertion reference documentation** -- Complete reference for all static assertions with examples. Markdown file that also serves as wizard context.

### Add After Validation (v2.x)

Features to add once the static phase DSL is proven and users are writing v2 specs.

- [ ] **`harness-test schema` command** -- Export JSON Schema derived from Pydantic models for IDE autocompletion. Add when users report they want editor support while writing specs.
- [ ] **Template-based generate mode (zero tokens)** -- `harness-test generate --template` produces a skeleton JSON spec without calling Agent SDK. Add when users want generation without token cost.
- [ ] **`phase: "trigger"` assertion types** -- `skill_triggered`, `skill_not_triggered`, `no_skill_triggered`. Extends DSL to phase 1. Add when behavioral runner supports trigger detection.
- [ ] **`phase: "trace"` assertion types** -- `tool_sequence`, `tool_called` with `args_contain`/`before`/`after`, `tool_not_called`. Extends DSL to phase 2. Add when trace logging is implemented.
- [ ] **Batch generate for entire project** -- `harness-test generate --all` scans every harness component and generates a comprehensive test suite. Add when single-file generation is stable.

### Future Consideration (v3+)

Features to defer until the phased DSL model is fully populated.

- [ ] **`phase: "conformance"` and `phase: "compliance"` assertion types** -- Statistical and judge-based assertions. Requires N-run orchestration and LLM-as-judge infrastructure.
- [ ] **Cross-phase test orchestration** -- Run static, then trigger, then trace in sequence with cascading failure handling.
- [ ] **Visual spec editor in TUI** -- Textual-based editor for building JSON specs interactively. Requires TUI infrastructure.
- [ ] **Spec linting command** -- `harness-test lint` validates specs without running them. Useful for CI.

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| JSON spec parser v2 | HIGH | MEDIUM | P1 |
| Static assertion types (6 keywords) | HIGH | LOW | P1 |
| Assertion-to-validator registry | HIGH | MEDIUM | P1 |
| Tight JSON validation + error messages | HIGH | LOW | P1 |
| Unified spec loader (JSON + YAML) | HIGH | LOW | P1 |
| `target` field for component filtering | MEDIUM | LOW | P1 |
| `harness-test generate` wizard | HIGH | HIGH | P1 |
| Assertion reference documentation | HIGH | MEDIUM | P1 |
| Typo-aware error suggestions | MEDIUM | LOW | P1 |
| `harness-test schema` command | MEDIUM | LOW | P2 |
| Template-based generate (zero tokens) | MEDIUM | LOW | P2 |
| Progressive assertion syntax (string + object) | MEDIUM | MEDIUM | P2 |
| Dry-run generate with diff preview | MEDIUM | LOW | P2 |
| Trigger phase assertions | MEDIUM | MEDIUM | P2 |
| Trace phase assertions | MEDIUM | MEDIUM | P2 |
| Batch generate for full project | LOW | MEDIUM | P3 |
| Conformance/compliance assertions | LOW | HIGH | P3 |
| Cross-phase orchestration | LOW | HIGH | P3 |

**Priority key:**
- P1: Must have for v2.0 launch
- P2: Should have, add in v2.x when triggered by usage
- P3: Future consideration, requires additional infrastructure

## Competitor Feature Analysis

Focused on DSL format, schema validation, and generation wizard patterns -- the three domains of this milestone.

| Feature | promptfoo | DeepEval | Zerocode | Harness Test v2 |
|---------|-----------|----------|----------|-----------------|
| **Spec format** | YAML primary, JSON supported | Python code (no declarative DSL) | JSON and YAML DSL, zero coding | JSON v2 with `phase:` routing |
| **Schema strictness** | Lenient (unknown fields ignored) | N/A (code-based) | Lenient (flexible matching) | Strict (`extra="forbid"`, typo suggestions) |
| **Assertion syntax** | String shorthand + full objects | Python method calls | Declarative validators in JSON | String keywords + typed objects |
| **Assertion types (static)** | None (no static phase concept) | None | Schema validation only | 6 harness-specific assertions |
| **Validation errors** | Generic YAML parse errors | Python tracebacks | Generic JSON parse errors | Pydantic paths + typo suggestions + fix hints |
| **Test generation** | `promptfoo init` scaffolds config | Synthetic data generation | None | Agent SDK wizard with harness context |
| **Schema export** | OpenAPI-style docs | N/A | None | Pydantic `model_json_schema()` export |
| **Format versioning** | No explicit version field | N/A | No version field | `version: "2.0"` with discriminated routing |
| **Phase/layer concept** | None (all tests are behavioral) | None (metrics-based) | None (sequential steps) | 5 phases (static through compliance) |
| **Backward compatibility** | Breaking changes between versions | Semver on package | N/A | v1 YAML + v2 JSON coexist |

### Key Competitive Observations

1. **No competitor has a static validation phase in their DSL.** promptfoo, DeepEval, and Zerocode all assume tests involve LLM execution. Harness-test's `phase: "static"` is genuinely novel -- deterministic validation expressed as declarative assertions that cost zero tokens.

2. **Schema strictness is an underserved area.** promptfoo ignores unknown fields. Most tools produce unhelpful parse errors. Harness-test's combination of `extra="forbid"` + typo suggestions + field-path error messages is a clear DX advantage.

3. **Agent SDK-powered generation with harness context is unique.** promptfoo's `init` produces generic scaffolds. DeepEval generates synthetic data. Harness-test's wizard understands the actual harness content and generates semantically meaningful assertions, not just structural templates.

## Interaction Patterns for Key Features

### Generate Wizard Flow

The `harness-test generate <harness-file>` command follows this interaction pattern:

```
User: harness-test generate CLAUDE.md

1. CLI scans CLAUDE.md via existing scanner
2. CLI displays: "Found 12 rules, 3 sections, 2 imports in CLAUDE.md"
3. CLI initializes ClaudeSDKClient with:
   - system_prompt: assertion reference + JSON schema + generation instructions
   - allowed_tools: ["Read", "Write"]
   - cwd: project directory
4. CLI sends prompt: "Generate a v2 JSON test spec for this CLAUDE.md: [scanned content]"
5. Agent SDK streams response via Rich Live display
6. Claude writes .harness-test/tests/claude-md-tests.json via Write tool
7. CLI validates the generated file against v2 Pydantic models
8. CLI displays: "Generated 4 test cases with 11 assertions"
   - If validation fails: "Generated spec has errors, regenerating..."
```

### JSON Spec Validation Flow

When a user runs `harness-test run static` with v2 JSON specs:

```
1. Unified loader discovers .json files in .harness-test/tests/
2. For each .json file:
   a. Parse JSON (syntax errors caught here with line numbers)
   b. Check version field ("2.0" routes to v2 models)
   c. Validate via Pydantic with extra="forbid"
   d. On error: show field path, error message, typo suggestion
   e. On success: return typed TestSuite v2 model
3. For each test with phase: "static":
   a. Resolve target (component type filter or all)
   b. For each assertion keyword:
      - Look up in assertion-to-validator registry
      - Call corresponding validator.check() method
      - Collect findings
   c. Return results in same ValidationResult format as v1
4. CLI renders results via existing render_validation_table()
```

## Sources

### Test DSL and Schema Validation
- [JSON Schema](https://json-schema.org/) -- Vocabulary for JSON data validation
- [Pydantic JSON Schema generation](https://docs.pydantic.dev/latest/concepts/json_schema/) -- `model_json_schema()` for schema export
- [Pydantic Strict Mode](https://docs.pydantic.dev/latest/concepts/strict_mode/) -- `ConfigDict(strict=True)` for type enforcement
- [Pydantic Configuration](https://docs.pydantic.dev/latest/api/config/) -- `extra="forbid"` for unknown field rejection
- [Pydantic Unions](https://docs.pydantic.dev/latest/concepts/unions/) -- Discriminated unions for assertion/phase typing
- [promptfoo Assertions Reference](https://www.promptfoo.dev/docs/configuration/expected-outputs/) -- 30+ assertion types, string shorthand + object syntax
- [promptfoo Configuration](https://www.promptfoo.dev/docs/configuration/guide/) -- YAML/JSON config structure, test case format
- [Zerocode YAML DSL](https://github.com/authorjapps/zerocode/wiki/YAML-DSL-For-Test-Scenarios) -- Zero-coding declarative test scenarios
- [DeepEval Test Cases](https://deepeval.com/docs/evaluation-test-cases) -- Python-based test case configuration
- [JSON Validation Best Practices 2025](https://dataformatterpro.com/blog/complete-json-validation-guide-2025/) -- Schema validation patterns
- [Backward Compatibility in Schema Evolution](https://www.dataexpert.io/blog/backward-compatibility-schema-evolution-guide/) -- Additive changes, version discrimination

### Agent SDK and Generation
- [Claude Agent SDK Python Reference](https://platform.claude.com/docs/en/agent-sdk/python) -- `ClaudeSDKClient`, `ClaudeAgentOptions`, tools, permissions
- [Claude Agent SDK Overview](https://platform.claude.com/docs/en/agent-sdk/overview) -- Architecture, built-in tools, custom tools
- [Claude Agent SDK Deep Dive](https://medium.com/@shivanshmay2019/claude-agent-sdk-deep-dive-what-it-means-to-use-claude-code-as-a-library-773aea121787) -- Production patterns for SDK usage
- [PostHog: What the AI Wizard taught us about LLM code generation](https://posthog.com/blog/correct-llm-code-generation) -- Practical patterns for AI-assisted generation at scale

---
*Feature research for: DSL v2 Static Phase, JSON test specs, schema validation, generate wizard*
*Researched: 2026-04-04*
