"""Package for DSL v2 JSON test spec loader.

Exposes the v2 loader entry point and error formatter. Kept as a
package (not a single module) to leave room for Phase 4 helpers
without refactoring.
"""

from harness_test.spec_loader_v2.errors import format_v2_errors
from harness_test.spec_loader_v2.loader import load_test_spec_v2

__all__ = ["format_v2_errors", "load_test_spec_v2"]
