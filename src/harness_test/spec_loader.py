"""YAML test spec loader with discovery and validation error context.

Provides three functions:
- ``load_test_spec(path)``: Load and validate a single YAML test spec file
- ``discover_test_specs(root)``: Find all .yaml/.yml files in .harness-test/tests/
- ``load_all_specs(root)``: Load and validate all discovered test specs
"""

from pathlib import Path

from pydantic import ValidationError
from ruamel.yaml import YAML

from harness_test.models.test_spec import TestSuite

yaml = YAML()
yaml.preserve_quotes = True


def load_test_spec(spec_path: Path) -> TestSuite:
    """Load and validate a YAML test spec file into a TestSuite model.

    Args:
        spec_path: Path to a ``.yaml`` or ``.yml`` test spec file.

    Returns:
        Validated ``TestSuite`` instance.

    Raises:
        ValueError: If the file is empty or contains invalid spec data.
            Error messages include the file path and field path for debugging.
    """
    with open(spec_path, encoding="utf-8") as f:
        raw_data = yaml.load(f)

    if raw_data is None:
        raise ValueError(f"Empty test spec at {spec_path}")

    try:
        return TestSuite.model_validate(raw_data)
    except ValidationError as e:
        details = _format_validation_errors(e)
        raise ValueError(
            f"Invalid test spec at {spec_path}:\n{details}"
        ) from e


def discover_test_specs(project_root: Path) -> list[Path]:
    """Discover test spec files in .harness-test/tests/ directory.

    Looks for ``*.yaml`` and ``*.yml`` files in the standard test
    directory location per D-02.

    Args:
        project_root: Path to the project root directory.

    Returns:
        Sorted list of Path objects for discovered spec files.
        Returns empty list if the test directory does not exist.
    """
    tests_dir = project_root / ".harness-test" / "tests"

    if not tests_dir.is_dir():
        return []

    yaml_files = list(tests_dir.glob("*.yaml")) + list(tests_dir.glob("*.yml"))
    return sorted(yaml_files)


def load_all_specs(project_root: Path) -> list[TestSuite]:
    """Load and validate all test specs from the project.

    Discovers spec files via ``discover_test_specs`` and loads each one.
    Fails fast on the first invalid spec (no partial loading).

    Args:
        project_root: Path to the project root directory.

    Returns:
        List of validated ``TestSuite`` instances.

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
