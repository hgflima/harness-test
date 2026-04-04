"""JSON loader for DSL v2 test specs.

Reads a .json file, parses with stdlib json, validates via TestSpecV2.
Produces the same ValueError contract as v1 spec_loader.load_test_spec
for uniform upstream handling (D-05, D-06).
"""

import json
from pathlib import Path

from pydantic import ValidationError

from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.spec_loader_v2.errors import format_v2_errors


def load_test_spec_v2(spec_path: Path) -> TestSpecV2:
    """Load and validate a JSON v2 test spec file.

    Args:
        spec_path: Path to a ``.json`` v2 test spec file.

    Returns:
        Validated ``TestSpecV2`` instance.

    Raises:
        ValueError: If JSON is malformed, version is wrong (D-06),
            or Pydantic validation fails. Error messages include file
            path, field path, expected/received values, and
            "did you mean?" hints for unknown fields (VAL-02, VAL-03).
    """
    text = spec_path.read_text(encoding="utf-8")

    try:
        raw = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"{spec_path}:{e.lineno}:{e.colno}\n"
            f"  error: JSON parse error\n"
            f"  details: {e.msg}"
        ) from e

    # D-06: JSON spec with version: "1.0" is a hard error.
    if isinstance(raw, dict) and raw.get("version") == "1.0":
        raise ValueError(
            f"{spec_path}: JSON specs require version: \"2.0\". "
            "Found \"1.0\". v1 uses YAML."
        )

    try:
        return TestSpecV2.model_validate(raw)
    except ValidationError as e:
        details = format_v2_errors(e, spec_path)
        raise ValueError(
            f"Invalid test spec at {spec_path}:\n{details}"
        ) from e
