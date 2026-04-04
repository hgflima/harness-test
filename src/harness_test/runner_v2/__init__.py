"""DSL v2 static executor package.

Parallel to runner/ (which hosts the behavioral Agent SDK executor).
Exports the registry for both spec-load-time target validation and
runtime assertion execution.
"""

from harness_test.runner_v2.registry import ASSERTION_REGISTRY, AssertionSpec

__all__ = ["ASSERTION_REGISTRY", "AssertionSpec"]
