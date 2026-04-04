"""Tests for the harness-test schema command (Plan 04-03 Task 1).

The ``schema`` command exports ``TestSpecV2.model_json_schema(mode='validation')``
as indented JSON to stdout via bare ``print()`` (CLAUDE.md convention, D-21, D-22).
"""

import json

from typer.testing import CliRunner

from harness_test.main import app

runner = CliRunner()


def test_schema_command_exits_zero() -> None:
    """`harness-test schema` exits with code 0."""
    result = runner.invoke(app, ["schema"])
    assert result.exit_code == 0


def test_schema_output_is_valid_json() -> None:
    """`harness-test schema` output is valid JSON parseable by json.loads."""
    result = runner.invoke(app, ["schema"])
    assert result.exit_code == 0
    parsed = json.loads(result.stdout)
    assert parsed["type"] == "object"


def test_schema_contains_all_six_assertion_defs() -> None:
    """Parsed schema `$defs` contains all six assertion class names."""
    result = runner.invoke(app, ["schema"])
    parsed = json.loads(result.stdout)
    defs = parsed["$defs"]
    for tag in [
        "ImportsResolveAssertion",
        "NoDuplicateRulesAssertion",
        "FrontmatterValidAssertion",
        "ScriptsExistAssertion",
        "ScriptsExecutableAssertion",
        "EventsRecognizedAssertion",
    ]:
        assert tag in defs, f"Missing assertion def: {tag}"


def test_schema_version_const_is_two_point_zero() -> None:
    """Parsed schema properties.version.const == '2.0'."""
    result = runner.invoke(app, ["schema"])
    parsed = json.loads(result.stdout)
    assert parsed["properties"]["version"]["const"] == "2.0"


def test_schema_phase_const_is_static() -> None:
    """Parsed schema properties.phase.const == 'static'."""
    result = runner.invoke(app, ["schema"])
    parsed = json.loads(result.stdout)
    assert parsed["properties"]["phase"]["const"] == "static"


def test_schema_discriminator_on_type() -> None:
    """Parsed schema properties.assert.items.discriminator.propertyName == 'type'."""
    result = runner.invoke(app, ["schema"])
    parsed = json.loads(result.stdout)
    assert (
        parsed["properties"]["assert"]["items"]["discriminator"]["propertyName"]
        == "type"
    )


def test_schema_additional_properties_false() -> None:
    """Parsed schema.additionalProperties is false (from extra='forbid')."""
    result = runner.invoke(app, ["schema"])
    parsed = json.loads(result.stdout)
    assert parsed["additionalProperties"] is False


def test_schema_help_works() -> None:
    """`harness-test schema --help` exits 0 and mentions the command."""
    result = runner.invoke(app, ["schema", "--help"])
    assert result.exit_code == 0
    assert "schema" in result.stdout.lower()


def test_schema_rejects_positional_argument() -> None:
    """`harness-test schema foo` fails (D-22 — no arguments)."""
    result = runner.invoke(app, ["schema", "foo"])
    assert result.exit_code != 0


def test_schema_output_has_no_ansi_codes() -> None:
    """Schema output uses bare print(), not Rich — no ANSI escapes."""
    result = runner.invoke(app, ["schema"])
    assert result.exit_code == 0
    assert "\x1b" not in result.stdout
