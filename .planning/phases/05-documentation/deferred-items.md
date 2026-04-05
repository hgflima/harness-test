# Deferred Items — Phase 05 Documentation

Items discovered during plan execution but deferred as out-of-scope for the
current plan. Not caused by current task's changes.

## From 05-02

### Pre-existing ruff warnings (30 total)

Discovered while running `uv run ruff check src/ tests/` for plan verification.
None are in files touched by 05-02 (`docs/schema.json`, `docs/schema.md`,
`tests/test_schema_drift.py`, `README.md`). All errors predate this plan.

Examples:
- F401 unused imports in `src/harness_test/cli.py`, `src/harness_test/runner/executor.py`, `tests/test_cli.py`, etc.
- 28/30 are `--fix` auto-fixable

**Recommendation:** Run `uv run ruff check src/ tests/ --fix` as a cleanup task
in a future hygiene plan, or defer until Phase 6 (wizard) touches these files.

**Not fixed here because:** Scope boundary — only auto-fix issues directly
caused by current task's changes.
