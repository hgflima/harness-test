"""Shared Pydantic models for harness-test."""

from typing import TYPE_CHECKING, Any

from harness_test.models.component import (
    AgentsMdComponent,
    ClaudeMdComponent,
    ComponentBase,
    ExecutorType,
    HarnessComponent,
    HookComponent,
    MemoryComponent,
    SkillComponent,
    SubagentComponent,
)
from harness_test.models.config import (
    AuthConfig,
    ComponentEntry,
    DefaultsConfig,
    ProjectConfig,
)
from harness_test.models.results import (
    AssertionResult,
    RunResult,
    RunSummary,
    TestResult,
    TokenUsage,
)
from harness_test.models.test_spec import (
    Assertion,
    ExitCodeAssertion,
    OutputContainsAssertion,
    OutputMatchesAssertion,
    OutputNotContainsAssertion,
    SetupStep,
    TestCase,
    TestConfig,
    TestSuite,
    ToolCalledAssertion,
    ToolNotCalledAssertion,
)
from harness_test.models.test_spec_v2 import (
    DISCRIMINATOR_TAGS,
    STATIC_ASSERTION_BY_TAG,
    EventsRecognizedAssertion,
    FrontmatterValidAssertion,
    ImportsResolveAssertion,
    NoDuplicateRulesAssertion,
    ScriptsExecutableAssertion,
    ScriptsExistAssertion,
    StaticAssertion,
    TestSpecV2,
)
from harness_test.models.validation import (
    Finding,
    Severity,
    ValidationResult,
)

# Lazy re-export of runner_v2 result models to avoid circular imports
# (runner_v2.executor imports from harness_test.models.*, which would
# re-enter this module). PEP 562 __getattr__ defers the import until
# first attribute access.
if TYPE_CHECKING:
    from harness_test.runner_v2.executor import (
        StaticAssertionResult,
        StaticRunResult,
    )


def __getattr__(name: str) -> Any:
    if name in ("StaticAssertionResult", "StaticRunResult"):
        from harness_test.runner_v2 import executor as _exec

        return getattr(_exec, name)
    raise AttributeError(
        f"module 'harness_test.models' has no attribute {name!r}"
    )


__all__ = [
    "AgentsMdComponent",
    "Assertion",
    "AssertionResult",
    "AuthConfig",
    "ClaudeMdComponent",
    "ComponentBase",
    "ComponentEntry",
    "DISCRIMINATOR_TAGS",
    "DefaultsConfig",
    "EventsRecognizedAssertion",
    "ExecutorType",
    "ExitCodeAssertion",
    "Finding",
    "FrontmatterValidAssertion",
    "HarnessComponent",
    "HookComponent",
    "ImportsResolveAssertion",
    "MemoryComponent",
    "NoDuplicateRulesAssertion",
    "OutputContainsAssertion",
    "OutputMatchesAssertion",
    "OutputNotContainsAssertion",
    "ProjectConfig",
    "RunResult",
    "RunSummary",
    "STATIC_ASSERTION_BY_TAG",
    "ScriptsExecutableAssertion",
    "ScriptsExistAssertion",
    "Severity",
    "SetupStep",
    "SkillComponent",
    "StaticAssertion",
    "StaticAssertionResult",
    "StaticRunResult",
    "SubagentComponent",
    "TestCase",
    "TestConfig",
    "TestResult",
    "TestSpecV2",
    "TestSuite",
    "TokenUsage",
    "ToolCalledAssertion",
    "ToolNotCalledAssertion",
    "ValidationResult",
]
