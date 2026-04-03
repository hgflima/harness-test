# Customer Journey To-Be: Harness Test

## Overview

This journey maps the experience of a Product Builder testing their Claude Code harness components (skills, rules, subagents, CLAUDE.md / AGENTS.md) using the Harness Test framework.

---

## Phase 1: Setup

**Happy path:**
1. User installs Harness Test via npm/pip/brew (single command)
2. User runs `harness-test init` in their project directory
3. Tool checks for Claude connectivity — detects active subscription (Pro/Max) or prompts for API key
4. Tool detects existing harness components (skills, rules, subagents, CLAUDE.md) automatically

**Exceptions:**
- **No connectivity found:** Tool asks the user to log in to Claude Code or provide an API key
- **Invalid API key:** Tool shows a clear error and re-prompts for credentials
- **No harness components detected:** Tool shows a message explaining what it looks for and asks the user to point to the correct directory

---

## Phase 2: Write Test Plan

**Happy path:**
1. User runs `harness-test generate`
2. Tool lists all detected harness components and asks which to test (default: all)
3. Tool presents a visual diagram (flowchart/mindmap) for each harness showing: the logical test path, inputs, and expected outputs — including deterministic assertions (x == 0, y == 1.2) and semantic assertions (output is semantically correct)
4. User reviews the diagram and confirms or adjusts
5. Tool produces one test spec file per harness component
6. User reviews and edits the test specs — adding assertions, expected behaviors, edge cases
7. User saves the test plans

**Exceptions:**
- **User wants to test a single harness:** User runs `harness-test generate <harness-name>` to generate the test spec only for that component
- **User disagrees with the proposed test path:** User provides feedback and tool regenerates the diagram
- **User prefers to write tests manually:** User creates a test spec file from scratch using a documented format
- **Harness component is too complex for auto-generation:** Tool generates a skeleton with TODOs and lets the user fill in the details
- **Test spec already exists for a harness:** Tool asks whether to overwrite or skip

---

## Phase 3: Execute Tests

**Happy path:**
1. User runs `harness-test run`
2. Tool executes each test case deterministically and programmatically — minimal AI dependency
3. User sees real-time progress in the terminal (pass/fail per test case)
4. All tests complete and tool displays a summary

**Exceptions:**
- **Test fails:** Tool shows the specific assertion that failed, the expected vs. actual output, and the harness component involved
- **Auth token expires mid-run:** Tool pauses, notifies the user, and resumes after re-auth
- **Timeout on a specific test:** Tool marks it as timed out, continues with remaining tests, and includes it in the report

---

## Phase 4: Review Report

**Happy path:**
1. Tool generates a structured report with: test coverage, tokens spent, performance metrics, pass/fail breakdown
2. User reviews which harness components are covered and which are not
3. User identifies underperforming or broken components at a glance
4. User exports or shares the report

**Exceptions:**
- **Zero coverage on some components:** Report highlights uncovered components and suggests test cases to add
- **Token spend is unexpectedly high:** Report flags outliers with per-test token breakdown

---

## Phase 5: Iterate

**Happy path:**
1. User fixes the harness components that failed
2. User runs `harness-test run` again
3. User sees improved results and updated report
4. User ships the harness with confidence

**Exceptions:**
- **User wants to run only failed tests:** User runs `harness-test run --failed` to re-run only what broke
- **User updates harness and wants to regenerate tests:** User runs `harness-test generate --update` to add tests for new/changed components

---

## Journey Diagram

```mermaid
graph TD
    A[Install Harness Test] --> B[harness-test init]
    B --> C{Claude connectivity?}
    C -->|Subscription detected| D[Auth OK]
    C -->|No connectivity| E[Prompt: log in or provide API key]
    E --> D
    D --> F{Harness components detected?}
    F -->|Yes| G[harness-test generate]
    F -->|No| H[Point to harness directory]
    H --> G
    G --> I[Select which harnesses to test]
    I --> J[Visual diagram: test paths + inputs + expected outputs]
    J --> K{User confirms?}
    K -->|Yes| L[Generate one test spec per harness]
    K -->|Adjust| M[User provides feedback]
    M --> J
    L --> N[Review and edit test specs]
    N --> O[harness-test run]
    O --> P[Real-time progress: pass/fail]
    P --> Q{All tests pass?}
    Q -->|Yes| R[Report: coverage + tokens + performance]
    Q -->|No| S[See failures + details]
    S --> T[Fix harness components]
    T --> U[harness-test run --failed]
    U --> Q
    R --> V{Coverage gaps?}
    V -->|Yes| W[Add missing test cases]
    W --> O
    V -->|No| X[Ship with confidence]
```
