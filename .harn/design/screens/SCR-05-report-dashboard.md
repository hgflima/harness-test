# SCR-05: Report Dashboard

## 1. Meta

| Field          | Value                                                        |
|----------------|--------------------------------------------------------------|
| **Command/View** | `harness-test report` / auto-shown after `harness-test run` |
| **Screen ID**  | SCR-05                                                       |
| **Status**     | Draft                                                        |
| **Date**       | 2026-04-02                                                   |
| **Depends on** | SCR-04 (Test Runner — at least one run must exist)           |
| **Navigates to** | SCR-06 (Test Detail — Enter on any row in breakdown table) |

---

## 2. Purpose

Comprehensive post-run report dashboard showing test coverage, pass/fail breakdown by component type, token usage, and performance metrics. This is the "understand what happened" screen that gives product builders a structured view of harness health. Highlights uncovered components and flags token usage outliers so users know exactly where to focus their iteration.

**User goal:** Review harness health at a glance — what passed, what failed, what's uncovered, and how much it cost.

**Journey phase:** Phase 4 (Review Report).

---

## 3. Wireframe

### State: Full Report (primary view)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                         Report: 2026-04-02   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Total Tests ──┐ ┌─ Pass Rate ────┐ ┌─ Coverage ─────┐ ┌─ Tokens ────┐│
│  │                │ │                │ │                 │ │             ││
│  │      28        │ │    82.1%       │ │     73%         │ │   12,847    ││
│  │   completed    │ │  23 of 28      │ │  11 of 15       │ │   tokens    ││
│  │                │ │                │ │  components     │ │             ││
│  └────────────────┘ └────────────────┘ └─────────────────┘ └─────────────┘│
│                                                                            │
│  ┌─ Breakdown by Component Type ──────────────────────────────────────────┐│
│  │  Type          Total  Pass  Fail  Skip  Coverage  Avg Duration        ││
│  │  ─────────────────────────────────────────────────────────────────     ││
│  │  Skills          14    11     2     1     5/7       1.2s               ││
│  │  Rules            6     6     0     0     3/3       0.4s               ││
│  │  Subagents        4     3     0     1     2/3       3.1s               ││
│  │  CLAUDE.md        2     1     1     0     1/1       0.9s               ││
│  │  AGENTS.md        2     2     0     0     1/1       1.4s               ││
│  │  ─────────────────────────────────────────────────────────────────     ││
│  │  TOTAL           28    23     3     2    11/15      1.3s               ││
│  └────────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ┌─ Uncovered Components ─────────────────────────────────────────────────┐│
│  │  ⚠ The following harness components have no test coverage:            ││
│  │                                                                        ││
│  │    skill/claude-api         No test spec found                         ││
│  │    skill/product-brief      No test spec found                         ││
│  │    subagent/deploy          All tests skipped (missing env)            ││
│  │    rule/naming-convention   No test spec found                         ││
│  │                                                                        ││
│  │  Run `harness-test generate` to create test specs for these.          ││
│  └────────────────────────────────────────────────────────────────────────┘│
│                                                                            │
│  ▶ Token Usage per Test ──────────────────────────────────────────────────│
│  ▶ Performance Metrics ───────────────────────────────────────────────────│
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  q Quit  r Rerun  F Rerun Failed  e Export  ↑↓ Scroll  Enter Detail      │
└──────────────────────────────────────────────────────────────────────────────┘
```

### State: Token Usage Expanded

```
│  ▼ Token Usage per Test ──────────────────────────────────────────────────│
│  │                                                                        │
│  │  Trend (last 5 runs):  ▁▂▃▂▄                                         │
│  │                                                                        │
│  │  Component                 Test                 Tokens    Status       │
│  │  ────────────────────────  ───────────────────  ────────  ──────       │
│  │  ⚠ subagent/review         assert-feedback       4,210   OUTLIER      │
│  │  ⚠ subagent/review         assert-structure      3,890   OUTLIER      │
│  │    skill/simplify          assert-reduction      1,820                 │
│  │    AGENTS.md/routing       assert-delegation     1,340                 │
│  │    skill/commit-message    assert-content          890                 │
│  │    skill/commit-message    assert-format           780                 │
│  │    CLAUDE.md/instructions  assert-priority         650                 │
│  │    skill/schedule          assert-cron-parse       540                 │
│  │    rule/no-console-log     detect-violation        120                 │
│  │    rule/no-console-log     allow-valid-code        110                 │
│  │    ...                                                                 │
│  │                                                                        │
│  │  Total: 12,847 tokens    Avg: 458/test    Outlier threshold: >2,000   │
│  └────────────────────────────────────────────────────────────────────────┘
```

### State: Performance Metrics Expanded

```
│  ▼ Performance Metrics ───────────────────────────────────────────────────│
│  │                                                                        │
│  │  Total Duration:   01:47        Avg per Test:    3.8s                  │
│  │  Fastest Test:     0.3s         Slowest Test:    4.3s                  │
│  │  Parallelism:      Sequential   Queue Wait:      0.0s                 │
│  │                                                                        │
│  │  Duration Distribution:                                                │
│  │  <1s   ████████████████████  14 tests                                 │
│  │  1-2s  ████████████          8 tests                                  │
│  │  2-3s  ████                  3 tests                                  │
│  │  3-5s  ████                  3 tests                                  │
│  │  >5s                         0 tests                                  │
│  │                                                                        │
│  └────────────────────────────────────────────────────────────────────────┘
```

### State: Comparison Mode

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS TEST                                    Compare: Run #3 vs Run #2 │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌─ Total Tests ──┐ ┌─ Pass Rate ────┐ ┌─ Coverage ─────┐ ┌─ Tokens ────┐│
│  │                │ │                │ │                 │ │             ││
│  │      28        │ │    82.1%       │ │     73%         │ │   12,847    ││
│  │   (same)       │ │  ▲ +10.7%     │ │  ▲ +13%        │ │  ▼ -1,203   ││
│  │                │ │                │ │                 │ │             ││
│  └────────────────┘ └────────────────┘ └─────────────────┘ └─────────────┘│
│                                                                            │
│  ┌─ Changes ──────────────────────────────────────────────────────────────┐│
│  │  Component                 Test                 Before    After        ││
│  │  ────────────────────────  ───────────────────  ────────  ──────       ││
│  │  ▲ skill/code-review       assert-coverage      FAIL      PASS        ││
│  │  ▲ CLAUDE.md/instructions  assert-priority      FAIL      PASS        ││
│  │  ▼ subagent/review         assert-feedback      PASS      FAIL        ││
│  │  ● skill/commit-message    assert-format        PASS      PASS        ││
│  │  ...                       (24 unchanged)                              ││
│  └────────────────────────────────────────────────────────────────────────┘│
│                                                                            │
├──────────────────────────────────────────────────────────────────────────────┤
│  q Quit  1 Run #3  2 Run #2  c Compare  ↑↓ Scroll  Enter Detail          │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Layout Structure

```
Screen (vertical stack, scrollable)
├── Header                              # App name + report date or comparison label
├── MetricCardsRow (horizontal)         # 4 metric cards in a row
│   ├── TotalTestsCard                  # Total tests count
│   ├── PassRateCard                    # Pass rate percentage + fraction
│   ├── CoverageCard                    # Coverage % + component fraction
│   └── TokensCard                      # Total tokens spent
├── BreakdownTable                      # DataTable: breakdown by component type
├── UncoveredPanel                      # Warning panel: uncovered components
├── TokenUsageSection (Collapsible)     # Expandable: token usage per test
│   ├── Sparkline                       # Token trend across runs
│   └── TokenTable                      # DataTable: per-test token usage
├── PerformanceSection (Collapsible)    # Expandable: performance metrics
│   ├── MetricRow                       # Duration, avg, fastest, slowest
│   └── DistributionChart               # ASCII bar chart of duration buckets
└── Footer                              # Keyboard shortcuts
```

**Docking:**
- Header: `dock: top`
- Footer: `dock: bottom`
- MetricCardsRow: fixed height (5 rows), horizontal layout with equal-width cards
- BreakdownTable: auto-height based on component type count
- UncoveredPanel: auto-height, hidden if no uncovered components
- Collapsible sections: collapsed by default, expand on click/Enter
- Content area: `overflow-y: auto` (scrollable)

---

## 5. Components

| Widget                | Textual Widget     | Purpose                                           | Design Token                        |
|-----------------------|--------------------|---------------------------------------------------|-------------------------------------|
| App Header            | `Header`           | App name, report date, or comparison label        | bg: `#1E293B`, text: `#F8FAFC`      |
| Total Tests Card      | `Static`           | Bordered card showing total test count            | border: `#334155`, text: `#F8FAFC`  |
| Pass Rate Card        | `Static`           | Bordered card showing pass percentage             | border: `#6EE7B7` if >=80%, `#FCA5A5` if <50%, `#FCD34D` otherwise |
| Coverage Card         | `Static`           | Bordered card showing component coverage          | border: `#6EE7B7` if 100%, `#FCD34D` if <100% |
| Tokens Card           | `Static`           | Bordered card showing total token spend           | border: `#334155`, text: `#F8FAFC`  |
| Metric Value          | `Digits`           | Large number display in each card                 | text: `#F8FAFC`                     |
| Metric Label          | `Static`           | Subtitle under each metric value                  | text: `#94A3B8`                     |
| Comparison Delta      | `Static`           | "▲ +10.7%" or "▼ -1,203" change indicator         | up: `#6EE7B7`, down: `#FCA5A5`     |
| Breakdown Table       | `DataTable`        | Component type rows with pass/fail/skip counts    | bg: `#1E293B`, border: `#334155`    |
| Breakdown Row         | `DataTable` row    | One row per component type                        | text: `#F8FAFC`                     |
| Breakdown Total Row   | `DataTable` row    | Summary total row                                 | text: `#F8FAFC`, bold               |
| Uncovered Panel       | `Static`           | Warning panel listing uncovered components        | bg: `#1E293B`, border: `#FCD34D`    |
| Uncovered Item        | `Static`           | Single uncovered component with reason            | icon: `#FCD34D`, text: `#F8FAFC`    |
| Uncovered Suggestion  | `Static`           | "Run `harness-test generate` to create..."        | text: `#94A3B8`                     |
| Token Section         | `Collapsible`      | Expandable section for token usage                | border: `#334155`                   |
| Token Sparkline       | `Sparkline`        | Token usage trend across last N runs              | color: `#8B5CF6`                    |
| Token Table           | `DataTable`        | Per-test token usage, sorted descending           | bg: `#1E293B`, border: `#334155`    |
| Token Outlier Row     | `DataTable` row    | Highlighted row for outlier token usage           | icon: `#FCD34D`, text: `#FCA5A5`    |
| Token Summary         | `Static`           | Total, avg, outlier threshold                     | text: `#94A3B8`                     |
| Performance Section   | `Collapsible`      | Expandable section for performance metrics        | border: `#334155`                   |
| Perf Metric Row       | `Static`           | Duration stats (total, avg, fastest, slowest)     | text: `#F8FAFC`, label: `#94A3B8`  |
| Duration Distribution | `Static`           | ASCII horizontal bar chart of duration buckets    | bar: `#6366F1`, text: `#F8FAFC`    |
| Changes Table         | `DataTable`        | Comparison mode: changed test results             | bg: `#1E293B`, border: `#334155`    |
| Change Improved       | `DataTable` row    | Test that went from FAIL to PASS                  | icon: `#6EE7B7`                     |
| Change Regressed      | `DataTable` row    | Test that went from PASS to FAIL                  | icon: `#FCA5A5`                     |
| Change Unchanged      | `DataTable` row    | Test with same result                             | text: `#475569`                     |
| App Footer            | `Footer`           | Keyboard shortcuts                                | bg: `#1E293B`, text: `#94A3B8`      |

---

## 6. States

### 6.1 Loading Report

- Header visible, body shows centered spinner
- Message: "Loading report..."
- Brief state (typically <500ms for local report data)

### 6.2 Full Report

Primary state (shown in main wireframe above).

- All metric cards populated with values
- Breakdown table shows all component types with counts
- Uncovered panel shown if any components lack coverage
- Collapsible sections for Token Usage and Performance (collapsed by default)
- Footer shows full shortcut set

### 6.3 Empty (no runs yet)

- All metric cards show "—" as value
- No breakdown table
- Center message:
  ```
  No test runs found.

  Run `harness-test run` to execute your test plan
  and generate a report.
  ```
- Footer shows: `q Quit  r Run Tests`

### 6.4 Full Report — All Pass, Full Coverage

- Pass Rate card border: `#6EE7B7`, value shows "100%"
- Coverage card border: `#6EE7B7`, value shows "100%"
- No Uncovered Panel (hidden)
- Success banner: "All components tested and passing"

### 6.5 Full Report — With Uncovered Components

- Coverage card border: `#FCD34D` (warning)
- Uncovered Panel visible with list of uncovered components and reasons
- Suggestion text at bottom of panel

### 6.6 Full Report — Token Outliers

- Tokens card border: `#FCD34D` (warning) when outliers detected
- Token table rows with `>2x average` tokens marked with `⚠ OUTLIER` badge
- Outlier threshold shown in summary line

### 6.7 Comparison Mode

- Invoked via `harness-test report --compare` or `c` key
- Header shows "Compare: Run #N vs Run #M"
- Metric cards show current values with delta indicators (▲ up / ▼ down)
- Changes Table replaces Breakdown Table, showing only tests with different results
- Improvements (FAIL->PASS) shown in green, regressions (PASS->FAIL) in red

---

## 7. Interactions

### 7.1 Keyboard Shortcuts

| Key          | Context         | Action                                          |
|--------------|-----------------|-------------------------------------------------|
| `q`          | Any             | Quit report dashboard                           |
| `r`          | Any             | Rerun all tests (navigates to SCR-04)           |
| `F`          | Report          | Rerun only failed tests (navigates to SCR-04)   |
| `e`          | Report          | Export report (JSON/text to clipboard or file)   |
| `c`          | Report          | Toggle Comparison Mode (select two runs)        |
| `↑` / `↓`   | Any             | Scroll through dashboard content                |
| `Enter`      | Breakdown Table | Open Test Detail (SCR-06) for selected component |
| `Enter`      | Token Table     | Open Test Detail (SCR-06) for selected test     |
| `Tab`        | Any             | Cycle focus between sections                    |
| `Space`      | Collapsible     | Toggle section expand/collapse                  |
| `1` / `2`    | Comparison      | Switch to Run #1 or Run #2 standalone view      |
| `Escape`     | Comparison      | Exit comparison mode                            |

### 7.2 Mouse Interactions

| Target              | Action         | Result                                    |
|---------------------|----------------|-------------------------------------------|
| Metric Card         | Click          | No action (informational)                 |
| Breakdown Row       | Click          | Select row (highlight)                    |
| Breakdown Row       | Double-click   | Navigate to filtered view of that component type |
| Uncovered Item      | Click          | No action (informational)                 |
| Collapsible Header  | Click          | Toggle expand/collapse                    |
| Token Table Row     | Click          | Select row                                |
| Token Table Row     | Double-click   | Open Test Detail (SCR-06)                 |
| Sparkline           | Hover          | Show tooltip with run # and token count   |
| Footer shortcut     | Click          | Execute the shortcut action               |

### 7.3 Export Behavior

- `e` key opens export options:
  - `j` — Export as JSON to `.harness-test/reports/report-{timestamp}.json`
  - `t` — Export as plain text to `.harness-test/reports/report-{timestamp}.txt`
  - `c` — Copy summary to clipboard (plain text)
- Confirmation: "Report exported to {path}" shown as brief toast notification

### 7.4 Collapsible Section Behavior

- Token Usage and Performance sections are collapsed by default
- Click header or press `Space`/`Enter` when focused to toggle
- Collapse icon: `▶` (collapsed) / `▼` (expanded)
- Smooth expand/collapse animation (Textual built-in)

---

## 8. Terminal Size Adaptation

### Minimum Size

- **Minimum columns:** 60
- **Minimum rows:** 20
- Below minimum: show message "Terminal too small. Minimum: 60x20. Current: {cols}x{rows}"

### Resize Behavior

| Terminal Width   | Adaptation                                                          |
|------------------|---------------------------------------------------------------------|
| 60-79 cols       | Compact: metric cards stack vertically (2 per row), truncate names  |
| 80-99 cols       | Standard: 4 metric cards in one row, full table columns             |
| 100-119 cols     | Standard+: additional padding, wider component names                |
| 120+ cols        | Wide: all content with comfortable spacing, sparkline wider         |

| Terminal Height  | Adaptation                                                          |
|------------------|---------------------------------------------------------------------|
| 20-29 rows       | Compact: metric cards + breakdown table only, no collapsible sections |
| 30-39 rows       | Standard: all sections visible, collapsible sections collapsed      |
| 40+ rows         | Expanded: auto-expand Token Usage section, more visible rows        |

### Metric Card Layout at Different Widths

```
60 cols (stacked — 2 per row):
┌─ Tests ───┐ ┌─ Pass ────┐
│    28      │ │   82.1%   │
└────────────┘ └────────────┘
┌─ Coverage ┐ ┌─ Tokens ──┐
│    73%     │ │  12,847   │
└────────────┘ └────────────┘

80+ cols (single row):
┌─ Tests ──┐ ┌─ Pass Rate ┐ ┌─ Coverage ──┐ ┌─ Tokens ──┐
│    28     │ │   82.1%    │ │    73%      │ │  12,847   │
└──────────┘ └────────────┘ └─────────────┘ └───────────┘
```

---

## 9. Accessibility

### Focus Order

1. Metric cards row (read-only — announces each card value)
2. Breakdown table (interactive — row selection, Enter to drill down)
3. Uncovered components panel (read-only — announces uncovered list)
4. Token Usage collapsible section (interactive — expand/collapse, row selection)
5. Performance collapsible section (interactive — expand/collapse)
6. Footer shortcuts (interactive — clickable actions)

### Screen Reader Announcements

| Event                      | Announcement                                               |
|----------------------------|------------------------------------------------------------|
| Report loaded              | "Report loaded. {total} tests, {pass_rate}% pass rate, {coverage}% coverage, {tokens} tokens." |
| Metric card focused        | "{label}: {value}. {subtitle}."                            |
| Comparison delta           | "{label}: {value}. Changed by {delta} from previous run."  |
| Uncovered component        | "Uncovered: {component}. {reason}."                        |
| Section expanded           | "{section name} expanded."                                 |
| Section collapsed          | "{section name} collapsed."                                |
| Token outlier              | "{component} {test}: {tokens} tokens. Flagged as outlier." |
| Export complete            | "Report exported to {path}."                               |
| No runs found              | "No test runs found. Run harness-test run to generate a report." |

### Keyboard Navigation

- Full operation without mouse is required
- `Tab` / `Shift+Tab` cycles between major sections
- Arrow keys navigate within tables and lists
- `Space` or `Enter` toggles collapsible sections
- Focus ring: `#6366F1` border on focused element
- All interactive elements have visible focus indicators

### Color-Blind Safety

- Metric card borders use color + text labels (not color alone)
- Comparison deltas use both arrows (▲/▼) and +/- signs with numeric values
- Outlier markers use both `⚠` icon and "OUTLIER" text label
- Pass/fail in breakdown table includes numeric counts (not just color)

---

## 10. Content

### Text Strings

| Key                            | Text                                                            |
|--------------------------------|-----------------------------------------------------------------|
| `header.title`                 | "HARNESS TEST"                                                  |
| `header.report_label`          | "Report: {date}"                                                |
| `header.compare_label`         | "Compare: Run #{a} vs Run #{b}"                                 |
| `card.total_tests.title`       | "Total Tests"                                                   |
| `card.total_tests.subtitle`    | "completed"                                                     |
| `card.pass_rate.title`         | "Pass Rate"                                                     |
| `card.pass_rate.subtitle`      | "{pass} of {total}"                                             |
| `card.coverage.title`          | "Coverage"                                                      |
| `card.coverage.subtitle`       | "{covered} of {total} components"                               |
| `card.tokens.title`            | "Tokens"                                                        |
| `card.tokens.subtitle`         | "tokens"                                                        |
| `card.delta.up`                | "▲ +{value}"                                                    |
| `card.delta.down`              | "▼ -{value}"                                                    |
| `card.delta.same`              | "(same)"                                                        |
| `breakdown.title`              | "Breakdown by Component Type"                                   |
| `breakdown.col.type`           | "Type"                                                          |
| `breakdown.col.total`          | "Total"                                                         |
| `breakdown.col.pass`           | "Pass"                                                          |
| `breakdown.col.fail`           | "Fail"                                                          |
| `breakdown.col.skip`           | "Skip"                                                          |
| `breakdown.col.coverage`       | "Coverage"                                                      |
| `breakdown.col.avg_duration`   | "Avg Duration"                                                  |
| `breakdown.row.skills`         | "Skills"                                                        |
| `breakdown.row.rules`          | "Rules"                                                         |
| `breakdown.row.subagents`      | "Subagents"                                                     |
| `breakdown.row.claude_md`      | "CLAUDE.md"                                                     |
| `breakdown.row.agents_md`      | "AGENTS.md"                                                     |
| `breakdown.row.total`          | "TOTAL"                                                         |
| `uncovered.title`              | "Uncovered Components"                                          |
| `uncovered.intro`              | "The following harness components have no test coverage:"       |
| `uncovered.reason.no_spec`     | "No test spec found"                                            |
| `uncovered.reason.all_skipped` | "All tests skipped ({reason})"                                  |
| `uncovered.suggestion`         | "Run `harness-test generate` to create test specs for these."   |
| `tokens.title`                 | "Token Usage per Test"                                          |
| `tokens.col.component`         | "Component"                                                     |
| `tokens.col.test`              | "Test"                                                          |
| `tokens.col.tokens`            | "Tokens"                                                        |
| `tokens.col.status`            | "Status"                                                        |
| `tokens.outlier_label`         | "OUTLIER"                                                       |
| `tokens.summary`               | "Total: {total} tokens    Avg: {avg}/test    Outlier threshold: >{threshold}" |
| `performance.title`            | "Performance Metrics"                                           |
| `performance.total_duration`   | "Total Duration:"                                               |
| `performance.avg_per_test`     | "Avg per Test:"                                                 |
| `performance.fastest`          | "Fastest Test:"                                                 |
| `performance.slowest`          | "Slowest Test:"                                                 |
| `performance.parallelism`      | "Parallelism:"                                                  |
| `performance.distribution`     | "Duration Distribution:"                                        |
| `empty.title`                  | "No test runs found."                                           |
| `empty.message`                | "Run `harness-test run` to execute your test plan and generate a report." |
| `all_pass_banner`              | "All components tested and passing"                             |
| `export.json`                  | "Export as JSON"                                                |
| `export.text`                  | "Export as plain text"                                          |
| `export.clipboard`             | "Copy summary to clipboard"                                    |
| `export.confirm`               | "Report exported to {path}"                                     |
| `error.terminal_too_small`     | "Terminal too small. Minimum: 60x20. Current: {cols}x{rows}"   |
| `changes.title`                | "Changes"                                                       |
| `changes.col.component`        | "Component"                                                     |
| `changes.col.test`             | "Test"                                                          |
| `changes.col.before`           | "Before"                                                        |
| `changes.col.after`            | "After"                                                         |
| `changes.unchanged`            | "({n} unchanged)"                                               |

### Footer Shortcut Labels

| Key     | Label              |
|---------|--------------------|
| `q`     | "Quit"             |
| `r`     | "Rerun"            |
| `F`     | "Rerun Failed"     |
| `e`     | "Export"           |
| `c`     | "Compare"          |
| `↑↓`   | "Scroll"           |
| `Enter` | "Detail"           |
| `Tab`   | "Next Section"     |
| `Space` | "Expand/Collapse"  |
| `1`     | "Run #1" (comparison mode) |
| `2`     | "Run #2" (comparison mode) |

### Component Type Labels

| Internal Key  | Display Label |
|---------------|---------------|
| `skills`      | "Skills"      |
| `rules`       | "Rules"       |
| `subagents`   | "Subagents"   |
| `claude_md`   | "CLAUDE.md"   |
| `agents_md`   | "AGENTS.md"   |

### Duration Bucket Labels

| Bucket  | Label     |
|---------|-----------|
| `<1s`   | "<1s"     |
| `1-2s`  | "1-2s"    |
| `2-3s`  | "2-3s"    |
| `3-5s`  | "3-5s"    |
| `>5s`   | ">5s"     |
