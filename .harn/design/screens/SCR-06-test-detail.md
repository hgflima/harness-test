# SCR-06: Test Detail

## 1. Meta

| Field          | Value                                                          |
|----------------|----------------------------------------------------------------|
| **Command/View** | Navigate from SCR-04 (Enter on test row) or SCR-05 (Enter on row) |
| **Screen ID**  | SCR-06                                                         |
| **Status**     | Draft                                                          |
| **Date**       | 2026-04-02                                                     |
| **Depends on** | SCR-04 (Test Runner) or SCR-05 (Report Dashboard)              |
| **Navigates to** | Back to SCR-04 or SCR-05 via `Escape` / `q`                 |

---

## 2. Purpose

Deep-dive view into a single test result showing expected vs actual output in a side-by-side diff layout, assertion details, and the full execution trace. This is the "understand why it failed" screen that lets product builders inspect exactly what went wrong (or confirm what went right) at the assertion level.

**User goal:** Understand exactly what a test produced vs what was expected, see which assertions passed or failed, and review the execution trace for debugging.

**Journey phase:** Phase 3 (Execute Tests — drill into failure) and Phase 4 (Review Report — drill into any result).

---

## 3. Wireframe

### State: Fail (primary view — side-by-side diff)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                              Test Detail     │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Test Info ────────────────────────────────────────────────────────────┐│
│  │  ✗ FAIL                                                               ││
│  │  Component:  skill/code-review          Duration: 2.1s                ││
│  │  Test:       assert-coverage            Tokens:   1,420               ││
│  │  Run:        2026-04-02 14:32:07                                      ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ┌─ Expected Output ───────────────┐ ┌─ Actual Output ────────────────┐  │
│  │                                 │ │                                │  │
│  │  {                              │ │  {                             │  │
│  │    "coverage": 80,              │ │    "coverage": 45,             │  │
│  │    "files_reviewed": [          │ │    "files_reviewed": [         │  │
│  │      "src/main.py",             │ │      "src/main.py"             │  │
│  │      "src/utils.py",            │ │    ],                          │  │
│  │      "tests/test_main.py"       │ │    "suggestions": []           │  │
│  │    ],                           │ │  }                             │  │
│  │    "suggestions": [             │ │                                │  │
│  │      "Add error handling",      │ │                                │  │
│  │      "Improve test coverage"    │ │                                │  │
│  │    ]                            │ │                                │  │
│  │  }                              │ │                                │  │
│  │                                 │ │                                │  │
│  └─────────────────────────────────┘ └────────────────────────────────┘  │
│                                                                            │
│  ┌─ Assertions ───────────────────────────────────────────────────────────┐│
│  │  #   Assertion                    Expected     Actual       Status    ││
│  │  ──────────────────────────────────────────────────────────────────── ││
│  │  1   coverage >= threshold        >= 80        45           ✗ FAIL   ││
│  │  2   files_reviewed is array      array        array        ✓ PASS   ││
│  │  3   files_reviewed.length >= 1   >= 1         1            ✓ PASS   ││
│  │  4   suggestions is array         array        array        ✓ PASS   ││
│  │  5   suggestions.length >= 1      >= 1         0            ✗ FAIL   ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ▶ Execution Trace ───────────────────────────────────────────────────────│
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  Escape Back  ←→ Prev/Next Test  r Rerun This  c Copy Output  d Diff     │
└──────────────────────────────────────────────────────────────────────────────┘
```

### State: Fail — Diff View (toggled with `d`)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                    Test Detail — Diff View   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Test Info ────────────────────────────────────────────────────────────┐│
│  │  ✗ FAIL                                                               ││
│  │  Component:  skill/code-review          Duration: 2.1s                ││
│  │  Test:       assert-coverage            Tokens:   1,420               ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ┌─ Diff (expected → actual) ────────────────────────────────────────────┐│
│  │    {                                                                   ││
│  │ -    "coverage": 80,                                                   ││
│  │ +    "coverage": 45,                                                   ││
│  │      "files_reviewed": [                                               ││
│  │        "src/main.py",                                                  ││
│  │ -      "src/utils.py",                                                 ││
│  │ -      "tests/test_main.py"                                            ││
│  │      ],                                                                ││
│  │ -    "suggestions": [                                                  ││
│  │ -      "Add error handling",                                           ││
│  │ -      "Improve test coverage"                                         ││
│  │ -    ]                                                                  ││
│  │ +    "suggestions": []                                                 ││
│  │    }                                                                   ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ┌─ Assertions ───────────────────────────────────────────────────────────┐│
│  │  (same as side-by-side view)                                          ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  Escape Back  ←→ Prev/Next Test  r Rerun This  c Copy Output  d Side     │
└──────────────────────────────────────────────────────────────────────────────┘
```

### State: Pass (green header)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                              Test Detail     │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Test Info ────────────────────────────────────────────────────────────┐│
│  │  ✓ PASS                                                               ││
│  │  Component:  skill/commit-message       Duration: 0.8s                ││
│  │  Test:       assert-format              Tokens:   780                 ││
│  │  Run:        2026-04-02 14:31:45                                      ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ┌─ Expected Output ───────────────┐ ┌─ Actual Output ────────────────┐  │
│  │                                 │ │                                │  │
│  │  feat: add user auth flow       │ │  feat: add user auth flow      │  │
│  │                                 │ │                                │  │
│  │  - Implement login endpoint     │ │  - Implement login endpoint    │  │
│  │  - Add JWT token generation     │ │  - Add JWT token generation    │  │
│  │  - Create auth middleware       │ │  - Create auth middleware      │  │
│  │                                 │ │                                │  │
│  └─────────────────────────────────┘ └────────────────────────────────┘  │
│                                                                            │
│  ┌─ Assertions ───────────────────────────────────────────────────────────┐│
│  │  #   Assertion                    Expected     Actual       Status    ││
│  │  ──────────────────────────────────────────────────────────────────── ││
│  │  1   format matches conventional  true         true         ✓ PASS   ││
│  │  2   subject line <= 72 chars     <= 72        28           ✓ PASS   ││
│  │  3   body contains bullet points  true         true         ✓ PASS   ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ▶ Execution Trace ───────────────────────────────────────────────────────│
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  Escape Back  ←→ Prev/Next Test  r Rerun This  c Copy Output             │
└──────────────────────────────────────────────────────────────────────────────┘
```

### State: Skip (amber header)

```
│  ┌─ Test Info ────────────────────────────────────────────────────────────┐│
│  │  ○ SKIP                                                               ││
│  │  Component:  subagent/deploy            Duration: —                   ││
│  │  Test:       skip-no-env                Tokens:   0                   ││
│  │  Run:        2026-04-02 14:32:15                                      ││
│  │  Reason:     Missing DEPLOY_TOKEN env variable                        ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ┌─ Skip Details ─────────────────────────────────────────────────────────┐│
│  │                                                                        ││
│  │  This test was skipped because a required precondition was not met.   ││
│  │                                                                        ││
│  │  Precondition:  env.DEPLOY_TOKEN must be set                          ││
│  │  Resolution:    Set DEPLOY_TOKEN in your environment or .env file     ││
│  │                                                                        ││
│  └───────────────────────────────────────────────────────────────────────┘│
```

### State: Timeout

```
│  ┌─ Test Info ────────────────────────────────────────────────────────────┐│
│  │  ⏱ TIMEOUT                                                            ││
│  │  Component:  subagent/review            Duration: 30.0s (limit)       ││
│  │  Test:       assert-deep-analysis       Tokens:   4,890               ││
│  │  Run:        2026-04-02 14:33:02                                      ││
│  └───────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ┌─ Timeout Details ──────────────────────────────────────────────────────┐│
│  │                                                                        ││
│  │  This test exceeded the 30-second timeout limit.                      ││
│  │                                                                        ││
│  │  Partial output received before timeout:                              ││
│  │  ────────────────────────────────────────                              ││
│  │  {                                                                     ││
│  │    "analysis": "Reviewing code structure...",                          ││
│  │    "progress": "2 of 5 files analyzed"                                ││
│  │  }                                                                     ││
│  │                                                                        ││
│  │  Suggestion: Increase timeout with --timeout 60 or simplify           ││
│  │  the harness component under test.                                    ││
│  └───────────────────────────────────────────────────────────────────────┘│
```

### Execution Trace Expanded

```
│  ▼ Execution Trace ───────────────────────────────────────────────────────│
│  │                                                                        │
│  │  14:32:05.102  INIT   Loading skill/code-review                       │
│  │  14:32:05.115  SETUP  Preparing test context: assert-coverage         │
│  │  14:32:05.118  INPUT  Sending input payload (342 bytes)               │
│  │  14:32:05.120  EXEC   Invoking skill with deterministic mode          │
│  │  14:32:06.340  RECV   Received response (1,420 tokens)                │
│  │  14:32:06.341  ASSERT Checking: coverage >= threshold                 │
│  │  14:32:06.341  ASSERT   Expected: >= 80                               │
│  │  14:32:06.341  ASSERT   Actual:   45                                  │
│  │  14:32:06.341  ASSERT   Result:   FAIL                                │
│  │  14:32:06.342  ASSERT Checking: files_reviewed is array               │
│  │  14:32:06.342  ASSERT   Result:   PASS                                │
│  │  14:32:07.200  DONE   Test complete — FAIL (2.1s)                     │
│  │                                                                        │
│  └────────────────────────────────────────────────────────────────────────│
```

---

## 4. Layout Structure

```
Screen (vertical stack, scrollable)
├── Header                               # App name + "Test Detail" label
├── TestInfoPanel                        # Status badge, component, test name, duration, tokens
├── OutputComparison (horizontal split)  # Side-by-side expected vs actual
│   ├── ExpectedPanel (left, 50%)        # Expected output
│   └── ActualPanel (right, 50%)         # Actual output (with diff highlights on fail)
├── DiffPanel (conditional)              # Unified diff view (toggled with `d`, replaces OutputComparison)
├── AssertionsTable                      # All assertions with pass/fail status
├── SkipDetails (conditional)            # Shown only for SKIP state
├── TimeoutDetails (conditional)         # Shown only for TIMEOUT state
├── ExecutionTrace (Collapsible)         # Expandable execution trace log
└── Footer                               # Keyboard shortcuts
```

**Docking:**
- Header: `dock: top`
- Footer: `dock: bottom`
- TestInfoPanel: fixed height (5-6 rows depending on state)
- OutputComparison: `height: 1fr` (flexible, min 8 rows), horizontal split 50/50
- DiffPanel: `height: 1fr` (replaces OutputComparison when toggled)
- AssertionsTable: auto-height based on assertion count
- ExecutionTrace: collapsible, collapsed by default
- Content area: `overflow-y: auto` (scrollable)

---

## 5. Components

| Widget                | Textual Widget     | Purpose                                           | Design Token                        |
|-----------------------|--------------------|---------------------------------------------------|-------------------------------------|
| App Header            | `Header`           | App name + "Test Detail" / "Test Detail -- Diff View" | bg: `#1E293B`, text: `#F8FAFC` |
| Test Info Panel       | `Static`           | Status badge, component, test, duration, tokens   | bg: `#1E293B`, border: status-dependent |
| Status Badge (Pass)   | `Static`           | "✓ PASS" label                                    | bg: `#6EE7B7`, text: `#0F172A`     |
| Status Badge (Fail)   | `Static`           | "✗ FAIL" label                                    | bg: `#FCA5A5`, text: `#0F172A`     |
| Status Badge (Skip)   | `Static`           | "○ SKIP" label                                    | bg: `#FCD34D`, text: `#0F172A`     |
| Status Badge (Timeout)| `Static`           | "⏱ TIMEOUT" label                                 | bg: `#FCA5A5`, text: `#0F172A`     |
| Component Label       | `Static`           | "Component: {name}"                               | label: `#94A3B8`, value: `#F8FAFC` |
| Test Label            | `Static`           | "Test: {name}"                                    | label: `#94A3B8`, value: `#F8FAFC` |
| Duration Label        | `Static`           | "Duration: {time}"                                | label: `#94A3B8`, value: `#F8FAFC` |
| Tokens Label          | `Static`           | "Tokens: {count}"                                 | label: `#94A3B8`, value: `#F8FAFC` |
| Run Timestamp         | `Static`           | "Run: {datetime}"                                 | label: `#94A3B8`, value: `#94A3B8` |
| Skip Reason           | `Static`           | "Reason: {reason}" (SKIP only)                    | label: `#94A3B8`, value: `#FCD34D` |
| Expected Panel        | `RichLog`          | Left panel: expected output (scrollable)          | bg: `#0F172A`, border: `#334155`, title: `#94A3B8` |
| Actual Panel          | `RichLog`          | Right panel: actual output (scrollable)           | bg: `#0F172A`, border: `#334155`, title: `#94A3B8` |
| Diff Line (Same)      | Rich text in panel | Unchanged line in expected/actual                 | text: `#F8FAFC`                     |
| Diff Line (Removed)   | Rich text in panel | Line in expected but not in actual                | bg: `#FCA5A520`, text: `#FCA5A5`   |
| Diff Line (Added)     | Rich text in panel | Line in actual but not in expected                | bg: `#6EE7B720`, text: `#6EE7B7`   |
| Diff Panel            | `RichLog`          | Unified diff view (toggled with `d`)              | bg: `#0F172A`, border: `#334155`    |
| Diff Prefix (-)       | Rich text          | Removed line prefix in unified diff               | text: `#FCA5A5`                     |
| Diff Prefix (+)       | Rich text          | Added line prefix in unified diff                 | text: `#6EE7B7`                     |
| Diff Prefix (space)   | Rich text          | Context line prefix in unified diff               | text: `#94A3B8`                     |
| Assertions Table      | `DataTable`        | All assertions with expected/actual/status        | bg: `#1E293B`, border: `#334155`    |
| Assertion Row (Pass)  | `DataTable` row    | Passing assertion row                             | status: `#6EE7B7`                   |
| Assertion Row (Fail)  | `DataTable` row    | Failing assertion row                             | status: `#FCA5A5`                   |
| Skip Details Panel    | `Static`           | Precondition and resolution for skipped tests     | bg: `#1E293B`, border: `#FCD34D`    |
| Timeout Details Panel | `Static`           | Timeout info, partial output, suggestion          | bg: `#1E293B`, border: `#FCA5A5`    |
| Partial Output        | `RichLog`          | Partial output received before timeout            | bg: `#0F172A`, border: `#334155`    |
| Execution Trace       | `Collapsible`      | Expandable section with timestamped trace         | border: `#334155`                   |
| Trace Log             | `RichLog`          | Timestamped execution events                      | bg: `#0F172A`                       |
| Trace Event (INIT)    | Rich text          | Initialization event                              | tag: `#8B5CF6`, text: `#F8FAFC`    |
| Trace Event (SETUP)   | Rich text          | Setup event                                       | tag: `#8B5CF6`, text: `#F8FAFC`    |
| Trace Event (INPUT)   | Rich text          | Input sent event                                  | tag: `#06B6D4`, text: `#F8FAFC`    |
| Trace Event (EXEC)    | Rich text          | Execution event                                   | tag: `#6366F1`, text: `#F8FAFC`    |
| Trace Event (RECV)    | Rich text          | Response received event                           | tag: `#06B6D4`, text: `#F8FAFC`    |
| Trace Event (ASSERT)  | Rich text          | Assertion check event                             | tag: `#FCD34D`, text: `#F8FAFC`    |
| Trace Event (DONE)    | Rich text          | Completion event                                  | tag: status-dependent               |
| App Footer            | `Footer`           | Keyboard shortcuts                                | bg: `#1E293B`, text: `#94A3B8`      |

---

## 6. States

### 6.1 Pass (green header)

- Test Info Panel border: `#6EE7B7`
- Status badge: "✓ PASS" with green background
- Expected and Actual panels show identical or semantically matching content
- No diff highlights (content matches)
- All assertion rows show `✓ PASS` in green
- Diff toggle (`d`) available but shows "No differences" message
- Footer: `Escape Back  ←→ Prev/Next Test  r Rerun This  c Copy Output`

### 6.2 Fail (red header, diff highlighted)

Primary state (shown in main wireframe above).

- Test Info Panel border: `#FCA5A5`
- Status badge: "✗ FAIL" with red background
- Expected and Actual panels show diff-highlighted content:
  - Lines only in Expected: red background tint (`#FCA5A520`)
  - Lines only in Actual: green background tint (`#6EE7B720`)
  - Matching lines: default color
- At least one assertion row shows `✗ FAIL` in red
- Diff toggle (`d`) switches between side-by-side and unified diff views
- Footer: `Escape Back  ←→ Prev/Next Test  r Rerun This  c Copy Output  d Diff`

### 6.3 Skip (amber header)

- Test Info Panel border: `#FCD34D`
- Status badge: "○ SKIP" with amber background
- Additional "Reason:" field in Test Info Panel
- No Expected/Actual panels (replaced by Skip Details Panel)
- Skip Details shows: precondition that was not met, resolution suggestion
- No Assertions Table (test was not executed)
- Execution Trace shows only INIT and SKIP events
- Footer: `Escape Back  ←→ Prev/Next Test  r Rerun This`

### 6.4 Timeout (with duration info)

- Test Info Panel border: `#FCA5A5`
- Status badge: "⏱ TIMEOUT" with red background
- Duration shows "{limit}s (limit)" to indicate the timeout was reached
- No Expected/Actual side-by-side (replaced by Timeout Details Panel)
- Timeout Details shows: timeout limit, partial output if any, suggestion
- Partial output displayed in a RichLog with note "Partial output received before timeout"
- Execution Trace shows events up to the timeout point, final event: "TIMEOUT — exceeded {limit}s"
- Footer: `Escape Back  ←→ Prev/Next Test  r Rerun This`

### 6.5 Loading

- Test Info Panel shows placeholder with spinner
- Message: "Loading test details..."
- Brief state (typically <200ms for local data)

---

## 7. Interactions

### 7.1 Keyboard Shortcuts

| Key          | Context         | Action                                            |
|--------------|-----------------|---------------------------------------------------|
| `Escape`     | Any             | Go back to previous screen (SCR-04 or SCR-05)    |
| `q`          | Any             | Go back to previous screen (same as Escape)       |
| `←`          | Any             | Navigate to previous test in the run              |
| `→`          | Any             | Navigate to next test in the run                  |
| `r`          | Any             | Rerun this single test                            |
| `c`          | Any             | Copy output to clipboard (actual output)          |
| `C`          | Any             | Copy expected + actual to clipboard               |
| `d`          | Fail            | Toggle between side-by-side and unified diff view |
| `↑` / `↓`   | Any             | Scroll content vertically                         |
| `Tab`        | Any             | Cycle focus: Info → Expected → Actual → Assertions → Trace |
| `Space`      | Exec. Trace     | Toggle execution trace expand/collapse            |
| `Home`       | Any             | Scroll to top                                     |
| `End`        | Any             | Scroll to bottom                                  |

### 7.2 Mouse Interactions

| Target              | Action         | Result                                      |
|---------------------|----------------|---------------------------------------------|
| Expected Panel      | Scroll         | Scroll expected output independently        |
| Actual Panel        | Scroll         | Scroll actual output independently          |
| Expected Panel      | Click          | Focus expected panel for keyboard scrolling |
| Actual Panel        | Click          | Focus actual panel for keyboard scrolling   |
| Assertion Row       | Click          | Highlight assertion row                     |
| Assertion Row       | Double-click   | Scroll output panels to relevant section    |
| Trace Header        | Click          | Toggle execution trace expand/collapse      |
| Trace Event         | Click          | No action (informational)                   |
| Footer shortcut     | Click          | Execute the shortcut action                 |

### 7.3 Side-by-Side Scroll Sync

- By default, Expected and Actual panels scroll in sync (linked scrolling)
- When one panel is focused and scrolled, the other follows
- Press `Shift+↑`/`Shift+↓` to scroll the focused panel independently
- Scroll position indicator shown at bottom-right of each panel: "Line X of Y"

### 7.4 Prev/Next Test Navigation

- `←` and `→` navigate through tests in the order they appear in the run
- Wraps around: last test `→` goes to first test, first test `←` goes to last
- Navigation respects any active filter from SCR-04 (e.g., if filtered to failures only, `←`/`→` navigates only between failed tests)
- Brief transition animation (fade) between test details

### 7.5 Rerun Single Test

- `r` triggers re-execution of the current test only
- Shows inline progress: Test Info Panel status changes to "◈ RUNNING..."
- On completion, the detail view updates in place with new results
- If rerun changes the status (e.g., FAIL to PASS), the entire view recolors

### 7.6 Copy Behavior

- `c` copies the actual output to system clipboard as plain text
- `C` copies both expected and actual with labels:
  ```
  === EXPECTED ===
  {expected output}

  === ACTUAL ===
  {actual output}
  ```
- Toast notification: "Copied to clipboard" shown briefly at bottom

---

## 8. Terminal Size Adaptation

### Minimum Size

- **Minimum columns:** 60
- **Minimum rows:** 24
- Below minimum: show message "Terminal too small. Minimum: 60x24. Current: {cols}x{rows}"

### Resize Behavior

| Terminal Width   | Adaptation                                                            |
|------------------|-----------------------------------------------------------------------|
| 60-79 cols       | Compact: stacked layout (expected above actual instead of side-by-side) |
| 80-119 cols      | Standard: side-by-side panels (40/40 split with 1-col divider)        |
| 120+ cols        | Wide: side-by-side panels with extra padding, wider assertion table    |

| Terminal Height  | Adaptation                                                            |
|------------------|-----------------------------------------------------------------------|
| 24-29 rows       | Compact: Test Info condensed to 3 rows, smaller output panels         |
| 30-39 rows       | Standard: all sections visible, execution trace collapsed             |
| 40+ rows         | Expanded: taller output panels, auto-expand execution trace           |

### Stacked Layout (narrow terminals, <80 cols)

```
┌────────────────────────────────────────────────────────┐
│  ✗ FAIL  skill/code-review  assert-coverage   2.1s    │
├────────────────────────────────────────────────────────┤
│  ┌─ Expected ──────────────────────────────────────┐  │
│  │  { "coverage": 80, ... }                        │  │
│  └─────────────────────────────────────────────────┘  │
│  ┌─ Actual ────────────────────────────────────────┐  │
│  │  { "coverage": 45, ... }                        │  │
│  └─────────────────────────────────────────────────┘  │
│  ┌─ Assertions ────────────────────────────────────┐  │
│  │  1  coverage >= 80   45    ✗ FAIL               │  │
│  │  2  files is array   OK    ✓ PASS               │  │
│  └─────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────┤
│  Esc Back  ←→ Nav  r Rerun  c Copy  d Diff           │
└────────────────────────────────────────────────────────┘
```

---

## 9. Accessibility

### Focus Order

1. Test Info Panel (read-only -- announces status, component, test, duration, tokens)
2. Expected Output panel (interactive -- scrollable)
3. Actual Output panel (interactive -- scrollable)
4. Assertions Table (interactive -- row selection)
5. Execution Trace collapsible (interactive -- expand/collapse, scrollable)
6. Footer shortcuts (interactive -- clickable actions)

For Skip state: focus order replaces Expected/Actual with Skip Details Panel.
For Timeout state: focus order replaces Expected/Actual with Timeout Details Panel.

### Screen Reader Announcements

| Event                     | Announcement                                                   |
|---------------------------|----------------------------------------------------------------|
| Detail view opened        | "Test detail: {component} {test-name}. Status: {status}. Duration: {duration}." |
| Navigate to next test     | "Navigated to test: {component} {test-name}. Status: {status}." |
| Navigate to prev test     | "Navigated to test: {component} {test-name}. Status: {status}." |
| Diff view toggled         | "Switched to {side-by-side/unified diff} view."               |
| Assertion focused         | "Assertion {n}: {description}. Expected: {expected}. Actual: {actual}. {status}." |
| Execution trace expanded  | "Execution trace expanded. {n} events."                       |
| Execution trace collapsed | "Execution trace collapsed."                                   |
| Rerun started             | "Rerunning test: {component} {test-name}."                    |
| Rerun complete            | "Rerun complete. Status: {status}. Duration: {duration}."     |
| Copy to clipboard         | "Output copied to clipboard."                                  |
| Skip detail               | "Test skipped. Reason: {reason}. Resolution: {resolution}."   |
| Timeout detail            | "Test timed out after {limit} seconds."                       |

### Keyboard Navigation

- Full operation without mouse is required
- `Tab` / `Shift+Tab` cycles between major sections
- Arrow keys scroll within focused panel or navigate assertion rows
- `Escape` always returns to the previous screen (never traps focus)
- Focus ring: `#6366F1` border on focused element
- Side-by-side panels: `Tab` moves between Expected and Actual
- Diff highlights use both color and prefix characters (`-`/`+`) for color-blind safety

### Color-Blind Safety

- Status uses both color and icon: `✓` PASS, `✗` FAIL, `○` SKIP, `⏱` TIMEOUT
- Diff lines use prefix characters (`-` for removed, `+` for added, space for context) in addition to color
- Assertion status column shows both icon and text label
- Panel borders use color + title text to distinguish Expected from Actual
- Trace event tags use text labels (INIT, SETUP, EXEC, etc.) alongside color coding

---

## 10. Content

### Text Strings

| Key                             | Text                                                         |
|---------------------------------|--------------------------------------------------------------|
| `header.title`                  | "HARNESS TEST"                                               |
| `header.subtitle`              | "Test Detail"                                                |
| `header.subtitle_diff`         | "Test Detail -- Diff View"                                   |
| `info.status.pass`             | "✓ PASS"                                                     |
| `info.status.fail`             | "✗ FAIL"                                                     |
| `info.status.skip`             | "○ SKIP"                                                     |
| `info.status.timeout`          | "⏱ TIMEOUT"                                                  |
| `info.component`               | "Component:"                                                 |
| `info.test`                    | "Test:"                                                      |
| `info.duration`                | "Duration:"                                                  |
| `info.tokens`                  | "Tokens:"                                                    |
| `info.run`                     | "Run:"                                                       |
| `info.reason`                  | "Reason:"                                                    |
| `info.duration_timeout`        | "{limit}s (limit)"                                           |
| `panel.expected`               | "Expected Output"                                            |
| `panel.actual`                 | "Actual Output"                                              |
| `panel.diff`                   | "Diff (expected -> actual)"                                  |
| `panel.no_diff`                | "No differences — expected and actual output match."         |
| `assertions.title`             | "Assertions"                                                 |
| `assertions.col.number`        | "#"                                                          |
| `assertions.col.assertion`     | "Assertion"                                                  |
| `assertions.col.expected`      | "Expected"                                                   |
| `assertions.col.actual`        | "Actual"                                                     |
| `assertions.col.status`        | "Status"                                                     |
| `skip.title`                   | "Skip Details"                                               |
| `skip.intro`                   | "This test was skipped because a required precondition was not met." |
| `skip.precondition`            | "Precondition:"                                              |
| `skip.resolution`              | "Resolution:"                                                |
| `timeout.title`                | "Timeout Details"                                            |
| `timeout.message`              | "This test exceeded the {limit}-second timeout limit."       |
| `timeout.partial`              | "Partial output received before timeout:"                    |
| `timeout.suggestion`           | "Suggestion: Increase timeout with --timeout {new_limit} or simplify the harness component under test." |
| `trace.title`                  | "Execution Trace"                                            |
| `trace.event.init`             | "INIT"                                                       |
| `trace.event.setup`            | "SETUP"                                                      |
| `trace.event.input`            | "INPUT"                                                      |
| `trace.event.exec`             | "EXEC"                                                       |
| `trace.event.recv`             | "RECV"                                                       |
| `trace.event.assert`           | "ASSERT"                                                     |
| `trace.event.done`             | "DONE"                                                       |
| `trace.event.timeout`          | "TIMEOUT"                                                    |
| `trace.event.skip`             | "SKIP"                                                       |
| `rerun.running`                | "◈ RUNNING..."                                               |
| `rerun.complete`               | "Rerun complete."                                            |
| `copy.actual`                  | "Copied to clipboard"                                        |
| `copy.both_header_expected`    | "=== EXPECTED ==="                                           |
| `copy.both_header_actual`      | "=== ACTUAL ==="                                             |
| `loading.message`              | "Loading test details..."                                    |
| `error.terminal_too_small`     | "Terminal too small. Minimum: 60x24. Current: {cols}x{rows}" |
| `scroll.position`              | "Line {current} of {total}"                                  |

### Footer Shortcut Labels

| Key       | Label                                     |
|-----------|-------------------------------------------|
| `Escape`  | "Back"                                    |
| `←→`     | "Prev/Next Test"                          |
| `r`       | "Rerun This"                              |
| `c`       | "Copy Output"                             |
| `C`       | "Copy Both"                               |
| `d`       | "Diff" (in side-by-side) / "Side" (in diff view) |
| `↑↓`     | "Scroll"                                  |
| `Tab`     | "Next Panel"                              |
| `Space`   | "Expand/Collapse"                         |

### Trace Event Format

```
{timestamp}  {tag:<6}  {description}
```

Example:
```
14:32:05.102  INIT   Loading skill/code-review
14:32:05.115  SETUP  Preparing test context: assert-coverage
14:32:06.341  ASSERT Checking: coverage >= threshold
14:32:06.341  ASSERT   Expected: >= 80
14:32:06.341  ASSERT   Actual:   45
14:32:06.341  ASSERT   Result:   FAIL
```

### Diff Line Format

Side-by-side (highlighting):
- Matching lines: default text color (`#F8FAFC`)
- Lines only in expected: red tint background, red text
- Lines only in actual: green tint background, green text

Unified diff:
```
 {unchanged line}
-{removed line}
+{added line}
 {unchanged line}
```
