"""Validation retry loop with feedback injection (D-13, D-14, D-15, D-16)."""

from collections.abc import Awaitable, Callable

from pydantic import ValidationError

from harness_test.models.test_spec_v2 import TestSpecV2


class WizardValidationExhausted(Exception):
    """Raised when all N validation retry attempts fail (D-15)."""

    exit_code: int = 1

    def __init__(
        self,
        attempts: int,
        last_error: str,
        last_raw: str,
        cumulative_cost: float,
        cumulative_tokens: int = 0,
    ) -> None:
        self.attempts = attempts
        self.last_error = last_error
        self.last_raw = last_raw
        self.cumulative_cost = cumulative_cost
        self.cumulative_tokens = cumulative_tokens
        super().__init__(f"Validation failed after {attempts} attempts. Last error: {last_error}")


def extract_json(text: str) -> str:
    """Strip ```json ... ``` or ``` ... ``` fences from agent output (Pitfall 2).

    Defensive 10-line helper: LLMs wrap JSON in fences ~5-10% of the time
    even when instructed otherwise.
    """
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _format_validation_error(exc: ValidationError) -> str:
    """Format Pydantic ValidationError for AGENT feedback (concise, actionable)."""
    lines = []
    for err in exc.errors():
        loc = " -> ".join(str(x) for x in err["loc"])
        input_val = err.get("input")
        lines.append(f"  {loc}: {err['msg']} (got: {input_val!r})")
    return "\n".join(lines)


async def validate_or_retry(
    system_prompt: str,
    initial_user_message: str,
    call_agent: Callable[[str, str], Awaitable[tuple[str, dict, float]]],
    max_attempts: int = 3,
) -> tuple[TestSpecV2, int, float, int]:
    """Attempt up to N validation retries; raise WizardValidationExhausted on exhaustion.

    The agent is expected to emit {"summary": "...", "spec": {...}} wrapping.
    Extracts the "spec" object and validates as TestSpecV2. Returns the validated
    spec. Summary is re-parsed by the caller from the raw response if needed.

    Returns:
        (TestSpecV2, turn_count, cumulative_cost, cumulative_tokens)
    """
    import json as json_lib

    cumulative_cost = 0.0
    cumulative_tokens = 0
    turn_count = 0
    message = initial_user_message
    last_error: str | None = None
    last_raw: str | None = None

    for _attempt in range(max_attempts):
        raw, usage, cost = await call_agent(system_prompt, message)
        cumulative_cost += cost
        cumulative_tokens += usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
        turn_count += 1
        last_raw = raw

        candidate_json = extract_json(raw)
        try:
            # Agent emits {"summary": ..., "spec": {...}} — extract "spec"
            outer = json_lib.loads(candidate_json)
            if not isinstance(outer, dict) or "spec" not in outer:
                raise ValueError("Expected {'summary': ..., 'spec': {...}} wrapping object")
            spec_json = json_lib.dumps(outer["spec"])
            spec = TestSpecV2.model_validate_json(spec_json)
            return spec, turn_count, cumulative_cost, cumulative_tokens
        except ValidationError as e:
            last_error = _format_validation_error(e)
        except (ValueError, json_lib.JSONDecodeError) as e:
            last_error = f"  root: {e} (got: {candidate_json[:200]!r})"

        message = (
            f"Your last output failed validation:\n{last_error}\n"
            f"Fix the error and emit ONLY the corrected JSON object "
            f"with the {{'summary': ..., 'spec': {{...}}}} wrapping."
        )

    raise WizardValidationExhausted(
        attempts=max_attempts,
        last_error=last_error or "unknown",
        last_raw=last_raw or "",
        cumulative_cost=cumulative_cost,
        cumulative_tokens=cumulative_tokens,
    )
