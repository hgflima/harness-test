"""System prompt construction from docs/assertions.md + docs/schema.json (D-13 Phase 5)."""

from pathlib import Path


class WizardDocsMissing(Exception):
    """Raised when required Phase 5 docs are absent at wizard startup."""

    exit_code: int = 2

    def __init__(self, missing: str) -> None:
        self.missing = missing
        super().__init__(str(self))

    def __str__(self) -> str:
        return f"docs/{self.missing} not found — run Phase 5 setup or restore the file from git."


_SYSTEM_PROMPT_TEMPLATE = """You are an assistant that authors harness-test v2 JSON specs.

The user will give you:
  (1) metadata about a single harness component (type + path + parsed fields)
  (2) the raw content of that component file
  (3) a brief 2-3 sentence explanation prefix the user will see above your JSON output

You must produce a valid v2 JSON spec (TestSpecV2) that asserts the most
appropriate static checks for that component. Output a JSON object of the form:

{{"summary": "<2-3 sentence explanation starting with 'This is a'>", "spec": {{<TestSpecV2 JSON>}}}}

The inner "spec" object MUST:
- Have top-level fields: "version": "2.0", "phase": "static", "assert": [...]
- Use the field key "assert" (NOT "assert_").
- Contain 0 or more assertions from the 6 allowed types.
- Not contain any extra/unknown fields (strict validation).

Output ONLY the JSON object. No markdown fences, no prose before/after.

Reference documentation follows:

============================================================
docs/assertions.md
============================================================
{assertions_md}

============================================================
docs/schema.json
============================================================
{schema_json}
============================================================
"""


def build_system_prompt(docs_root: Path) -> str:
    """Load docs/assertions.md + docs/schema.json verbatim and inject into system prompt.

    Phase 5 D-13 mandates verbatim loading — no parsers, no mirror constants.
    Raises WizardDocsMissing if either doc is absent (Research Q4 answer: fail loudly).
    """
    assertions_path = docs_root / "assertions.md"
    schema_path = docs_root / "schema.json"
    if not assertions_path.is_file():
        raise WizardDocsMissing(missing="assertions.md")
    if not schema_path.is_file():
        raise WizardDocsMissing(missing="schema.json")
    assertions_md = assertions_path.read_text(encoding="utf-8")
    schema_json = schema_path.read_text(encoding="utf-8")
    return _SYSTEM_PROMPT_TEMPLATE.format(
        assertions_md=assertions_md,
        schema_json=schema_json,
    )
