"""Test runner package: orchestrates behavioral test execution.

Provides ``run_tests()`` which iterates test suites sequentially (D-09),
executes each test via Agent SDK, evaluates assertions, collects results,
and persists them as JSON.
"""

import logging
import subprocess
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from harness_test.models.results import (
    AssertionResult,
    RunResult,
    RunSummary,
    TestResult,
    TokenUsage,
)
from harness_test.models.test_spec import TestSuite
from harness_test.runner.assertions import CapturedOutput, evaluate_all_assertions
from harness_test.runner.collector import estimate_cost, save_results
from harness_test.runner.executor import execute_test, run_setup_teardown

logger = logging.getLogger(__name__)


async def run_tests(
    suites: list[TestSuite],
    project_dir: Path,
    results_dir: Path,
    on_test_complete: Callable[[TestResult], None] | None = None,
    test_filter: list[str] | None = None,
) -> RunResult:
    """Run all test suites sequentially and collect results.

    Args:
        suites: List of validated ``TestSuite`` objects.
        project_dir: Path to the project root (passed to Agent SDK as cwd).
        results_dir: Path to ``.harness-test/results/`` for persisting results.
        on_test_complete: Optional callback invoked after each test completes.
            Used by the CLI layer to stream progress (D-15).
        test_filter: Optional list of ``"suite_name::test_name"`` strings to
            restrict which tests run (for ``--failed`` reruns, D-14).

    Returns:
        ``RunResult`` with all test results and computed summary.
    """
    results: list[TestResult] = []

    for suite in suites:
        for test in suite.tests:
            # Skip non-behavioral tests (static handled by validators,
            # statistical deferred to v2)
            if test.layer != "behavioral":
                continue

            # Apply test filter for --failed reruns
            qualified_name = f"{suite.name}::{test.name}"
            if test_filter is not None and qualified_name not in test_filter:
                continue

            start_time = time.monotonic()
            status = "pass"
            error_message: str | None = None
            assertion_results: list[AssertionResult] = []
            captured = CapturedOutput()

            try:
                # Run setup steps (D-06: isolation via setup/teardown)
                await run_setup_teardown(test.setup, phase="setup")
            except subprocess.CalledProcessError as exc:
                status = "error"
                error_message = (
                    f"Setup failed: {exc.cmd!r} exited with code {exc.returncode}"
                )
                elapsed = time.monotonic() - start_time
                test_result = TestResult(
                    name=test.name,
                    suite_name=suite.name,
                    harness=suite.harness,
                    layer=test.layer,
                    status=status,
                    assertion_results=[],
                    usage=TokenUsage(),
                    cost=0.0,
                    duration=elapsed,
                    error_message=error_message,
                )
                # Always run teardown even if setup failed
                await run_setup_teardown(test.teardown, phase="teardown")
                if on_test_complete is not None:
                    on_test_complete(test_result)
                results.append(test_result)
                continue

            try:
                # Execute test via Agent SDK
                captured = await execute_test(
                    test.prompt,
                    str(project_dir),
                    timeout=suite.config.timeout,
                )

                # Evaluate assertions
                assertion_results = evaluate_all_assertions(
                    test.assertions, captured
                )

                # Determine status
                if captured.exit_code != 0 and any(
                    a.type == "exit_code" for a in test.assertions
                ):
                    # exit_code assertion handles this
                    pass

                if all(r.passed for r in assertion_results):
                    status = "pass"
                else:
                    status = "fail"

            except Exception as exc:
                status = "error"
                error_message = str(exc)
                logger.exception("Test execution error for %s", test.name)

            elapsed = time.monotonic() - start_time

            # Fallback cost estimation if SDK did not report cost
            test_cost = captured.cost
            if test_cost == 0.0 and captured.usage:
                input_tok = captured.usage.get("input_tokens", 0)
                output_tok = captured.usage.get("output_tokens", 0)
                if input_tok or output_tok:
                    test_cost = estimate_cost(input_tok, output_tok)

            test_result = TestResult(
                name=test.name,
                suite_name=suite.name,
                harness=suite.harness,
                layer=test.layer,
                status=status,
                assertion_results=assertion_results,
                usage=TokenUsage(
                    input_tokens=captured.usage.get("input_tokens", 0),
                    output_tokens=captured.usage.get("output_tokens", 0),
                ),
                cost=test_cost,
                duration=elapsed,
                error_message=error_message,
            )

            # Always run teardown
            await run_setup_teardown(test.teardown, phase="teardown")

            if on_test_complete is not None:
                on_test_complete(test_result)

            results.append(test_result)

    # Compute summary
    summary = RunSummary(
        total=len(results),
        passed=sum(1 for r in results if r.status == "pass"),
        failed=sum(1 for r in results if r.status == "fail"),
        errors=sum(1 for r in results if r.status == "error"),
        timeouts=sum(1 for r in results if r.status == "timeout"),
        total_tokens=sum(
            r.usage.input_tokens + r.usage.output_tokens for r in results
        ),
        total_cost=sum(r.cost for r in results),
        total_duration=sum(r.duration for r in results),
    )

    run_result = RunResult(
        results=results,
        summary=summary,
        timestamp=datetime.now().isoformat(),
    )

    # Persist results (D-11, D-12)
    save_results(run_result, results_dir)

    return run_result
