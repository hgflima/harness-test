"""Tests for call_agent_for_draft() async SDK wrapper."""

from unittest.mock import patch

import pytest
from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock

from harness_test.wizard.sdk_call import call_agent_for_draft


async def _fake_stream(
    text: str, input_tokens: int = 100, output_tokens: int = 50, cost: float = 0.001
):
    yield AssistantMessage(
        content=[TextBlock(text=text)], model="claude-test", parent_tool_use_id=None
    )
    yield ResultMessage(
        subtype="success",
        duration_ms=100,
        duration_api_ms=90,
        is_error=False,
        num_turns=1,
        session_id="test",
        total_cost_usd=cost,
        usage={"input_tokens": input_tokens, "output_tokens": output_tokens},
    )


@pytest.mark.asyncio
@patch("harness_test.wizard.sdk_call.query")
async def test_returns_text_usage_cost(mock_query, tmp_path) -> None:
    def side_effect(prompt, options):
        return _fake_stream(
            '{"summary":"ok","spec":{"version":"2.0","phase":"static","assert":[]}}'
        )

    mock_query.side_effect = side_effect
    text, usage, cost = await call_agent_for_draft(
        system_prompt="sys",
        user_message="user",
        cwd=str(tmp_path),
    )
    assert '"summary":"ok"' in text
    assert usage["input_tokens"] == 100
    assert usage["output_tokens"] == 50
    assert cost == 0.001


@pytest.mark.asyncio
@patch("harness_test.wizard.sdk_call.query")
async def test_options_omit_setting_sources(mock_query, tmp_path) -> None:
    captured_options = []

    def side_effect(prompt, options):
        captured_options.append(options)
        return _fake_stream("{}")

    mock_query.side_effect = side_effect
    await call_agent_for_draft(system_prompt="sys", user_message="m", cwd=str(tmp_path))
    opts = captured_options[0]
    # Wizard MUST omit setting_sources (it calls Claude as a model, not a harness runner)
    # setting_sources is None/not-set by default in ClaudeAgentOptions
    assert opts.setting_sources is None or opts.setting_sources == []
    assert opts.permission_mode == "default"
    assert opts.max_turns == 1
    assert opts.cwd == str(tmp_path)
    assert opts.system_prompt == "sys"
