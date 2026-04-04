# Stack Research: v2.0 DSL v2 Static Phase

**Domain:** JSON-based DSL v2 parsing, strict validation, Agent SDK-powered test generation wizard
**Researched:** 2026-04-04
**Confidence:** HIGH

> **Scope:** This research covers ONLY stack additions/changes for v2.0 features.
> Existing validated stack (Python 3.12+, Typer, Pydantic 2.x, ruamel.yaml, Rich, Claude Agent SDK, pytest, ruff, pyright) is NOT re-researched.

## Key Finding: Zero New Dependencies Required

The v2.0 DSL v2 Static Phase requires **no new pip dependencies**. Every capability needed is already available through the existing Pydantic 2.12+ and Claude Agent SDK 0.1.55+ stack. The work is purely in how we use them.

## Stack Additions for v2.0

### New Capabilities from Existing Dependencies

| Capability | Provided By | Version | How It's Used |
|------------|-------------|---------|---------------|
| Strict JSON validation | Pydantic `ConfigDict(strict=True, extra='forbid')` | >=2.12 (installed: 2.12.5) | DSL v2 models reject unknown fields and refuse type coercion |
| JSON Schema generation | Pydantic `model_json_schema()` | >=2.12 (installed: 2.12.5) | Export DSL v2 schema for documentation and editor autocompletion |
| JSON file parsing | Python stdlib `json` | 3.12+ | Load `.json` test spec files alongside YAML |
| Discriminated union dispatch | Pydantic `Annotated[..., Field(discriminator="phase")]` | >=2.12 (installed: 2.12.5) | Route test cases to phase-specific assertion models |
| Agent SDK wizard | `claude-agent-sdk` `query()` | >=0.1.55 (installed: 0.1.55) | One-shot test generation from harness file analysis |
| Structured output from wizard | Pydantic `model_validate_json()` | >=2.12 (installed: 2.12.5) | Parse Agent SDK wizard output into DSL v2 models |
| YAML backward compat | `ruamel.yaml` | >=0.19 (installed: 0.19.1) | Continue loading v1 YAML specs; write generated specs as YAML |

### No New Dependencies

The following were evaluated and rejected because existing stack covers the need:

| Considered | Why Not Needed | What to Use Instead |
|------------|----------------|---------------------|
| `jsonschema` (standalone) | Already a transitive dep (4.26.0 via mcp), but NOT needed for v2.0 Static Phase. The `output_json_schema` assertion is Phase 3 (conformance), out of scope. | Pydantic `extra='forbid'` + `strict=True` handles all DSL validation |
| `json-schema-to-pydantic` | Generates Pydantic models from JSON Schema at runtime. We define models in code -- no need for dynamic generation. | Hand-written Pydantic models with `ConfigDict` |
| `datamodel-code-generator` | Generates Python code from JSON Schema. Same rationale -- we write our own models. | Hand-written Pydantic models |
| `cerberus` / `voluptuous` | Alternative validation libraries. Pydantic already does everything they do, faster (Rust core). | Pydantic 2.x |
| `strictyaml` | Schema-validated YAML parsing. Pydantic handles validation after YAML parsing, making strictyaml redundant. | `ruamel.yaml` parse + Pydantic validate |

## Pydantic Configuration for DSL v2 Tight Validation

### The Core Pattern: Strict Base Model

All DSL v2 models should inherit from a strict base that rejects unknown fields and refuses type coercion:

```python
from pydantic import BaseModel, ConfigDict

class StrictBase(BaseModel):
    """Base for all DSL v2 models. Rejects unknown fields, refuses coercion."""
    model_config = ConfigDict(
        strict=True,       # No type coercion (str "5" won't become int 5)
        extra="forbid",    # Unknown fields raise ValidationError
        validate_default=True,  # Even defaults get validated
    )
```

**Why each setting matters:**
- `strict=True` -- Prevents silent type coercion. A user who writes `timeout: "60"` (string) gets an immediate error instead of silent conversion. This is "tight JSON validation."
- `extra='forbid'` -- A user who writes `asert:` (typo) or `phases: static` (wrong field) gets an immediate error instead of silent ignore. This is "rejection of unknown fields."
- `validate_default=True` -- Ensures defaults are valid even when not explicitly provided. Prevents model drift.

**Confidence:** HIGH -- Verified against [Pydantic ConfigDict docs](https://docs.pydantic.dev/latest/api/config/) and [Strict Mode docs](https://docs.pydantic.dev/latest/concepts/strict_mode/).

### Important: Strict Mode and JSON/YAML Parsing

Pydantic applies "looser rules" for JSON input via `model_validate_json()` -- for example, date strings are accepted even in strict mode. Since our specs come from YAML (parsed by ruamel.yaml into Python dicts) and then validated via `model_validate()`, strict mode applies FULL strictness. This is the desired behavior.

The parsing pipeline is:

```
.yaml/.json file
    → ruamel.yaml.load() / json.load()  →  Python dict
    → TestSuiteV2.model_validate(dict)   →  Validated Pydantic model (strict)
```

### Discriminated Union for Phase-Specific Test Cases

The DSL v2 design uses `phase` as the discriminator field. Each phase has different valid assertion types:

```python
from typing import Annotated, Literal
from pydantic import Field

class StaticTestCase(StrictBase):
    phase: Literal["static"] = "static"
    target: str | None = None
    assert_: list[StaticAssertion] = Field(alias="assert")

class TriggerTestCase(StrictBase):
    phase: Literal["trigger"] = "trigger"
    prompt: str
    assert_: list[TriggerAssertion] = Field(alias="assert")

# ... more phases later

TestCaseV2 = Annotated[
    StaticTestCase | TriggerTestCase,  # Add phases as implemented
    Field(discriminator="phase"),
]
```

**Why `Field(alias="assert")`:** The DSL uses `assert:` as a key, but `assert` is a Python reserved word. Pydantic's alias system handles this cleanly.

**Confidence:** HIGH -- This is the same discriminated union pattern already used for v1 assertions (see `test_spec.py` line 62-70). Proven in production.

### JSON Schema Export for Documentation

Pydantic can generate JSON Schema from models, useful for documentation and editor autocompletion:

```python
schema = TestSuiteV2.model_json_schema()
# Produces standard JSON Schema Draft 2020-12
# Can be saved as .json for VS Code/IntelliJ YAML validation
```

**Confidence:** HIGH -- Verified against [Pydantic JSON Schema docs](https://docs.pydantic.dev/latest/concepts/json_schema/).

## Agent SDK Pattern for Generate Wizard

### query() One-Shot Pattern (Recommended)

The `harness-test generate <harness-file>` wizard should use `query()`, not `ClaudeSDKClient`:

```python
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt=f"Analyze this harness file and generate test specs:\n\n{harness_content}",
    options=ClaudeAgentOptions(
        system_prompt="You are a test generation expert for Claude Code harness files. "
                      "Generate DSL v2 test specs in JSON format...",
        permission_mode="acceptEdits",      # Allow file writes
        allowed_tools=["Read", "Write"],    # Read harness, write specs
        cwd=project_root,
        max_turns=10,                       # Bounded generation
        max_budget_usd=0.50,               # Cost guard for wizard
        setting_sources=["project"],        # Load CLAUDE.md context
    ),
):
    # Stream progress to Rich console
    pass
```

**Why `query()` not `ClaudeSDKClient`:**
- The wizard is a single task: analyze harness, generate tests. No multi-turn conversation needed.
- `query()` handles the full agent loop (read file, reason, write output) in one call.
- Simpler error handling -- no session lifecycle to manage.

**Why `setting_sources=["project"]`:**
- The wizard needs to read the project's CLAUDE.md and skills to understand what to test.
- `setting_sources=["project"]` loads these automatically.

**Confidence:** HIGH -- Verified against [Agent SDK Python reference](https://platform.claude.com/docs/en/agent-sdk/python). Same `query()` pattern already used in v1 behavioral runner.

### Structured Output via System Prompt

The wizard needs to produce valid DSL v2 JSON. Use the system prompt to instruct the model, then validate with Pydantic:

```python
# After receiving agent output:
try:
    suite = TestSuiteV2.model_validate_json(agent_json_output)
except ValidationError as e:
    # Show validation errors to user, suggest manual editing
    pass
```

This is more robust than trying to force JSON Schema through the Agent SDK API -- the SDK's `query()` returns freeform text, and Pydantic validation catches any malformation.

## Integration Points with Existing Code

### spec_loader.py Changes

The current `spec_loader.py` loads YAML and validates against `TestSuite` (v1). For v2:

1. **Version detection:** Read the `version` field to dispatch to v1 or v2 models
2. **Format detection:** Support both `.yaml` and `.json` file extensions
3. **Unified return type:** Both v1 and v2 loaders return a common interface (or v2 model with v1 adapter)

```python
def load_test_spec(spec_path: Path) -> TestSuite | TestSuiteV2:
    if spec_path.suffix == ".json":
        with open(spec_path) as f:
            raw = json.load(f)
    else:
        raw = yaml.load(spec_path)

    version = raw.get("version", "1.0")
    if version.startswith("2."):
        return TestSuiteV2.model_validate(raw)
    return TestSuite.model_validate(raw)
```

### model layer Changes

New models needed (all built on existing Pydantic):

| New Model | Location | Purpose |
|-----------|----------|---------|
| `StrictBase` | `models/base.py` (new) | Shared `ConfigDict(strict=True, extra='forbid')` base |
| `TestSuiteV2` | `models/test_spec_v2.py` (new) | Top-level v2 spec: `version`, `harness`, `config`, `tests` |
| `TestCaseV2` | `models/test_spec_v2.py` | Discriminated union on `phase` field |
| `StaticTestCase` | `models/test_spec_v2.py` | Phase 0 test case with static assertions |
| `StaticAssertion` | `models/test_spec_v2.py` | Union of `imports_resolve`, `no_duplicate_rules`, etc. |
| `TestConfigV2` | `models/test_spec_v2.py` | V2 config block (extends v1 with new fields) |

**Key design decision:** Keep v1 models untouched. Add v2 models alongside. The spec_loader dispatches based on version. This avoids breaking the 218 passing tests.

### validator/ Integration

The existing validators (imports, duplicates, frontmatter, hooks) already implement the logic. The DSL v2 static assertions map directly to existing validator functions:

| DSL v2 Assertion | Existing Validator |
|------------------|--------------------|
| `imports_resolve` | `validator/imports.py` |
| `no_duplicate_rules` | `validator/duplicates.py` |
| `frontmatter_valid` | `validator/frontmatter.py` |
| `scripts_exist` | `validator/hooks.py` |
| `scripts_executable` | `validator/hooks.py` |
| `events_recognized` | `validator/hooks.py` |

The migration is a thin adapter layer, not a rewrite.

## What NOT to Add

| Do Not Add | Why | Risk if Added |
|------------|-----|---------------|
| `jsonschema` as a direct dependency | It's already a transitive dep (via mcp). Adding it directly couples us to its version. Phase 3 `output_json_schema` assertion is out of scope for this milestone. | Version conflicts with mcp; premature dependency |
| `Textual` | Listed in v1 research as future TUI. Not needed for v2.0 DSL + wizard features. | Scope creep, 10+ MB dependency for unused feature |
| `scipy` | Statistical tests are out of scope for v2.0 Static Phase. | Scope creep |
| Any YAML schema validator | Pydantic handles all validation after YAML parsing. Adding a YAML-level schema validator creates duplicate validation logic. | Maintenance burden, inconsistent error messages |
| `prompt_toolkit` / `questionary` | Tempting for the wizard's interactive prompts. But the wizard uses Agent SDK (LLM-driven), not traditional CLI prompts. Typer handles any simple user input needed. | Dependency for no benefit |
| New Python version requirement | Python 3.12+ is sufficient. 3.13 adds nothing we need. | Narrows user base |

## Version Compatibility Matrix

| Existing Package | Current Version | v2.0 Compatible | Notes |
|------------------|-----------------|------------------|-------|
| pydantic | 2.12.5 | YES | `ConfigDict(strict=True, extra='forbid')` available since 2.0. Discriminated unions stable since 2.5. |
| pydantic-settings | 2.13.1 | YES | No changes needed |
| claude-agent-sdk | 0.1.55 | YES | `query()` and `ClaudeAgentOptions` API stable. 0.1.54 latest on PyPI; 0.1.55 in use. |
| ruamel.yaml | 0.19.1 | YES | Continues to handle v1 YAML specs and v2 YAML specs |
| typer | 0.24.1 | YES | New `generate` subcommand is standard Typer pattern |
| rich | 14.3.3 | YES | Wizard progress display uses existing Rich patterns |
| Python stdlib `json` | 3.12+ | YES | Standard library -- always available |

## Installation Changes

```bash
# No new dependencies needed for v2.0 DSL v2 Static Phase
# The existing pyproject.toml dependencies are sufficient:
#   pydantic>=2.12     → strict mode, extra='forbid', discriminated unions, JSON Schema export
#   claude-agent-sdk>=0.1.55  → query() for generate wizard
#   ruamel.yaml>=0.19  → YAML parsing for backward compat
#   typer>=0.24        → new 'generate' subcommand
#   rich>=14.0         → wizard progress output

# Verify current deps cover everything:
uv sync  # That's it.
```

## Sources

- [Pydantic ConfigDict API](https://docs.pydantic.dev/latest/api/config/) -- `strict`, `extra='forbid'`, `validate_default` options (HIGH confidence)
- [Pydantic Strict Mode docs](https://docs.pydantic.dev/latest/concepts/strict_mode/) -- behavior with `model_validate` vs `model_validate_json`, field-level overrides (HIGH confidence)
- [Pydantic JSON Schema docs](https://docs.pydantic.dev/latest/concepts/json_schema/) -- `model_json_schema()` for schema export (HIGH confidence)
- [Pydantic Models docs](https://docs.pydantic.dev/latest/concepts/models/) -- `model_validate()`, discriminated unions (HIGH confidence)
- [Claude Agent SDK Python reference](https://platform.claude.com/docs/en/agent-sdk/python) -- `query()`, `ClaudeAgentOptions`, `setting_sources`, `max_turns` (HIGH confidence)
- [PyPI: claude-agent-sdk](https://pypi.org/project/claude-agent-sdk/) -- version 0.1.54 latest on PyPI (HIGH confidence)
- [PyPI: pydantic](https://pypi.org/project/pydantic/) -- version 2.12.5 stable, 2.13.0b3 in beta (HIGH confidence)
- Existing codebase: `src/harness_test/models/test_spec.py` -- v1 discriminated union pattern, verified working (HIGH confidence)
- Existing codebase: `src/harness_test/spec_loader.py` -- v1 YAML loader, integration point (HIGH confidence)
- Existing codebase: `pyproject.toml` -- current dependency versions (HIGH confidence)
- Installed packages: `jsonschema 4.26.0` confirmed as transitive dependency via mcp (HIGH confidence)

---
*Stack research for: v2.0 DSL v2 Static Phase -- JSON-based DSL parsing, tight validation, Agent SDK wizard*
*Researched: 2026-04-04*
