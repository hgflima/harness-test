"""harness-test generate wizard: interactive JSON spec authoring via Agent SDK.

Public API:
  - GenerateSession: cumulative token/cost/turn tracking per wizard session
  - resolve_component: path -> HarnessComponent via scan_project() reuse (D-02)
  - Exceptions: WizardRefused, WizardUnknownFile, WizardDocsMissing, WizardValidationExhausted
"""

from harness_test.wizard.resolver import (
    WizardRefused,
    WizardUnknownFile,
    resolve_component,
)
from harness_test.wizard.session import GenerateSession

__all__ = [
    "GenerateSession",
    "WizardRefused",
    "WizardUnknownFile",
    "resolve_component",
]
