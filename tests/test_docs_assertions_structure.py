"""Smoke test for docs/assertions.md structure (D-15).

Protects Phase 6 wizard's verbatim consumption of docs/assertions.md by
asserting that all 6 static assertion tags appear as H2 headings and that
each section contains the four mandated H3 subsections (D-05). If any of
these invariants break, the wizard's extraction logic (Phase 6) may
silently miss content.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from harness_test.models.test_spec_v2 import DISCRIMINATOR_TAGS

DOCS_ASSERTIONS_PATH = Path(__file__).parent.parent / "docs" / "assertions.md"

REQUIRED_H3_SUBSECTIONS = (
    "### Description",
    "### Applies to",
    "### Example",
    "### Fails when",
)


@pytest.fixture(scope="module")
def assertions_doc() -> str:
    """Load docs/assertions.md once per module."""
    assert DOCS_ASSERTIONS_PATH.exists(), (
        f"docs/assertions.md not found at {DOCS_ASSERTIONS_PATH}. "
        f"DOC-01 requires this file to exist."
    )
    return DOCS_ASSERTIONS_PATH.read_text(encoding="utf-8")


@pytest.mark.parametrize("tag", sorted(DISCRIMINATOR_TAGS))
def test_assertion_has_h2_heading(tag: str, assertions_doc: str) -> None:
    """Every assertion tag must appear as an H2 heading with backticks (D-05)."""
    expected_heading = f"## `{tag}`"
    assert expected_heading in assertions_doc, (
        f"Missing H2 heading {expected_heading!r} in docs/assertions.md. "
        f"Phase 6 wizard relies on this structure (D-15)."
    )


def test_all_six_assertions_present(assertions_doc: str) -> None:
    """Exactly 6 assertion H2 headings must appear (one per DISCRIMINATOR_TAGS)."""
    h2_count = sum(
        1 for line in assertions_doc.splitlines() if line.startswith("## `") and line.endswith("`")
    )
    assert h2_count == len(DISCRIMINATOR_TAGS), (
        f"Expected {len(DISCRIMINATOR_TAGS)} assertion H2 headings, found {h2_count}."
    )


@pytest.mark.parametrize("subsection", REQUIRED_H3_SUBSECTIONS)
def test_required_h3_subsection_appears_six_times(
    subsection: str, assertions_doc: str
) -> None:
    """Each mandated H3 subsection must appear at least once per assertion (D-05)."""
    count = sum(1 for line in assertions_doc.splitlines() if line == subsection)
    assert count >= len(DISCRIMINATOR_TAGS), (
        f"H3 subsection {subsection!r} appears {count} times, expected "
        f">= {len(DISCRIMINATOR_TAGS)} (one per assertion). D-05 requires "
        f"all four subsections per assertion section."
    )


def test_each_assertion_section_has_all_four_subsections(assertions_doc: str) -> None:
    """Each assertion H2 section must contain all 4 H3 subsections in order (D-05).

    Splits the document by H2 boundaries, then for each assertion section
    verifies the four subsection headings appear in the expected order.
    """
    lines = assertions_doc.splitlines()
    # Find indices of every assertion H2 heading line
    h2_indices = [
        i for i, line in enumerate(lines)
        if line.startswith("## `") and line.endswith("`")
    ]
    assert len(h2_indices) == len(DISCRIMINATOR_TAGS), (
        f"Expected {len(DISCRIMINATOR_TAGS)} H2 headings, found {len(h2_indices)}"
    )
    # For each section, collect lines until next H2 (or EOF)
    for idx, start in enumerate(h2_indices):
        end = h2_indices[idx + 1] if idx + 1 < len(h2_indices) else len(lines)
        section_lines = lines[start:end]
        heading = lines[start]
        for subsection in REQUIRED_H3_SUBSECTIONS:
            assert subsection in section_lines, (
                f"Section {heading!r} is missing required subsection "
                f"{subsection!r} (D-05 mandates all four in every assertion section)."
            )
        # Check order: indices within the section must be monotonically increasing
        positions = [
            section_lines.index(subsection) for subsection in REQUIRED_H3_SUBSECTIONS
        ]
        assert positions == sorted(positions), (
            f"Section {heading!r} has H3 subsections out of order. "
            f"Expected: Description -> Applies to -> Example -> Fails when (D-05)."
        )
