"""Rich-themed validation error formatter for v2 JSON specs.

Produces ruff-style output (D-09) with:
- File path and field path on first line (colon-separated)
- Labeled lines for error, expected, received, and optional hint
- Rich themed colors (D-10) that auto-respect NO_COLOR env var
- "Did you mean?" hints for unknown field names via difflib (D-11, D-12, VAL-03)

Strips discriminator tags from loc paths (Pattern 4) so users see
'assert[0].taregt' not 'assert[0].imports_resolve.taregt'.

v1 _format_validation_errors() in spec_loader.py stays untouched.
"""

import difflib
from pathlib import Path

from pydantic import BaseModel, ValidationError
from rich.console import Console
from rich.markup import escape
from rich.theme import Theme

from harness_test.models.test_spec_v2 import (
    DISCRIMINATOR_TAGS,
    STATIC_ASSERTION_BY_TAG,
    TestSpecV2,
)

_theme = Theme(
    {
        "err.path": "cyan",
        "err.label": "dim",
        "err.error": "bold red",
        "err.expected": "green",
        "err.received": "yellow",
        "err.hint": "bold blue",
    }
)


def format_loc(loc: tuple) -> str:
    """Convert Pydantic loc tuple to user-facing field path.

    Strips discriminator tag segments (per Pattern 4). Integer segments
    become list-index suffixes on the preceding part.

    Examples:
        ('assert', 0, 'imports_resolve', 'taregt') -> 'assert[0].taregt'
        ('asert',)                                 -> 'asert'
        ()                                         -> '<root>'
    """
    if not loc:
        return "<root>"
    parts: list[str] = []
    for seg in loc:
        if isinstance(seg, int):
            if parts:
                parts[-1] = f"{parts[-1]}[{seg}]"
            else:
                parts.append(f"[{seg}]")
        elif seg in DISCRIMINATOR_TAGS:
            continue
        else:
            parts.append(str(seg))
    return ".".join(parts) if parts else "<root>"


def suggest_field(unknown: str, allowed: list[str]) -> str | None:
    """Return the closest-matching allowed field name, or None.

    Uses difflib.get_close_matches with cutoff=0.6, n=1 per D-11
    and Pitfall 7.
    """
    matches = difflib.get_close_matches(unknown, allowed, n=1, cutoff=0.6)
    return matches[0] if matches else None


def _allowed_fields_for_loc(loc: tuple) -> list[str]:
    """Return allowed field names (including aliases) for the model at loc.

    Phase 3 dispatch (per research 'pragmatic known-field lookup'):
    - Root loc (extra field at top of TestSpecV2)           -> TestSpecV2 fields
    - loc contains a discriminator tag                       -> that assertion class's fields
    - loc ends inside an assertion item without a tag        -> union of all assertion fields
    """
    # Default: top-level TestSpecV2 fields (using alias where defined)
    model_cls: type[BaseModel] = TestSpecV2
    for seg in loc:
        if isinstance(seg, str) and seg in STATIC_ASSERTION_BY_TAG:
            model_cls = STATIC_ASSERTION_BY_TAG[seg]
            break
    return _field_names(model_cls)


def _field_names(model_cls: type[BaseModel]) -> list[str]:
    """Return the user-visible field names for a model (aliases preferred)."""
    names: list[str] = []
    for fname, finfo in model_cls.model_fields.items():
        names.append(finfo.alias if finfo.alias else fname)
    return names


def format_v2_errors(exc: ValidationError, spec_path: Path) -> str:
    """Format a Pydantic ValidationError as a multi-line styled string.

    Output shape per error (ruff-style, D-09)::

        {spec_path}:{field_path}
          error: {message}
          expected: {expected}
          received: {received}
          hint: did you mean '{suggestion}'?   # only for extra_forbidden

    Colors via Rich Theme (D-10), auto-respects NO_COLOR (verified).
    User input is escaped (Pitfall 4) to avoid Rich markup collisions.
    """
    # soft_wrap=True disables hard wrapping at console width so long paths
    # (e.g., temp dirs in tests, nested project trees) stay on one line.
    console = Console(theme=_theme, soft_wrap=True)
    with console.capture() as cap:
        for err in exc.errors():
            _print_one_error(console, err, spec_path)
    return cap.get().rstrip()


def _print_one_error(
    console: Console, err: dict, spec_path: Path
) -> None:
    """Print a single Pydantic error dict as 3-5 styled lines."""
    loc = err.get("loc", ())
    err_type = err.get("type", "")
    msg = err.get("msg", "")
    received = err.get("input", "")
    ctx = err.get("ctx") or {}

    field_path = format_loc(loc)

    # Derive "expected" from ctx when present; fall back to message heuristics
    if err_type == "literal_error":
        expected = str(ctx.get("expected", ""))
    elif err_type == "extra_forbidden":
        expected = "no extra fields"
    elif err_type == "missing":
        expected = "field required"
    elif err_type.startswith("union_tag"):
        expected = str(ctx.get("expected_tags", ""))
    else:
        expected = err_type

    # Build "did you mean?" hint for extra_forbidden (VAL-03, D-12)
    hint: str | None = None
    if err_type == "extra_forbidden" and loc:
        unknown = str(loc[-1])
        allowed = _allowed_fields_for_loc(loc[:-1])
        match = suggest_field(unknown, allowed)
        if match is not None:
            hint = f"did you mean '{match}'?"

    # Emit lines (escape all user-supplied strings for Rich markup safety)
    console.print(
        f"[err.path]{escape(str(spec_path))}:{escape(field_path)}[/]"
    )
    console.print(
        f"  [err.label]error:[/] [err.error]{escape(msg)}[/]"
    )
    console.print(
        f"  [err.label]expected:[/] [err.expected]{escape(expected)}[/]"
    )
    console.print(
        f"  [err.label]received:[/] [err.received]{escape(repr(received))}[/]"
    )
    if hint:
        console.print(
            f"  [err.label]hint:[/] [err.hint]{escape(hint)}[/]"
        )
