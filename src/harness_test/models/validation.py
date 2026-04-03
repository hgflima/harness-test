"""Validation result models for harness-test findings."""

from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel


class Severity(StrEnum):
    """Severity levels for validation findings."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class Finding(BaseModel):
    """A single validation finding for a harness component."""

    component_path: Path
    component_type: str
    severity: Severity
    rule_id: str
    message: str
    suggestion: str | None = None


class ValidationResult(BaseModel):
    """Complete validation output with computed properties."""

    findings: list[Finding] = []
    components_checked: int = 0
    timestamp: str = ""

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.ERROR)

    @property
    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.WARNING)

    @property
    def info_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.INFO)

    @property
    def has_errors(self) -> bool:
        return self.error_count > 0

    def summary_line(self) -> str:
        """Return D-12 format summary line."""
        return (
            f"{self.error_count} errors, {self.warning_count} warnings, "
            f"{self.info_count} info across {self.components_checked} components"
        )
