"""harness-test generate wizard: interactive JSON spec authoring via Agent SDK.

Public API:
  - GenerateSession: cumulative token/cost/turn tracking per wizard session
  - resolve_component: path -> HarnessComponent via scan_project() reuse (D-02)
  - build_system_prompt: load docs/* verbatim into Agent SDK system prompt (D-13)
  - call_agent_for_draft: async claude_agent_sdk.query() wrapper (D-12)
  - validate_or_retry: validation retry loop with feedback injection (D-13, D-14)
  - Exceptions: WizardRefused, WizardUnknownFile, WizardDocsMissing, WizardValidationExhausted
"""

from harness_test.wizard.prompt import WizardDocsMissing, build_system_prompt
from harness_test.wizard.resolver import (
    WizardRefused,
    WizardUnknownFile,
    resolve_component,
)
from harness_test.wizard.sdk_call import call_agent_for_draft
from harness_test.wizard.session import GenerateSession
from harness_test.wizard.validate import (
    WizardValidationExhausted,
    extract_json,
    validate_or_retry,
)

__all__ = [
    "GenerateSession",
    "WizardDocsMissing",
    "WizardRefused",
    "WizardUnknownFile",
    "WizardValidationExhausted",
    "build_system_prompt",
    "call_agent_for_draft",
    "extract_json",
    "resolve_component",
    "validate_or_retry",
]
