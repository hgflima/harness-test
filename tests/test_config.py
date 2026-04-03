"""Tests for config module: detect_auth, write_config, load_config."""

from pathlib import Path
from unittest.mock import patch

import pytest

from harness_test.config import detect_auth, load_config, write_config
from harness_test.models.component import ClaudeMdComponent, ExecutorType
from harness_test.models.config import AuthConfig, ProjectConfig


class TestDetectAuth:
    """Tests for detect_auth() function."""

    def test_returns_subscription_when_claude_found(self) -> None:
        """detect_auth() returns AuthConfig(method='subscription') when `which claude` succeeds."""
        with patch("shutil.which", return_value="/usr/local/bin/claude"):
            auth = detect_auth()
            assert auth.method == "subscription"

    def test_returns_api_key_when_env_set(self) -> None:
        """detect_auth() returns AuthConfig(method='api_key') when ANTHROPIC_API_KEY is set."""
        with (
            patch("shutil.which", return_value=None),
            patch.dict("os.environ", {"ANTHROPIC_API_KEY": "sk-test-key"}),
        ):
            auth = detect_auth()
            assert auth.method == "api_key"
            assert auth.api_key_env == "ANTHROPIC_API_KEY"

    def test_returns_subscription_as_fallback(self) -> None:
        """detect_auth() returns AuthConfig(method='subscription') as fallback default."""
        with (
            patch("shutil.which", return_value=None),
            patch.dict("os.environ", {}, clear=True),
        ):
            auth = detect_auth()
            assert auth.method == "subscription"


class TestWriteConfig:
    """Tests for write_config() function."""

    def test_creates_harness_test_directory(self, tmp_path: Path) -> None:
        """write_config() creates .harness-test/ directory."""
        components = [
            ClaudeMdComponent(
                path=tmp_path / "CLAUDE.md",
                executor=ExecutorType.SDK,
                sections=["Rules"],
            )
        ]
        auth = AuthConfig(method="subscription")
        write_config(tmp_path, components, auth)

        assert (tmp_path / ".harness-test").is_dir()

    def test_writes_config_yaml(self, tmp_path: Path) -> None:
        """write_config() writes config.yaml with version, auth, components, defaults."""
        components = [
            ClaudeMdComponent(
                path=tmp_path / "CLAUDE.md",
                executor=ExecutorType.SDK,
                sections=["Rules"],
            )
        ]
        auth = AuthConfig(method="subscription")
        config_path = write_config(tmp_path, components, auth)

        assert config_path.is_file()
        assert config_path.name == "config.yaml"

    def test_config_yaml_is_valid_yaml(self, tmp_path: Path) -> None:
        """write_config() config.yaml is valid YAML loadable by ruamel.yaml."""
        from ruamel.yaml import YAML

        yaml = YAML()

        components = [
            ClaudeMdComponent(
                path=tmp_path / "CLAUDE.md",
                executor=ExecutorType.SDK,
            )
        ]
        auth = AuthConfig(method="subscription")
        config_path = write_config(tmp_path, components, auth)

        data = yaml.load(config_path)
        assert data is not None
        assert data["version"] == "1.0"
        assert data["auth"]["method"] == "subscription"

    def test_config_yaml_components_match_scan(self, tmp_path: Path) -> None:
        """write_config() config.yaml components list matches scan results."""
        components = [
            ClaudeMdComponent(
                path=tmp_path / "CLAUDE.md",
                executor=ExecutorType.SDK,
            )
        ]
        auth = AuthConfig(method="subscription")
        write_config(tmp_path, components, auth)

        config = load_config(tmp_path)
        assert len(config.components) == 1
        assert config.components[0].component_type == "claude_md"
        assert config.components[0].executor == "sdk"


class TestLoadConfig:
    """Tests for load_config() function."""

    def test_reads_back_written_config(self, tmp_path: Path) -> None:
        """load_config() reads .harness-test/config.yaml and returns ProjectConfig."""
        components = [
            ClaudeMdComponent(
                path=tmp_path / "CLAUDE.md",
                executor=ExecutorType.SDK,
            )
        ]
        auth = AuthConfig(method="api_key", api_key_env="ANTHROPIC_API_KEY")
        write_config(tmp_path, components, auth)

        config = load_config(tmp_path)
        assert isinstance(config, ProjectConfig)
        assert config.version == "1.0"
        assert config.auth.method == "api_key"
        assert len(config.components) == 1

    def test_raises_file_not_found_for_missing_config(self, tmp_path: Path) -> None:
        """load_config() raises FileNotFoundError when config.yaml does not exist."""
        with pytest.raises(FileNotFoundError):
            load_config(tmp_path)
