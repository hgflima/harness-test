"""Async claude_agent_sdk.query() wrapper for JSON-authoring calls (D-10, D-12).

Key differences vs runner/executor.py:
  - NO setting_sources (wizard calls Claude as JSON-authoring model, not harness runner)
  - permission_mode="default" (no tool writes needed)
  - max_turns=1 (single-shot JSON generation per call)
"""

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    query,
)


async def call_agent_for_draft(
    system_prompt: str,
    user_message: str,
    cwd: str,
) -> tuple[str, dict, float]:
    """Call agent once, return (text_output, usage, cost_usd).

    Fresh query() per call (D-12 — no ClaudeSDKClient, mitigates bugs #560/#603).
    """
    options = ClaudeAgentOptions(
        cwd=cwd,
        system_prompt=system_prompt,
        permission_mode="default",
        max_turns=1,
        # NOTE: setting_sources deliberately OMITTED — wizard is not loading
        # the project's harness config; it's using Claude as a JSON writer.
    )

    text_parts: list[str] = []
    usage: dict = {}
    cost: float = 0.0

    async for message in query(prompt=user_message, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    text_parts.append(block.text)
        elif isinstance(message, ResultMessage):
            usage = message.usage or {}
            cost = message.total_cost_usd or 0.0

    return "".join(text_parts), usage, cost
