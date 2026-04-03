"""Assertion evaluators for behavioral test output.

Evaluates each of the 6 assertion types against captured Agent SDK output.
Uses ``match assertion.type:`` dispatch on the discriminated union's type field.
"""

import json
import re
from dataclasses import dataclass, field

from harness_test.models.results import AssertionResult
from harness_test.models.test_spec import Assertion


@dataclass
class CapturedOutput:
    """Raw output captured from an Agent SDK execution.

    Internal dataclass (not Pydantic) -- never serialized to users.
    """

    output: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    cost: float = 0.0
    exit_code: int = 0


def evaluate_assertion(
    assertion: Assertion, captured: CapturedOutput
) -> AssertionResult:
    """Evaluate a single assertion against captured output.

    Dispatches on ``assertion.type`` to the appropriate evaluator.
    Returns an ``AssertionResult`` with pass/fail, expected, and actual values.
    """
    match assertion.type:
        case "output_contains":
            passed = assertion.value in captured.output
            actual = None if passed else captured.output[:200]
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=assertion.value,
                actual=actual,
            )

        case "output_not_contains":
            pos = captured.output.find(assertion.value)
            passed = pos == -1
            actual = None if passed else f"Found at position {pos}"
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=f"NOT {assertion.value}",
                actual=actual,
            )

        case "output_matches":
            match_obj = re.search(assertion.pattern, captured.output)
            passed = match_obj is not None
            actual = match_obj.group(0) if passed else "No match found"
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=assertion.pattern,
                actual=actual,
            )

        case "tool_called":
            tool_names = [tc["name"] for tc in captured.tool_calls]
            matching_tools = [
                tc
                for tc in captured.tool_calls
                if tc["name"] == assertion.tool
            ]
            if not matching_tools:
                return AssertionResult(
                    type=assertion.type,
                    passed=False,
                    expected=assertion.tool,
                    actual=str(tool_names),
                )

            if assertion.args_contain is not None:
                passed = any(
                    assertion.args_contain in json.dumps(tc["input"])
                    for tc in matching_tools
                )
            else:
                passed = True

            actual = None if passed else str(tool_names)
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=assertion.tool,
                actual=actual,
            )

        case "tool_not_called":
            tool_names = [tc["name"] for tc in captured.tool_calls]
            passed = assertion.tool not in tool_names
            actual = None if passed else str(tool_names)
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=f"NOT {assertion.tool}",
                actual=actual,
            )

        case "exit_code":
            passed = captured.exit_code == assertion.value
            actual = None if passed else str(captured.exit_code)
            return AssertionResult(
                type=assertion.type,
                passed=passed,
                expected=str(assertion.value),
                actual=actual,
            )

        case _:
            return AssertionResult(
                type=str(assertion.type),
                passed=False,
                expected="unknown assertion type",
                actual=str(assertion.type),
            )


def evaluate_all_assertions(
    assertions: list[Assertion], captured: CapturedOutput
) -> list[AssertionResult]:
    """Evaluate all assertions against captured output.

    Returns a list of ``AssertionResult`` in the same order as input assertions.
    """
    return [evaluate_assertion(a, captured) for a in assertions]
