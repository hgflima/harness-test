"""Drift test for docs/schema.json (D-11).

Enforces that the committed JSON Schema artifact stays byte-for-byte
identical to TestSpecV2.model_json_schema(mode='validation') output.
If TestSpecV2 changes without docs/schema.json being regenerated, this
test fails with a clear regeneration instruction.

Generation recipe (mirrors src/harness_test/cli.py §schema command):
    schema = TestSpecV2.model_json_schema(mode='validation')
    output = json.dumps(schema, indent=2) + "\n"
"""

from __future__ import annotations

import json
from pathlib import Path

from harness_test.models.test_spec_v2 import TestSpecV2

SCHEMA_JSON_PATH = Path(__file__).parent.parent / "docs" / "schema.json"


def _generate_live_schema_bytes() -> str:
    """Reproduce `harness-test schema` output exactly.

    Must match cli.py §schema command:
      - mode='validation'
      - json.dumps with indent=2 (no sort_keys)
      - print() adds one trailing newline
    """
    schema_dict = TestSpecV2.model_json_schema(mode="validation")
    return json.dumps(schema_dict, indent=2) + "\n"


def test_schema_json_exists() -> None:
    """docs/schema.json must be committed to the repo (D-03)."""
    assert SCHEMA_JSON_PATH.exists(), (
        f"docs/schema.json not found at {SCHEMA_JSON_PATH}. "
        f"DOC-02 requires this committed artifact. "
        f"Regenerate: uv run harness-test schema > docs/schema.json"
    )


def test_schema_json_matches_model() -> None:
    """docs/schema.json must byte-for-byte match live TestSpecV2 schema (D-11)."""
    live = _generate_live_schema_bytes()
    committed = SCHEMA_JSON_PATH.read_text(encoding="utf-8")
    assert live == committed, (
        "docs/schema.json is stale. TestSpecV2 has changed but the committed "
        "JSON Schema artifact was not regenerated.\n"
        "Fix: uv run harness-test schema > docs/schema.json\n"
        "Then: re-run the test suite to confirm parity."
    )


def test_schema_json_is_valid_json() -> None:
    """docs/schema.json must be parseable as JSON (defense-in-depth)."""
    content = SCHEMA_JSON_PATH.read_text(encoding="utf-8")
    parsed = json.loads(content)
    assert isinstance(parsed, dict), "schema.json root must be a JSON object"


def test_schema_json_has_trailing_newline() -> None:
    """docs/schema.json must end with exactly one trailing newline.

    This mirrors print()'s behavior in cli.py §schema command so that
    `harness-test schema > docs/schema.json` produces a file that is
    byte-for-byte identical to the committed artifact.
    """
    content = SCHEMA_JSON_PATH.read_text(encoding="utf-8")
    assert content.endswith("\n"), (
        "docs/schema.json must end with a trailing newline (matches "
        "print() behavior in harness-test schema command)."
    )
    assert not content.endswith("\n\n"), (
        "docs/schema.json must end with exactly ONE trailing newline, "
        "not two or more."
    )


def test_schema_contains_all_six_discriminator_tags() -> None:
    """The committed schema must expose all 6 static assertion discriminator tags.

    Defense-in-depth check: if TestSpecV2's discriminated union ever loses
    a variant, this test catches it even before the drift check runs.
    """
    content = SCHEMA_JSON_PATH.read_text(encoding="utf-8")
    expected_tags = {
        "imports_resolve",
        "no_duplicate_rules",
        "frontmatter_valid",
        "scripts_exist",
        "scripts_executable",
        "events_recognized",
    }
    for tag in expected_tags:
        assert f'"{tag}"' in content, (
            f"docs/schema.json is missing discriminator tag {tag!r}. "
            f"Either TestSpecV2 regressed or schema.json is stale."
        )
