"""Tests for GenerateSession cost/token/turn accumulator."""

from harness_test.wizard.session import GenerateSession


def test_default_session_is_zeroed() -> None:
    s = GenerateSession()
    assert s.total_tokens == 0
    assert s.total_cost == 0.0
    assert s.turns == 0


def test_add_turn_accumulates() -> None:
    s = GenerateSession()
    s.add_turn(tokens=100, cost=0.001)
    s.add_turn(tokens=250, cost=0.005)
    assert s.total_tokens == 350
    assert s.total_cost == 0.006
    assert s.turns == 2


def test_session_rejects_extra_fields() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        GenerateSession(total_tokens=0, total_cost=0.0, turns=0, extra_field="x")  # type: ignore[call-arg]
