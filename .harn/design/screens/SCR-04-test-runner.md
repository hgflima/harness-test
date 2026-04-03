# SCR-04: Test Runner

## 1. Meta

| Field          | Value                                                    |
|----------------|----------------------------------------------------------|
| **Command/View** | `harness-test run` / `harness-test run --failed`      |
| **Screen ID**  | SCR-04                                                   |
| **Status**     | Draft                                                    |
| **Date**       | 2026-04-02                                               |
| **Depends on** | SCR-03 (Test Plan Generation — test specs must exist)    |
| **Navigates to** | SCR-06 (Test Detail — Enter on any test row)          |

---

## 2. Purpose

Real-time test execution dashboard with live progress streaming. This is the core "watch it happen" screen where product builders see each test case execute against their harness components in real time, with pass/fail/skip results appearing as they complete. The `--failed` flag restricts execution to only previously-failed tests for rapid iteration.

**User goal:** Execute test plans and monitor progress with immediate feedback on what passes and what breaks.

**Journey phase:** Phase 3 (Execute Tests) and Phase 5 (Iterate — via `--failed`).

---

## 3. Wireframe

### State: Running (primary view — live execution in progress)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                            Run: 2026-04-02   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Overall Progress ──────────────────────────────────────────────────┐   │
│  │  ████████████████████░░░░░░░░░░░░░░░░░░░░░░░░░░░  12 / 28 tests   │   │
│  │                                                        42%         │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
│  ┌─ Counters ─────────────────────────────────────────────────────────┐   │
│  │   ✓ Pass       ✗ Fail       ○ Skip       ◈ Running    ⏱ Elapsed  │   │
│  │     9            2            1            1          00:34        │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
│  ┌─ Live Results ─────────────────────────────────────────────────────┐   │
│  │  ✓  skill/commit-message    assert-format       PASS     0.8s     │   │
│  │  ✓  skill/commit-message    assert-content      PASS     1.2s     │   │
│  │  ✗  skill/code-review       assert-coverage     FAIL     2.1s     │   │
│  │     Expected: >= 80%  Actual: 45%                                  │   │
│  │  ✓  rule/no-console-log     detect-violation    PASS     0.3s     │   │
│  │  ✓  rule/no-console-log     allow-valid-code    PASS     0.4s     │   │
│  │  ○  subagent/deploy         skip-no-env         SKIP     —        │   │
│  │     Reason: Missing DEPLOY_TOKEN env variable                      │   │
│  │  ✓  skill/simplify          assert-reduction    PASS     1.8s     │   │
│  │  ✗  CLAUDE.md/instructions  assert-priority     FAIL     0.9s     │   │
│  │     Expected: "override"  Actual: "append"                         │   │
│  │  ✓  rule/test-before-push   detect-missing      PASS     0.5s     │   │
│  │  ✓  subagent/review         assert-feedback     PASS     3.2s     │   │
│  │  ✓  skill/schedule          assert-cron-parse   PASS     0.7s     │   │
│  │  ◈  AGENTS.md/routing       assert-delegation   RUN      ...      │   │
│  │  ░  skill/loop              assert-interval     WAIT               │   │
│  │  ░  skill/loop              assert-output       WAIT               │   │
│  │  ░  ...                     (15 more pending)                      │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  q Quit  r Rerun All  f Filter  ↑↓ Scroll  Enter Detail  / Search        │
└──────────────────────────────────────────────────────────────────────────────┘
```

### State: Complete (all tests finished — with failures)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                            Run: 2026-04-02   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Overall Progress ──────────────────────────────────────────────────┐   │
│  │  ████████████████████████████████████████████████  28 / 28 tests   │   │
│  │                                                       100%         │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
│  ┌─ Summary ──────────────────────────────────────────────────────────┐   │
│  │   ✓ Pass       ✗ Fail       ○ Skip       ⏱ Total Time            │   │
│  │     23           3            2            01:47                   │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
│  ┌─ Failures ─────────────────────────────────────────────────────────┐   │
│  │  Component                  Test                 Duration          │   │
│  │  ─────────────────────────  ───────────────────  ────────          │   │
│  │  ✗ skill/code-review        assert-coverage      2.1s             │   │
│  │  ✗ CLAUDE.md/instructions   assert-priority      0.9s             │   │
│  │  ✗ subagent/review          assert-structure     4.3s             │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
│  ┌─ All Results (scrollable) ─────────────────────────────────────────┐   │
│  │  ✓  skill/commit-message    assert-format       PASS     0.8s     │   │
│  │  ✓  skill/commit-message    assert-content      PASS     1.2s     │   │
│  │  ✗  skill/code-review       assert-coverage     FAIL     2.1s     │   │
│  │  ...                                                               │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  q Quit  r Rerun All  F Rerun Failed  ↑↓ Scroll  Enter Detail  Tab View  │
└──────────────────────────────────────────────────────────────────────────────┘
```

### State: `--failed` flag (re-running only failed tests)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                  Rerun Failed: 2026-04-02    │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Rerun Progress (failed only) ─────────────────────────────────────┐   │
│  │  ██████████████████████████████░░░░░░░░░░░░░░░░░   2 / 3 tests    │   │
│  │                                                        66%         │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
│  ┌─ Note ─────────────────────────────────────────────────────────────┐   │
│  │  Running 3 previously-failed tests (25 passed tests skipped)       │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
│  ┌─ Live Results ─────────────────────────────────────────────────────┐   │
│  │  ✓  skill/code-review       assert-coverage     PASS     1.9s     │   │
│  │  ✓  CLAUDE.md/instructions  assert-priority     PASS     0.7s     │   │
│  │  ◈  subagent/review         assert-structure    RUN      ...      │   │
│  └────────────────────────────────────────────────────────────────────┘   │
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  q Quit  r Rerun All  ↑↓ Scroll  Enter Detail                            │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Layout Structure

```
Screen (vertical stack)
├── Header                          # App name + run date/mode
├── ProgressSection (vertical)      # Overall progress area
│   ├── ProgressBar                 # Visual progress bar with fraction label
│   └── CounterRow (horizontal)     # Pass / Fail / Skip / Running / Elapsed
├── LiveResultsPanel (vertical)     # Scrollable live results log
│   ├── ResultRow (repeated)        # One row per test: icon + component + test + status + duration
│   └── FailureDetail (inline)      # Expanded failure info shown inline below failed rows
├── SummaryPanel (conditional)      # Shown only in Complete state — failures table
└── Footer                          # Keyboard shortcuts
```

**Docking:**
- Header: `dock: top`
- Footer: `dock: bottom`
- ProgressSection: fixed height (5 rows)
- CounterRow: fixed height (3 rows)
- LiveResultsPanel: `height: 1fr` (fills remaining space, scrollable)
- SummaryPanel: collapsible, shown at completion

---

## 5. Components

| Widget             | Textual Widget     | Purpose                                      | Design Token                |
|--------------------|--------------------|----------------------------------------------|-----------------------------|
| App Header         | `Header`           | App name, run mode, date                     | bg: `#1E293B`, text: `#F8FAFC` |
| Progress Bar       | `ProgressBar`      | Overall test completion (0-100%)             | bar: `#6366F1`, track: `#334155` |
| Progress Label     | `Static`           | "X / Y tests — Z%"                          | text: `#F8FAFC`             |
| Pass Counter       | `Digits`           | Count of passed tests                        | color: `#6EE7B7`            |
| Fail Counter       | `Digits`           | Count of failed tests                        | color: `#FCA5A5`            |
| Skip Counter       | `Digits`           | Count of skipped tests                       | color: `#FCD34D`            |
| Running Counter    | `Digits`           | Count of currently running tests             | color: `#22D3EE`            |
| Elapsed Timer      | `Static`           | Elapsed time (MM:SS format)                  | text: `#94A3B8`             |
| Live Results Log   | `Log`              | Streaming test results with auto-scroll      | bg: `#0F172A`               |
| Result Row (Pass)  | `Static` (in Log)  | "✓ component  test-name  PASS  duration"     | icon: `#6EE7B7`, text: `#F8FAFC` |
| Result Row (Fail)  | `Static` (in Log)  | "✗ component  test-name  FAIL  duration"     | icon: `#FCA5A5`, text: `#F8FAFC` |
| Result Row (Skip)  | `Static` (in Log)  | "○ component  test-name  SKIP  —"            | icon: `#FCD34D`, text: `#94A3B8` |
| Result Row (Run)   | `Static` (in Log)  | "◈ component  test-name  RUN   ..."          | icon: `#22D3EE`, text: `#F8FAFC` |
| Result Row (Wait)  | `Static` (in Log)  | "░ component  test-name  WAIT"               | text: `#475569`             |
| Failure Detail     | `Static` (in Log)  | Inline expected vs actual (indented)         | text: `#FCA5A5`             |
| Failures Table     | `DataTable`        | Summary of all failed tests (Complete state) | border: `#FCA5A5`           |
| Rerun Note         | `Static`           | Info banner for `--failed` mode              | bg: `#1E293B`, text: `#FCD34D` |
| App Footer         | `Footer`           | Keyboard shortcuts                           | bg: `#1E293B`, text: `#94A3B8` |

---

## 6. States

### 6.1 Ready (pre-run)

Shown briefly before execution begins.

- Progress bar at 0%
- All counters at 0
- Live results log empty
- Message: "Preparing test run... Detected X test cases across Y components"
- Footer shows: `q Quit  Enter Start`

### 6.2 Running (live progress)

Primary state during execution (shown in main wireframe above).

- Progress bar advances with each completed test
- Counters update in real time
- Live results log auto-scrolls to newest entry
- Currently executing test shows `◈ RUN` status with animated `...`
- Pending tests show `░ WAIT` in muted text
- Failed tests show inline detail (expected vs actual) immediately below
- Footer shows: `q Quit  r Rerun All  f Filter  ↑↓ Scroll  Enter Detail  / Search`

### 6.3 Complete — All Pass

- Progress bar at 100%, colored `#6EE7B7` (success)
- Banner: "All 28 tests passed" in success color
- No failures table shown
- Auto-transition to Report Dashboard (SCR-05) after 2-second delay, or user presses Enter
- Footer shows: `q Quit  r Rerun All  Enter Report  ↑↓ Scroll`

### 6.4 Complete — With Failures

- Progress bar at 100%, colored `#FCA5A5` (error)
- Failures table shown at top of results area (DataTable with failed test rows)
- Banner: "28 tests complete — 3 failed, 2 skipped"
- Footer shows: `q Quit  r Rerun All  F Rerun Failed  ↑↓ Scroll  Enter Detail  Tab View`

### 6.5 Interrupted (user cancelled)

- Progress bar frozen at current position, colored `#FCD34D` (warning)
- Banner: "Run interrupted — 12 of 28 tests completed"
- All pending tests marked as "CANCELLED"
- Results so far remain visible and navigable
- Footer shows: `q Quit  r Resume  R Restart  ↑↓ Scroll  Enter Detail`

### 6.6 Error — Auth Expired

- Progress bar frozen, colored `#FCA5A5` (error)
- Modal overlay:
  ```
  ┌─ Authentication Required ───────────────────┐
  │                                              │
  │  Your Claude session has expired.            │
  │                                              │
  │  Please re-authenticate and press Enter      │
  │  to resume the test run.                     │
  │                                              │
  │  Tests completed: 8 / 28                     │
  │  Tests will resume from where they stopped.  │
  │                                              │
  │         [Enter] Resume    [q] Quit           │
  └──────────────────────────────────────────────┘
  ```

### 6.7 Error — Timeout

- The timed-out test is marked with `⏱ TIMEOUT` status in `#FCA5A5`
- Inline detail: "Test exceeded 30s timeout limit"
- Execution continues with remaining tests
- Timeout counts as a failure in the summary

---

## 7. Interactions

### 7.1 Keyboard Shortcuts

| Key          | Context          | Action                                    |
|--------------|------------------|-------------------------------------------|
| `q`          | Any              | Quit test runner (confirm if running)     |
| `r`          | Any              | Rerun all tests from scratch              |
| `F`          | Complete         | Rerun only failed tests (`--failed`)      |
| `f`          | Running/Complete | Toggle filter: All / Pass / Fail / Skip   |
| `↑` / `↓`   | Any              | Scroll through results log                |
| `Enter`      | Complete         | Open Test Detail (SCR-06) for selected row |
| `Enter`      | Ready            | Start test run                            |
| `/`          | Running/Complete | Search/filter results by component name   |
| `Tab`        | Complete         | Toggle between Failures view and All view |
| `Escape`     | Modal/Filter     | Close modal or cancel filter              |
| `Home`       | Any              | Scroll to top of results                  |
| `End`        | Any              | Scroll to bottom of results               |
| `Page Up`    | Any              | Scroll results one page up                |
| `Page Down`  | Any              | Scroll results one page down              |

### 7.2 Mouse Interactions

| Target             | Action         | Result                                   |
|--------------------|----------------|------------------------------------------|
| Result Row         | Click          | Select row (highlight)                   |
| Result Row         | Double-click   | Open Test Detail (SCR-06)                |
| Progress Bar       | Hover          | Show tooltip: "X of Y complete"          |
| Counter (Fail)     | Click          | Filter to show only failed tests         |
| Counter (Pass)     | Click          | Filter to show only passed tests         |
| Footer shortcut    | Click          | Execute the shortcut action              |

### 7.3 Auto-Scroll Behavior

- During Running state: log auto-scrolls to show newest result
- If user scrolls up manually: auto-scroll pauses, "↓ New results" indicator appears at bottom
- Pressing `End` or clicking the indicator resumes auto-scroll

### 7.4 `--failed` Flag Behavior

- On invocation: loads previous run results from `.harness-test/last-run.json`
- Filters to only tests with `FAIL` or `TIMEOUT` status
- Shows info banner: "Running N previously-failed tests (M passed tests skipped)"
- If no previous run exists: shows error "No previous run found. Run `harness-test run` first."
- If no failures in previous run: shows "No failed tests to rerun. All tests passed in last run."

---

## 8. Terminal Size Adaptation

### Minimum Size

- **Minimum columns:** 60
- **Minimum rows:** 20
- Below minimum: show message "Terminal too small. Minimum: 60x20. Current: {cols}x{rows}"

### Resize Behavior

| Terminal Width   | Adaptation                                                      |
|------------------|-----------------------------------------------------------------|
| 60-79 cols       | Compact mode: truncate component names, hide duration column    |
| 80-119 cols      | Standard mode: full component names, all columns visible        |
| 120+ cols        | Wide mode: additional spacing, inline failure details wider     |

| Terminal Height  | Adaptation                                                      |
|------------------|-----------------------------------------------------------------|
| 20-29 rows       | Compact: hide counter row, progress + log only                 |
| 30-39 rows       | Standard: all sections visible                                  |
| 40+ rows         | Expanded: more visible log lines, summary panel always shown   |

### Column Layout at Different Widths

```
60 cols (compact):
✓ skill/commit-m.. format     PASS

80 cols (standard):
✓  skill/commit-message    assert-format       PASS     0.8s

120 cols (wide):
✓  skill/commit-message         assert-format              PASS        0.8s        2,340 tok
```

---

## 9. Accessibility

### Focus Order

1. Progress section (read-only — announces current progress)
2. Counter row (read-only — announces pass/fail/skip/running counts)
3. Live results log (interactive — scrollable, selectable rows)
4. Footer shortcuts (interactive — clickable actions)

### Screen Reader Announcements

| Event                  | Announcement                                           |
|------------------------|--------------------------------------------------------|
| Test passes            | "{component} {test-name}: passed in {duration}"        |
| Test fails             | "{component} {test-name}: failed. Expected {x}, got {y}" |
| Test skipped           | "{component} {test-name}: skipped. Reason: {reason}"  |
| Run complete (pass)    | "Test run complete. All {n} tests passed."             |
| Run complete (fail)    | "Test run complete. {pass} passed, {fail} failed, {skip} skipped." |
| Progress milestone     | "Progress: {n} of {total} tests complete. {percent}%." |

### Keyboard Navigation

- Full operation without mouse is required
- All interactive elements reachable via `Tab` / `Shift+Tab`
- Arrow keys navigate within the results log
- Focus ring: `#6366F1` border on focused element
- High-contrast mode: all status colors meet WCAG AA (4.5:1) against `#0F172A` background

### Color-Blind Safety

- Status indicators use both color and symbol: `✓` (pass), `✗` (fail), `○` (skip), `◈` (running), `░` (wait)
- Text labels ("PASS", "FAIL", "SKIP", "RUN", "WAIT") accompany all colored indicators

---

## 10. Content

### Text Strings

| Key                        | Text                                                          |
|----------------------------|---------------------------------------------------------------|
| `header.title`             | "HARNESS TEST"                                                |
| `header.run_label`         | "Run: {date}"                                                 |
| `header.rerun_label`       | "Rerun Failed: {date}"                                        |
| `progress.label`           | "{current} / {total} tests"                                   |
| `progress.percent`         | "{percent}%"                                                  |
| `counter.pass`             | "✓ Pass"                                                      |
| `counter.fail`             | "✗ Fail"                                                      |
| `counter.skip`             | "○ Skip"                                                      |
| `counter.running`          | "◈ Running"                                                   |
| `counter.elapsed`          | "⏱ Elapsed"                                                   |
| `ready.message`            | "Preparing test run... Detected {n} test cases across {m} components" |
| `failed_note`              | "Running {n} previously-failed tests ({m} passed tests skipped)" |
| `complete.all_pass`        | "All {n} tests passed"                                        |
| `complete.with_failures`   | "{total} tests complete — {fail} failed, {skip} skipped"      |
| `interrupted.message`      | "Run interrupted — {completed} of {total} tests completed"    |
| `timeout.detail`           | "Test exceeded {limit}s timeout limit"                        |
| `failure.expected`         | "Expected: {value}"                                           |
| `failure.actual`           | "Actual: {value}"                                             |
| `skip.reason`              | "Reason: {reason}"                                            |
| `error.no_previous_run`    | "No previous run found. Run `harness-test run` first."        |
| `error.no_failures`        | "No failed tests to rerun. All tests passed in last run."     |
| `error.terminal_too_small` | "Terminal too small. Minimum: 60x20. Current: {cols}x{rows}"  |
| `auth.title`               | "Authentication Required"                                     |
| `auth.message`             | "Your Claude session has expired."                            |
| `auth.instruction`         | "Please re-authenticate and press Enter to resume the test run." |
| `auth.progress`            | "Tests completed: {completed} / {total}"                      |
| `auth.resume_note`         | "Tests will resume from where they stopped."                  |

### Footer Shortcut Labels

| Key     | Label            |
|---------|------------------|
| `q`     | "Quit"           |
| `r`     | "Rerun All"      |
| `F`     | "Rerun Failed"   |
| `f`     | "Filter"         |
| `↑↓`   | "Scroll"         |
| `Enter` | "Detail" / "Start" / "Report" (context-dependent) |
| `/`     | "Search"         |
| `Tab`   | "View"           |
| `Home`  | "Top"            |
| `End`   | "Bottom"         |

### Status Labels

| Status    | Icon | Label      | Color     |
|-----------|------|------------|-----------|
| Pass      | `✓`  | `PASS`     | `#6EE7B7` |
| Fail      | `✗`  | `FAIL`     | `#FCA5A5` |
| Skip      | `○`  | `SKIP`     | `#FCD34D` |
| Running   | `◈`  | `RUN`      | `#22D3EE` |
| Waiting   | `░`  | `WAIT`     | `#475569` |
| Timeout   | `⏱`  | `TIMEOUT`  | `#FCA5A5` |
| Cancelled | `—`  | `CANCELLED`| `#94A3B8` |

### Result Row Format

```
{icon}  {component:<24}  {test-name:<20}  {status:<8}  {duration:>6}
```

Example:
```
✓  skill/commit-message    assert-format       PASS     0.8s
```
