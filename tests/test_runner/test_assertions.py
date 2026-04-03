"""Tests for assertion evaluators and CapturedOutput dataclass."""

import pytest

from harness_test.models.test_spec import (
    ExitCodeAssertion,
    OutputContainsAssertion,
    OutputMatchesAssertion,
    OutputNotContainsAssertion,
    ToolCalledAssertion,
    ToolNotCalledAssertion,
)
from harness_test.runner.assertions import (
    CapturedOutput,
    evaluate_all_assertions,
    evaluate_assertion,
)


# ---------------------------------------------------------------------------
# CapturedOutput dataclass
# ---------------------------------------------------------------------------


class TestCapturedOutput:
    def test_default_values(self):
        captured = CapturedOutput()
        assert captured.output == ""
        assert captured.tool_calls == []
        assert captured.usage == {}
        assert captured.cost == 0.0
        assert captured.exit_code == 0

    def test_custom_values(self):
        captured = CapturedOutput(
            output="hello world",
            tool_calls=[{"name": "Write", "input": {}}],
            usage={"input_tokens": 100, "output_tokens": 50},
            cost=0.001,
            exit_code=1,
        )
        assert captured.output == "hello world"
        assert len(captured.tool_calls) == 1
        assert captured.usage["input_tokens"] == 100
        assert captured.cost == 0.001
        assert captured.exit_code == 1


# ---------------------------------------------------------------------------
# output_contains assertions
# ---------------------------------------------------------------------------


class TestOutputContainsAssertion:
    def test_passes_when_value_found(self):
        assertion = OutputContainsAssertion(value="hello")
        captured = CapturedOutput(output="say hello world")
        result = evaluate_assertion(assertion, captured)
        assert result.passed is True
        assert result.type == "output_contains"
        assert result.expected == "hello"

    def test_fails_when_value_missing(self):
        assertion = OutputContainsAssertion(value="missing")
        captured = CapturedOutput(output="hello")
        result = evaluate_assertion(assertion, captured)
        assert result.passed is False
        assert result.type == "output_contains"
        assert result.expected == "missing"
        assert result.actual is not None
        assert "hello" in result.actual


# ---------------------------------------------------------------------------
# output_not_contains assertions
# ---------------------------------------------------------------------------


class TestOutputNotContainsAssertion:
    def test_passes_when_value_absent(self):
        assertion = OutputNotContainsAssertion(value="error")
        captured = CapturedOutput(output="all good")
        result = evaluate_assertion(assertion, captured)
        assert result.passed is True
        assert result.type == "output_not_contains"

    def test_fails_when_value_present(self):
        assertion = OutputNotContainsAssertion(value="error")
        captured = CapturedOutput(output="got error")
        result = evaluate_assertion(assertion, captured)
        assert result.passed is False
        assert result.type == "output_not_contains"
        assert "Found at position" in (result.actual or "")


# ---------------------------------------------------------------------------
# output_matches assertions
# ---------------------------------------------------------------------------


class TestOutputMatchesAssertion:
    def test_passes_when_pattern_matches(self):
        assertion = OutputMatchesAssertion(pattern=r"\d{3}")
        captured = CapturedOutput(output="code 404 here")
        result = evaluate_assertion(assertion, captured)
        assert result.passed is True
        assert result.type == "output_matches"
        assert result.actual == "404"

    def test_fails_when_pattern_not_found(self):
        assertion = OutputMatchesAssertion(pattern=r"\d{3}")
        captured = CapturedOutput(output="no digits")
        result = evaluate_assertion(assertion, captured)
        assert result.passed is False
        assert result.type == "output_matches"
        assert result.actual == "No match found"


# ---------------------------------------------------------------------------
# tool_called assertions
# ---------------------------------------------------------------------------


class TestToolCalledAssertion:
    def test_passes_when_tool_was_called(self):
        assertion = ToolCalledAssertion(tool="Write")
        captured = CapturedOutput(
            tool_calls=[{"name": "Write", "input": {}}]
        )
        result = evaluate_assertion(assertion, captured)
        assert result.passed is True
        assert result.type == "tool_called"

    def test_fails_when_tool_not_called(self):
        assertion = ToolCalledAssertion(tool="Write")
        captured = CapturedOutput(tool_calls=[])
        result = evaluate_assertion(assertion, captured)
        assert result.passed is False
        assert result.type == "tool_called"

    def test_passes_with_args_contain(self):
        assertion = ToolCalledAssertion(tool="Write", args_contain="test.py")
        captured = CapturedOutput(
            tool_calls=[
                {"name": "Write", "input": {"file_path": "test.py"}}
            ]
        )
        result = evaluate_assertion(assertion, captured)
        assert result.passed is True

    def test_fails_with_wrong_args(self):
        assertion = ToolCalledAssertion(tool="Write", args_contain="test.py")
        captured = CapturedOutput(
            tool_calls=[
                {"name": "Write", "input": {"file_path": "other.py"}}
            ]
        )
        result = evaluate_assertion(assertion, captured)
        assert result.passed is False


# ---------------------------------------------------------------------------
# tool_not_called assertions
# ---------------------------------------------------------------------------


class TestToolNotCalledAssertion:
    def test_passes_when_tool_absent(self):
        assertion = ToolNotCalledAssertion(tool="Bash")
        captured = CapturedOutput(
            tool_calls=[{"name": "Write", "input": {}}]
        )
        result = evaluate_assertion(assertion, captured)
        assert result.passed is True
        assert result.type == "tool_not_called"

    def test_fails_when_tool_present(self):
        assertion = ToolNotCalledAssertion(tool="Bash")
        captured = CapturedOutput(
            tool_calls=[{"name": "Bash", "input": {}}]
        )
        result = evaluate_assertion(assertion, captured)
        assert result.passed is False


# ---------------------------------------------------------------------------
# exit_code assertions
# ---------------------------------------------------------------------------


class TestExitCodeAssertion:
    def test_passes_when_code_matches(self):
        assertion = ExitCodeAssertion(value=0)
        captured = CapturedOutput(exit_code=0)
        result = evaluate_assertion(assertion, captured)
        assert result.passed is True
        assert result.type == "exit_code"

    def test_fails_when_code_differs(self):
        assertion = ExitCodeAssertion(value=0)
        captured = CapturedOutput(exit_code=1)
        result = evaluate_assertion(assertion, captured)
        assert result.passed is False
        assert result.actual == "1"


# ---------------------------------------------------------------------------
# evaluate_all_assertions
# ---------------------------------------------------------------------------


class TestEvaluateAllAssertions:
    def test_evaluates_multiple_assertions(self):
        assertions = [
            OutputContainsAssertion(value="hello"),
            ExitCodeAssertion(value=0),
        ]
        captured = CapturedOutput(output="hello world", exit_code=0)
        results = evaluate_all_assertions(assertions, captured)
        assert len(results) == 2
        assert all(r.passed for r in results)

    def test_mixed_pass_fail(self):
        assertions = [
            OutputContainsAssertion(value="hello"),
            OutputContainsAssertion(value="missing"),
        ]
        captured = CapturedOutput(output="hello world")
        results = evaluate_all_assertions(assertions, captured)
        assert len(results) == 2
        assert results[0].passed is True
        assert results[1].passed is False
