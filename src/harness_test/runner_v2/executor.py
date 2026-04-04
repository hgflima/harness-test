"""v2 static executor — run assertions against scanned components.

Entry point is ``run_static_spec``. Flow per assertion (D-07):
  1. Look up AssertionSpec in ASSERTION_REGISTRY.
  2. Compute effective_types = target ∩ registry.component_types
     (or registry.component_types if target is None per D-09).
  3. Filter components by type.
  4. Call run_rules_filtered with the registry's rule_ids.
  5. Pass if findings empty, fail otherwise (D-04).

Sync function (D-06) — static validation is CPU-bound.
"""

import time
from pathlib import Path

from pydantic import BaseModel

from harness_test.models.component import HarnessComponent
from harness_test.models.test_spec_v2 import TestSpecV2
from harness_test.models.validation import Finding
from harness_test.runner_v2.registry import ASSERTION_REGISTRY
from harness_test.validator import run_rules_filtered


class StaticAssertionResult(BaseModel):
    """Result of evaluating a single static assertion (D-13).

    Passed iff findings list is empty (D-04).
    """

    assertion_type: str
    target: list[str] | None
    passed: bool
    components_checked: int
    findings: list[Finding] = []


class StaticRunResult(BaseModel):
    """Result of running all assertions in a v2 static spec (D-14)."""

    spec_file: Path
    assertion_results: list[StaticAssertionResult] = []
    passed: bool
    duration_seconds: float


def run_static_spec(
    spec: TestSpecV2,
    spec_file: Path,
    components: list[HarnessComponent],
    project_root: Path,
) -> StaticRunResult:
    """Execute all assertions in a v2 spec against scanned components.

    Args:
        spec: Validated v2 test spec (from load_test_spec_v2).
        spec_file: Path to the spec JSON file (surfaced in StaticRunResult
            for the display layer).
        components: Scanned harness components (from scan_project).
        project_root: Project root for rules that resolve paths/imports.

    Returns:
        StaticRunResult aggregating per-assertion outcomes.
    """
    start = time.monotonic()

    assertion_results: list[StaticAssertionResult] = []
    for assertion in spec.assert_:
        reg = ASSERTION_REGISTRY[assertion.type]
        # D-09 + D-10: target None -> full registry set; list -> intersection.
        if assertion.target is None:
            effective_types = reg.component_types
        else:
            effective_types = reg.component_types & frozenset(assertion.target)

        checked = [
            c for c in components if c.component_type in effective_types
        ]
        findings = run_rules_filtered(
            components=checked,
            rule_id_filter=reg.rule_ids,
            component_type_filter=effective_types,
            project_root=project_root,
        )

        assertion_results.append(
            StaticAssertionResult(
                assertion_type=assertion.type,
                target=assertion.target,
                passed=(len(findings) == 0),
                components_checked=len(checked),
                findings=findings,
            )
        )

    return StaticRunResult(
        spec_file=spec_file,
        assertion_results=assertion_results,
        passed=all(r.passed for r in assertion_results),
        duration_seconds=time.monotonic() - start,
    )
