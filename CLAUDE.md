## Project

**Harness Test** — A CLI testing framework for Claude Code harness components (CLAUDE.md, skills, hooks, subagents, AGENTS.md). Three testing layers: static validation (zero tokens), behavioral testing (per-test cost), and statistical evaluation (multi-run).

**Core Value:** Test your Claude Code harness the same way you test code — run a command, get a report, know what works.

## Tech Stack

Python 3.12+ | Typer (CLI) | Pydantic (models) | Rich (output) | ruamel.yaml (specs) | claude-agent-sdk (executor)

Package manager: `uv` | Linter/formatter: `ruff` | Type checker: `pyright` | Tests: `pytest` + `pytest-asyncio`

## Commands

```bash
uv sync                              # Install dependencies
uv run harness-test init             # Discover components, detect auth, create config
uv run harness-test run --layer static    # Zero-token static validation
uv run harness-test run              # Behavioral tests via Agent SDK
uv run harness-test run --failed     # Re-run only failed tests
uv run harness-test report           # Show results with pass/fail, tokens, cost
uv run harness-test report --json    # JSON output for CI
uv run pytest                        # Run test suite (218 tests)
uv run ruff check src/ tests/        # Lint
uv run ruff format src/ tests/       # Format
```

## Project Structure

```
src/harness_test/
  cli.py          # All CLI commands (init, run, report)
  config.py       # Auth detection + config management
  spec_loader.py  # YAML test spec loader
  models/         # Pydantic models (component, config, test_spec, results, validation)
  scanner/        # One scanner per harness type + scan_project() orchestrator
  validator/      # One validator per concern + validate_all() orchestrator
  runner/         # Agent SDK executor, assertions, result collector, run_tests()
  reporter/       # Rich formatter + render_report()
tests/            # Mirrors src/ structure
.harness-test/    # Runtime config (config.yaml, test results)
```

For detailed module map and data flow, see [agent_docs/architecture.md](agent_docs/architecture.md).

## Conventions

- All data crosses module boundaries as Pydantic models, never raw dicts
- Each harness component type has a matched scanner + validator pair
- YAML parsing uses ruamel.yaml (not PyYAML) for round-trip fidelity
- Agent SDK `setting_sources=["project"]` for behavioral tests; SDK does NOT load AGENTS.md or memory
- Exit codes: 0 = success, 1 = failures/errors, 2 = runtime/config errors
- `--json` output uses Pydantic `model_dump_json()` via `print()` (not `console.print()`)
