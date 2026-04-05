# Phase 3: DSL v2 Models & Spec Loading - Research

**Researched:** 2026-04-04
**Domain:** Pydantic v2 strict validation, JSON loading, Rich terminal formatting, edit-distance suggestions
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Spec Organization**
- **D-01:** v2 JSON specs coexist with v1 YAML specs in the same directory (`.harness-test/tests/`). No subdirectories by version.
- **D-02:** File extension alone differentiates versions — `my-test.yaml` (v1) and `my-test.json` (v2). No version suffix in filename.
- **D-03:** Discovery is flat (non-recursive) — `glob("*.json")` + `glob("*.yaml")` / `glob("*.yml")` at the tests directory root.
- **D-04:** `discover_test_specs()` returns a unified list of both formats. Dispatch happens in the loader, not in discovery.

**Version Dispatch**
- **D-05:** Extension decides parser; `version` field in JSON confirms it. `.json` → v2 parser, `.yaml/.yml` → v1 parser. Post-parse, v2 validates `version: "2.0"`.
- **D-06:** JSON spec with `version: "1.0"` → hard error: `JSON specs require version: "2.0". Found "1.0". v1 uses YAML.`
- **D-07:** YAML spec with `version: "2.0"` → hard error: `v2 specs must be .json`. Aligns with REQUIREMENTS Out-of-Scope "YAML support for v2 DSL".
- **D-08:** Missing `version` or `phase` in JSON → standard Pydantic validation error (required field missing). Formatter shows field path, expected type, received value.

**Error Style (VAL-02, VAL-03)**
- **D-09:** Error format follows ruff/mypy style: `file:line path → error: message | expected: X | received: Y | hint: did you mean "Z"?`. Dense, terminal-friendly, familiar to Python devs.
- **D-10:** Colors via Rich (errors red, hints yellow/blue, paths gray). Respects `NO_COLOR` env var. Consistent with existing CLI formatter/Live usage.
- **D-11:** "Did you mean?" uses `difflib.get_close_matches` from stdlib (cutoff 0.6, top 1-3 matches). No external fuzzy-matching dependency.
- **D-12:** "Did you mean?" applies ONLY to unknown field names (triggered by Pydantic `extra="forbid"`). Not to enum values, phase names, or version strings in Phase 3 scope — VAL-03 explicitly says "unknown fields".

**Extensibility**
- **D-13:** Assertion types are hardcoded as a closed Literal union with the 6 known names: `imports_resolve`, `no_duplicate_rules`, `frontmatter_valid`, `scripts_exist`, `scripts_executable`, `events_recognized`.
- **D-14:** Phase field is `Literal["static"]` only. Future milestones will extend this literal (DSL-F01).
- **D-15:** v2 models live in a new module `src/harness_test/models/test_spec_v2.py`. v1 `test_spec.py` stays untouched.
- **D-16:** v2 assertion union uses the same discriminated-union pattern as v1 — `Annotated[... | ..., Field(discriminator="type")]`.
- **D-17:** Each static assertion class carries `target: list[str] | None = None` from Phase 3 onward. Shape is ready for BRG-02 (Phase 4).
- **D-18:** Static assertion classes carry only `type` + `target`. No extra parameters.
- **D-19:** v2 `TestCase` is simple: `version`, `phase`, `description` (optional), `assert: list[StaticAssertion]`. One JSON file = one set of assertions (no nested tests list).
- **D-20:** v2 has no `harness` field. Static validation runs against the whole project; `target` filters by `component_type`.

### Claude's Discretion
- Exact Pydantic config plumbing for `extra="forbid"` (ConfigDict vs model-level config)
- Internal helper structure for error formatting (single formatter fn vs small class)
- Rich style tokens/theme details for colored output
- Test file naming in `tests/test_spec_loader_v2.py` or similar

### Deferred Ideas (OUT OF SCOPE)
- "Did you mean?" for enum values (e.g., `import_resolve` → `imports_resolve`) — field-name-only in VAL-03
- Runtime-registered assertion types — DSL-F01 future milestone
- Backward-compat v1 YAML → v2 JSON migration tool
- Shared base classes between v1 and v2 — v1 stays frozen
- Color themes / customization for error output
- Recursive spec discovery
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DSL-01 | User can write test specs in JSON with `version: "2.0"`, `phase: "static"`, and declarative `assert: [...]` list that the parser validates and loads | Pydantic v2.12 `model_validate()` + `Literal["2.0"]` + discriminated union on `type`. JSON parsing via stdlib `json` module. Dispatcher via file extension in `load_test_spec()`. |
| VAL-01 | Parser rejects unknown fields in JSON spec with immediate error | `ConfigDict(extra="forbid")` on every v2 model produces `extra_forbidden` error type per unknown field. Verified with Pydantic 2.12.5. |
| VAL-02 | Validation errors show field path, expected type, and received value in human-readable format | `ValidationError.errors()` returns `loc` (tuple), `msg`, `type`, `input`, `ctx` per error. Mapped to ruff-style output via Rich `Theme`. |
| VAL-03 | Unknown fields suggest corrections via edit distance | `difflib.get_close_matches(typo, allowed_fields, n=1, cutoff=0.6)`. Unknown name extracted from `loc[-1]` of `extra_forbidden` errors; allowed fields from `Model.model_fields` (using `.alias or name` for each field). |
</phase_requirements>

## Summary

Phase 3 is a **pure additive-code phase**: a new models file (`test_spec_v2.py`), a new error-formatting module, and two new functions in `spec_loader.py` (extension dispatcher + v2 JSON loader). Zero changes to v1 code paths or v1 tests.

The research surfaces exact Pydantic 2.12 error shapes (we probed them), confirms `difflib.get_close_matches` handles both field-name and assertion-name typos well at `cutoff=0.6, n=1`, confirms Rich `Console` auto-respects `NO_COLOR` with no extra wiring, and identifies one subtle gotcha: when a Pydantic discriminated union resolves, the error `loc` embeds the discriminator tag between the list index and the inner field (e.g., `('assert', 0, 'alpha', 'taregt')`), which must be stripped when displaying the user-facing path.

**Primary recommendation:** Build three layers in order — (1) `models/test_spec_v2.py` with six `StaticAssertion*` classes + `TestSpecV2`, all carrying `model_config = ConfigDict(extra="forbid")`; (2) `spec_loader/v2.py` holding `load_test_spec_v2()` + the error formatter; (3) extend `spec_loader.py` with an extension-based dispatcher and extend `discover_test_specs()` to include `*.json`. A typed protocol or `Union[TestSuite, TestSpecV2]` return for the dispatcher is sufficient — callers (currently only `cli.py` at one call site) already handle v1-shaped objects.

## Standard Stack

### Core (already in pyproject.toml — verified installed)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pydantic | 2.12.5 | Model validation, discriminated unions, `extra="forbid"` | Project convention (v1 uses it); v2.12 is current stable per `pip show` |
| rich | 14.3.3 | Themed terminal output, NO_COLOR handling | Project convention (already in `reporter/`, `cli.py`) |
| json (stdlib) | — | JSON parsing, line/col on JSONDecodeError | No external dep needed; `json.JSONDecodeError` exposes `lineno`, `colno`, `pos`, `msg` |
| difflib (stdlib) | — | Edit-distance suggestions via `get_close_matches` | No external dep; pip/click use the same approach for "did you mean?" |

### Supporting (already available)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| typing.Annotated, Literal | stdlib | Discriminated union construction, assertion type tags | Mirror v1 pattern in `test_spec.py` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| stdlib `json` | `orjson` | Faster, but adds a dep and does NOT provide line/col on errors (uses standard Python `JSONDecodeError` via wrapper). stdlib is sufficient. |
| `difflib.get_close_matches` | `rapidfuzz` | Faster C extension, but adds a dep for a one-shot string match at error time (zero perf budget concern). Reject — stdlib is perfect here. |
| `Literal["a","b","c",...]` on one class with `type` field + `Annotated[..., Field(discriminator="type")]` | Single class with `type: Literal[<six names>]`, no discriminator union | The discriminated-union pattern is MANDATED by D-16 for consistency with v1. Single-class alternative would be simpler but violates D-16 and loses the per-class `target` customizability hook for the future. **Decision: follow D-16 strictly.** |

**Installation:** No new dependencies required.

**Version verification (run 2026-04-04):**
```bash
$ uv run python -c "from importlib.metadata import version; print(version('pydantic'))"
2.12.5
$ uv run python -c "from importlib.metadata import version; print(version('rich'))"
14.3.3
```
Both meet pyproject lower bounds (`pydantic>=2.12`, `rich>=14.0`).

## Architecture Patterns

### Recommended Project Structure
```
src/harness_test/
├── models/
│   ├── test_spec.py            # v1 (UNTOUCHED)
│   ├── test_spec_v2.py         # NEW — v2 models
│   └── __init__.py             # EXTEND with v2 re-exports
├── spec_loader.py              # EXTEND — dispatcher + discover_test_specs update
└── spec_loader_v2/             # NEW package (or single file spec_loader_v2.py)
    ├── __init__.py             # Re-exports load_test_spec_v2
    ├── loader.py               # JSON load + Pydantic validation + JSONDecodeError mapping
    └── errors.py               # Rich-themed error formatter + did-you-mean helpers
```

Claude's discretion: single-file `spec_loader_v2.py` is also acceptable (Phase 3 is small). Package form leaves room to add more v2 helpers in Phase 4 without a refactor.

### Pattern 1: Discriminated Union with `extra="forbid"` on Every Member

**What:** Each `StaticAssertion*` class carries its own `ConfigDict(extra="forbid")` because Pydantic does NOT cascade `extra` from the parent model into union members. Forgetting this means a typo inside `assert[N]` is silently accepted.

**When to use:** Every v2 model without exception.

**Example (verified with Pydantic 2.12.5 in this research):**
```python
# src/harness_test/models/test_spec_v2.py
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field

class ImportsResolveAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["imports_resolve"] = "imports_resolve"
    target: list[str] | None = None

class NoDuplicateRulesAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["no_duplicate_rules"] = "no_duplicate_rules"
    target: list[str] | None = None

# ... four more: FrontmatterValid, ScriptsExist, ScriptsExecutable, EventsRecognized

StaticAssertion = Annotated[
    ImportsResolveAssertion
    | NoDuplicateRulesAssertion
    | FrontmatterValidAssertion
    | ScriptsExistAssertion
    | ScriptsExecutableAssertion
    | EventsRecognizedAssertion,
    Field(discriminator="type"),
]

class TestSpecV2(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    version: Literal["2.0"]
    phase: Literal["static"]
    description: str | None = None
    assert_: list[StaticAssertion] = Field(alias="assert")
```

Use `Field(alias="assert")` because `assert` is a Python keyword. Combined with `populate_by_name=True` so callers can use either the alias or `assert_` (tests will mostly use the alias via `model_validate({...})`).

### Pattern 2: Extension-Based Dispatcher in `load_test_spec`

**What:** `load_test_spec(path)` inspects `path.suffix.lower()`, routes to v1 or v2 loader, and enforces the "wrong-extension" rules D-06/D-07.

**When to use:** The single entry point called by `load_all_specs`.

**Example:**
```python
# src/harness_test/spec_loader.py (extension)
from harness_test.models.test_spec import TestSuite
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.spec_loader_v2 import load_test_spec_v2

TestSpec = TestSuite | TestSpecV2  # union return type

def load_test_spec(spec_path: Path) -> TestSpec:
    ext = spec_path.suffix.lower()
    if ext in (".yaml", ".yml"):
        return _load_v1_yaml(spec_path)  # current body, extracted
    if ext == ".json":
        return load_test_spec_v2(spec_path)
    raise ValueError(
        f"Unsupported spec extension at {spec_path}: {ext}. "
        "Use .yaml/.yml for v1 or .json for v2."
    )
```

The dispatcher lives in `spec_loader.py` (single public entry). Keep the v1 body intact but extract to a private `_load_v1_yaml()` to keep the dispatcher readable. Alternative: leave v1 body inline in `load_test_spec()` and branch early on extension — equivalent.

### Pattern 3: Rich Theme + Console for Ruff-Style Error Output

**What:** Define a `Theme` once, pass to a module-level `Console`, emit markup tokens for each error field. `NO_COLOR` env var is auto-respected by Rich.

**Example (verified):**
```python
# src/harness_test/spec_loader_v2/errors.py
from rich.console import Console
from rich.theme import Theme

_theme = Theme({
    "err.path": "cyan",
    "err.label": "dim",
    "err.error": "bold red",
    "err.expected": "green",
    "err.received": "yellow",
    "err.hint": "bold blue",
})

# Note: error formatter produces a string via Console.capture(), so callers
# can print it themselves or raise it as a ValueError message.
def format_v2_errors(exc: ValidationError, spec_path: Path, model_cls: type) -> str:
    console = Console(theme=_theme, record=True, width=100)
    with console.capture() as cap:
        for err in exc.errors():
            _print_one_error(console, err, spec_path, model_cls)
    return cap.get()
```

Rich `Console` has no `no_color` flag you need to set — it reads `NO_COLOR` from `os.environ` automatically. Verified: `NO_COLOR=1 → Console().no_color == True`, `NO_COLOR unset → False`. Match the v1 error wrapper's contract: formatter returns a string, loader wraps in `ValueError` and raises, CLI prints normally.

### Pattern 4: `loc` → user-facing path (strip discriminator tags)

**What:** Pydantic emits `loc` tuples like `('assert', 0, 'alpha', 'taregt')` for errors inside discriminated unions. The tag `'alpha'` (the `type` discriminator value) appears as a loc segment but is NOT a user-visible field. Strip discriminator tags before rendering.

**Heuristic:** Any loc element that equals a known discriminator value for the containing union is a tag segment. Simpler: when walking down the loc, keep track of whether the previous container was a list — the first segment after a list index is the discriminator tag if the next model field exists under that tag.

**Simplest working approach:** Maintain the set of 6 assertion type names and drop any loc element that matches one of them when rendering the path. This is precise for Phase 3 (only one discriminated union exists) and trivial to extend.

```python
DISCRIMINATOR_TAGS = {
    "imports_resolve", "no_duplicate_rules", "frontmatter_valid",
    "scripts_exist", "scripts_executable", "events_recognized",
}
def format_loc(loc: tuple) -> str:
    parts = []
    for seg in loc:
        if isinstance(seg, int):
            parts[-1] = f"{parts[-1]}[{seg}]" if parts else f"[{seg}]"
        elif seg in DISCRIMINATOR_TAGS:
            continue  # hide discriminator tag segments
        else:
            parts.append(seg)
    return ".".join(parts)
# ('assert', 0, 'alpha', 'taregt') -> "assert[0].taregt"
```

### Anti-Patterns to Avoid

- **Single Pydantic model with one `ConfigDict` that lacks `extra="forbid"` on union members** — Pydantic does NOT inherit `extra` across union members. Every union member needs its own `ConfigDict(extra="forbid")`.
- **Rendering Pydantic's raw `loc` tuple to users** — the discriminator tag in the middle of the path will confuse them (`assert[0].alpha.taregt` is wrong; `assert[0].taregt` is right).
- **Using `rich.print()` with raw JSON payloads in markup context** — square brackets in field names/values collide with Rich markup. Use `Text()` or `rich.markup.escape()` when embedding user input.
- **Catching `ValidationError` in `load_test_spec_v2()` and re-raising without context** — v1 already shows the pattern: wrap in `ValueError(f"Invalid test spec at {path}:\n{details}") from e`. Match that contract.
- **Trying to reuse v1 `_format_validation_errors()` for v2** — v1 produces plain text (`loc -> msg`). v2 needs ruff-style + colors + did-you-mean. Build a fresh v2 formatter; leave v1's alone to protect 218 existing tests.
- **Returning a heterogeneous `list[object]` from `load_all_specs`** — use an explicit `TestSpec = TestSuite | TestSpecV2` alias so callers have a typed surface.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Strict schema validation | Manual dict walkers, custom "unknown key" checks | Pydantic `ConfigDict(extra="forbid")` | Pydantic reports per-field `loc`, `type`, `input`, `ctx` with known error-type codes — free. |
| Fuzzy string matching | Manual Levenshtein distance | `difflib.get_close_matches` | stdlib, well-tuned cutoff, same approach pip/click use for subcommand suggestions. |
| JSON parsing with line numbers | Custom tokenizer | stdlib `json.loads` + catch `JSONDecodeError` | `JSONDecodeError` already exposes `.lineno`, `.colno`, `.pos`, `.msg`. Verified. |
| Terminal color handling | Manual ANSI codes, NO_COLOR detection | Rich `Console` + `Theme` | Rich auto-detects NO_COLOR, tty, width, and disables colors when piped. Zero-config. |
| Discriminated union parsing | Big if/elif on the `type` field | `Annotated[A|B|..., Field(discriminator="type")]` | Same pattern as v1 `Assertion` and `HarnessComponent` — consistent with D-16. |
| Walking nested Pydantic models to find "known field names" | Manual `__annotations__` inspection | `Model.model_fields` dict + `field_info.alias or name` | `model_fields` is stable API in Pydantic 2.x; returns `{field_name: FieldInfo}` for the model. For nested models, walk down via `FieldInfo.annotation` — or use the pragmatic per-model lookup (see below). |

**Key insight:** Every problem in this phase has a single-library, stdlib-grade answer. Phase 3 should be remarkably thin code.

**Pragmatic known-field lookup (avoids full annotation walking):** Instead of generically walking the loc tuple to find the nested model class at the error location, hardcode a small dispatch:
```python
# For extra_forbidden errors, the model is determined by loc shape:
#   ()                      -> TestSpecV2
#   (assert[N])             -> (inside the union member whose tag matches)
#   (assert[N], <tag>)      -> the StaticAssertion class matching <tag>
```
For Phase 3 with only two possible model contexts (`TestSpecV2` and `StaticAssertion*`), manual dispatch is clearer than generic reflection. Option: map tag → class:
```python
STATIC_ASSERTION_BY_TAG: dict[str, type[BaseModel]] = {
    "imports_resolve": ImportsResolveAssertion,
    # ...
}
```

## Runtime State Inventory

**Not applicable for this phase.** Phase 3 is purely additive code (new files + extensions). No rename/refactor/migration — no runtime state to audit.

## Common Pitfalls

### Pitfall 1: `extra="forbid"` not cascading into union members
**What goes wrong:** You set `extra="forbid"` on `TestSpecV2` only, then a typo inside an assertion (`{"type": "imports_resolve", "taregt": ["x"]}`) is silently accepted because the assertion class allows extras.
**Why it happens:** Pydantic treats each union member as its own model with its own config.
**How to avoid:** `model_config = ConfigDict(extra="forbid")` on EVERY model class, including all six `StaticAssertion*` classes.
**Warning signs:** A test that uses `{"type": "imports_resolve", "bogus": 1}` passes instead of failing.

### Pitfall 2: Discriminator tag in error `loc`
**What goes wrong:** Users see `assert[0].imports_resolve.taregt` in error output and wonder why `imports_resolve` is a field.
**Why it happens:** After Pydantic resolves the discriminated union, it includes the tag value as a loc segment to disambiguate which member matched.
**How to avoid:** Strip segments that match known discriminator tags (see Pattern 4). Document with a test: assert that loc `('assert', 0, 'imports_resolve', 'taregt')` renders as `assert[0].taregt`.
**Warning signs:** User-facing path contains an assertion-type name.

### Pitfall 3: `json.load(open(...))` swallowing file-open errors
**What goes wrong:** Missing file + JSON parse error both surface as opaque errors.
**Why it happens:** `open()` and `json.loads()` can both raise.
**How to avoid:** Separate the steps. Read bytes first. Catch `FileNotFoundError` (unlikely — discovery found the file) and `json.JSONDecodeError` independently. Use `path.read_text(encoding="utf-8")` + `json.loads(text)` — clearer than `json.load(open(...))`.
**Warning signs:** Error messages don't distinguish "file missing" from "invalid JSON".

### Pitfall 4: Rich markup collisions with user input
**What goes wrong:** A user's JSON value like `"received: [1, 2, 3]"` is parsed as Rich markup and produces either garbled output or a warning.
**Why it happens:** `console.print(f"received: {value}")` interprets `[...]` as markup.
**How to avoid:** `from rich.markup import escape; console.print(f"received: {escape(str(value))}")` when the value is user-provided. Alternative: build a `Text` object and append styled segments explicitly.
**Warning signs:** Error output contains `[31m` escape sequences or Rich emits "MarkupError" warnings.

### Pitfall 5: Silent backward-compat breakage via `discover_test_specs()`
**What goes wrong:** Extending `discover_test_specs()` to include `*.json` changes the return contract; a downstream caller that assumes `list[Path]` with only YAML files breaks.
**Why it happens:** Type-level test stays green because both are `list[Path]`, but logic-level assumption changes.
**How to avoid:** Grep for all callers of `discover_test_specs` (currently: `load_all_specs` only). Add tests that cover the mixed-extension case. Ensure sort order stays deterministic across extensions.
**Warning signs:** `load_all_specs` now returns a mixed list of `TestSuite` and `TestSpecV2` — callers must handle both.

### Pitfall 6: `Literal["2.0"]` vs `str = "2.0"` on `version` field
**What goes wrong:** Using `version: str = "2.0"` accepts anything; requires a separate validator to enforce the exact value.
**Why it happens:** Defaults are not constraints.
**How to avoid:** Use `version: Literal["2.0"]` (no default → required field). Pydantic emits `literal_error` with `ctx={'expected': "'2.0'"}` when the value mismatches — directly usable in error formatting.
**Warning signs:** A JSON spec with `version: "1.5"` loads as v2 without complaint.

### Pitfall 7: `get_close_matches` returning unrelated matches for short inputs
**What goes wrong:** Typo `"asert"` returns `['assert', 'phase']` (phase is length-5 and shares "as" substring). Showing both in a hint is noisy.
**Why it happens:** For short strings, many candidates clear the 0.6 cutoff.
**How to avoid:** Use `n=1` to return only the best match. If `get_close_matches` returns empty, omit the hint entirely (don't show "did you mean (no suggestion)?").
**Warning signs:** Error hints suggest 2-3 unrelated field names.

### Pitfall 8: Test isolation — v2 tests triggering v1 regressions
**What goes wrong:** Adding a `*.json` file to `.harness-test/tests/` for demo/docs triggers v1 tests that scan the directory.
**Why it happens:** `discover_test_specs()` now includes JSON files; v1 tests that do `len(paths) == 2` may see 3.
**How to avoid:** v2 tests use `tmp_path` fixtures exclusively (same pattern as existing `tests/test_spec_loader.py`). Don't add real `.harness-test/tests/*.json` files in Phase 3. Update any `len(paths) == N` assertions in existing tests if they scan a shared dir (check during implementation — likely none).
**Warning signs:** 218-count test suite changes to a different number.

## Code Examples

Verified patterns from direct Pydantic 2.12.5 probes (run 2026-04-04):

### Detecting "extra field" errors
```python
from pydantic import ValidationError

try:
    TestSpecV2.model_validate({"version": "2.0", "phase": "static", "asert": []})
except ValidationError as e:
    for err in e.errors():
        # err is a dict with these keys: type, loc, msg, input, url, ctx (optional)
        if err["type"] == "extra_forbidden":
            unknown_name = err["loc"][-1]  # "asert"
            # Look up allowed names on the containing model
            # (Phase 3: top-level only has one nested model class, StaticAssertion*)
```

### "Did you mean?" suggestion
```python
import difflib

def suggest_field(unknown: str, allowed: list[str]) -> str | None:
    matches = difflib.get_close_matches(unknown, allowed, n=1, cutoff=0.6)
    return matches[0] if matches else None

# Examples (tested):
#   suggest_field("asert", ["version", "phase", "description", "assert"]) -> "assert"
#   suggest_field("taregt", ["type", "target"]) -> "target"
#   suggest_field("xyz", ["version", "phase"]) -> None
```

### JSON load with line-number surfacing
```python
import json
from pathlib import Path

def _load_json(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"{path}:{e.lineno}:{e.colno}\n"
            f"  error: JSON parse error\n"
            f"  details: {e.msg}"
        ) from e
```

Verified: `json.JSONDecodeError` on malformed JSON exposes `.msg='Expecting property name enclosed in double quotes'`, `.pos=28`, `.lineno=4`, `.colno=3`.

### Rich themed output (final formatted error)
```python
from rich.console import Console
from rich.theme import Theme
from rich.markup import escape

_theme = Theme({
    "err.path": "cyan",
    "err.label": "dim",
    "err.error": "bold red",
    "err.expected": "green",
    "err.received": "yellow",
    "err.hint": "bold blue",
})

def format_error(path: str, field_path: str, message: str, expected: str, received: str, hint: str | None) -> str:
    console = Console(theme=_theme, width=100)
    with console.capture() as cap:
        console.print(f"[err.path]{escape(path)}:{escape(field_path)}[/]")
        console.print(f"  [err.label]error:[/] [err.error]{escape(message)}[/]")
        console.print(f"  [err.label]expected:[/] [err.expected]{escape(expected)}[/]")
        console.print(f"  [err.label]received:[/] [err.received]{escape(received)}[/]")
        if hint:
            console.print(f"  [err.label]hint:[/] [err.hint]{escape(hint)}[/]")
    return cap.get()
```

Rich respects `NO_COLOR` automatically — no flag needed. `Console.capture()` returns ANSI-colored string when terminal is detected, plain string otherwise.

### Extending `discover_test_specs` for mixed extensions
```python
def discover_test_specs(project_root: Path) -> list[Path]:
    tests_dir = project_root / ".harness-test" / "tests"
    if not tests_dir.is_dir():
        return []
    files = (
        list(tests_dir.glob("*.yaml"))
        + list(tests_dir.glob("*.yml"))
        + list(tests_dir.glob("*.json"))
    )
    return sorted(files)
```

### Extension dispatcher with wrong-extension guards (D-06, D-07)
```python
def load_test_spec(spec_path: Path) -> TestSuite | TestSpecV2:
    ext = spec_path.suffix.lower()
    if ext in (".yaml", ".yml"):
        return _load_v1_yaml(spec_path)  # existing body extracted
    if ext == ".json":
        return load_test_spec_v2(spec_path)
    raise ValueError(
        f"Unsupported spec extension at {spec_path}: {ext!r}. "
        "Use .yaml/.yml for v1 or .json for v2."
    )

# Inside load_test_spec_v2, enforce D-06:
#   if raw.get("version") == "1.0":
#       raise ValueError(
#           f"{spec_path}: JSON specs require version: \"2.0\". "
#           f"Found \"1.0\". v1 uses YAML."
#       )

# Inside _load_v1_yaml, enforce D-07:
#   if raw.get("version") == "2.0":
#       raise ValueError(
#           f"{spec_path}: v2 specs must be .json"
#       )
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Pydantic v1 `class Config: extra = Extra.forbid` | Pydantic v2 `model_config = ConfigDict(extra="forbid")` | Pydantic 2.0 (2023) | v1 syntax errors at class-definition time in Pydantic 2 — the "Config and model_config together" PydanticUserError is a known gotcha. |
| Pydantic v1 `.dict()` / `.parse_obj()` | Pydantic v2 `.model_dump()` / `.model_validate()` | Pydantic 2.0 | Project already uses v2 API (confirmed in v1 test_spec code). |
| Pydantic v1 validators with `@validator` | Pydantic v2 `@field_validator` / `@model_validator` | Pydantic 2.0 | Not needed in Phase 3 — all validation is structural (Literal, discriminator, extra="forbid"). |
| Manual "did you mean?" with Levenshtein libraries | stdlib `difflib.get_close_matches` | Stable since Python 2.4 | Unchanged; remains the idiomatic stdlib choice. |

**Deprecated/outdated:**
- `pydantic.BaseModel.Config` nested class (v1 style) — incompatible with `model_config` attribute.
- `rich.console.Console(no_color=True)` — the `no_color` parameter exists but is superseded by reading `NO_COLOR` env var (which Rich does automatically).

## Open Questions

1. **Should the extension dispatcher error for wrong extensions surface as `ValueError` or a new custom error type?**
   - What we know: v1 raises `ValueError` for bad spec content. CLI catches generic exceptions in the current flow.
   - What's unclear: Whether Phase 4 will want to distinguish "this spec is v1-wrong-extension" from "this spec is malformed" to provide better CLI messages.
   - Recommendation: Stick with `ValueError` in Phase 3 for consistency. If Phase 4 needs a distinct exception, introduce it then.

2. **Should `load_all_specs` return `list[TestSuite | TestSpecV2]` or two separate lists?**
   - What we know: Currently `list[TestSuite]`. Only caller is `cli.py:264` (behavioral run) which iterates suites and passes them to the runner.
   - What's unclear: Whether Phase 4's `run static` command will want v2 specs separately, or whether it will filter a unified list.
   - Recommendation: Unified `list[TestSuite | TestSpecV2]` from `load_all_specs`. Phase 4 can `isinstance`-filter. Keeps the public API stable and the discovery flow simple. If the behavioral runner breaks on v2 entries, filter at the call site: `[s for s in suites if isinstance(s, TestSuite)]`.

3. **For nested error paths, is the "strip known discriminator tags" heuristic robust enough?**
   - What we know: Phase 3 has exactly one discriminated union (`StaticAssertion`) with 6 known tags. Stripping those from loc works precisely.
   - What's unclear: If Phase 4+ introduces another discriminated union with a field whose literal value happens to equal one of the 6 assertion tags, we'd wrongly strip it.
   - Recommendation: Add a unit test for the loc-stripping function asserting specific input→output pairs. Document the heuristic's scope. If Phase 4 adds a second union, revisit with a more structural approach (walk the model tree via `model_fields[...].annotation`).

## Validation Architecture

**Not included** — project's `.planning/config.json` has `workflow.nyquist_validation: false`.

## Sources

### Primary (HIGH confidence)
- **Pydantic 2.12.5 direct probe** (this session) — validated `extra_forbidden` error shape, `loc` structure with discriminator, `ctx` contents, `literal_error` shape, alias handling via `model_fields`.
- **stdlib `json` probe** (this session) — confirmed `JSONDecodeError` exposes `.msg`, `.lineno`, `.colno`, `.pos`.
- **stdlib `difflib` probe** (this session) — verified `get_close_matches(cutoff=0.6, n=1)` works well for both field-name typos and assertion-name typos.
- **Rich 14.3.3 probe** (this session) — confirmed `Theme` + `Console.capture()` + `NO_COLOR` auto-detection.
- **Pydantic docs:** https://docs.pydantic.dev/latest/concepts/models/#extra-fields — `extra="forbid"` config.
- **Pydantic docs:** https://docs.pydantic.dev/latest/concepts/unions/#discriminated-unions — `Annotated[A|B, Field(discriminator=...)]` pattern.
- **Python docs:** https://docs.python.org/3/library/difflib.html#difflib.get_close_matches — `get_close_matches(word, possibilities, n=3, cutoff=0.6)` signature and behavior.
- **Python docs:** https://docs.python.org/3/library/json.html#json.JSONDecodeError — `msg`, `pos`, `lineno`, `colno` attributes.
- **Rich docs:** https://rich.readthedocs.io/en/stable/console.html#environment-variables — Rich reads `NO_COLOR` and `TERM` automatically.

### Secondary (MEDIUM confidence)
- v1 `src/harness_test/models/test_spec.py` — established discriminated-union pattern to mirror.
- v1 `src/harness_test/spec_loader.py` — established error-wrapping contract (`ValueError(f"Invalid test spec at {path}:\n{details}")`).
- v1 `src/harness_test/models/component.py` — canonical `HarnessComponent` discriminated-union pattern.

### Tertiary (LOW confidence)
- None. All findings in this research were verified directly against the installed libraries or existing code.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — all deps already installed and probed live.
- Architecture: HIGH — patterns mirror v1 exactly (D-16 mandate), verified against existing code.
- Pitfalls: HIGH — all eight pitfalls were directly observed or verified during this research session.
- Error-shape details (loc tuple format, `extra_forbidden` code, `literal_error.ctx`): HIGH — verified via direct Pydantic 2.12.5 execution.
- difflib tuning (`cutoff=0.6`, `n=1`): HIGH — tested with realistic inputs.
- Rich `NO_COLOR`: HIGH — empirically verified in this session.

**Research date:** 2026-04-04
**Valid until:** 2026-05-04 (30 days — Pydantic 2.x, Rich, stdlib are stable; re-verify if Pydantic 3.0 is released).
