"""Tests for validate_or_retry() + extract_json() + error formatting."""

from unittest.mock import AsyncMock

import pytest

from harness_test.wizard.validate import (
    WizardValidationExhausted,
    extract_json,
    validate_or_retry,
)


def test_extract_json_plain_passthrough() -> None:
    assert extract_json('{"a": 1}') == '{"a": 1}'


def test_extract_json_strips_json_fence() -> None:
    assert extract_json('```json\n{"a":1}\n```') == '{"a":1}'


def test_extract_json_strips_bare_fence() -> None:
    assert extract_json('```\n{"a":1}\n```') == '{"a":1}'


def test_extract_json_strips_whitespace() -> None:
    assert extract_json('  \n  {"a":1}  \n  ') == '{"a":1}'


_VALID_SPEC = (
    '{"summary":"This is a skill.",'
    '"spec":{"version":"2.0","phase":"static","assert":[{"type":"frontmatter_valid"}]}}'
)

_INVALID_SPEC_UNKNOWN_ASSERTION = (
    '{"summary":"bad","spec":{"version":"2.0","phase":"static",'
    '"assert":[{"type":"not_a_real_assertion"}]}}'
)


@pytest.mark.asyncio
async def test_validates_on_first_attempt() -> None:
    call_agent = AsyncMock(
        return_value=(_VALID_SPEC, {"input_tokens": 100, "output_tokens": 50}, 0.001)
    )
    spec, turns, cost, tokens = await validate_or_retry(
        system_prompt="sys",
        initial_user_message="user",
        call_agent=call_agent,
        max_attempts=3,
    )
    assert spec.version == "2.0"
    assert spec.phase == "static"
    assert len(spec.assert_) == 1
    assert turns == 1
    assert cost == 0.001
    assert tokens == 150


@pytest.mark.asyncio
async def test_validates_on_second_attempt() -> None:
    call_agent = AsyncMock(
        side_effect=[
            (_INVALID_SPEC_UNKNOWN_ASSERTION, {"input_tokens": 50, "output_tokens": 25}, 0.0005),
            (_VALID_SPEC, {"input_tokens": 60, "output_tokens": 30}, 0.0006),
        ]
    )
    spec, turns, cost, tokens = await validate_or_retry(
        system_prompt="sys",
        initial_user_message="user",
        call_agent=call_agent,
        max_attempts=3,
    )
    assert turns == 2
    assert cost == pytest.approx(0.0011)
    assert tokens == 165


@pytest.mark.asyncio
async def test_raises_exhausted_after_3_attempts() -> None:
    call_agent = AsyncMock(
        return_value=(
            _INVALID_SPEC_UNKNOWN_ASSERTION,
            {"input_tokens": 10, "output_tokens": 10},
            0.0001,
        )
    )
    with pytest.raises(WizardValidationExhausted) as exc_info:
        await validate_or_retry(
            system_prompt="sys",
            initial_user_message="user",
            call_agent=call_agent,
            max_attempts=3,
        )
    assert exc_info.value.attempts == 3
    assert exc_info.value.exit_code == 1
    assert exc_info.value.last_raw == _INVALID_SPEC_UNKNOWN_ASSERTION
    assert exc_info.value.cumulative_cost == pytest.approx(0.0003)
    assert exc_info.value.cumulative_tokens == 60
    assert call_agent.call_count == 3


@pytest.mark.asyncio
async def test_retry_feedback_includes_error() -> None:
    captured_messages = []

    async def fake_agent(sys, msg):
        captured_messages.append(msg)
        return (_INVALID_SPEC_UNKNOWN_ASSERTION, {"input_tokens": 10, "output_tokens": 10}, 0.0001)

    with pytest.raises(WizardValidationExhausted):
        await validate_or_retry(
            system_prompt="sys",
            initial_user_message="initial user msg",
            call_agent=fake_agent,
            max_attempts=2,
        )
    assert captured_messages[0] == "initial user msg"
    assert "failed validation" in captured_messages[1]
    assert "Fix the error" in captured_messages[1]


@pytest.mark.asyncio
async def test_rejects_missing_spec_wrapping() -> None:
    # Agent emits bare spec without {"summary": ..., "spec": ...} wrapping
    bare = '{"version":"2.0","phase":"static","assert":[]}'
    call_agent = AsyncMock(return_value=(bare, {"input_tokens": 10, "output_tokens": 10}, 0.0001))
    with pytest.raises(WizardValidationExhausted) as exc_info:
        await validate_or_retry(
            system_prompt="sys",
            initial_user_message="user",
            call_agent=call_agent,
            max_attempts=2,
        )
    assert (
        "wrapping" in exc_info.value.last_error.lower()
        or "spec" in exc_info.value.last_error.lower()
    )
