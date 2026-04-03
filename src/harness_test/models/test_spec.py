"""Pydantic models for YAML test specifications.

Defines the schema for test suites, test cases, and assertion types
used by the behavioral testing layer. Assertions use a discriminated
union on the ``type`` field, following the same pattern as
``HarnessComponent`` on ``component_type``.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Assertion types (discriminated union on "type")
# ---------------------------------------------------------------------------


class OutputContainsAssertion(BaseModel):
    """Assert that agent output contains a specific string."""

    type: Literal["output_contains"] = "output_contains"
    value: str


class OutputNotContainsAssertion(BaseModel):
    """Assert that agent output does NOT contain a specific string."""

    type: Literal["output_not_contains"] = "output_not_contains"
    value: str


class OutputMatchesAssertion(BaseModel):
    """Assert that agent output matches a regex pattern."""

    type: Literal["output_matches"] = "output_matches"
    pattern: str


class ToolCalledAssertion(BaseModel):
    """Assert that a specific tool was called during execution."""

    type: Literal["tool_called"] = "tool_called"
    tool: str
    args_contain: str | None = None


class ToolNotCalledAssertion(BaseModel):
    """Assert that a specific tool was NOT called during execution."""

    type: Literal["tool_not_called"] = "tool_not_called"
    tool: str


class ExitCodeAssertion(BaseModel):
    """Assert a specific exit code from the agent execution."""

    type: Literal["exit_code"] = "exit_code"
    value: int


Assertion = Annotated[
    OutputContainsAssertion
    | OutputNotContainsAssertion
    | OutputMatchesAssertion
    | ToolCalledAssertion
    | ToolNotCalledAssertion
    | ExitCodeAssertion,
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Test structure models
# ---------------------------------------------------------------------------


class SetupStep(BaseModel):
    """A shell command to run during setup or teardown."""

    run: str


class TestConfig(BaseModel):
    """Configuration overrides for a test suite."""

    timeout: int = 60
    model: str | None = None


class TestCase(BaseModel):
    """A single test case within a test suite."""

    name: str
    layer: Literal["static", "behavioral", "statistical"]
    prompt: str
    assertions: list[Assertion]
    setup: list[SetupStep] = []
    teardown: list[SetupStep] = []


class TestSuite(BaseModel):
    """A complete test suite loaded from a YAML spec file.

    Corresponds to one ``.yaml`` file in ``.harness-test/tests/``.
    """

    version: str = "1.0"
    harness: str
    name: str
    description: str = ""
    config: TestConfig = TestConfig()
    tests: list[TestCase]
