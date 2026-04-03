"""Tests for result collector: save_results, load_results, estimate_cost."""

import json
from pathlib import Path

import pytest

from harness_test.models.results import RunResult, RunSummary, TestResult, TokenUsage
from harness_test.runner.collector import (
    MODEL_PRICING,
    estimate_cost,
    load_results,
    save_results,
)


class TestEstimateCost:
    def test_default_model_pricing(self):
        cost = estimate_cost(1000, 500)
        # Default model (claude-sonnet-4-6): (3.0, 15.0) per MTok
        expected = (1000 * 3.0 / 1_000_000) + (500 * 15.0 / 1_000_000)
        assert cost == pytest.approx(expected)

    def test_known_model(self):
        cost = estimate_cost(1000, 500, model="claude-sonnet-4-6")
        input_rate, output_rate = MODEL_PRICING["claude-sonnet-4-6"]
        expected = (1000 * input_rate / 1_000_000) + (
            500 * output_rate / 1_000_000
        )
        assert cost == pytest.approx(expected)

    def test_unknown_model_uses_default(self):
        cost = estimate_cost(1000, 500, model="unknown-model-xyz")
        # Falls back to default pricing
        expected = (1000 * 3.0 / 1_000_000) + (500 * 15.0 / 1_000_000)
        assert cost == pytest.approx(expected)


class TestSaveResults:
    def test_creates_timestamped_and_latest_json(self, tmp_path: Path):
        result = RunResult(
            results=[
                TestResult(
                    name="test1",
                    suite_name="suite1",
                    harness="claude-md",
                    layer="behavioral",
                    status="pass",
                    usage=TokenUsage(input_tokens=100, output_tokens=50),
                    cost=0.001,
                    duration=1.5,
                )
            ],
            summary=RunSummary(
                total=1,
                passed=1,
                total_tokens=150,
                total_cost=0.001,
                total_duration=1.5,
            ),
            timestamp="2026-04-03T10:00:00",
        )
        results_dir = tmp_path / "results"
        saved_path = save_results(result, results_dir)

        # Timestamped file created
        assert saved_path.exists()
        assert saved_path.suffix == ".json"
        assert saved_path.parent == results_dir

        # latest.json also created
        latest_path = results_dir / "latest.json"
        assert latest_path.exists()

        # Content matches
        saved_data = json.loads(saved_path.read_text())
        latest_data = json.loads(latest_path.read_text())
        assert saved_data == latest_data
        assert saved_data["results"][0]["name"] == "test1"


class TestLoadResults:
    def test_loads_from_latest_json(self, tmp_path: Path):
        result = RunResult(
            results=[
                TestResult(
                    name="test1",
                    suite_name="suite1",
                    harness="claude-md",
                    layer="behavioral",
                    status="pass",
                )
            ],
            summary=RunSummary(total=1, passed=1),
            timestamp="2026-04-03T10:00:00",
        )
        results_dir = tmp_path / "results"
        save_results(result, results_dir)

        loaded = load_results(results_dir)
        assert len(loaded.results) == 1
        assert loaded.results[0].name == "test1"
        assert loaded.summary.total == 1

    def test_raises_when_no_results(self, tmp_path: Path):
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        with pytest.raises(FileNotFoundError, match="No previous run found"):
            load_results(empty_dir)
