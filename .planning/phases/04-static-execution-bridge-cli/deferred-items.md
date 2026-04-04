# Phase 4 Deferred Items

Pre-existing issues discovered during execution but out of scope (not caused by current task changes).

## Out-of-scope lint findings

### tests/test_validator/test_hooks.py: F401 unused import `os`

**Discovered:** 2026-04-04 during Plan 04-01 Task 2 (unrelated file)
**Not caused by:** Plan 04-01 changes
**Fix required:** Remove `import os` on line 3
**Scope:** Pre-existing; should be cleaned up in a dedicated lint pass plan.
