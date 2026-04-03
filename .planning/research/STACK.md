# Stack Research

**Domain:** CLI + TUI testing framework for Claude Code harness components (Python)
**Researched:** 2026-04-03
**Confidence:** HIGH

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.12+ | Runtime | Required by Claude Agent SDK (>=3.10). 3.12 gives TaskGroup, ExceptionGroup, and improved error messages. 3.13 optional for free-threaded experiments but not required. |
| claude-agent-sdk | >=0.1.55 | Primary executor for behavioral/statistical tests | This IS the product's core. Provides `query()` async iterator, `ClaudeAgentOptions` with `setting_sources` for native harness loading (CLAUDE.md, skills, hooks), built-in tool execution, hooks, subagents, session management. Replaces the old `claude-code-sdk` (deprecated). |
| Typer | >=0.24 | CLI framework | Type-hint driven, auto-generates help, shell completion, built on Click internally. Active development (0.24.1 as of Feb 2026). Zero boilerplate for subcommands (`init`, `run`, `generate`, `report`). |
| Textual | >=8.0 | TUI framework | Production-stable (8.2.1 as of Mar 2026). Async-first, CSS-like styling, rich widget library, built-in testing via `app.run_test()`. The only serious Python TUI framework for complex multi-screen apps. |
| Pydantic | >=2.12 | Data validation for configs, test specs, results | Type-safe parsing with excellent error messages. 2.12.5 stable, 2.13 in beta. Rust-powered core (pydantic-core) gives 5-50x speedup over v1. Discriminated unions perfect for assertion type dispatch. |
| ruamel.yaml | >=0.19 | YAML parsing for test specs | YAML 1.2 compliant (PyYAML is stuck on 1.1). Preserves comments and formatting on round-trip -- critical when `generate` writes test specs that users later hand-edit. 0.19.1 as of Jan 2026. |
| Rich | >=14.0 | Terminal rendering (non-TUI output) | Textual dependency, already in the tree. Use directly for `report --format terminal` output, progress bars in non-TUI mode, and pretty error formatting. 14.3.3 as of Feb 2026. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| anyio | >=4.13 | Async primitives (TaskGroup, etc.) | Underlying async layer for claude-agent-sdk. Use its TaskGroup for parallel test execution in Layer 2/3. Already a transitive dependency. |
| scipy | >=1.14 | Statistical computations | Layer 3 only: confidence intervals (`scipy.stats.t.interval`), Wilson score intervals for pass rates. Lightweight import of just `scipy.stats`. Do NOT pull in statsmodels -- overkill for this use case. |
| httpx | >=0.28 | HTTP client | Only if needed for future webhook/CI integrations. NOT needed for MVP -- claude-agent-sdk handles all API communication. |
| pydantic-settings | >=2.7 | Environment variable / config file loading | For `.harness-test/config.yaml` configuration with env var overrides (e.g., `ANTHROPIC_API_KEY`). Small addition on top of Pydantic. |

### Development Tools

| Tool | Version | Purpose | Notes |
|------|---------|---------|-------|
| uv | >=0.11 | Package manager, virtualenv, Python installer | 10-100x faster than pip. Use `uv init`, `uv add`, `uv lock`. Generates `uv.lock` for reproducible builds. Standard for new Python projects in 2025-2026. |
| ruff | >=0.15 | Linter + formatter (replaces flake8, black, isort) | Single tool, written in Rust, 100x faster than alternatives. Configure in `pyproject.toml` under `[tool.ruff]`. 0.15.9 as of Apr 2026. |
| pytest | >=9.0 | Test framework for harness-test's own tests | 9.0.2 stable. Requires Python >=3.10 (matches our 3.12+ target). Fixtures, parametrize, and async support via pytest-asyncio. |
| pytest-asyncio | >=1.3 | Async test support | 1.3.0 stable (Nov 2025). Major v1.0 rewrite in May 2025 simplified API significantly. Use `mode="auto"` in pyproject.toml to avoid decorating every test. |
| pytest-xdist | >=3.8 | Parallel test execution | For running harness-test's own test suite in parallel. NOT used in the product's test runner (that uses anyio TaskGroup directly). |
| textual-dev | >=1.8 | Textual development tools | CSS live reload, dev console, screenshot testing. Install as dev dependency only. 1.8.0 as of Oct 2025. |
| pyright | >=1.1 | Static type checker | Faster than mypy (3-5x on large codebases), better defaults (checks untyped code), weekly releases, powers VS Code Pylance. Use strict mode for core modules. |

## Installation

```bash
# Initialize project with uv
uv init harness-test --python 3.12
cd harness-test

# Core dependencies
uv add "claude-agent-sdk>=0.1.55"
uv add "typer>=0.24"
uv add "textual>=8.0"
uv add "pydantic>=2.12"
uv add "pydantic-settings>=2.7"
uv add "ruamel.yaml>=0.19"
uv add "rich>=14.0"

# Layer 3 statistical support
uv add "scipy>=1.14"

# Dev dependencies
uv add --dev "pytest>=9.0"
uv add --dev "pytest-asyncio>=1.3"
uv add --dev "pytest-xdist>=3.8"
uv add --dev "ruff>=0.15"
uv add --dev "pyright>=1.1"
uv add --dev "textual-dev>=1.8"
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Typer | Click | Never for this project. Typer wraps Click and adds type-hint magic. Use Click only if you need lower-level control over parameter types, which we don't. |
| Typer | argparse | Never. argparse is stdlib but requires 3-5x more boilerplate for the same functionality. No auto-completion, no rich help formatting. |
| Textual | urwid | Never. urwid is callback-based, no CSS styling, no async-first design. Would require 5x more code for the same UI. |
| Textual | blessed/curses | Never. Raw terminal libraries with no widget system. Building a multi-screen TUI from scratch would be months of work. |
| ruamel.yaml | PyYAML | Only if comment preservation is explicitly not needed AND you want fewer dependencies. PyYAML 6.0.3 is stable but stuck on YAML 1.1, which has boolean parsing gotchas (`yes`/`no`/`on`/`off` parsed as booleans). Since users will hand-edit test specs, ruamel.yaml's round-trip fidelity justifies the switch. |
| ruamel.yaml | strictyaml | If you want schema validation baked into YAML parsing. However, Pydantic already handles validation better, making strictyaml redundant. |
| Pydantic | attrs/dataclasses | Only for simple internal data. Pydantic's discriminated unions, JSON Schema generation, and validation error messages make it superior for user-facing config/spec parsing. |
| uv | pip + venv | Only in constrained environments that cannot install uv. For development, uv is strictly better -- same interface, 100x faster. |
| uv | Poetry | Never for new projects in 2026. Poetry's resolver is slower, its lock format is non-standard, and uv has surpassed it in features and ecosystem support. |
| uv | PDM | Technically viable but smaller ecosystem. uv is backed by Astral (same team as ruff) with stronger momentum. |
| ruff | flake8 + black + isort | Never. Three tools vs one, slower, more configuration surface. ruff replaces all three with a single `pyproject.toml` section. |
| pyright | mypy | If you need plugin support (Django, SQLAlchemy). We don't -- this is a CLI/TUI tool with no ORM. Pyright is faster and more standards-forward. |
| scipy.stats | statsmodels | Only if you need regression modeling or ANOVA. For confidence intervals and pass rate statistics, `scipy.stats` is sufficient and much lighter. |
| claude-agent-sdk | anthropic (raw API) | Never for this project. The raw Anthropic SDK requires implementing your own tool loop. Claude Agent SDK provides the full agent runtime with built-in tools, which is exactly what we need to simulate real Claude Code behavior. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `claude-code-sdk` | Deprecated. Renamed to `claude-agent-sdk` in late 2025. Package is no longer maintained. | `claude-agent-sdk` -- same API, just `s/ClaudeCodeOptions/ClaudeAgentOptions/` |
| `anthropic` SDK directly | Requires manual tool loop implementation. Does not load harness (CLAUDE.md, skills, hooks). Cannot simulate real Claude Code behavior. | `claude-agent-sdk` with `setting_sources=["project"]` |
| PyYAML for test spec writing | Loses comments on round-trip. YAML 1.1 boolean gotchas will confuse users. | `ruamel.yaml` for write paths; PyYAML acceptable for read-only parsing if ruamel causes issues |
| `black` / `flake8` / `isort` | Three separate tools, slower, more config. Ruff replaces all three. | `ruff` for both linting and formatting |
| `mypy` | Slower, weaker defaults (skips untyped code), no built-in language server. | `pyright` in strict mode |
| `poetry` | Slower resolver, non-standard lock format, losing mindshare to uv. | `uv` for package management |
| `click` directly | Typer provides the same functionality with less code via type hints. | `typer` (which wraps Click internally) |
| `prompt_toolkit` | Tempting for input handling, but Textual already provides everything needed for TUI input. Adding prompt_toolkit creates widget system conflicts. | Textual's built-in Input, TextArea widgets |
| `statsmodels` | 50+ MB install for functionality we can get from scipy.stats in <5 lines. Overkill for pass rate confidence intervals. | `scipy.stats` for statistical computations |
| `asyncio.run()` in test runner | Blocks the event loop. Cannot be nested. | `anyio.TaskGroup` for concurrent test execution; Textual's async `run_test()` for TUI tests |

## Stack Patterns by Variant

**If user has Claude Code subscription (Pro/Max) but no API key:**
- Use `claude-agent-sdk` with subscription auth (SDK detects automatically)
- Set `permission_mode="acceptEdits"` for non-interactive execution
- `setting_sources=["project"]` loads CLAUDE.md and skills natively

**If user has API key only:**
- Set `ANTHROPIC_API_KEY` env var before SDK initialization
- Same `claude-agent-sdk` API, different auth path
- Consider `max_budget_usd` option to prevent runaway costs in Layer 3

**If testing AGENTS.md or memory-dependent components:**
- Fall back to CLI headless executor: `claude -p "<prompt>" --output-format json`
- These features are CLI-only; Agent SDK does not load them even with `setting_sources`
- Use `subprocess` with `asyncio.create_subprocess_exec` for async CLI execution

**If running Layer 3 statistical tests (N runs):**
- Use `anyio.TaskGroup` to run N concurrent Agent SDK queries
- Limit concurrency with `anyio.CapacityLimiter` to avoid rate limits
- Use `scipy.stats.t.interval()` for confidence intervals on pass rates
- Use Wilson score interval for small N (<30) where normal approximation fails

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| claude-agent-sdk >=0.1.55 | Python >=3.10 | SDK bundles Claude Code CLI binary. Requires `ANTHROPIC_API_KEY` or active Claude Code subscription. |
| Textual >=8.0 | Python >=3.9, Rich >=14.0 | Rich is a hard dependency of Textual. Version alignment is automatic. |
| Typer >=0.24 | Python >=3.10, Click >=8.0 | Typer wraps Click. Do not pin Click separately. |
| Pydantic >=2.12 | Python >=3.9, pydantic-core >=2.27 | pydantic-core is auto-installed. Do not pin separately. |
| ruamel.yaml >=0.19 | Python >=3.9 | No C extension required. Pure Python fallback available. |
| pytest >=9.0 | Python >=3.10, pytest-asyncio >=1.0 | pytest-asyncio 1.x had breaking changes from 0.x. Ensure >=1.0. |
| pytest-asyncio >=1.3 | anyio >=4.0 | Uses anyio internally since v1.0. Compatible with both asyncio and trio backends. |
| ruff >=0.15 | Python >=3.7 (checked code) | Ruff itself is a standalone binary. Checks code targeting any Python version. |
| uv >=0.11 | Any Python >=3.8 (managed projects) | uv manages Python installations itself. Can install Python 3.12 if not present. |

## Key Configuration

### pyproject.toml skeleton

```toml
[project]
name = "harness-test"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "claude-agent-sdk>=0.1.55",
    "typer>=0.24",
    "textual>=8.0",
    "pydantic>=2.12",
    "pydantic-settings>=2.7",
    "ruamel.yaml>=0.19",
    "rich>=14.0",
    "scipy>=1.14",
]

[project.optional-dependencies]
dev = [
    "pytest>=9.0",
    "pytest-asyncio>=1.3",
    "pytest-xdist>=3.8",
    "ruff>=0.15",
    "pyright>=1.1",
    "textual-dev>=1.8",
]

[project.scripts]
harness-test = "harness_test.main:app"

[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "N", "UP", "B", "SIM", "TCH", "RUF"]

[tool.ruff.format]
quote-style = "double"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.pyright]
pythonVersion = "3.12"
typeCheckingMode = "strict"
```

## Claude Agent SDK Key API Surface

The SDK's API is central to this project. Key constructs:

```python
# Primary executor pattern for behavioral tests
from claude_agent_sdk import query, ClaudeAgentOptions

async for message in query(
    prompt="<test prompt>",
    options=ClaudeAgentOptions(
        cwd="/path/to/project",
        setting_sources=["project"],          # Loads CLAUDE.md, skills, hooks
        allowed_tools=["Read", "Edit", "Bash", "Glob", "Grep"],
        permission_mode="acceptEdits",        # Non-interactive
        max_turns=5,                          # Bounded execution
        max_budget_usd=0.50,                  # Cost guard
        model="claude-sonnet-4-6",            # Configurable
        system_prompt={
            "type": "preset",
            "preset": "claude_code",          # Use Claude Code's system prompt
        },
    ),
):
    # message types: SystemMessage, AssistantMessage, ToolUseMessage, ToolResultMessage, ResultMessage
    pass
```

**Important SDK behaviors:**
- `setting_sources=None` (default) loads NO filesystem settings -- isolated mode
- `setting_sources=["project"]` loads `.claude/settings.json`, CLAUDE.md, skills, hooks
- `setting_sources=["user", "project", "local"]` loads everything (closest to real Claude Code)
- SDK does NOT load AGENTS.md or memory files -- those require CLI fallback
- SDK bundles Claude Code CLI binary internally -- no separate installation needed

## Sources

- [PyPI: claude-agent-sdk 0.1.55](https://pypi.org/project/claude-agent-sdk/) -- version, Python requirement (HIGH confidence)
- [Claude Agent SDK overview](https://platform.claude.com/docs/en/agent-sdk/overview) -- capabilities, setting_sources, migration from claude-code-sdk (HIGH confidence)
- [Claude Agent SDK Python reference](https://platform.claude.com/docs/en/agent-sdk/python) -- full API surface, ClaudeAgentOptions, query() signature (HIGH confidence)
- [PyPI: Typer 0.24.1](https://pypi.org/project/typer/) -- version, Python requirement (HIGH confidence)
- [PyPI: Textual 8.2.1](https://pypi.org/project/textual/) -- version, Python requirement (HIGH confidence)
- [PyPI: Pydantic 2.12.5](https://pypi.org/project/pydantic/) -- version, Python requirement (HIGH confidence)
- [PyPI: ruamel.yaml 0.19.1](https://pypi.org/project/ruamel.yaml/) -- version, YAML 1.2 support, round-trip (HIGH confidence)
- [PyPI: Rich 14.3.3](https://pypi.org/project/rich/) -- version (HIGH confidence)
- [PyPI: pytest 9.0.2](https://pypi.org/project/pytest/) -- version (HIGH confidence)
- [PyPI: pytest-asyncio 1.3.0](https://pypi.org/project/pytest-asyncio/) -- version, v1.0 breaking changes (HIGH confidence)
- [PyPI: ruff 0.15.9](https://pypi.org/project/ruff/) -- version (HIGH confidence)
- [PyPI: uv 0.11.3](https://pypi.org/project/uv/) -- version (HIGH confidence)
- [PyPI: anyio 4.13.0](https://pypi.org/project/anyio/) -- version (HIGH confidence)
- [PyPI: pytest-xdist 3.8.0](https://pypi.org/project/pytest-xdist/) -- version (HIGH confidence)
- [PyPI: textual-dev 1.8.0](https://pypi.org/project/textual-dev/) -- version (HIGH confidence)
- [PyPI: PyYAML 6.0.3](https://pypi.org/project/PyYAML/) -- version, YAML 1.1 limitation (HIGH confidence)
- [ruamel.yaml vs PyYAML comparison](https://yaml.dev/doc/ruamel.yaml/pyyaml/) -- YAML 1.2 vs 1.1, comment preservation (MEDIUM confidence)
- [Claude Agent SDK migration guide](https://platform.claude.com/docs/en/agent-sdk/migration-guide) -- claude-code-sdk deprecation (HIGH confidence)

---
*Stack research for: Python CLI + TUI testing framework for Claude Code harness components*
*Researched: 2026-04-03*
