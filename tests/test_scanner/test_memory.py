"""Tests for MemoryScanner."""

from pathlib import Path

import pytest

from harness_test.scanner.memory import MemoryScanner
from harness_test.models.component import MemoryComponent, ExecutorType


@pytest.fixture
def scanner() -> MemoryScanner:
    return MemoryScanner()


class TestMemoryDiscovery:
    """Tests for memory directory discovery."""

    def test_discovers_memory_directory(self, scanner: MemoryScanner, tmp_path: Path) -> None:
        """MemoryScanner.scan() discovers memory directory and returns MemoryComponent."""
        # Create a fake memory directory
        memory_dir = tmp_path / "memory"
        memory_dir.mkdir()
        (memory_dir / "MEMORY.md").write_text("# Memory Index\n")
        (memory_dir / "topic1.md").write_text("# Topic 1\n")

        # Pass memory_path directly (config override per D-06)
        scanner_with_path = MemoryScanner(memory_path=memory_dir)
        results = scanner_with_path.scan(tmp_path)
        assert len(results) == 1
        assert isinstance(results[0], MemoryComponent)

    def test_returns_empty_when_no_memory_dir(self, scanner: MemoryScanner, empty_project: Path) -> None:
        """MemoryScanner.scan() returns empty list when memory directory does not exist."""
        results = scanner.scan(empty_project)
        assert results == []

    def test_lists_memory_files(self, scanner: MemoryScanner, tmp_path: Path) -> None:
        """MemoryScanner.scan() lists .md files in memory directory."""
        memory_dir = tmp_path / "memory"
        memory_dir.mkdir()
        (memory_dir / "MEMORY.md").write_text("# Memory Index\n")
        (memory_dir / "topic1.md").write_text("# Topic 1\n")
        (memory_dir / "topic2.md").write_text("# Topic 2\n")

        scanner_with_path = MemoryScanner(memory_path=memory_dir)
        results = scanner_with_path.scan(tmp_path)
        assert len(results) == 1
        assert len(results[0].memory_files) == 3

    def test_component_is_cli_executor(self, scanner: MemoryScanner, tmp_path: Path) -> None:
        """MemoryComponent has executor set to CLI."""
        memory_dir = tmp_path / "memory"
        memory_dir.mkdir()
        (memory_dir / "MEMORY.md").write_text("# Index\n")

        scanner_with_path = MemoryScanner(memory_path=memory_dir)
        results = scanner_with_path.scan(tmp_path)
        assert results[0].executor == ExecutorType.CLI

    def test_never_fails_on_missing_memory(self, scanner: MemoryScanner, tmp_path: Path) -> None:
        """MemoryScanner.scan() does not raise on missing memory (pitfall 6)."""
        # Should not crash even when pointed at nonexistent path
        bad_scanner = MemoryScanner(memory_path=tmp_path / "nonexistent")
        results = bad_scanner.scan(tmp_path)
        assert results == []
