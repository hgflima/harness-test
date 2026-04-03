"""Tests for YAML test spec loader with discovery and validation."""

from pathlib import Path

import pytest


@pytest.fixture
def tmp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory with .harness-test/tests/ structure."""
    tests_dir = tmp_path / ".harness-test" / "tests"
    tests_dir.mkdir(parents=True)
    return tmp_path


@pytest.fixture
def valid_spec_yaml() -> str:
    """Return valid test spec YAML content."""
    return """\
version: "1.0"
harness: CLAUDE.md
name: Claude MD Tests
description: Tests for CLAUDE.md component
config:
  timeout: 120
tests:
  - name: test basic output
    layer: behavioral
    prompt: Say hello
    assertions:
      - type: output_contains
        value: hello
  - name: test no errors
    layer: behavioral
    prompt: Do something safe
    assertions:
      - type: output_not_contains
        value: error
      - type: exit_code
        value: 0
"""


def test_load_test_spec_valid(tmp_project: Path, valid_spec_yaml: str):
    """load_test_spec with valid YAML returns TestSuite with correct fields."""
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_project / ".harness-test" / "tests" / "claude-md.yaml"
    spec_path.write_text(valid_spec_yaml)

    suite = load_test_spec(spec_path)
    assert suite.version == "1.0"
    assert suite.harness == "CLAUDE.md"
    assert suite.name == "Claude MD Tests"
    assert suite.config.timeout == 120
    assert len(suite.tests) == 2
    assert suite.tests[0].name == "test basic output"
    assert suite.tests[0].layer == "behavioral"
    assert suite.tests[0].prompt == "Say hello"
    assert len(suite.tests[0].assertions) == 1


def test_load_test_spec_empty_file(tmp_project: Path):
    """load_test_spec with empty file raises ValueError with file path."""
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_project / ".harness-test" / "tests" / "empty.yaml"
    spec_path.write_text("")

    with pytest.raises(ValueError, match="empty"):
        load_test_spec(spec_path)


def test_load_test_spec_invalid_yaml(tmp_project: Path):
    """load_test_spec with invalid YAML raises ValueError with file path."""
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_project / ".harness-test" / "tests" / "bad.yaml"
    spec_path.write_text("version: 1.0\nharness: X\nname: T\ntests: not_a_list\n")

    with pytest.raises(ValueError, match=str(spec_path)):
        load_test_spec(spec_path)


def test_load_test_spec_missing_required_field(tmp_project: Path):
    """load_test_spec with missing required field raises ValueError with field name."""
    from harness_test.spec_loader import load_test_spec

    # Missing 'harness' field
    spec_path = tmp_project / ".harness-test" / "tests" / "missing.yaml"
    spec_path.write_text(
        'version: "1.0"\nname: Test\ntests:\n  - name: t\n    layer: behavioral\n    prompt: p\n    assertions:\n      - type: exit_code\n        value: 0\n'
    )

    with pytest.raises(ValueError, match="harness"):
        load_test_spec(spec_path)


def test_discover_test_specs_finds_yaml_files(tmp_project: Path, valid_spec_yaml: str):
    """discover_test_specs returns list of Paths for *.yaml and *.yml files."""
    from harness_test.spec_loader import discover_test_specs

    tests_dir = tmp_project / ".harness-test" / "tests"
    (tests_dir / "a.yaml").write_text(valid_spec_yaml)
    (tests_dir / "b.yml").write_text(valid_spec_yaml)
    # Non-yaml file should be ignored
    (tests_dir / "readme.txt").write_text("ignore me")

    paths = discover_test_specs(tmp_project)
    assert len(paths) == 2
    names = [p.name for p in paths]
    assert "a.yaml" in names
    assert "b.yml" in names


def test_discover_test_specs_empty_dir(tmp_project: Path):
    """discover_test_specs with empty test dir returns empty list."""
    from harness_test.spec_loader import discover_test_specs

    paths = discover_test_specs(tmp_project)
    assert paths == []


def test_discover_test_specs_no_tests_dir(tmp_path: Path):
    """discover_test_specs with no .harness-test/tests/ returns empty list."""
    from harness_test.spec_loader import discover_test_specs

    paths = discover_test_specs(tmp_path)
    assert paths == []


def test_load_all_specs_multiple(tmp_project: Path, valid_spec_yaml: str):
    """load_all_specs with 2 valid specs returns list of 2 TestSuite objects."""
    from harness_test.spec_loader import load_all_specs

    tests_dir = tmp_project / ".harness-test" / "tests"
    (tests_dir / "a.yaml").write_text(valid_spec_yaml)
    (tests_dir / "b.yaml").write_text(
        valid_spec_yaml.replace("Claude MD Tests", "Second Suite")
    )

    suites = load_all_specs(tmp_project)
    assert len(suites) == 2
    names = {s.name for s in suites}
    assert "Claude MD Tests" in names
    assert "Second Suite" in names


def test_load_all_specs_invalid_raises(tmp_project: Path, valid_spec_yaml: str):
    """load_all_specs with 1 valid and 1 invalid spec raises ValueError."""
    from harness_test.spec_loader import load_all_specs

    tests_dir = tmp_project / ".harness-test" / "tests"
    (tests_dir / "good.yaml").write_text(valid_spec_yaml)
    (tests_dir / "bad.yaml").write_text("version: 1.0\nname: Bad\ntests: not_a_list\n")

    with pytest.raises(ValueError):
        load_all_specs(tmp_project)
