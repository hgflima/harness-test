"""Tests for test spec and result Pydantic models."""

import json

import pytest
from pydantic import ValidationError


# -- Assertion type tests --


def test_output_contains_assertion_validates():
    """OutputContainsAssertion with type and value validates."""
    from harness_test.models.test_spec import OutputContainsAssertion

    a = OutputContainsAssertion(type="output_contains", value="hello")
    assert a.type == "output_contains"
    assert a.value == "hello"


def test_output_not_contains_assertion_validates():
    """OutputNotContainsAssertion with type and value validates."""
    from harness_test.models.test_spec import OutputNotContainsAssertion

    a = OutputNotContainsAssertion(type="output_not_contains", value="error")
    assert a.type == "output_not_contains"
    assert a.value == "error"


def test_output_matches_assertion_validates():
    """OutputMatchesAssertion with type and pattern validates."""
    from harness_test.models.test_spec import OutputMatchesAssertion

    a = OutputMatchesAssertion(type="output_matches", pattern=r"\d+")
    assert a.type == "output_matches"
    assert a.pattern == r"\d+"


def test_tool_called_assertion_validates():
    """ToolCalledAssertion with type and tool validates, args_contain optional."""
    from harness_test.models.test_spec import ToolCalledAssertion

    a = ToolCalledAssertion(type="tool_called", tool="Write")
    assert a.type == "tool_called"
    assert a.tool == "Write"
    assert a.args_contain is None

    a2 = ToolCalledAssertion(type="tool_called", tool="Write", args_contain="hello.py")
    assert a2.args_contain == "hello.py"


def test_tool_not_called_assertion_validates():
    """ToolNotCalledAssertion with type and tool validates."""
    from harness_test.models.test_spec import ToolNotCalledAssertion

    a = ToolNotCalledAssertion(type="tool_not_called", tool="Bash")
    assert a.type == "tool_not_called"
    assert a.tool == "Bash"


def test_exit_code_assertion_validates():
    """ExitCodeAssertion with type and value validates."""
    from harness_test.models.test_spec import ExitCodeAssertion

    a = ExitCodeAssertion(type="exit_code", value=0)
    assert a.type == "exit_code"
    assert a.value == 0


def test_assertion_discriminated_union_dispatches():
    """Assertion union dispatches on type field for all 6 types."""
    from pydantic import TypeAdapter

    from harness_test.models.test_spec import Assertion

    adapter = TypeAdapter(Assertion)

    cases = [
        {"type": "output_contains", "value": "hi"},
        {"type": "output_not_contains", "value": "err"},
        {"type": "output_matches", "pattern": r"\d+"},
        {"type": "tool_called", "tool": "Write"},
        {"type": "tool_not_called", "tool": "Bash"},
        {"type": "exit_code", "value": 0},
    ]
    for data in cases:
        result = adapter.validate_python(data)
        assert result.type == data["type"]


def test_invalid_assertion_type_raises_error():
    """Invalid assertion type raises ValidationError."""
    from pydantic import TypeAdapter

    from harness_test.models.test_spec import Assertion

    adapter = TypeAdapter(Assertion)
    with pytest.raises(ValidationError):
        adapter.validate_python({"type": "invalid_type", "value": "x"})


# -- TestCase tests --


def test_test_case_validates():
    """TestCase with required fields validates."""
    from harness_test.models.test_spec import TestCase

    tc = TestCase(
        name="test basic output",
        layer="behavioral",
        prompt="Say hello",
        assertions=[{"type": "output_contains", "value": "hello"}],
    )
    assert tc.name == "test basic output"
    assert tc.layer == "behavioral"
    assert tc.prompt == "Say hello"
    assert len(tc.assertions) == 1


def test_test_case_layer_values():
    """TestCase validates static, behavioral, statistical layers; rejects invalid."""
    from harness_test.models.test_spec import TestCase

    for layer in ("static", "behavioral", "statistical"):
        tc = TestCase(
            name="t",
            layer=layer,
            prompt="p",
            assertions=[{"type": "exit_code", "value": 0}],
        )
        assert tc.layer == layer

    with pytest.raises(ValidationError):
        TestCase(
            name="t",
            layer="invalid_layer",
            prompt="p",
            assertions=[{"type": "exit_code", "value": 0}],
        )


def test_test_case_setup_teardown():
    """TestCase with setup and teardown steps validates."""
    from harness_test.models.test_spec import TestCase

    tc = TestCase(
        name="test with setup",
        layer="behavioral",
        prompt="Do something",
        assertions=[{"type": "exit_code", "value": 0}],
        setup=[{"run": "mkdir /tmp/test"}],
        teardown=[{"run": "rm -rf /tmp/test"}],
    )
    assert len(tc.setup) == 1
    assert tc.setup[0].run == "mkdir /tmp/test"
    assert len(tc.teardown) == 1
    assert tc.teardown[0].run == "rm -rf /tmp/test"


# -- TestSuite tests --


def test_test_suite_validates():
    """TestSuite with version, harness, name, tests validates."""
    from harness_test.models.test_spec import TestSuite

    suite = TestSuite(
        version="1.0",
        harness="CLAUDE.md",
        name="Claude MD Tests",
        tests=[
            {
                "name": "test 1",
                "layer": "behavioral",
                "prompt": "p",
                "assertions": [{"type": "exit_code", "value": 0}],
            }
        ],
    )
    assert suite.version == "1.0"
    assert suite.harness == "CLAUDE.md"
    assert suite.name == "Claude MD Tests"
    assert len(suite.tests) == 1


# -- TestConfig tests --


def test_test_config_defaults():
    """TestConfig defaults to timeout=60."""
    from harness_test.models.test_spec import TestConfig

    cfg = TestConfig()
    assert cfg.timeout == 60
    assert cfg.model is None


def test_test_config_custom_timeout():
    """TestConfig with custom timeout validates."""
    from harness_test.models.test_spec import TestConfig

    cfg = TestConfig(timeout=120)
    assert cfg.timeout == 120


# -- Result model tests --


def test_assertion_result_validates():
    """AssertionResult with required fields validates."""
    from harness_test.models.results import AssertionResult

    ar = AssertionResult(type="output_contains", passed=True, expected="hello")
    assert ar.type == "output_contains"
    assert ar.passed is True
    assert ar.expected == "hello"
    assert ar.actual is None


def test_test_result_validates():
    """TestResult with all fields validates."""
    from harness_test.models.results import TestResult, TokenUsage

    tr = TestResult(
        name="test basic",
        suite_name="Claude MD Tests",
        harness="CLAUDE.md",
        layer="behavioral",
        status="pass",
        assertion_results=[],
        usage=TokenUsage(input_tokens=100, output_tokens=50),
        cost=0.001,
        duration=2.5,
    )
    assert tr.name == "test basic"
    assert tr.status == "pass"
    assert tr.usage.input_tokens == 100
    assert tr.cost == 0.001


def test_test_result_status_values():
    """TestResult validates pass/fail/error/timeout statuses."""
    from harness_test.models.results import TestResult

    for status in ("pass", "fail", "error", "timeout"):
        tr = TestResult(
            name="t",
            suite_name="s",
            harness="h",
            layer="behavioral",
            status=status,
        )
        assert tr.status == status


def test_run_result_validates():
    """RunResult with results list and summary validates."""
    from harness_test.models.results import RunResult, RunSummary

    rr = RunResult(
        results=[],
        summary=RunSummary(total=10, passed=8, failed=2),
    )
    assert rr.summary.total == 10
    assert rr.summary.passed == 8


def test_run_result_json_serialization():
    """RunResult.model_dump_json() produces valid JSON."""
    from harness_test.models.results import RunResult, RunSummary

    rr = RunResult(
        results=[],
        summary=RunSummary(total=5, passed=5),
    )
    json_str = rr.model_dump_json()
    parsed = json.loads(json_str)
    assert parsed["summary"]["total"] == 5


def test_run_summary_pass_rate():
    """RunSummary pass_rate computes correctly."""
    from harness_test.models.results import RunSummary

    s1 = RunSummary(total=10, passed=7)
    assert s1.pass_rate == 0.7

    s2 = RunSummary(total=0, passed=0)
    assert s2.pass_rate == 0.0


def test_run_summary_pass_rate_edge_cases():
    """RunSummary pass_rate handles various edge cases."""
    from harness_test.models.results import RunSummary

    s_all = RunSummary(total=5, passed=5)
    assert s_all.pass_rate == 1.0

    s_none = RunSummary(total=5, passed=0)
    assert s_none.pass_rate == 0.0


# -- Re-export tests --


def test_models_init_exports_test_spec_types():
    """models/__init__.py re-exports TestSuite and assertion types."""
    from harness_test.models import (
        Assertion,
        ExitCodeAssertion,
        OutputContainsAssertion,
        OutputMatchesAssertion,
        OutputNotContainsAssertion,
        TestCase,
        TestConfig,
        TestSuite,
        ToolCalledAssertion,
        ToolNotCalledAssertion,
    )

    # Just verify imports work
    assert TestSuite is not None
    assert Assertion is not None


def test_models_init_exports_result_types():
    """models/__init__.py re-exports RunResult and related types."""
    from harness_test.models import (
        AssertionResult,
        RunResult,
        RunSummary,
        TestResult,
        TokenUsage,
    )

    assert RunResult is not None
    assert TestResult is not None
