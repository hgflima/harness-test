"""Scanner protocol defining the contract for harness component scanners."""

from pathlib import Path
from typing import Protocol

from harness_test.models.component import HarnessComponent


class ComponentScanner(Protocol):
    """Protocol for harness component scanners.

    Each scanner implementation discovers and parses components of a specific type
    from the project directory. Implementations are provided in Plan 02.
    """

    component_type: str

    def scan(self, project_root: Path) -> list[HarnessComponent]:
        """Discover and parse components of this type from the project root.

        Args:
            project_root: Path to the project root directory.

        Returns:
            List of discovered harness components.
        """
        ...
