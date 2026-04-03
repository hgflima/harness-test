"""Pydantic models for test execution results.

Captures per-test outcomes, assertion results, token usage,
cost estimates, and run-level summaries. These models are serialized
to JSON for result persistence and report rendering.
"""

from typing import Literal

from pydantic import BaseModel


class AssertionResult(BaseModel):
    """Result of evaluating a single assertion against captured output."""

    type: str
    passed: bool
    expected: str
    actual: str | None = None


class TokenUsage(BaseModel):
    """Token usage counters for a single test execution."""

    input_tokens: int = 0
    output_tokens: int = 0


class TestResult(BaseModel):
    """Result of executing a single test case."""

    name: str
    suite_name: str
    harness: str
    layer: str
    status: Literal["pass", "fail", "error", "timeout"]
    assertion_results: list[AssertionResult] = []
    usage: TokenUsage = TokenUsage()
    cost: float = 0.0
    duration: float = 0.0
    error_message: str | None = None


class RunSummary(BaseModel):
    """Aggregate summary of a complete test run."""

    total: int = 0
    passed: int = 0
    failed: int = 0
    errors: int = 0
    timeouts: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    total_duration: float = 0.0

    @property
    def pass_rate(self) -> float:
        """Return pass rate as a float between 0.0 and 1.0."""
        if self.total == 0:
            return 0.0
        return self.passed / self.total


class RunResult(BaseModel):
    """Complete result of a test run, including all test results and summary."""

    results: list[TestResult] = []
    summary: RunSummary = RunSummary()
    timestamp: str = ""
