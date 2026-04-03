"""Agent SDK executor: wraps ``query()`` with timeout and message capture.

Each test gets a fresh ``query()`` call (D-06) with
``setting_sources=["project"]`` (D-07) for native harness loading.
"""

import asyncio
import logging
import subprocess
import time

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    query,
)

from harness_test.models.test_spec import SetupStep
from harness_test.runner.assertions import CapturedOutput

logger = logging.getLogger(__name__)

# Try importing RateLimitEvent -- some SDK versions may not export it
try:
    from claude_agent_sdk import RateLimitEvent
except ImportError:  # pragma: no cover
    RateLimitEvent = None  # type: ignore[assignment,misc]


async def run_setup_teardown(
    steps: list[SetupStep], phase: str = "setup"
) -> None:
    """Run setup or teardown shell commands.

    For setup: ``check=True`` so failures raise ``CalledProcessError``
    and the test is marked as error (Pitfall 6).
    For teardown: ``check=False`` so failures don't mask test errors;
    warnings are logged on non-zero exit.
    """
    for step in steps:
        result = subprocess.run(
            step.run,
            shell=True,
            check=(phase == "setup"),
            capture_output=True,
            text=True,
        )
        if phase != "setup" and result.returncode != 0:
            logger.warning(
                "Teardown command failed (exit %d): %s",
                result.returncode,
                step.run,
            )


async def execute_test(
    prompt: str,
    cwd: str,
    timeout: int = 60,
    max_turns: int = 10,
) -> CapturedOutput:
    """Execute a single test via Agent SDK and return captured output.

    Creates a fresh session per test (D-06). Uses ``asyncio.wait_for``
    for timeout enforcement (D-08). Captures text, tool calls, usage,
    and cost from the SDK message stream (D-10).
    """
    options = ClaudeAgentOptions(
        cwd=cwd,
        setting_sources=["project"],
        permission_mode="acceptEdits",
        max_turns=max_turns,
    )

    text_parts: list[str] = []
    tool_calls: list[dict] = []
    usage: dict = {}
    cost: float = 0.0
    exit_code: int = 0

    async def _run() -> None:
        nonlocal usage, cost, exit_code
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if hasattr(block, "text"):
                        text_parts.append(block.text)
                    elif hasattr(block, "name"):  # ToolUseBlock
                        tool_calls.append(
                            {"name": block.name, "input": block.input}
                        )
            elif isinstance(message, ResultMessage):
                usage = message.usage or {}
                cost = message.total_cost_usd or 0.0
                if message.is_error:
                    exit_code = 1
            elif RateLimitEvent is not None and isinstance(
                message, RateLimitEvent
            ):
                pass  # SDK handles rate limits internally

    try:
        await asyncio.wait_for(_run(), timeout=timeout)
    except asyncio.TimeoutError:
        logger.warning("Test timed out after %ds", timeout)
        exit_code = 1

    return CapturedOutput(
        output="\n".join(text_parts),
        tool_calls=tool_calls,
        usage=usage,
        cost=cost,
        exit_code=exit_code,
    )
