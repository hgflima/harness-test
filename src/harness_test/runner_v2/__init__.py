"""DSL v2 static executor package.

Parallel to runner/ (which hosts the behavioral Agent SDK executor).
Exports the registry, executor entry point, result models, and Rich
display renderer for CLI consumption (Plan 04-03).

The registry is imported eagerly because test_spec_v2.py depends on
it at model-class-definition time. The executor, result models, and
display are exposed via PEP 562 ``__getattr__`` to break the cycle
where models/test_spec_v2.py -> runner_v2.registry -> runner_v2/__init__
-> executor -> models.test_spec_v2.
"""

from typing import TYPE_CHECKING, Any

from harness_test.runner_v2.registry import ASSERTION_REGISTRY, AssertionSpec

if TYPE_CHECKING:
    from harness_test.runner_v2.display import render_static_results
    from harness_test.runner_v2.executor import (
        StaticAssertionResult,
        StaticRunResult,
        run_static_spec,
    )

__all__ = [
    "ASSERTION_REGISTRY",
    "AssertionSpec",
    "StaticAssertionResult",
    "StaticRunResult",
    "render_static_results",
    "run_static_spec",
]

_LAZY_EXPORTS = {
    "StaticAssertionResult": "harness_test.runner_v2.executor",
    "StaticRunResult": "harness_test.runner_v2.executor",
    "run_static_spec": "harness_test.runner_v2.executor",
    "render_static_results": "harness_test.runner_v2.display",
}


def __getattr__(name: str) -> Any:
    if name in _LAZY_EXPORTS:
        from importlib import import_module

        module = import_module(_LAZY_EXPORTS[name])
        return getattr(module, name)
    raise AttributeError(
        f"module 'harness_test.runner_v2' has no attribute {name!r}"
    )
