"""Tests for extension-based dispatcher in spec_loader.

Covers:
- .yaml / .yml files still dispatch to v1 (regression)
- .json files dispatch to v2 loader (new)
- Case-insensitive extension matching (.JSON uppercase)
- Unsupported extension raises ValueError
- D-07: YAML with version: "2.0" rejected with "v2 specs must be .json"
- discover_test_specs includes .json files (mixed discovery, sorted)
- load_all_specs returns mixed list[TestSuite | TestSpecV2]
- Fail-fast on first invalid spec
"""

import json
from pathlib import Path

import pytest


# ---- valid v1 YAML content for regression tests ---------------------------

VALID_V1_YAML = """\
version: "1.0"
harness: CLAUDE.md
name: Sample
tests: []
"""

VALID_V2_JSON = {
    "version": "2.0",
    "phase": "static",
    "assert": [{"type": "imports_resolve"}],
}


# ---- Tests 1-2: backward compat (.yaml / .yml still dispatch to v1) -------


def test_dispatch_yaml_extension_returns_testsuite(tmp_path: Path):
    """load_test_spec(Path('x.yaml')) still returns a TestSuite from valid v1 YAML."""
    from harness_test.models.test_spec import TestSuite
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_path / "v1.yaml"
    spec_path.write_text(VALID_V1_YAML)
    result = load_test_spec(spec_path)
    assert isinstance(result, TestSuite)
    assert result.name == "Sample"


def test_dispatch_yml_extension_returns_testsuite(tmp_path: Path):
    """load_test_spec(Path('x.yml')) still returns a TestSuite from valid v1 YAML."""
    from harness_test.models.test_spec import TestSuite
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_path / "v1.yml"
    spec_path.write_text(VALID_V1_YAML)
    result = load_test_spec(spec_path)
    assert isinstance(result, TestSuite)


# ---- Test 3: .json files dispatch to v2 loader ----------------------------


def test_dispatch_json_extension_returns_testspecv2(tmp_path: Path):
    """load_test_spec(Path('x.json')) returns a TestSpecV2 from valid v2 JSON."""
    from harness_test.models.test_spec_v2 import TestSpecV2
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_path / "v2.json"
    spec_path.write_text(json.dumps(VALID_V2_JSON))
    result = load_test_spec(spec_path)
    assert isinstance(result, TestSpecV2)
    assert result.version == "2.0"
    assert len(result.assert_) == 1


# ---- Test 4: case-insensitive extension -----------------------------------


def test_dispatch_uppercase_json_extension(tmp_path: Path):
    """load_test_spec(Path('x.JSON')) (uppercase) also dispatches to v2."""
    from harness_test.models.test_spec_v2 import TestSpecV2
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_path / "v2.JSON"
    spec_path.write_text(json.dumps(VALID_V2_JSON))
    result = load_test_spec(spec_path)
    assert isinstance(result, TestSpecV2)


# ---- Test 5: unsupported extension ----------------------------------------


def test_dispatch_unsupported_extension_raises(tmp_path: Path):
    """load_test_spec(Path('x.txt')) raises with 'Unsupported spec extension' and '.txt'."""
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_path / "bad.txt"
    spec_path.write_text("irrelevant")
    with pytest.raises(ValueError) as excinfo:
        load_test_spec(spec_path)
    msg = str(excinfo.value)
    assert "Unsupported spec extension" in msg
    assert ".txt" in msg


# ---- Test 6: D-07 guard (YAML with v2 version) -----------------------------


def test_yaml_with_v2_version_rejected(tmp_path: Path):
    """YAML file with version: '2.0' raises ValueError 'v2 specs must be .json'."""
    from harness_test.spec_loader import load_test_spec

    spec_path = tmp_path / "bad.yaml"
    spec_path.write_text('version: "2.0"\nharness: CLAUDE.md\nname: x\ntests: []\n')
    with pytest.raises(ValueError) as excinfo:
        load_test_spec(spec_path)
    assert "v2 specs must be .json" in str(excinfo.value)


# ---- Test 7: mixed discovery ----------------------------------------------


def test_discover_returns_mixed_json_yaml_sorted(tmp_path: Path):
    """discover_test_specs returns a sorted mixed list of .json and .yaml files."""
    from harness_test.spec_loader import discover_test_specs

    tests_dir = tmp_path / ".harness-test" / "tests"
    tests_dir.mkdir(parents=True)
    (tests_dir / "b.json").write_text("{}")
    (tests_dir / "a.yaml").write_text("")
    (tests_dir / "c.json").write_text("{}")
    (tests_dir / "d.yml").write_text("")

    result = discover_test_specs(tmp_path)
    # Sorted alphabetically by Path.name
    names = [p.name for p in result]
    assert names == sorted(names)
    assert "a.yaml" in names
    assert "b.json" in names
    assert "c.json" in names
    assert "d.yml" in names
    assert len(result) == 4


# ---- Test 8: missing tests dir returns empty -------------------------------


def test_discover_returns_empty_when_dir_missing(tmp_path: Path):
    """discover_test_specs returns empty list when .harness-test/tests/ does not exist."""
    from harness_test.spec_loader import discover_test_specs

    result = discover_test_specs(tmp_path)
    assert result == []


# ---- Test 9: json-only discovery (no regression) --------------------------


def test_discover_only_json_files(tmp_path: Path):
    """discover_test_specs with only .json files returns only .json files."""
    from harness_test.spec_loader import discover_test_specs

    tests_dir = tmp_path / ".harness-test" / "tests"
    tests_dir.mkdir(parents=True)
    (tests_dir / "a.json").write_text("{}")
    (tests_dir / "b.json").write_text("{}")

    result = discover_test_specs(tmp_path)
    assert len(result) == 2
    assert all(p.suffix == ".json" for p in result)


# ---- Test 10: heterogeneous load_all_specs --------------------------------


def test_load_all_specs_mixed_types(tmp_path: Path):
    """load_all_specs returns a heterogeneous list[TestSuite | TestSpecV2]."""
    from harness_test.models.test_spec import TestSuite
    from harness_test.models.test_spec_v2 import TestSpecV2
    from harness_test.spec_loader import load_all_specs

    tests_dir = tmp_path / ".harness-test" / "tests"
    tests_dir.mkdir(parents=True)
    (tests_dir / "v1.yaml").write_text(VALID_V1_YAML)
    (tests_dir / "v2.json").write_text(json.dumps(VALID_V2_JSON))

    result = load_all_specs(tmp_path)
    assert len(result) == 2
    types = {type(x) for x in result}
    assert TestSuite in types
    assert TestSpecV2 in types


# ---- Test 11: v1-only load_all_specs (backward compat) --------------------


def test_load_all_specs_v1_only_backward_compat(tmp_path: Path):
    """load_all_specs with only v1 YAML files returns list[TestSuite]."""
    from harness_test.models.test_spec import TestSuite
    from harness_test.spec_loader import load_all_specs

    tests_dir = tmp_path / ".harness-test" / "tests"
    tests_dir.mkdir(parents=True)
    (tests_dir / "a.yaml").write_text(VALID_V1_YAML)
    (tests_dir / "b.yml").write_text(VALID_V1_YAML)

    result = load_all_specs(tmp_path)
    assert len(result) == 2
    assert all(isinstance(x, TestSuite) for x in result)


# ---- Test 12: fail-fast on first invalid spec -----------------------------


def test_load_all_specs_fails_fast_on_first_invalid(tmp_path: Path):
    """load_all_specs fails fast on first invalid spec (does not continue)."""
    from harness_test.spec_loader import load_all_specs

    tests_dir = tmp_path / ".harness-test" / "tests"
    tests_dir.mkdir(parents=True)
    # a.json is invalid (missing required fields) — sorted first
    (tests_dir / "a.json").write_text(json.dumps({}))
    (tests_dir / "z.yaml").write_text(VALID_V1_YAML)

    with pytest.raises(ValueError):
        load_all_specs(tmp_path)
