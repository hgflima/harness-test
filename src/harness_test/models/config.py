"""Project configuration models for harness-test."""

from pathlib import Path

from pydantic import BaseModel


class AuthConfig(BaseModel):
    """Authentication configuration."""

    method: str = "subscription"
    api_key_env: str = "ANTHROPIC_API_KEY"


class ComponentEntry(BaseModel):
    """A component entry in the project config."""

    component_type: str
    path: str
    executor: str


class DefaultsConfig(BaseModel):
    """Default settings for test execution."""

    model: str = "claude-sonnet-4-6"
    executor: str = "sdk"
    timeout: int = 60


class ProjectConfig(BaseModel):
    """Project configuration loaded from .harness-test/config.yaml."""

    version: str = "1.0"
    auth: AuthConfig = AuthConfig()
    project_root: Path = Path(".")
    components: list[ComponentEntry] = []
    defaults: DefaultsConfig = DefaultsConfig()
