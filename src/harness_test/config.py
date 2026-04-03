"""Config module: auth detection, config writer, and config loader.

Manages .harness-test/config.yaml creation and loading.
"""

import os
import shutil
from pathlib import Path

from ruamel.yaml import YAML

from harness_test.models.component import HarnessComponent
from harness_test.models.config import (
    AuthConfig,
    ComponentEntry,
    DefaultsConfig,
    ProjectConfig,
)

yaml = YAML()
yaml.preserve_quotes = True
yaml.default_flow_style = False

_CONFIG_DIR = ".harness-test"
_CONFIG_FILE = "config.yaml"


def detect_auth() -> AuthConfig:
    """Detect authentication method for Claude access.

    Priority:
    1. `claude` CLI found via `which claude` -> subscription auth
    2. ANTHROPIC_API_KEY env var set -> API key auth
    3. Default: subscription (user may need to configure later)

    Per D-14, D-15: auto-detect everything, minimal required config.
    """
    # Check if claude CLI is available (subscription auth)
    if shutil.which("claude") is not None:
        return AuthConfig(method="subscription")

    # Check for API key env var
    if os.environ.get("ANTHROPIC_API_KEY"):
        return AuthConfig(method="api_key", api_key_env="ANTHROPIC_API_KEY")

    # Default fallback: subscription (no error per D-14, D-15)
    return AuthConfig(method="subscription")


def write_config(
    project_root: Path,
    components: list[HarnessComponent],
    auth: AuthConfig,
) -> Path:
    """Write .harness-test/config.yaml with discovered components.

    Args:
        project_root: Path to the project root directory.
        components: List of discovered harness components from scanners.
        auth: Detected authentication configuration.

    Returns:
        Path to the written config.yaml file.
    """
    config_dir = project_root / _CONFIG_DIR
    config_dir.mkdir(parents=True, exist_ok=True)

    # Build component entries, excluding those with parse errors
    component_entries = [
        ComponentEntry(
            component_type=c.component_type,
            path=str(c.path),
            executor=str(c.executor),
        )
        for c in components
        if c.parse_error is None
    ]

    config = ProjectConfig(
        version="1.0",
        auth=auth,
        project_root=project_root,
        components=component_entries,
        defaults=DefaultsConfig(),
    )

    # Serialize to dict, then write YAML
    config_data = config.model_dump(mode="json")
    # Convert project_root to string for YAML serialization
    config_data["project_root"] = str(config_data["project_root"])

    config_path = config_dir / _CONFIG_FILE
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config_data, f)

    return config_path


def load_config(project_root: Path) -> ProjectConfig:
    """Load .harness-test/config.yaml and return ProjectConfig.

    Args:
        project_root: Path to the project root directory.

    Returns:
        Validated ProjectConfig instance.

    Raises:
        FileNotFoundError: If config.yaml does not exist.
        ValueError: If config.yaml content is invalid.
    """
    config_path = project_root / _CONFIG_DIR / _CONFIG_FILE

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Config file not found at {config_path}. "
            f"Run 'harness-test init' to create it."
        )

    with open(config_path, encoding="utf-8") as f:
        data = yaml.load(f)

    if data is None:
        raise ValueError(f"Config file at {config_path} is empty.")

    try:
        return ProjectConfig.model_validate(data)
    except Exception as e:
        raise ValueError(
            f"Invalid config at {config_path}: {e}"
        ) from e
