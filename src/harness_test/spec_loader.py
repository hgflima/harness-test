"""Test spec loader with extension-based dispatch for v1 YAML and v2 JSON.

Provides:
- ``load_test_spec(path)``: Dispatches by file extension to v1 YAML or v2 JSON loader
- ``discover_test_specs(root)``: Find .yaml/.yml/.json files in .harness-test/tests/
- ``load_all_specs(root)``: Load and validate all discovered test specs (mixed types)

Extension rules (D-05):
- ``.yaml`` / ``.yml`` -> v1 parser (TestSuite)
- ``.json``           -> v2 parser (TestSpecV2)

Wrong-extension guards (D-06 enforced in v2 loader, D-07 enforced here).
"""

from pathlib import Path

from pydantic import ValidationError
from ruamel.yaml import YAML

from harness_test.models.test_spec import TestSuite
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.spec_loader_v2 import load_test_spec_v2

yaml = YAML()
yaml.preserve_quotes = True

TestSpec = TestSuite | TestSpecV2


def load_test_spec(spec_path: Path) -> TestSpec:
    """Load and validate a test spec file, dispatched by extension.

    Args:
        spec_path: Path to a test spec file. Supported extensions:
            ``.yaml`` / ``.yml`` (v1) and ``.json`` (v2).

    Returns:
        Validated ``TestSuite`` (v1) or ``TestSpecV2`` (v2).

    Raises:
        ValueError: If the extension is unsupported, the file content
            is empty, or the spec fails validation.
    """
    ext = spec_path.suffix.lower()
    if ext in (".yaml", ".yml"):
        return _load_v1_yaml(spec_path)
    if ext == ".json":
        return load_test_spec_v2(spec_path)
    raise ValueError(
        f"Unsupported spec extension at {spec_path}: {ext!r}. "
        "Use .yaml/.yml for v1 or .json for v2."
    )


def _load_v1_yaml(spec_path: Path) -> TestSuite:
    """Load and validate a v1 YAML test spec file into a TestSuite model.

    Enforces D-07: YAML specs with ``version: "2.0"`` are rejected.

    Args:
        spec_path: Path to a ``.yaml`` or ``.yml`` test spec file.

    Returns:
        Validated ``TestSuite`` instance.

    Raises:
        ValueError: If the file is empty, declares v2, or contains
            invalid spec data. Error messages include the file path
            and field path for debugging.
    """
    with open(spec_path, encoding="utf-8") as f:
        raw_data = yaml.load(f)

    if raw_data is None:
        raise ValueError(f"Empty test spec at {spec_path}")

    # D-07: YAML file declaring v2 is a hard error.
    if isinstance(raw_data, dict) and raw_data.get("version") == "2.0":
        raise ValueError(
            f"{spec_path}: v2 specs must be .json"
        )

    try:
        return TestSuite.model_validate(raw_data)
    except ValidationError as e:
        details = _format_validation_errors(e)
        raise ValueError(
            f"Invalid test spec at {spec_path}:\n{details}"
        ) from e


def discover_test_specs(project_root: Path) -> list[Path]:
    """Discover test spec files in .harness-test/tests/ directory.

    Looks for ``*.yaml``, ``*.yml``, and ``*.json`` files in the standard
    test directory location (D-02, D-03). Flat (non-recursive) glob.

    Args:
        project_root: Path to the project root directory.

    Returns:
        Sorted list of Path objects for discovered spec files (mixed
        extensions). Returns empty list if the test directory does
        not exist.
    """
    tests_dir = project_root / ".harness-test" / "tests"

    if not tests_dir.is_dir():
        return []

    spec_files = (
        list(tests_dir.glob("*.yaml"))
        + list(tests_dir.glob("*.yml"))
        + list(tests_dir.glob("*.json"))
    )
    return sorted(spec_files)


def load_all_specs(project_root: Path) -> list[TestSpec]:
    """Load and validate all test specs from the project.

    Discovers spec files via ``discover_test_specs`` and loads each one.
    Fails fast on the first invalid spec (no partial loading).

    Returns a mixed list of v1 ``TestSuite`` and v2 ``TestSpecV2``
    instances. Callers that only handle one type should
    ``isinstance``-filter the result.

    Args:
        project_root: Path to the project root directory.

    Returns:
        List of validated spec instances (mixed types).

    Raises:
        ValueError: If any discovered spec file is invalid.
    """
    spec_paths = discover_test_specs(project_root)
    return [load_test_spec(path) for path in spec_paths]


def _format_validation_errors(exc: ValidationError) -> str:
    """Format Pydantic validation errors with field path context.

    Args:
        exc: The Pydantic ``ValidationError`` to format.

    Returns:
        Human-readable multi-line string with field paths and error messages.
    """
    lines = []
    for err in exc.errors():
        loc = " -> ".join(str(x) for x in err["loc"])
        msg = err["msg"]
        lines.append(f"  {loc}: {msg}")
    return "\n".join(lines)
