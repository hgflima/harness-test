# Phase 3: DSL v2 Models & Spec Loading - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-04
**Phase:** 03-dsl-v2-models-spec-loading
**Areas discussed:** Spec Organization, Version Dispatch, Error Style, Extensibility

---

## Spec Organization

### Q1: Where do v2 JSON specs live?
| Option | Description | Selected |
|--------|-------------|----------|
| Same directory (.harness-test/tests/) | v2 .json coexists with v1 .yaml in the same directory. Dispatch by extension. User has one "tests folder" only. | ✓ |
| Subdirectories per version | .harness-test/tests/v1/*.yaml and .harness-test/tests/v2/*.json. Clear physical separation but fragments the space. | |
| Configurable via config.yaml | User defines where to look. Flexible but more complex and requires setup. | |

**User's choice:** Same directory (recommended)

### Q2: Naming convention for v2 files?
| Option | Description | Selected |
|--------|-------------|----------|
| Extension alone differentiates | my-test.yaml (v1) and my-test.json (v2). Same base name ok, extension alone differentiates. | ✓ |
| Explicit .v2.json suffix | my-test.v2.json. Makes version visible in filename, but verbose. | |
| No naming rule | Any .json file in the directory. More flexible, user decides. | |

**User's choice:** Extension alone (recommended)

### Q3: Spec discovery should be recursive?
| Option | Description | Selected |
|--------|-------------|----------|
| Flat (root directory only) | glob('*.json') in tests directory. Simple, predictable, aligns with current discover_test_specs(). | ✓ |
| Recursive (subdirectories) | glob('**/*.json'). Allows organizing tests by domain/feature in subfolders. | |

**User's choice:** Flat (recommended)

### Q4: Same discover_test_specs() returns both v1 and v2?
| Option | Description | Selected |
|--------|-------------|----------|
| Yes, unified list | discover_test_specs() returns .yaml and .json together. Loader dispatches after. Less duplication. | ✓ |
| Separate functions | discover_v1_specs() + discover_v2_specs(). Contracts separated by version, more explicit. | |

**User's choice:** Unified list (recommended)

**Notes:** User accepted all 4 recommended options with no corrections.

---

## Version Dispatch

### Q1: Primary dispatch strategy?
| Option | Description | Selected |
|--------|-------------|----------|
| Extension decides parser, version confirms | .json → v2 parser, .yaml → v1 parser. Then validates version: '2.0' in JSON. Two checks: file + content. Consistent with D-02. | ✓ |
| Extension only | .json is always v2, .yaml always v1. version field in JSON is redundant or informational. | |
| Version field only | Always parse as generic JSON/YAML, then look at version. Works with any extension. | |

**User's choice:** Extension + version confirmation (recommended)

### Q2: JSON with version: '1.0' — what to do?
| Option | Description | Selected |
|--------|-------------|----------|
| Hard error | 'JSON specs require version: "2.0". Found "1.0". v1 uses YAML.' Fail fast, teaches the mental model. | ✓ |
| Accept and try loading as v2 | Ignores version, validates against v2 model assuming user mistyped the field. | |
| Warning and try v1 parser over JSON | Permissive. Probably fails but tries. | |

**User's choice:** Hard error (recommended)

### Q3: YAML v2 (someone writes version: '2.0' in .yaml)?
| Option | Description | Selected |
|--------|-------------|----------|
| Hard error: v2 is JSON-only | Aligned with REQUIREMENTS 'Out of Scope: YAML support for v2 DSL'. Message: 'v2 specs must be .json'. | ✓ |
| Accept (read YAML, validate as v2) | Contradicts OoS from REQUIREMENTS. Not recommended. | |

**User's choice:** Hard error (recommended)

### Q4: When v2 JSON lacks version or phase field?
| Option | Description | Selected |
|--------|-------------|----------|
| Standard Pydantic validation error | Required fields in v2 model. Formatter shows path+type+value. Same UX as any VAL-02. | ✓ |
| Fallback: try v1 if JSON lacks version | More tolerant but confuses the mental model. | |

**User's choice:** Standard Pydantic error (recommended)

**Notes:** User accepted all 4 recommended options with no corrections.

---

## Error Style

### Q1: Visual format of each validation error?
| Option | Description | Selected |
|--------|-------------|----------|
| ruff/mypy style | file:line path → error: message, expected: X, got: Y. Dense, ideal for terminal, Python dev family. | ✓ |
| Rust compiler style (with snippets) | Shows file excerpt with arrow pointing to error. More verbose but very didactic. | |
| Simple list (current formatter) | Reuses existing _format_validation_errors(). Consistency with v1, less work. | |

**User's choice:** ruff/mypy style (recommended) — preview: `spec.json:12:tests[0].assert[2].type ... hint: did you mean 'imports_resolve'?`

### Q2: Colors in terminal via Rich?
| Option | Description | Selected |
|--------|-------------|----------|
| Yes | errors red, hints blue/yellow, paths gray. Consistent with rest of CLI. Respects NO_COLOR env. | ✓ |
| Plain (no colors) | Plain text to ease pipe/grep. User uses --no-color if wanted. | |

**User's choice:** Yes (recommended)

### Q3: 'did you mean?' algorithm (VAL-03)?
| Option | Description | Selected |
|--------|-------------|----------|
| Levenshtein via difflib.get_close_matches | Python stdlib, cutoff 0.6, returns top 1-3 matches. Standard in CLIs (pip, click). | ✓ |
| Simple prefix matching | Suggests fields starting with same letters. Fast but less flexible. | |
| External library (rapidfuzz, fuzzywuzzy) | More algorithms but adds dependency. Overkill. | |

**User's choice:** difflib stdlib (recommended)

### Q4: 'Did you mean?' applies to what?
| Option | Description | Selected |
|--------|-------------|----------|
| Only unknown fields | extra='forbid' catches 'asert'→'assert'. Scope aligned with VAL-03 'unknown fields'. Minimum viable. | ✓ |
| Fields + enum values (assertion types) | 'import_resolve'→'imports_resolve'. More useful in practice. | |
| Everything (fields + enums + phases + versions) | Broad, helps everywhere but requires more transversal implementation. | |

**User's choice:** Only unknown fields (recommended)

**Notes:** User accepted all 4 recommended options with no corrections.

---

## Extensibility

### Q1: Vocabulary of assertion types in static phase?
| Option | Description | Selected |
|--------|-------------|----------|
| Hardcoded: the 6 known | Literal union with the 6 names only. YAGNI, phase 4 defines the registry. | ✓ |
| Open: free string with runtime registration | Accepts any string, Phase 4 registers what exists. More extensible but defers validation. | |

**User's choice:** Hardcoded (recommended)

### Q2: Model for future phases (behavioral, statistical, compliance)?
| Option | Description | Selected |
|--------|-------------|----------|
| Literal['static'] only | Phase 3 accepts only phase='static'. DSL-F01 adds others. Minimal, aligned with 'Static Phase' milestone. | ✓ |
| Literal['static','behavioral','statistical'] now | Define vocabulary already, rejecting others with 'not implemented' message. | |
| Any string | Very open. User may typo phase without help. | |

**User's choice:** Literal['static'] only (recommended)

### Q3: Structural relationship between v1 and v2 models?
| Option | Description | Selected |
|--------|-------------|----------|
| Separate (v2 in own file) | New module test_spec_v2.py. V1 immutable. Clear what's legacy. Zero risk to 218 tests. | ✓ |
| Share base classes | Refactor v1 and v2 to inherit from common base. DRY but risk in stable code. | |
| v2 replaces and v1 becomes adapter | More invasive. v1 YAML becomes view over v2 model. Out of phase 3 scope. | |

**User's choice:** Separate modules (recommended)

### Q4: Where does v2 assertion union live?
| Option | Description | Selected |
|--------|-------------|----------|
| Discriminated union in v1 pattern | Annotated[...|..., Field(discriminator='type')] with StaticAssertion* classes by type. Architectural consistency with HarnessComponent and v1 Assertion. | ✓ |
| Simple union without discriminator | Less precise typing, Pydantic decides by trial-and-error. Against project pattern. | |
| One class with type: Literal[...] | If assertions have no specific fields beyond 'type'. Simpler if fields are equal. | |

**User's choice:** Discriminated union (recommended)

**Notes:** User accepted all 4 recommended options with no corrections.

---

## Extensibility — Follow-ups

### Q5: `target` field (BRG-02 filter by component type) — when does it come?
| Option | Description | Selected |
|--------|-------------|----------|
| In phase 3, optional | `target: list[str] | None = None` in all 6 assertions. Models ready for BRG-02 without blocking phase 4. Shape only. | ✓ |
| Add in phase 4 | Phase 3 defines only `type`. Phase 4 adds `target`. Models incomplete until then. | |

**User's choice:** Phase 3, optional (recommended)

### Q6: Assertions have other fields beyond type/target?
| Option | Description | Selected |
|--------|-------------|----------|
| No, only type + target | The 6 static assertions are boolean calls against v1 validators. No parameters needed. | ✓ |
| Yes, some specific | e.g., scripts_executable could accept expected chmod. Would complicate and no clear use case. | |

**User's choice:** Only type + target (recommended)

### Q7: v2 `TestCase` keeps name/description or simplifies?
| Option | Description | Selected |
|--------|-------------|----------|
| Simple: description + assert[] | Each JSON v2 spec is a test case. No setup/teardown/prompt like v1. Fields: version, phase, description?, assert[]. | ✓ |
| List of test cases inside spec | Like v1: TestSuite contains tests: list[TestCase]. But for static makes sense 1 file = 1 set of assertions. | |

**User's choice:** Simple (recommended)

### Q8: How does v2 express 'which harness to test'? (v1 has `harness` field)
| Option | Description | Selected |
|--------|-------------|----------|
| Not needed — static runs over whole project | Validators already receive all_components. `target` filters by component_type. No specific 'harness' in static. | ✓ |
| Keeps `harness` field like v1 | Semantic compat between v1/v2, but redundant in static phase. | |

**User's choice:** Not needed (recommended)

**Notes:** User accepted all 4 recommended options with no corrections.

---

## Claude's Discretion

- Pydantic ConfigDict placement for `extra="forbid"` (per-model vs shared base)
- Internal structure of the v2 error formatter (function vs class)
- Rich style token/theme specifics
- Test file organization for v2 loader tests

## Deferred Ideas

- "Did you mean?" for enum values (import_resolve → imports_resolve) — VAL-03 is field-name-only
- Runtime-registered assertion types — DSL-F01 future milestone
- Automatic v1→v2 migration tool — explicitly OoS in REQUIREMENTS.md
- Shared base classes between v1 and v2 — rejected in favor of isolation
- Color themes / customization
- Recursive spec discovery
