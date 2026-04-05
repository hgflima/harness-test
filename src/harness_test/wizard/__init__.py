"""harness-test generate wizard: interactive JSON spec authoring via Agent SDK.

Public API:
  - generate_spec: top-level orchestrator (run by CLI)
  - GenerateSession: cumulative cost/token/turn tracking
  - resolve_component, build_system_prompt, call_agent_for_draft, validate_or_retry
  - derive_output_path, emit_dry_run, write_spec_to_file, resolve_collision
  - Exceptions: WizardRefused, WizardUnknownFile, WizardDocsMissing,
                WizardValidationExhausted, EditorFailure
"""

from harness_test.wizard.output import (
    derive_output_path,
    emit_dry_run,
    resolve_collision,
    write_spec_to_file,
)
from harness_test.wizard.prompt import WizardDocsMissing, build_system_prompt
from harness_test.wizard.refine import EditorFailure
from harness_test.wizard.resolver import (
    WizardRefused,
    WizardUnknownFile,
    resolve_component,
)
from harness_test.wizard.runner import generate_spec
from harness_test.wizard.sdk_call import call_agent_for_draft
from harness_test.wizard.session import GenerateSession
from harness_test.wizard.validate import (
    WizardValidationExhausted,
    extract_json,
    validate_or_retry,
)

__all__ = [
    "EditorFailure",
    "GenerateSession",
    "WizardDocsMissing",
    "WizardRefused",
    "WizardUnknownFile",
    "WizardValidationExhausted",
    "build_system_prompt",
    "call_agent_for_draft",
    "derive_output_path",
    "emit_dry_run",
    "extract_json",
    "generate_spec",
    "resolve_collision",
    "resolve_component",
    "validate_or_retry",
    "write_spec_to_file",
]
