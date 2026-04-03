"""Result collector: save/load test results and cost estimation.

Persists ``RunResult`` as timestamped JSON files and provides
a ``latest.json`` shortcut for ``--failed`` reruns (D-12, D-14).
"""

from datetime import datetime
from pathlib import Path

from harness_test.models.results import RunResult

# Pricing per million tokens: (input_rate, output_rate)
# Used as fallback when SDK does not report total_cost_usd
# (e.g., subscription auth where cost is not surfaced)
MODEL_PRICING: dict[str, tuple[float, float]] = {
    "claude-sonnet-4-6": (3.0, 15.0),
    "claude-opus-4-6": (15.0, 75.0),
    "claude-haiku-3-5": (0.8, 4.0),
}

_DEFAULT_PRICING = (3.0, 15.0)


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    model: str = "claude-sonnet-4-6",
) -> float:
    """Estimate USD cost from token counts using MODEL_PRICING lookup.

    Falls back to default pricing if model is not in the pricing table.
    """
    input_rate, output_rate = MODEL_PRICING.get(model, _DEFAULT_PRICING)
    return (input_tokens * input_rate / 1_000_000) + (
        output_tokens * output_rate / 1_000_000
    )


def save_results(result: RunResult, results_dir: Path) -> Path:
    """Save run results as timestamped JSON and update latest.json.

    Creates ``results_dir`` if it does not exist.
    Returns the path to the timestamped JSON file.
    """
    results_dir.mkdir(parents=True, exist_ok=True)

    # Timestamped file (D-11)
    timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
    timestamped_path = results_dir / f"{timestamp}.json"
    json_content = result.model_dump_json(indent=2)
    timestamped_path.write_text(json_content, encoding="utf-8")

    # latest.json overwrite (D-12)
    latest_path = results_dir / "latest.json"
    latest_path.write_text(json_content, encoding="utf-8")

    return timestamped_path


def load_results(results_dir: Path) -> RunResult:
    """Load the latest run results from ``latest.json``.

    Raises:
        FileNotFoundError: If no ``latest.json`` exists in results_dir.
    """
    latest_path = results_dir / "latest.json"
    if not latest_path.is_file():
        raise FileNotFoundError(
            "No previous run found. Run harness-test run first."
        )

    content = latest_path.read_text(encoding="utf-8")
    return RunResult.model_validate_json(content)
