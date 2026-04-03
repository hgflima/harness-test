"""Integration tests for run_tests() orchestrator.

All tests mock execute_test() to avoid real Agent SDK calls.
"""

import subprocess
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from harness_test.models.results import RunResult
from harness_test.models.test_spec import (
    ExitCodeAssertion,
    OutputContainsAssertion,
    SetupStep,
    TestCase,
    TestConfig,
    TestSuite,
)
from harness_test.runner import run_tests
from harness_test.runner.assertions import CapturedOutput


def _make_suite(
    name: str = "test-suite",
    harness: str = "claude-md",
    tests: list[TestCase] | None = None,
    timeout: int = 60,
) -> TestSuite:
    """Helper to build a TestSuite for testing."""
    if tests is None:
        tests = [
            TestCase(
                name="basic-test",
                layer="behavioral",
                prompt="Say hello",
                assertions=[OutputContainsAssertion(value="hello")],
            )
        ]
    return TestSuite(
        harness=harness,
        name=name,
        config=TestConfig(timeout=timeout),
        tests=tests,
    )


def _make_captured(
    output: str = "hello world",
    tool_calls: list[dict] | None = None,
    usage: dict | None = None,
    cost: float = 0.01,
    exit_code: int = 0,
) -> CapturedOutput:
    """Helper to build a CapturedOutput for mocking."""
    return CapturedOutput(
        output=output,
        tool_calls=tool_calls or [],
        usage=usage or {"input_tokens": 100, "output_tokens": 50},
        cost=cost,
        exit_code=exit_code,
    )


@pytest.mark.asyncio
class TestRunTestsOrchestrator:
    async def test_basic_passing_suite(self, tmp_path: Path):
        """Test that a simple passing suite produces correct RunResult."""
        suite = _make_suite()
        results_dir = tmp_path / "results"

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(output="hello world"),
        ):
            result = await run_tests(
                [suite], tmp_path, results_dir
            )

        assert isinstance(result, RunResult)
        assert result.summary.total == 1
        assert result.summary.passed == 1
        assert result.summary.failed == 0
        assert len(result.results) == 1
        assert result.results[0].status == "pass"
        assert result.results[0].name == "basic-test"

    async def test_failing_assertion(self, tmp_path: Path):
        """Test that a failed assertion produces status='fail'."""
        suite = _make_suite(
            tests=[
                TestCase(
                    name="fail-test",
                    layer="behavioral",
                    prompt="Say something",
                    assertions=[OutputContainsAssertion(value="missing")],
                )
            ]
        )
        results_dir = tmp_path / "results"

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(output="hello world"),
        ):
            result = await run_tests(
                [suite], tmp_path, results_dir
            )

        assert result.summary.total == 1
        assert result.summary.failed == 1
        assert result.results[0].status == "fail"

    async def test_on_test_complete_callback(self, tmp_path: Path):
        """Test that on_test_complete is called for each test."""
        suite = _make_suite(
            tests=[
                TestCase(
                    name="test-a",
                    layer="behavioral",
                    prompt="prompt a",
                    assertions=[OutputContainsAssertion(value="hello")],
                ),
                TestCase(
                    name="test-b",
                    layer="behavioral",
                    prompt="prompt b",
                    assertions=[OutputContainsAssertion(value="hello")],
                ),
            ]
        )
        results_dir = tmp_path / "results"
        callback = MagicMock()

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(output="hello world"),
        ):
            result = await run_tests(
                [suite], tmp_path, results_dir,
                on_test_complete=callback,
            )

        assert callback.call_count == 2
        assert result.summary.total == 2

    async def test_test_filter(self, tmp_path: Path):
        """Test that test_filter restricts which tests run."""
        suite = _make_suite(
            name="my-suite",
            tests=[
                TestCase(
                    name="included",
                    layer="behavioral",
                    prompt="prompt",
                    assertions=[OutputContainsAssertion(value="hello")],
                ),
                TestCase(
                    name="excluded",
                    layer="behavioral",
                    prompt="prompt",
                    assertions=[OutputContainsAssertion(value="hello")],
                ),
            ],
        )
        results_dir = tmp_path / "results"

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(output="hello world"),
        ):
            result = await run_tests(
                [suite], tmp_path, results_dir,
                test_filter=["my-suite::included"],
            )

        assert result.summary.total == 1
        assert result.results[0].name == "included"

    async def test_setup_failure_marks_error(self, tmp_path: Path):
        """Test that setup failure marks the test as 'error'."""
        suite = _make_suite(
            tests=[
                TestCase(
                    name="setup-fail",
                    layer="behavioral",
                    prompt="prompt",
                    assertions=[OutputContainsAssertion(value="hello")],
                    setup=[SetupStep(run="false")],  # `false` exits 1
                ),
            ],
        )
        results_dir = tmp_path / "results"

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(),
        ):
            result = await run_tests(
                [suite], tmp_path, results_dir
            )

        assert result.summary.total == 1
        assert result.summary.errors == 1
        assert result.results[0].status == "error"
        assert "Setup failed" in (result.results[0].error_message or "")

    async def test_saves_results_to_disk(self, tmp_path: Path):
        """Test that results are saved to results_dir."""
        suite = _make_suite()
        results_dir = tmp_path / "results"

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(output="hello world"),
        ):
            await run_tests([suite], tmp_path, results_dir)

        latest = results_dir / "latest.json"
        assert latest.exists()

    async def test_skips_non_behavioral_tests(self, tmp_path: Path):
        """Test that non-behavioral layer tests are skipped."""
        suite = _make_suite(
            tests=[
                TestCase(
                    name="static-test",
                    layer="static",
                    prompt="irrelevant",
                    assertions=[OutputContainsAssertion(value="x")],
                ),
                TestCase(
                    name="behavioral-test",
                    layer="behavioral",
                    prompt="Say hello",
                    assertions=[OutputContainsAssertion(value="hello")],
                ),
            ],
        )
        results_dir = tmp_path / "results"

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(output="hello world"),
        ):
            result = await run_tests(
                [suite], tmp_path, results_dir
            )

        # Only behavioral test runs
        assert result.summary.total == 1
        assert result.results[0].name == "behavioral-test"

    async def test_summary_aggregation(self, tmp_path: Path):
        """Test that RunSummary aggregates tokens, cost, duration correctly."""
        suite = _make_suite(
            tests=[
                TestCase(
                    name="test1",
                    layer="behavioral",
                    prompt="prompt",
                    assertions=[OutputContainsAssertion(value="hello")],
                ),
                TestCase(
                    name="test2",
                    layer="behavioral",
                    prompt="prompt",
                    assertions=[OutputContainsAssertion(value="hello")],
                ),
            ],
        )
        results_dir = tmp_path / "results"

        with patch(
            "harness_test.runner.execute_test",
            new_callable=AsyncMock,
            return_value=_make_captured(
                output="hello",
                usage={"input_tokens": 100, "output_tokens": 50},
                cost=0.01,
            ),
        ):
            result = await run_tests(
                [suite], tmp_path, results_dir
            )

        assert result.summary.total == 2
        assert result.summary.passed == 2
        assert result.summary.total_tokens == 300  # 150 * 2
        assert result.summary.total_cost == pytest.approx(0.02)
