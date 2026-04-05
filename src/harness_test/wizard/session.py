"""GenerateSession: cumulative cost/token/turn tracker for a wizard run (D-08, D-10)."""

from pydantic import BaseModel, ConfigDict


class GenerateSession(BaseModel):
    """Tracks cumulative tokens, cost, and turns across a wizard session.

    Printed in the final cost summary (D-10) and in the retry-exhausted
    error block (D-15). Users self-regulate based on per-turn cost display.
    """

    model_config = ConfigDict(extra="forbid")
    total_tokens: int = 0
    total_cost: float = 0.0
    turns: int = 0

    def add_turn(self, tokens: int, cost: float) -> None:
        """Increment cumulative counters after each agent call."""
        self.total_tokens += tokens
        self.total_cost += cost
        self.turns += 1
