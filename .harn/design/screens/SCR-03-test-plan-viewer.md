# SCR-03: Test Plan Viewer

## 1. Meta

| Field         | Value                                              |
|---------------|-----------------------------------------------------|
| Command/View  | `harness-test generate` then automatic view, or `harness-test plan` |
| Status         | Draft                                               |
| Date           | 2026-04-02                                          |
| Author         | Design System                                       |
| Journey Phase  | Generate / Iterate                                  |
| Depends On     | SCR-01 (Init Wizard -- config must exist)           |
| Leads To       | Test Runner (future SCR-04)                         |

---

## 2. Purpose

The Test Plan Viewer displays generated test plans for harness components. It renders test paths as ASCII flowchart diagrams showing the execution sequence, and lists all assertions (both deterministic and semantic) in a structured table. Users can switch between component tabs, review generated plans, edit assertions in-place, and approve plans for execution.

**User goal:** Review, understand, and optionally refine auto-generated test plans before running them.

**Success criteria:** User can read the test flow diagram, verify assertions match expectations, edit any incorrect assertions, and approve the plan for execution.

---

## 3. Wireframe

### Default State -- Review Mode

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test  >  Test Plans                          3 plans  ✓ 2 approved │
├──────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┬──────────────┬──────────────┐                               │
│  │ commit.md ● │ review-pr.md │ lint-rule.md │                               │
│  └─────────────┴──────────────┴──────────────┘                               │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Test Path: commit.md                                                        │
│  ─────────────────────                                                       │
│                                                                              │
│  ┌─────────┐     ┌──────────────┐     ┌──────────────┐     ┌────────────┐   │
│  │  Setup  │────>│  Trigger     │────>│  Execute     │────>│  Verify    │   │
│  │         │     │              │     │              │     │            │   │
│  │ Stage   │     │ "commit      │     │ Skill runs   │     │ Assert     │   │
│  │ files   │     │  these       │     │ generates    │     │ commit     │   │
│  │ in git  │     │  changes"    │     │ message      │     │ format     │   │
│  └─────────┘     └──────────────┘     └──────────────┘     └────────────┘   │
│       │                                     │                    │           │
│       ▼                                     ▼                    ▼           │
│  ┌─────────┐                          ┌──────────────┐     ┌────────────┐   │
│  │ Input:  │                          │ Side effect: │     │ Output:    │   │
│  │ diff    │                          │ git commit   │     │ message    │   │
│  │ payload │                          │ created      │     │ matches    │   │
│  └─────────┘                          └──────────────┘     └────────────┘   │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Assertions (6)                                                              │
│  ──────────────                                                              │
│                                                                              │
│  ┌────┬──────────────┬────────────────────────────────┬──────────┬─────────┐ │
│  │ #  │ Type         │ Assertion                      │ Category │ Status  │ │
│  ├────┼──────────────┼────────────────────────────────┼──────────┼─────────┤ │
│  │ 1  │ Deterministic│ Exit code equals 0             │ Output   │ Ready   │ │
│  │ 2  │ Deterministic│ Commit message starts with     │ Output   │ Ready   │ │
│  │    │              │ conventional prefix            │          │         │ │
│  │ 3  │ Deterministic│ Git commit exists in log       │ Side Eff │ Ready   │ │
│  │ 4  │ Semantic     │ Message accurately describes   │ Quality  │ Ready   │ │
│  │    │              │ the staged changes             │          │         │ │
│  │ 5  │ Semantic     │ No unrelated files included    │ Safety   │ Ready   │ │
│  │ 6  │ Deterministic│ Only staged files committed    │ Safety   │ Ready   │ │
│  └────┴──────────────┴────────────────────────────────┴──────────┴─────────┘ │
│                                                                              │
│  Expected Input:  git diff --staged (sample payload from project)            │
│  Expected Output: "feat: add user authentication endpoint"                   │
│                                                                              │
│  [ Edit Plan ]  [ Approve Plan ]  [ Run Tests ]  [ Export YAML ]             │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  Tab switch component  ↑↓ scroll  e edit  a approve  r run  q quit           │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Generating State (Progress)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test  >  Test Plans                                 Generating...  │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│                                                                              │
│         ╭────────────────────────────────────────────────────────╮            │
│         │                                                        │            │
│         │   Generating Test Plans                                │            │
│         │   ─────────────────────                                │            │
│         │                                                        │            │
│         │   Analyzing harness components and generating          │            │
│         │   test plans with assertions...                        │            │
│         │                                                        │            │
│         │   ██████████████████░░░░░░░░░░░░  60%                  │            │
│         │                                                        │            │
│         │   ✓ commit.md           12 assertions generated        │            │
│         │   ✓ review-pr.md         8 assertions generated        │            │
│         │   ◌ lint-rule.md         analyzing...                  │            │
│         │   · style-rule.md        queued                        │            │
│         │                                                        │            │
│         │   Elapsed: 12s                                         │            │
│         │                                                        │            │
│         ╰────────────────────────────────────────────────────────╯            │
│                                                                              │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  Generating test plans...  Esc cancel                                        │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Edit Mode

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test  >  Test Plans  >  Edit                          EDIT MODE    │
├──────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┬──────────────┬──────────────┐                               │
│  │ commit.md ● │ review-pr.md │ lint-rule.md │                               │
│  └─────────────┴──────────────┴──────────────┘                               │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Editing Assertion #4                                                        │
│  ────────────────────                                                        │
│                                                                              │
│  Type:     [ Semantic       ▼ ]                                              │
│  Category: [ Quality        ▼ ]                                              │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐     │
│  │ Assertion:                                                          │     │
│  │ Message accurately describes the staged changes                     │     │
│  │                                                                     │     │
│  │                                                                     │     │
│  └──────────────────────────────────────────────────────────────────────┘     │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐     │
│  │ Expected Input:                                                     │     │
│  │ git diff --staged (sample payload from project)                     │     │
│  │                                                                     │     │
│  └──────────────────────────────────────────────────────────────────────┘     │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐     │
│  │ Expected Output:                                                    │     │
│  │ "feat: add user authentication endpoint"                            │     │
│  │                                                                     │     │
│  └──────────────────────────────────────────────────────────────────────┘     │
│                                                                              │
│  [ + Add Assertion ]                                                         │
│                                                                              │
│                 [ Save Changes ]  [ Discard ]  [ Delete Assertion ]          │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  Tab next field  Ctrl+S save  Esc discard  Ctrl+D delete assertion           │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Empty State -- No Plans

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test  >  Test Plans                                    0 plans     │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│                                                                              │
│                                                                              │
│                                                                              │
│                                                                              │
│         No test plans generated yet.                                         │
│                                                                              │
│         Run harness-test generate to create test plans                       │
│         from your detected harness components.                               │
│                                                                              │
│         Components available: 7                                              │
│                                                                              │
│                      [ Generate Now ]                                        │
│                                                                              │
│                                                                              │
│                                                                              │
│                                                                              │
│                                                                              │
│                                                                              │
│                                                                              │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  g generate  q quit  ? help                                                  │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Layout Structure

```
Screen (80x24 minimum)
├── Header (1 row, full width)
│   ├── Breadcrumb: "Harness Test > Test Plans [> Edit]" (left-aligned)
│   └── Status summary: "N plans  ✓ M approved" or "Generating..." (right-aligned)
├── TabBar (TabbedContent, 2 rows, full width)
│   └── Tabs: one per harness component with generated plan
│       └── Active tab indicator: ● (dot after name) for modified/unsaved
├── Body (flexible height, full width, vertical split)
│   ├── DiagramSection (top, 40-50% height)
│   │   ├── SectionTitle (Static: "Test Path: {component}")
│   │   └── FlowDiagram (Static: ASCII box-and-arrow diagram)
│   ├── Divider (1 row, "─" repeated)
│   └── SpecSection (bottom, 50-60% height)
│       ├── SectionTitle (Static: "Assertions ({n})")
│       ├── AssertionsTable (DataTable)
│       ├── ExpectedIO (Static: input/output summaries)
│       └── ActionBar (Horizontal: Edit, Approve, Run, Export)
├── Footer (1 row, full width)
│   └── Contextual keybinding hints
```

**Edit Mode Layout (replaces body):**

```
Body (edit mode)
├── EditTitle (Static: "Editing Assertion #{n}")
├── TypeSelect (Select: Deterministic / Semantic)
├── CategorySelect (Select: Output / Side Effect / Quality / Safety)
├── AssertionTextArea (TextArea: assertion description)
├── InputTextArea (TextArea: expected input)
├── OutputTextArea (TextArea: expected output)
├── AddButton (Button: "+ Add Assertion")
└── EditActionBar (Horizontal: Save, Discard, Delete)
```

**Textual CSS sketch:**

```css
TabBar {
    dock: top;
    height: 3;
    background: $background;
    border-bottom: solid $border;
}

TabBar Tab {
    padding: 0 2;
    background: $background;
}

TabBar Tab.-active {
    background: $surface;
    border-bottom: solid $primary;
    color: $text;
}

DiagramSection {
    height: 45%;
    min-height: 8;
    padding: 1 2;
    overflow: auto;
}

SpecSection {
    height: 1fr;
    padding: 1 2;
    overflow-y: auto;
}

FlowDiagram {
    color: $accent;
    content-align: center middle;
}

AssertionsTable {
    height: auto;
    max-height: 60%;
}

ActionBar {
    dock: bottom;
    height: 3;
    align: left middle;
    padding: 0 1;
}

EditTextArea {
    height: 4;
    border: round $border;
    margin: 0 0 1 0;
}

EditTextArea:focus {
    border: round $primary;
}
```

---

## 5. Components

| Widget ID              | Textual Widget   | Purpose                                       | Design Token                   |
|------------------------|------------------|-----------------------------------------------|--------------------------------|
| `header`               | Header           | Breadcrumb + plan status summary               | bg: $surface (#1E293B)         |
| `footer`               | Footer           | Contextual keybinding hints                    | bg: $surface (#1E293B)         |
| `tab-bar`              | TabbedContent    | Switch between component test plans            | active-tab-border: $primary (#6366F1) |
| `tab-item`             | TabPane          | Individual component tab                       | bg: $background (#0F172A), active: $surface (#1E293B) |
| `tab-modified-dot`     | (Static within)  | Unsaved changes indicator (●)                  | color: $warning (#FCD34D)      |
| `diagram-section`      | Container        | Top section housing the flow diagram           | bg: $background (#0F172A)      |
| `diagram-title`        | Static           | "Test Path: {name}" heading                    | color: $text (#F8FAFC), bold   |
| `flow-diagram`         | Static           | ASCII flowchart of test execution path         | box: $accent (#06B6D4), arrow: $muted (#94A3B8), text: $text (#F8FAFC) |
| `section-divider`      | Rule             | Horizontal separator between diagram and specs | color: $border (#334155)       |
| `spec-section`         | Container        | Bottom section for assertions and details      | bg: $surface (#1E293B)         |
| `spec-title`           | Static           | "Assertions ({n})" heading                     | color: $text (#F8FAFC), bold   |
| `assertions-table`     | DataTable        | Tabular list of all assertions                 | header-bg: $elevated (#334155), row-highlight: $primary-dim |
| `expected-input`       | Static           | Expected input summary                         | label: $muted (#94A3B8), value: $text (#F8FAFC) |
| `expected-output`      | Static           | Expected output summary                        | label: $muted (#94A3B8), value: $text (#F8FAFC) |
| `btn-edit`             | Button           | Enter edit mode                                | variant: default               |
| `btn-approve`          | Button           | Mark plan as approved for execution            | variant: success               |
| `btn-run`              | Button           | Execute test plan                              | variant: primary               |
| `btn-export`           | Button           | Export plan as YAML                            | variant: default               |
| `gen-progress`         | ProgressBar      | Generation progress indicator                  | color: $accent (#06B6D4)       |
| `gen-log`              | RichLog          | Live generation results                        | ✓: $success (#6EE7B7)         |
| `gen-elapsed`          | Static           | Elapsed time counter                           | color: $muted (#94A3B8)        |
| `edit-title`           | Static           | "Editing Assertion #{n}"                       | color: $text (#F8FAFC), bold   |
| `type-select`          | Select           | Assertion type dropdown                        | border-focus: $primary (#6366F1) |
| `category-select`      | Select           | Assertion category dropdown                    | border-focus: $primary (#6366F1) |
| `assertion-textarea`   | TextArea         | Editable assertion text                        | border: $border, focus: $primary |
| `input-textarea`       | TextArea         | Editable expected input                        | border: $border, focus: $primary |
| `output-textarea`      | TextArea         | Editable expected output                       | border: $border, focus: $primary |
| `btn-add-assertion`    | Button           | Add new assertion row                          | variant: default, label: "+ Add Assertion" |
| `btn-save`             | Button           | Save edits                                     | variant: success               |
| `btn-discard`          | Button           | Discard edits, return to review                | variant: error                 |
| `btn-delete-assertion` | Button           | Remove selected assertion                      | variant: error                 |
| `empty-state`          | Static           | No plans available message                     | color: $muted (#94A3B8), center |
| `btn-generate-now`     | Button           | Trigger generation from empty state            | variant: primary               |

---

## 6. States

### 6.1 Generating (Progress)

- Centered card layout (same pattern as Init Wizard scanning step)
- ProgressBar animates as components are processed
- RichLog shows per-component status:
  - `✓ component.md  N assertions generated` -- $success (#6EE7B7)
  - `◌ component.md  analyzing...` -- $accent (#22D3EE)
  - `· component.md  queued` -- $muted (#94A3B8)
- Elapsed time counter updates every second
- Header right shows "Generating..."
- Footer: "Generating test plans... Esc cancel"
- Auto-transitions to Review Mode when all plans complete

### 6.2 Review Mode (Default)

- TabbedContent populated with one tab per component
- Active tab shows:
  - Flow diagram in top section (ASCII boxes with arrows)
  - Assertions table in bottom section
  - Expected input/output below table
  - Action buttons at bottom
- Non-active tabs accessible via Tab key or click
- Approved plans show ✓ in tab label; modified plans show ●
- Header right: "N plans ✓ M approved"

### 6.3 Edit Mode

- Triggered by pressing `e` or clicking "Edit Plan"
- Breadcrumb updates: "Harness Test > Test Plans > Edit"
- Header right shows "EDIT MODE" in $warning (#FCD34D)
- Body replaced with form fields:
  - Type dropdown (Deterministic / Semantic)
  - Category dropdown (Output / Side Effect / Quality / Safety)
  - TextArea for assertion description
  - TextArea for expected input
  - TextArea for expected output
- Row navigation: Up/Down to switch which assertion is being edited
- "+ Add Assertion" button at end of form
- Action buttons: Save Changes, Discard, Delete Assertion
- Tab label shows ● (modified indicator) in $warning (#FCD34D)

### 6.4 Empty (No Plans)

- No tabs shown
- Centered message: "No test plans generated yet."
- Subtext: "Run harness-test generate to create test plans from your detected harness components."
- Shows available component count
- Single "Generate Now" button
- Footer: "g generate q quit ? help"

### 6.5 Plan Approved

- Assertion table rows gain ✓ prefix in Status column
- All statuses change from "Ready" to "Approved" in $success (#6EE7B7)
- Tab label shows checkmark: "component.md ✓"
- "Approve Plan" button changes to "Revoke Approval" (variant: warning)
- "Run Tests" button becomes enabled/highlighted

### 6.6 Partial Approval

- Some plans approved, others not
- Header shows accurate counts: "3 plans ✓ 1 approved"
- "Run Tests" button enabled (runs only approved plans)
- Tooltip/hint: "Will run 1 of 3 plans"

### 6.7 Generation Error

- If generation fails for a component:
  - Tab label shows "✗" in $error (#FCA5A5)
  - Detail area shows error message:
    ```
    ┌─ Error ──────────────────────────────────────────────┐
    │ Failed to generate test plan for: deploy.md          │
    │                                                      │
    │ Error: Component file is empty or malformed.         │
    │                                                      │
    │ [ Retry ]  [ Skip ]                                  │
    └──────────────────────────────────────────────────────┘
    ```
  - Error border color: $error (#FCA5A5)

---

## 7. Interactions

### Keyboard -- Review Mode

| Key             | Context               | Action                                        |
|-----------------|-----------------------|-----------------------------------------------|
| `Tab`           | Tab bar               | Switch to next component tab                  |
| `Shift+Tab`     | Tab bar               | Switch to previous component tab              |
| `Up` / `k`      | Assertions table      | Move to previous assertion row                |
| `Down` / `j`    | Assertions table      | Move to next assertion row                    |
| `Enter`         | Assertion row         | Edit selected assertion (enters Edit Mode)    |
| `e`             | Any (Review)          | Enter Edit Mode for current plan              |
| `a`             | Any (Review)          | Toggle approve/revoke for current plan        |
| `r`             | Any (Review)          | Run approved test plans                       |
| `x`             | Any (Review)          | Export current plan as YAML                   |
| `Page Up`       | Body                  | Scroll diagram up                             |
| `Page Down`     | Body                  | Scroll assertions down                        |
| `d`             | Diagram section       | Toggle diagram expand/collapse                |
| `q`             | Any                   | Quit viewer                                   |
| `Escape`        | Any                   | Quit viewer (same as q)                       |
| `?`             | Any                   | Toggle help overlay                           |
| `Ctrl+C`        | Any                   | Force quit                                    |
| `1-9`           | Tab bar               | Jump to Nth tab directly                      |

### Keyboard -- Edit Mode

| Key             | Context               | Action                                        |
|-----------------|-----------------------|-----------------------------------------------|
| `Tab`           | Form fields           | Move to next field                            |
| `Shift+Tab`     | Form fields           | Move to previous field                        |
| `Ctrl+S`        | Any (Edit)            | Save changes, return to Review Mode           |
| `Escape`        | Any (Edit)            | Discard changes, return to Review Mode        |
| `Ctrl+D`        | Any (Edit)            | Delete current assertion (with confirmation)  |
| `Ctrl+N`        | Any (Edit)            | Add new assertion                             |
| `Up` / `Down`   | Select widget         | Navigate dropdown options                     |
| `Enter`         | Select widget         | Confirm dropdown selection                    |

### Keyboard -- Generating State

| Key             | Context               | Action                                        |
|-----------------|-----------------------|-----------------------------------------------|
| `Escape`        | Generating            | Cancel generation (with confirmation)         |
| `Ctrl+C`        | Generating            | Force quit                                    |

### Mouse

| Target            | Action          | Result                                       |
|-------------------|-----------------|----------------------------------------------|
| Tab               | Click           | Switch to that component's plan              |
| Assertion row     | Click           | Highlight row                                |
| Assertion row     | Double-click    | Edit that assertion (enters Edit Mode)       |
| Diagram node      | Click           | Highlight corresponding assertion (future)   |
| Edit Plan btn     | Click           | Enter Edit Mode                              |
| Approve Plan btn  | Click           | Toggle plan approval                         |
| Run Tests btn     | Click           | Execute approved test plans                  |
| Export YAML btn   | Click           | Export plan to file                          |
| Save Changes btn  | Click           | Save edits                                   |
| Discard btn       | Click           | Discard edits                                |
| + Add Assertion   | Click           | Append new assertion row                     |
| Select dropdown   | Click           | Open dropdown options                        |
| TextArea          | Click           | Focus for text editing                       |

### Navigation Flow

```
                    ┌─────────────┐
                    │  Generate   │
                    │  (progress) │
                    └──────┬──────┘
                           │ auto
                           ▼
┌──────────┐       ┌─────────────┐       ┌─────────────┐
│  Empty   │──g──> │  Review     │──e──> │  Edit Mode  │
│  State   │       │  Mode       │ <─Esc─│             │
└──────────┘       └──────┬──────┘       └─────────────┘
                          │ a
                          ▼
                   ┌─────────────┐
                   │  Approved   │──r──> Test Runner (SCR-04)
                   └─────────────┘
```

---

## 8. Terminal Size Adaptation

| Property             | Value                                       |
|----------------------|---------------------------------------------|
| Minimum columns      | 70                                          |
| Minimum rows         | 20                                          |
| Recommended          | 110x35                                      |
| Maximum width used   | Unbounded (diagram and table stretch)       |

### Resize Behavior -- Horizontal

| Terminal Width   | Adaptation                                                    |
|------------------|---------------------------------------------------------------|
| < 70 cols        | Show error: "Terminal too narrow. Minimum: 70 columns."       |
| 70-89 cols       | Compact diagram (shorter boxes). Assertion column truncated. Tab names truncated to 10 chars. |
| 90-109 cols      | Standard diagram. Full assertion text. Full tab names.         |
| 110-140 cols     | Comfortable spacing. Diagram boxes wider with more text.       |
| > 140 cols       | Diagram centered with padding. Table columns gain extra width. |

### Resize Behavior -- Vertical

| Terminal Height  | Adaptation                                                    |
|------------------|---------------------------------------------------------------|
| < 20 rows        | Show error: "Terminal too short. Minimum: 20 rows."           |
| 20-24 rows       | Diagram collapsed to single-line summary. Assertions table: 4 visible rows. No expected I/O shown. |
| 25-34 rows       | Diagram: 6-8 rows (compact). Assertions: 5-8 rows. Expected I/O visible. |
| 35-50 rows       | Diagram: 10-12 rows (full). Assertions: 8-15 rows. Full layout. |
| > 50 rows        | Extra vertical space in diagram. Assertions table grows.       |

### Diagram Complexity Adaptation

| Available Width  | Diagram Layout                                |
|-----------------|-----------------------------------------------|
| < 80 cols        | Vertical flow (top-to-bottom, stacked boxes) |
| 80-100 cols      | Horizontal flow (left-to-right, 4 boxes)     |
| > 100 cols       | Horizontal flow with sub-nodes below          |

### Assertions Table Column Priority

| Priority | Column      | Min Width | Truncation         |
|----------|-------------|-----------|---------------------|
| 1        | #           | 3         | Never truncated     |
| 2        | Type        | 13        | "Det." / "Sem."     |
| 3        | Status      | 7         | Icon only (✓/·)    |
| 4        | Category    | 8         | First 3 chars + "." |
| 5        | Assertion   | 20        | Ellipsis right      |

---

## 9. Accessibility

### Focus Order -- Review Mode

1. Header (read-only, announced)
2. Tab bar (TabbedContent tabs, left-right navigation)
3. Diagram section (read-only, scrollable)
4. Assertions table (navigable with Up/Down)
5. Expected input/output (read-only)
6. Action buttons: Edit Plan, Approve Plan, Run Tests, Export YAML
7. Footer (read-only, announced)

### Focus Order -- Edit Mode

1. Header (read-only, announced)
2. Tab bar (read-only in edit mode, shows current component)
3. Type select dropdown
4. Category select dropdown
5. Assertion TextArea
6. Expected Input TextArea
7. Expected Output TextArea
8. Add Assertion button
9. Save Changes button, Discard button, Delete Assertion button
10. Footer (read-only, announced)

### Screen Reader Announcements

| Event                       | Announcement                                                |
|-----------------------------|-------------------------------------------------------------|
| Screen opens                | "Test Plan Viewer. {N} plans loaded."                       |
| Tab switch                  | "Viewing test plan for {component}. {N} assertions."        |
| Generation starts           | "Generating test plans for {N} components."                 |
| Generation progress         | "{component}: {N} assertions generated."                    |
| Generation complete         | "All test plans generated. {total} assertions across {N} plans." |
| Assertion selected          | "Assertion {n}: {type}. {description}. Status: {status}."  |
| Edit mode entered           | "Edit mode. Editing assertion {n} of {component}."          |
| Edit mode exited            | "Returned to review mode."                                  |
| Plan approved               | "Test plan for {component} approved."                       |
| Plan approval revoked       | "Approval revoked for {component}."                         |
| Assertion saved             | "Assertion {n} updated."                                    |
| Assertion added             | "New assertion added. Total: {N}."                          |
| Assertion deleted           | "Assertion {n} deleted. Remaining: {N}."                    |
| Export complete              | "Plan exported to {path}."                                  |
| Empty state                 | "No test plans. Press g to generate."                       |
| Error                       | "Error: {message}."                                         |

### Keyboard Navigation

- TabbedContent navigable with Tab/Shift+Tab between tabs
- Number keys 1-9 for direct tab access
- DataTable navigable with Up/Down arrow keys and j/k vim bindings
- All form fields in Edit Mode reachable via Tab
- Escape always returns to previous context (Edit -> Review -> Quit)
- No keyboard traps in any mode
- Visual focus: solid $primary (#6366F1) border

### Color Independence

- Assertion types distinguished by text label ("Deterministic" / "Semantic"), not color alone
- Status uses both color AND symbol:
  - Ready: default text + "Ready"
  - Approved: green (#6EE7B7) + "✓ Approved"
  - Error: red (#FCA5A5) + "✗ Error"
- Diagram boxes use border characters, not background color, for structure
- Tab active state uses underline border AND brighter text, not color alone
- Modified indicator uses both ● symbol AND position context

---

## 10. Content

### Labels and Headings

| ID                     | Text                                          |
|------------------------|-----------------------------------------------|
| `breadcrumb-review`    | Harness Test > Test Plans                     |
| `breadcrumb-edit`      | Harness Test > Test Plans > Edit              |
| `plan-count`           | {n} plans                                     |
| `approved-count`       | ✓ {n} approved                               |
| `generating-label`     | Generating...                                 |
| `edit-mode-label`      | EDIT MODE                                     |
| `diagram-title`        | Test Path: {component}                        |
| `assertions-title`     | Assertions ({n})                              |
| `edit-title`           | Editing Assertion #{n}                        |

### Flow Diagram Node Labels

| Node         | Label Template                          |
|--------------|-----------------------------------------|
| Setup        | Setup: {setup_description}              |
| Trigger      | Trigger: {trigger_text}                 |
| Execute      | Execute: {execution_description}        |
| Verify       | Verify: {verification_description}      |
| Input        | Input: {input_type}                     |
| Output       | Output: {output_description}            |
| Side Effect  | Side effect: {effect_description}       |

### Table Headers

| Column    | Header Text   |
|-----------|---------------|
| Column 1  | #             |
| Column 2  | Type          |
| Column 3  | Assertion     |
| Column 4  | Category      |
| Column 5  | Status        |

### Assertion Types

| Value            | Display         | Abbreviation |
|------------------|-----------------|--------------|
| `deterministic`  | Deterministic   | Det.         |
| `semantic`       | Semantic        | Sem.         |

### Assertion Categories

| Value          | Display       | Description                            |
|----------------|---------------|----------------------------------------|
| `output`       | Output        | Validates command/skill output text    |
| `side_effect`  | Side Eff      | Validates file system or env changes   |
| `quality`      | Quality       | Semantic quality of AI-generated text  |
| `safety`       | Safety        | Ensures no unintended side effects     |

### Assertion Statuses

| Value        | Display       | Color                |
|--------------|---------------|----------------------|
| `ready`      | Ready         | $text (#F8FAFC)      |
| `approved`   | ✓ Approved    | $success (#6EE7B7)  |
| `error`      | ✗ Error       | $error (#FCA5A5)     |
| `skipped`    | ○ Skipped     | $warning (#FCD34D)   |

### Button Labels

| ID                   | Text               | Shortcut     |
|----------------------|---------------------|-------------|
| `btn-edit`           | Edit Plan           | e            |
| `btn-approve`        | Approve Plan        | a            |
| `btn-revoke`         | Revoke Approval     | a            |
| `btn-run`            | Run Tests           | r            |
| `btn-export`         | Export YAML         | x            |
| `btn-save`           | Save Changes        | Ctrl+S       |
| `btn-discard`        | Discard             | Esc          |
| `btn-delete`         | Delete Assertion    | Ctrl+D       |
| `btn-add`            | + Add Assertion     | Ctrl+N       |
| `btn-generate-now`   | Generate Now        | g            |
| `btn-retry`          | Retry               | --           |
| `btn-skip`           | Skip                | --           |

### Form Field Labels (Edit Mode)

| ID                   | Label              | Placeholder / Default          |
|----------------------|--------------------|--------------------------------|
| `field-type`         | Type               | Deterministic                  |
| `field-category`     | Category           | Output                         |
| `field-assertion`    | Assertion          | Describe what should be true   |
| `field-input`        | Expected Input     | Input data or command           |
| `field-output`       | Expected Output    | Expected result or pattern      |

### Status Messages

| ID                     | Text                                                                  |
|------------------------|-----------------------------------------------------------------------|
| `gen-analyzing`        | Analyzing harness components and generating test plans with assertions... |
| `gen-elapsed`          | Elapsed: {seconds}s                                                   |
| `gen-complete`         | ✓ {component}  {n} assertions generated                              |
| `gen-active`           | ◌ {component}  analyzing...                                          |
| `gen-queued`           | · {component}  queued                                                |
| `gen-error`            | Failed to generate test plan for: {component}                        |
| `empty-title`          | No test plans generated yet.                                         |
| `empty-body`           | Run harness-test generate to create test plans from your detected harness components. |
| `empty-count`          | Components available: {n}                                            |
| `err-terminal-cols`    | Terminal too narrow. Minimum: 70 columns.                            |
| `err-terminal-rows`    | Terminal too short. Minimum: 20 rows.                                |
| `confirm-delete`       | Delete assertion #{n}? This cannot be undone. [y/N]                  |
| `confirm-cancel-gen`   | Cancel generation? Progress will be lost. [y/N]                      |
| `export-success`       | Plan exported to {path}                                              |
| `run-hint`             | Will run {n} of {total} plans                                        |

### Footer Hints

| Context            | Text                                                              |
|--------------------|-------------------------------------------------------------------|
| Review mode        | Tab switch component  Up/Down scroll  e edit  a approve  r run  q quit |
| Edit mode          | Tab next field  Ctrl+S save  Esc discard  Ctrl+D delete assertion |
| Generating         | Generating test plans...  Esc cancel                              |
| Empty              | g generate  q quit  ? help                                       |

### Expected I/O Labels

| ID                  | Text                                    |
|---------------------|-----------------------------------------|
| `expected-input`    | Expected Input:  {input_summary}        |
| `expected-output`   | Expected Output: {output_summary}       |
