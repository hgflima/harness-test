# Pitfalls Research

**Domain:** YAML-to-JSON DSL migration, Pydantic strict validation, Agent SDK generate wizard, documentation-as-source-of-truth
**Researched:** 2026-04-04
**Confidence:** HIGH (codebase analysis + official docs + verified SDK issues)

## Critical Pitfalls

### Pitfall 1: v1/v2 Spec Coexistence Breaks Discriminated Union Routing

**What goes wrong:**
The v1 `TestSuite` model uses `version: "1.0"` with `layer` field on test cases and `assertions` as the field name. The v2 DSL uses `version: "2.0"` with `phase` field and `assert` as the field name. If both versions coexist (migration period), a naive union `TestSuiteV1 | TestSuiteV2` discriminated on `version` will fail silently when a v2 spec contains a typo in the version field (e.g., `version: "2"` instead of `"2.0"`), routing it to v1 parsing and producing confusing errors about missing `layer` field instead of telling the user their version string is wrong.

**Why it happens:**
Pydantic discriminated unions match on exact Literal values. The discriminator field `version` with `Literal["1.0"]` vs `Literal["2.0"]` has no fallback. An unrecognized version value produces a generic "no match" error that lists all variants' failures, burying the real issue. This is documented as a known UX problem in [pydantic/pydantic#11043](https://github.com/pydantic/pydantic/issues/11043) where error paths become duplicated/nested with discriminated unions.

**How to avoid:**
Do NOT use a discriminated union for version routing. Instead, write an explicit version dispatcher function in `spec_loader.py` that reads the `version` field first, validates it against known versions, and only then routes to the correct model. This gives a single, clear error: "Unknown spec version '2'. Supported: 1.0, 2.0".

```python
def load_spec(raw_data: dict) -> TestSuiteV1 | TestSuiteV2:
    version = raw_data.get("version", "1.0")
    if version == "1.0":
        return TestSuiteV1.model_validate(raw_data)
    elif version == "2.0":
        return TestSuiteV2.model_validate(raw_data)
    else:
        raise ValueError(f"Unknown spec version '{version}'. Supported: 1.0, 2.0")
```

**Warning signs:**
- Users report "confusing validation errors" when writing v2 specs
- Error messages mention fields from the wrong version
- Tests fail silently because wrong model parsed the spec

**Phase to address:**
Phase 1 (JSON DSL parser) -- this is the first thing the parser must handle correctly.

---

### Pitfall 2: `extra="forbid"` Breaks Existing YAML Specs on Upgrade

**What goes wrong:**
Adding `model_config = ConfigDict(extra="forbid")` to the v2 `TestSuite` model for "tight validation" will reject any unexpected fields. But if this is also applied to the base models or v1 models during refactoring, existing v1 YAML specs that have extra metadata fields users may have added will suddenly fail validation on upgrade. Even for v2, the DSL design doc shows `target: hooks` as an optional field on static tests -- if this field is forgotten in the Pydantic model but present in the spec, `extra="forbid"` rejects the entire spec instead of ignoring the field.

**Why it happens:**
Pydantic's `extra="forbid"` is all-or-nothing per model. The v2 DSL has phase-specific optional fields (`target`, `runs`, `pass_rate`, `judge`, `context`) that only apply to certain phases. If the model does not account for every possible field across all phases, forbid rejects specs that are actually valid. Additionally, `extra="forbid"` does NOT propagate to nested models automatically -- it must be set on every model in the hierarchy.

**How to avoid:**
1. Apply `extra="forbid"` ONLY to v2 models, never retrofit onto v1 models
2. Use a phased approach: create a union model per phase where each phase model includes only its valid fields plus `extra="forbid"`, rather than one mega-model with all fields optional
3. Test with ALL example specs from the DSL design doc before shipping
4. When adding `extra="forbid"` to nested models (assertions, judge config), do it explicitly on each -- it does not inherit

**Warning signs:**
- Users report "extra fields not permitted" on specs that look correct
- Fields from the DSL design doc are not represented in the Pydantic model
- Nested models accept extra fields despite parent having `extra="forbid"`

**Phase to address:**
Phase 1 (JSON DSL parser) -- model design must account for all phase-specific fields from day one.

---

### Pitfall 3: `assert` as Field Name Collides with Python Keyword

**What goes wrong:**
The DSL v2 design uses `assert:` as the key for test assertions (visible in the design doc examples). In Python, `assert` is a reserved keyword and cannot be used as a Pydantic field name directly. Writing `assert: list[Assertion]` in a model is a SyntaxError.

**Why it happens:**
The DSL was designed from the user's perspective (clean YAML/JSON syntax) without considering Python model constraints. This is a common trap when DSL design and implementation language have keyword conflicts.

**How to avoid:**
Use Pydantic's `Field(alias="assert")` to map the JSON/YAML key `assert` to a Python-safe field name like `assertions` (matching the v1 naming). This requires `model_config = ConfigDict(populate_by_name=True)` to allow both the alias and the field name to work.

```python
class TestCaseV2(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    name: str
    phase: Literal["static", "trigger", "trace", "conformance", "compliance"]
    assertions: list[StaticAssertion] = Field(alias="assert", default=[])
```

**Warning signs:**
- SyntaxError during model definition
- Validation errors saying `assert` field is missing when users provide it
- Serialization outputs `assertions` instead of `assert` in generated JSON

**Phase to address:**
Phase 1 (JSON DSL parser) -- must be resolved in the model definition itself.

---

### Pitfall 4: Agent SDK Session Leaks in Generate Wizard Multi-Turn Flow

**What goes wrong:**
The `harness-test generate` wizard uses `ClaudeSDKClient` for multi-turn conversation (gather info, generate spec, refine). If the wizard crashes mid-conversation, the SDK session is not cleaned up. Worse, [Issue #560](https://github.com/anthropics/claude-agent-sdk-python/issues/560) documents that `ClaudeSDKClient` does not isolate context between different `session_id` values within a single long-lived client -- context from one generate session can leak into another.

**Why it happens:**
The SDK persists sessions as `.jsonl` files under `~/.claude/projects/<encoded-cwd>/`. Unlike `query()` which creates fresh sessions, `ClaudeSDKClient` maintains state. If the wizard is interrupted (Ctrl+C, crash, timeout), the async context manager's `disconnect()` may not fire. Orphaned session files accumulate. And per Issue #560, even explicit session ID changes do not fully reset context within a single client instance.

**How to avoid:**
1. Use `query()` (not `ClaudeSDKClient`) for the generate wizard -- each step is a fresh session with explicit context passed as prompt text
2. If multi-turn is needed, use separate `query()` calls with `resume=session_id` between steps, capturing the session ID from `ResultMessage`
3. Wrap all SDK calls in try/finally with explicit cleanup
4. Set `max_turns` and `max_budget_usd` to prevent runaway generation sessions
5. Never reuse a single `ClaudeSDKClient` instance across different logical wizard runs

```python
# GOOD: Fresh query per wizard step, pass context explicitly
session_id = None
async for msg in query(prompt=f"Analyze {harness_file}. Context: {context}",
                       options=ClaudeAgentOptions(max_turns=5, max_budget_usd=0.50)):
    if isinstance(msg, ResultMessage):
        session_id = msg.session_id
        result = msg.result

# Follow-up with resume
async for msg in query(prompt="Generate the test spec JSON based on your analysis",
                       options=ClaudeAgentOptions(resume=session_id, max_turns=5)):
    ...
```

**Warning signs:**
- Growing disk usage in `~/.claude/projects/`
- Wizard produces output referencing a previous user's harness file
- Token costs higher than expected for simple generations

**Phase to address:**
Phase 3 (generate wizard) -- but architecture decision must be made in Phase 1 design.

---

### Pitfall 5: Rate Limit Crashes Kill Generate Wizard Mid-Conversation

**What goes wrong:**
[Issue #603](https://github.com/anthropics/claude-agent-sdk-python/issues/603) documents that `rate_limit_event` messages from the CLI cause `MessageParseError` in the Python SDK, terminating the async generator. For `query()` this means a single lost call. For the generate wizard, this means the entire multi-step flow crashes after the user has already provided input, losing all progress.

**Why it happens:**
The Python SDK's `_read_messages()` does not filter `rate_limit_event` before parsing. The TypeScript SDK handles this correctly. Claude Code Pro/Max users hit rate limits frequently during peak hours. The wizard's multi-turn nature means it makes several SDK calls in sequence -- any one can trigger this.

**How to avoid:**
1. Pin to an SDK version where this is fixed (check CHANGELOG.md before each release)
2. Until fixed, wrap every `query()` call in retry logic with exponential backoff
3. Save wizard state (gathered context, partial specs) to disk after each successful step so recovery is possible
4. Implement a checkpoint-resume pattern: if the wizard crashes, `harness-test generate --resume` can pick up from the last saved state

```python
async def safe_query(prompt: str, options: ClaudeAgentOptions, retries: int = 3):
    for attempt in range(retries):
        try:
            result_text = ""
            async for msg in query(prompt=prompt, options=options):
                if isinstance(msg, ResultMessage):
                    result_text = msg.result or ""
            return result_text
        except Exception as e:
            if "rate_limit" in str(e).lower() or "MessageParseError" in str(e):
                if attempt < retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
            raise
```

**Warning signs:**
- `MessageParseError: Unknown message type: rate_limit_event` in logs
- Wizard crashes intermittently during peak hours
- Users report "lost my generation progress"

**Phase to address:**
Phase 3 (generate wizard) -- retry logic must be built into the executor from the start.

---

### Pitfall 6: v1 Assertion Union Cannot Accept v2 Static Assertions Without Breaking Existing Tests

**What goes wrong:**
The v1 `Assertion` discriminated union has 6 variants (`output_contains`, `output_not_contains`, `output_matches`, `tool_called`, `tool_not_called`, `exit_code`). The v2 DSL introduces new static assertion types (`imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`). If these are added to the same `Assertion` union, the discriminator `type` field now has 12+ possible values. The v1 test runner receives v2 assertion types it cannot evaluate, and the v2 static runner receives v1 behavioral assertions it should not process.

**Why it happens:**
The temptation is to put all assertion types in one union for "simplicity." But assertions are phase-specific -- static assertions are evaluated by validators (zero tokens), while behavioral assertions are evaluated by the runner (token cost). Mixing them in one union loses this critical semantic boundary.

**How to avoid:**
Create separate assertion unions per phase:
- `StaticAssertion` -- union of `imports_resolve`, `no_duplicate_rules`, etc.
- `BehavioralAssertion` -- existing v1 union (renamed)
- `TriggerAssertion`, `TraceAssertion`, `ConformanceAssertion`, `ComplianceAssertion` -- future phases

Each `TestCase` variant (keyed on `phase`) uses the appropriate assertion union. The phase field determines which assertion types are valid -- enforced at the type level, not at runtime.

**Warning signs:**
- Runtime errors "unknown assertion type" when running static tests
- Behavioral test runner receives assertion types it cannot evaluate
- Tests pass validation but fail at execution with cryptic evaluator errors

**Phase to address:**
Phase 1 (JSON DSL parser) -- the assertion type hierarchy must be designed correctly before any assertions are implemented.

---

### Pitfall 7: Validators v1 Become Orphaned When Static Assertions Take Over

**What goes wrong:**
The v1 architecture has 5 validators (`claude_md`, `hooks`, `references`, `rules`, `skills`) that run via `validate_all()`. The v2 DSL introduces declarative static assertions (`imports_resolve`, `scripts_exist`, etc.) that describe what to check. The migration trap: developers build the v2 assertion evaluators from scratch instead of delegating to the existing validators, duplicating logic. Or worse, they wire v2 assertions to validators but the validator API (`check(component, components, project_root) -> list[Finding]`) does not match the assertion API (`evaluate(component) -> bool`), leading to an awkward adapter layer.

**Why it happens:**
The v1 validators produce `Finding` objects with severity/suggestion/rule_id -- rich diagnostic output. The v2 assertions produce pass/fail booleans. These are fundamentally different interfaces. The temptation is to pick one and rewrite the other, but both are needed: assertions for DSL-driven testing, validators for diagnostic richness.

**How to avoid:**
Make validators the execution engine, assertions the declarative interface. Each static assertion type maps to a specific validator rule. The v2 static runner translates `assert: [imports_resolve]` into "run the `ReferencesValidator` and check that no ERROR findings exist for rule `imports_resolve`." This preserves all existing validator logic and error messages.

```python
ASSERTION_TO_VALIDATOR_RULE = {
    "imports_resolve": ("references", "REF-001"),
    "no_duplicate_rules": ("rules", "RULE-001"),
    "frontmatter_valid": ("skills", "SKILL-001"),
    "scripts_exist": ("hooks", "HOOK-001"),
    "scripts_executable": ("hooks", "HOOK-002"),
    "events_recognized": ("hooks", "HOOK-003"),
}
```

**Warning signs:**
- Two code paths checking the same thing (validator + assertion evaluator)
- Static assertion fails but `harness-test run static` passes (or vice versa)
- Changes to validator logic not reflected in assertion results

**Phase to address:**
Phase 2 (validator migration) -- this is the central design decision of the migration phase.

---

### Pitfall 8: Documentation Drift Between Generated Specs and Assertion Reference

**What goes wrong:**
The generate wizard reads documentation to understand what assertions are available. If the documentation says `imports_resolve` is valid but the Pydantic model expects `resolve_imports`, the wizard generates specs that fail validation. Users follow the docs, get validation errors, and lose trust in both the docs and the tool.

**Why it happens:**
Documentation-as-source-of-truth requires the documentation to be the ACTUAL source from which code is derived. In practice, code evolves (field renamed, assertion added) and docs lag behind. The generate wizard amplifies this because it uses docs as its prompt context -- stale docs produce stale generated specs.

**How to avoid:**
1. Generate the assertion reference documentation FROM the Pydantic models, not the other way around. A script extracts `Literal` values, field descriptions, and type info from the model definitions and produces the reference docs.
2. The generate wizard's system prompt should include the actual Pydantic model schema (`TestSuiteV2.model_json_schema()`), not prose documentation.
3. Add a CI check: parse the docs, extract assertion names, compare against model `Literal` values. Any mismatch fails the build.

```python
# Generate assertion reference from models
def generate_assertion_reference():
    schema = TestSuiteV2.model_json_schema()
    # Extract assertion types from discriminated union definitions
    # Write to docs/assertions.md
```

**Warning signs:**
- Generated specs fail validation with "unknown assertion type"
- Docs mention assertions not in the codebase (or vice versa)
- Users report "the example in the docs doesn't work"

**Phase to address:**
Phase 4 (documentation) -- but the schema-first generation approach must be decided in Phase 1.

---

### Pitfall 9: JSON Parsing Loses YAML-Specific Features Users Depend On

**What goes wrong:**
The v2 DSL is JSON-based, but the v1 DSL was YAML. Users who have existing v1 YAML specs with comments (inline documentation), anchors/aliases (DRY patterns), and multi-line strings (long prompts) will find that JSON equivalents are significantly more verbose and lose all comments. A "migration tool" that converts YAML to JSON strips comments silently, losing documentation that users embedded in their test specs.

**Why it happens:**
JSON has no comment syntax, no anchor/alias mechanism, and requires explicit `\n` for multi-line strings. These are fundamental format limitations, not implementation bugs. The DSL design doc shows examples in YAML despite describing a "JSON DSL" -- this ambiguity suggests the format decision may not be fully settled.

**How to avoid:**
1. Support BOTH formats: `.json` files use JSON parser, `.yaml`/`.yml` files use ruamel.yaml parser. Both produce the same Pydantic models. This is low-cost (the YAML parser already exists) and avoids forcing migration.
2. If JSON-only is chosen: provide a `harness-test migrate` command that converts YAML to JSON with comments extracted as `description` fields on tests and warnings about lost features.
3. Never silently drop data -- if a YAML spec uses anchors, the migration tool should expand them and warn the user.

**Warning signs:**
- Users refuse to adopt v2 because they lose comments
- Converted specs are 3-4x longer than YAML originals
- Users maintain parallel YAML/JSON specs (maintenance nightmare)

**Phase to address:**
Phase 1 (JSON DSL parser) -- format support decision must be made before any specs are written.

---

### Pitfall 10: `phase` vs `layer` Field Rename Creates Silent v1 Breakage

**What goes wrong:**
The v1 model uses `layer: Literal["static", "behavioral", "statistical"]` on `TestCase`. The v2 design uses `phase: Literal["static", "trigger", "trace", "conformance", "compliance"]`. If the spec loader is updated to accept `phase` but forgets to keep `layer` as a backward-compatible alias, ALL existing v1 behavioral test specs break silently -- the parser either rejects them (if `phase` is required) or defaults them to the wrong phase.

The runner at line 57 of `runner/__init__.py` checks `if test.layer != "behavioral": continue` -- if v2 tests use `phase` instead of `layer`, the runner skips them entirely with no error.

**Why it happens:**
Field renames across DSL versions are one of the most common migration bugs. The rename is clean in isolation but has tendrils throughout the codebase: `spec_loader.py`, `runner/__init__.py`, `cli.py` (layer argument), `_run_behavioral()`, and the `TestResult` model all reference `layer`.

**How to avoid:**
1. In v2 models, use `phase` as the canonical field. In v1 models, keep `layer`.
2. The version dispatcher (from Pitfall 1) routes to the correct model, so both fields coexist safely in their respective model versions.
3. Add a deprecation path: if a v1 spec is loaded, log a warning suggesting migration to v2.
4. The runner must handle BOTH field names during the transition: check `phase` first, fall back to `layer`.
5. Add explicit tests: load a v1 spec, verify it runs. Load a v2 spec, verify it runs. Load both in the same project, verify both run.

**Warning signs:**
- `harness-test run behavioral` reports "0 tests found" after upgrade
- Tests silently skipped with no error message
- v1 specs fail with "field required: phase"

**Phase to address:**
Phase 1 + Phase 2 -- model design in Phase 1, runner integration in Phase 2.

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Single mega-model for all phases | Less code, one model to maintain | Impossible to enforce phase-specific field constraints; `extra="forbid"` cannot work because every phase's optional fields must be present | Never -- phase-specific models are essential |
| Keeping v1 YAML as the only format | No parser work needed | Blocks JSON schema validation, blocks IDE autocomplete via JSON Schema, blocks generate wizard output | Only if v2 is abandoned entirely |
| Hardcoding assertion names in wizard prompt | Quick wizard implementation | Docs/code/wizard diverge; adding new assertion requires 3 changes | Only for initial prototype; replace with schema-derived prompts before shipping |
| Using `model_construct()` to skip validation | Faster test execution | Bypasses `extra="forbid"` entirely (documented Pydantic behavior); invalid specs pass silently | Never in production code; acceptable only in test fixtures |
| Sharing one `ClaudeSDKClient` across wizard steps | Saves reconnection overhead | Session leak risk per Issue #560; context contamination between unrelated generations | Never -- use `query()` with `resume` instead |
| Storing wizard state only in SDK session | No state management code | Session files are machine-local, not portable; crash loses all progress; no way to inspect partial state | Never -- save wizard state as structured JSON alongside spec output |

## Integration Gotchas

Common mistakes when connecting to external services and libraries.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Agent SDK `query()` for wizard | Not setting `max_turns` -- wizard generation can spin into 20+ turns of self-refinement, burning tokens | Set `max_turns=5` and `max_budget_usd=0.50` for generation steps; let user explicitly ask for more |
| Agent SDK `setting_sources` | Using `setting_sources=["project"]` during generate -- the wizard loads the target CLAUDE.md and follows its instructions instead of generating specs about it | Use `setting_sources=[]` (empty) for the generate wizard so it operates as a clean agent, reading the harness file via Read tool rather than loading it as instructions |
| ruamel.yaml + JSON coexistence | Using `json.loads()` for JSON and `yaml.load()` for YAML in the same loader -- ruamel.yaml actually parses JSON too (JSON is valid YAML), leading to ambiguous behavior when a file has `.yaml` extension but JSON content | Use file extension to determine parser: `.json` -> `json.loads()`, `.yaml`/`.yml` -> `yaml.load()`. Never auto-detect format from content. |
| Pydantic `model_json_schema()` for wizard context | Assuming the JSON Schema output is human-readable enough for an LLM prompt -- Pydantic's schema output includes `$defs`, `allOf`, `discriminator` objects that confuse LLMs | Post-process the schema into a simplified reference format before injecting into wizard prompts. Extract assertion type names, required fields, and descriptions into a flat list. |
| Pydantic `extra="forbid"` + `Field(alias=...)` | Setting `extra="forbid"` but forgetting `populate_by_name=True` -- users who use the Python field name instead of the alias get "extra field" errors | Always pair `extra="forbid"` with `populate_by_name=True` when using aliases |
| Agent SDK `permission_mode` for wizard | Using `"acceptEdits"` for generate -- the wizard should READ the harness file but never WRITE to the project during generation | Use `permission_mode="plan"` or set `allowed_tools=["Read", "Glob", "Grep"]` (read-only) for the analysis step; only allow Write when saving the generated spec |

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Loading all specs then filtering by phase | Slow startup for large test suites | Add `phase` filter to `discover_test_specs()` -- skip parsing files that don't match requested phase (check first few lines for `phase:` or `"phase":` before full parse) | 50+ spec files, each with 20+ tests |
| Validating all components for every static test | Redundant work when test targets a specific component | Cache `validate_all()` results and let assertions query the cache by component/rule | 100+ components across a monorepo |
| Agent SDK session file accumulation from wizard runs | Disk fills up with orphaned `.jsonl` session files under `~/.claude/projects/` | Implement cleanup: delete session files after successful generation, or add `harness-test cleanup` command | 100+ wizard runs in a single project |
| Eagerly loading all assertion evaluators at import time | Slow import even when running a single phase | Lazy-load phase-specific evaluators. Static evaluators should not import Agent SDK. | When Agent SDK import itself takes 2+ seconds (it spawns a subprocess) |

## Security Mistakes

Domain-specific security issues relevant to a testing framework that executes LLM agents.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Generate wizard writes spec files to arbitrary paths | Path traversal -- wizard could overwrite project files if LLM hallucinates a file path | Validate output path: must be under `.harness-test/tests/` and have `.json` or `.yaml` extension. Use `Path.resolve()` and check `is_relative_to()`. |
| Wizard prompt includes sensitive content from scanned CLAUDE.md | API keys or secrets embedded in CLAUDE.md rules get sent to the LLM via wizard prompt | Scrub known secret patterns (API keys, tokens, passwords) from harness content before injecting into wizard prompts. Warn user if secrets detected. |
| Test specs with `setup` commands run arbitrary shell | Malicious test spec could `rm -rf /` in setup step | Document that test specs are code and should be reviewed. Do not auto-run specs generated by the wizard without user confirmation. Keep existing `check=True` for setup but add path sandboxing if feasible. |
| Generated specs stored with `0644` permissions | Other users on shared machines can read test specs that may contain prompts with proprietary context | Create generated files with `0600` permissions. Spec files in `.harness-test/tests/` should be owner-readable only by default. |

## UX Pitfalls

Common user experience mistakes when building a DSL migration and code generation wizard.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Requiring JSON-only for v2 with no YAML option | Users with existing YAML specs feel forced to rewrite everything; adoption resistance | Support both formats. JSON for new specs (IDE autocomplete via JSON Schema), YAML for existing specs (backward compat). |
| Wizard asks too many questions before generating | User fatigue -- users want to see output fast, then refine | Generate a spec from the harness file with zero questions, show it, then ask "What would you like to change?" -- output-first, refine-second. |
| Validation errors show Pydantic internals | `1 validation error for TestSuiteV2 tests -> 0 -> assert -> 0 -> tagged-union[union[...]]` is unreadable | Translate Pydantic errors into user-friendly messages: "Test 'imports resolvem', assertion 1: unknown assertion type 'import_resolve'. Did you mean 'imports_resolve'?" |
| No migration path -- users must rewrite specs manually | High friction kills adoption; users stick with v1 forever | Provide `harness-test migrate` that converts v1 YAML to v2 JSON/YAML with clear warnings about changes (layer->phase, assertions->assert) |
| JSON Schema not published for IDE support | Users write JSON specs with no autocomplete, no inline validation | Generate and publish a JSON Schema file from `TestSuiteV2.model_json_schema()`. Ship it in the package and reference it via `$schema` in generated specs. |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **v2 parser:** Does it handle v1 specs gracefully? Test with the existing `sample-claude-md.yaml` -- it must still load and run.
- [ ] **`extra="forbid"`:** Is it set on ALL nested models (TestConfig, assertion types, SetupStep, judge config), not just the top-level TestSuite?
- [ ] **`assert` alias:** Does serialization output `assert` (not `assertions`) when writing generated specs? Test `model_dump(by_alias=True)`.
- [ ] **Phase-specific assertions:** Can a `static` test only contain static assertions? Does validation reject `output_contains` in a static test?
- [ ] **Generate wizard:** Does it work with BOTH auth methods (Claude Code subscription AND API key)? The existing `detect_auth()` must gate wizard availability.
- [ ] **Generate wizard:** Does it set `setting_sources=[]` to avoid loading the target CLAUDE.md as its own instructions?
- [ ] **Error messages:** Are ALL Pydantic validation errors translated to user-friendly format? Test with typos in assertion names, missing required fields, wrong phase values.
- [ ] **JSON Schema file:** Is it generated from the Pydantic model and included in the package distribution?
- [ ] **Runner integration:** Does `run_tests()` handle v2 specs with `phase: "static"` by routing to validators (not trying to call Agent SDK)?
- [ ] **Backward compat test:** Run the full existing test suite (218 tests) after v2 changes -- zero regressions.

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| v1/v2 union routing produces confusing errors | LOW | Replace union with explicit version dispatcher function. All tests pass because the underlying models are unchanged. |
| `extra="forbid"` breaks existing specs | MEDIUM | Add the missing fields to the model, or remove `extra="forbid"` from the affected model and add it back after all fields are accounted for. Requires re-testing all specs. |
| `assert` keyword collision | LOW | Add `Field(alias="assert")` and `populate_by_name=True`. No data migration needed. |
| Session leaks from wizard | LOW | Run cleanup script to delete orphaned session files. Switch from `ClaudeSDKClient` to `query()` + `resume`. |
| Rate limit crash kills wizard | MEDIUM | Add retry logic. If wizard state was not saved, user must restart. Implement checkpoint-resume to reduce future impact. |
| Assertion union pollution | HIGH | Refactor into per-phase assertion unions. Requires changing model definitions, test runner, and all assertion evaluators. Do this before shipping, not after. |
| Validator orphaning (duplicate logic) | HIGH | Delete duplicate evaluator code, wire assertions to validators. Requires careful testing to ensure parity. |
| Doc drift in wizard prompts | MEDIUM | Switch to schema-derived prompts. Regenerate docs from models. Add CI check for drift. |
| JSON format losing YAML features | LOW | Add YAML support to v2 parser (already exists for v1). No code deletion needed. |
| `phase` vs `layer` breakage | MEDIUM | Add `layer` as alias for `phase` with deprecation warning. Update runner to check both fields. Grep codebase for all `layer` references. |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| v1/v2 union routing (#1) | Phase 1: JSON DSL parser | Load v1 spec, load v2 spec, load malformed version -- all produce correct behavior |
| `extra="forbid"` breakage (#2) | Phase 1: JSON DSL parser | Test every example from DSL design doc; test existing v1 spec still loads |
| `assert` keyword (#3) | Phase 1: JSON DSL parser | `TestCaseV2(assert=[...])` works in both Python construction and JSON deserialization |
| Session leaks (#4) | Phase 3: generate wizard | Run wizard 10 times, check disk usage of `~/.claude/projects/`; verify no cross-session contamination |
| Rate limit crashes (#5) | Phase 3: generate wizard | Simulate rate limit (mock SDK) -- wizard retries and completes; state is checkpointed |
| Assertion union pollution (#6) | Phase 1: JSON DSL parser | Static test with `output_contains` assertion fails validation; behavioral test with `imports_resolve` fails validation |
| Validator orphaning (#7) | Phase 2: validator migration | Change a validator rule, verify the corresponding assertion result changes. Zero duplicate code paths. |
| Documentation drift (#8) | Phase 4: documentation | CI check: parse docs, compare against model schema. Add/remove assertion, verify docs update. |
| JSON loses YAML features (#9) | Phase 1: JSON DSL parser | v1 YAML spec with comments loads without error; `.json` and `.yaml` extensions both work for v2 |
| `phase` vs `layer` rename (#10) | Phase 1 + Phase 2 | Existing 218 tests pass; v1 specs with `layer` run; v2 specs with `phase` run |

## Sources

- [Pydantic v2 Strict Mode docs](https://docs.pydantic.dev/latest/concepts/strict_mode/) -- HIGH confidence
- [Pydantic v2 Configuration docs (extra="forbid")](https://docs.pydantic.dev/latest/api/config/) -- HIGH confidence
- [Pydantic issue #11043: Poor error messages with discriminated unions](https://github.com/pydantic/pydantic/issues/11043) -- HIGH confidence
- [Pydantic v2 Unions docs](https://docs.pydantic.dev/latest/concepts/unions/) -- HIGH confidence
- [Claude Agent SDK Python reference](https://platform.claude.com/docs/en/agent-sdk/python) -- HIGH confidence
- [Claude Agent SDK sessions documentation](https://platform.claude.com/docs/en/agent-sdk/sessions) -- HIGH confidence
- [SDK Issue #560: ClaudeSDKClient session isolation failure](https://github.com/anthropics/claude-agent-sdk-python/issues/560) -- HIGH confidence
- [SDK Issue #603: rate_limit_event crashes Python SDK](https://github.com/anthropics/claude-agent-sdk-python/issues/603) -- HIGH confidence
- [SDK Issue #337: @filepath syntax not supported, agents silently dropped](https://github.com/anthropics/claude-agent-sdk-python/issues/337) -- HIGH confidence
- [YAML to JSON CI migration pitfalls](https://dev.to/jsonviewertool/yaml-to-json-in-ci-pipelines-why-it-breaks-more-often-than-you-expect-3in2) -- MEDIUM confidence
- [PostHog: LLM code generation at scale](https://posthog.com/blog/correct-llm-code-generation) -- MEDIUM confidence
- [Documentation drift and spec-driven development](https://www.cinfinitysolutions.com/limitless-blog/version-drift-doc-chaos) -- MEDIUM confidence
- Codebase analysis: `src/harness_test/models/test_spec.py`, `spec_loader.py`, `runner/__init__.py`, `validator/__init__.py` -- HIGH confidence (direct source code)

---
*Pitfalls research for: DSL v2 Static Phase -- YAML-to-JSON migration, Pydantic strict validation, Agent SDK generate wizard*
*Researched: 2026-04-04*
