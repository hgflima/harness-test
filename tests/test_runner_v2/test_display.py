"""Tests for render_static_results (D-15, D-16, D-17).

Covers:
- one row per assertion per spec (D-15)
- indented finding details beneath FAIL rows (D-16)
- verbose mode listing checked components under PASS rows (D-17)
- Target column formatting (None -> 'all', list -> comma-joined)
- PASS/FAIL color markup
"""

from pathlib import Path

from rich.console import Console

from harness_test.models.validation import Finding, Severity
from harness_test.runner_v2 import (
    StaticAssertionResult,
    StaticRunResult,
    render_static_results,
)


def _capture(run_results: list[StaticRunResult], verbose: bool = False) -> str:
    # Rich must use force_terminal=True + color_system to keep style markers
    # when capturing. Default Console in capture() still renders markup,
    # but ANSI colors are stripped — we assert on textual content only.
    console = Console(width=120, force_terminal=False)
    with console.capture() as cap:
        render_static_results(run_results, console, verbose=verbose)
    return cap.get()


def test_empty_run_results_prints_no_specs_message() -> None:
    """Test 1: empty list prints a no-specs message without crashing."""
    output = _capture([])
    assert "No static specs" in output


def test_pass_row_shows_components_checked() -> None:
    """Test 2: one PASS assertion prints a row with PASS and the count."""
    run = StaticRunResult(
        spec_file=Path("my-test.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=3,
                findings=[],
            )
        ],
        passed=True,
        duration_seconds=0.01,
    )
    output = _capture([run])
    assert "my-test.json" in output
    assert "imports_resolve" in output
    assert "PASS" in output
    assert "3" in output


def test_spec_file_name_in_output() -> None:
    """Test 3: table row includes the spec file basename."""
    run = StaticRunResult(
        spec_file=Path("/abs/path/to/my-test.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=1,
                findings=[],
            )
        ],
        passed=True,
        duration_seconds=0.01,
    )
    output = _capture([run])
    assert "my-test.json" in output


def test_one_row_per_assertion_per_spec() -> None:
    """Test 4: 3 assertions in one spec produce 3 rows (D-15)."""
    run = StaticRunResult(
        spec_file=Path("multi.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=1,
                findings=[],
            ),
            StaticAssertionResult(
                assertion_type="no_duplicate_rules",
                target=None,
                passed=True,
                components_checked=1,
                findings=[],
            ),
            StaticAssertionResult(
                assertion_type="frontmatter_valid",
                target=None,
                passed=True,
                components_checked=2,
                findings=[],
            ),
        ],
        passed=True,
        duration_seconds=0.02,
    )
    output = _capture([run])
    assert "imports_resolve" in output
    assert "no_duplicate_rules" in output
    assert "frontmatter_valid" in output


def test_fail_row_includes_indented_findings() -> None:
    """Test 5: FAIL rows render findings beneath with file:message (rule_id) (D-16)."""
    finding = Finding(
        component_path=Path("CLAUDE.md"),
        component_type="claude_md",
        severity=Severity.ERROR,
        rule_id="broken-import",
        message="import target not found: './missing.md'",
    )
    run = StaticRunResult(
        spec_file=Path("t.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=False,
                components_checked=1,
                findings=[finding],
            )
        ],
        passed=False,
        duration_seconds=0.01,
    )
    output = _capture([run])
    assert "FAIL" in output
    assert "CLAUDE.md" in output
    assert "import target not found" in output
    assert "broken-import" in output


def test_pass_row_at_default_verbose_has_no_detail_lines() -> None:
    """Test 6: PASS rows at verbose=False do not render extra detail lines."""
    run = StaticRunResult(
        spec_file=Path("t.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=5,
                findings=[],
            )
        ],
        passed=True,
        duration_seconds=0.01,
    )
    output = _capture([run], verbose=False)
    # Default mode: no "checked" verbose line beneath the table
    # The per-PASS detail line (D-17) should only appear with verbose=True
    assert "(checked " not in output


def test_verbose_mode_lists_checked_components_under_pass_rows() -> None:
    """Test 7: verbose=True adds a detail line under PASS rows (D-17)."""
    run = StaticRunResult(
        spec_file=Path("t.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=4,
                findings=[],
            )
        ],
        passed=True,
        duration_seconds=0.01,
    )
    output = _capture([run], verbose=True)
    # A verbose line mentioning how many components were checked
    assert "checked 4" in output or "Checked 4" in output


def test_table_column_headers_present() -> None:
    """Test 8: table columns include Spec, Assertion, Target, Status, Checked, Findings."""
    run = StaticRunResult(
        spec_file=Path("t.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=1,
                findings=[],
            )
        ],
        passed=True,
        duration_seconds=0.01,
    )
    output = _capture([run])
    assert "Spec" in output
    assert "Assertion" in output
    assert "Target" in output
    assert "Status" in output
    assert "Checked" in output
    assert "Findings" in output


def test_target_none_renders_as_all() -> None:
    """Test 9a: target=None renders in Target column as 'all'."""
    run = StaticRunResult(
        spec_file=Path("t.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=1,
                findings=[],
            )
        ],
        passed=True,
        duration_seconds=0.01,
    )
    output = _capture([run])
    assert "all" in output


def test_target_list_renders_as_comma_joined() -> None:
    """Test 9b: target=['skill','subagent'] renders comma-joined."""
    run = StaticRunResult(
        spec_file=Path("t.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="frontmatter_valid",
                target=["skill", "subagent"],
                passed=True,
                components_checked=3,
                findings=[],
            )
        ],
        passed=True,
        duration_seconds=0.01,
    )
    output = _capture([run])
    assert "skill,subagent" in output or "skill, subagent" in output


def test_pass_and_fail_labels_present_in_output() -> None:
    """Test 10: both PASS and FAIL markers appear for mixed results."""
    finding = Finding(
        component_path=Path("x.md"),
        component_type="claude_md",
        severity=Severity.ERROR,
        rule_id="broken-import",
        message="bad",
    )
    run = StaticRunResult(
        spec_file=Path("mixed.json"),
        assertion_results=[
            StaticAssertionResult(
                assertion_type="imports_resolve",
                target=None,
                passed=True,
                components_checked=1,
                findings=[],
            ),
            StaticAssertionResult(
                assertion_type="no_duplicate_rules",
                target=None,
                passed=False,
                components_checked=1,
                findings=[finding],
            ),
        ],
        passed=False,
        duration_seconds=0.01,
    )
    output = _capture([run])
    assert "PASS" in output
    assert "FAIL" in output
