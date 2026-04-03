# SCR-01: Init Wizard

## 1. Meta

| Field         | Value                                          |
|---------------|------------------------------------------------|
| Command/View  | `harness-test init`                            |
| Status         | Draft                                          |
| Date           | 2026-04-02                                     |
| Author         | Design System                                  |
| Journey Phase  | Init                                           |
| Depends On     | None (entry point)                             |
| Leads To       | SCR-02 (Harness Explorer), SCR-03 (Test Plan)  |

---

## 2. Purpose

The Init Wizard is the first-run experience for Harness Test. It guides the user through a sequential setup flow: welcome orientation, authentication configuration, automatic scanning for harness components in the current project, review of detected components, and final confirmation to generate the `.harness-test.yml` config file.

**User goal:** Go from zero to a working harness-test configuration in under 60 seconds.

**Success criteria:** User exits the wizard with a valid config file containing detected components and auth credentials.

---

## 3. Wireframe

### Step 1 of 4 -- Welcome

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test                                                    Step 1/4   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│                                                                              │
│         ╭────────────────────────────────────────────────────────╮            │
│         │                                                        │            │
│         │              ██  Harness Test  v0.1.0                   │            │
│         │                                                        │            │
│         │   CLI testing tool for Claude Code harness components   │            │
│         │                                                        │            │
│         │   This wizard will:                                    │            │
│         │     1. Configure authentication                        │            │
│         │     2. Scan your project for harness components         │            │
│         │     3. Generate a test configuration                   │            │
│         │                                                        │            │
│         │   ● ○ ○ ○                                              │            │
│         │                                                        │            │
│         │                              [ Continue ]  [ Cancel ]  │            │
│         ╰────────────────────────────────────────────────────────╯            │
│                                                                              │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  Tab navigate  Enter confirm  Esc cancel  ? help                             │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Step 2 of 4 -- Authentication

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test                                                    Step 2/4   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│         ╭────────────────────────────────────────────────────────╮            │
│         │                                                        │            │
│         │   Authentication                                       │            │
│         │   ──────────────                                       │            │
│         │                                                        │            │
│         │   Select authentication method:                        │            │
│         │                                                        │            │
│         │     (●) Auto-detect (Claude subscription)              │            │
│         │     ( ) API Key                                        │            │
│         │     ( ) Environment variable (ANTHROPIC_API_KEY)       │            │
│         │                                                        │            │
│         │   ┌──────────────────────────────────────────────┐     │            │
│         │   │ API Key: ●                                   │     │            │
│         │   └──────────────────────────────────────────────┘     │            │
│         │   Visible only when "API Key" is selected              │            │
│         │                                                        │            │
│         │   ○ ● ○ ○                                              │            │
│         │                                                        │            │
│         │                    [ Back ]  [ Continue ]  [ Cancel ]   │            │
│         ╰────────────────────────────────────────────────────────╯            │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  Tab navigate  Enter confirm  Esc cancel  ? help                             │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Step 3 of 4 -- Scanning

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test                                                    Step 3/4   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│         ╭────────────────────────────────────────────────────────╮            │
│         │                                                        │            │
│         │   Scanning Project                                     │            │
│         │   ────────────────                                     │            │
│         │                                                        │            │
│         │   Searching for harness components...                  │            │
│         │                                                        │            │
│         │   ████████████████░░░░░░░░░░░░░░  45%                  │            │
│         │                                                        │            │
│         │   ✓ CLAUDE.md                        found             │            │
│         │   ✓ .claude/skills/                  3 skills           │            │
│         │   ◌ .claude/rules/                   scanning...        │            │
│         │   · AGENTS.md                        pending            │            │
│         │   · .claude/subagents/               pending            │            │
│         │                                                        │            │
│         │   ○ ○ ● ○                                              │            │
│         │                                                        │            │
│         ╰────────────────────────────────────────────────────────╯            │
│                                                                              │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  Scanning in progress...  Esc cancel                                         │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Step 4 of 4 -- Summary and Confirm

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test                                                    Step 4/4   │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│         ╭────────────────────────────────────────────────────────╮            │
│         │                                                        │            │
│         │   Detected Components                                  │            │
│         │   ───────────────────                                  │            │
│         │                                                        │            │
│         │   ┌──────────┬───────────────────────┬─────────┐       │            │
│         │   │ Type     │ Path                  │ Status  │       │            │
│         │   ├──────────┼───────────────────────┼─────────┤       │            │
│         │   │ Config   │ CLAUDE.md             │ ✓ Ready │       │            │
│         │   │ Config   │ AGENTS.md             │ ✓ Ready │       │            │
│         │   │ Skill    │ .claude/skills/foo.md │ ✓ Ready │       │            │
│         │   │ Skill    │ .claude/skills/bar.md │ ✓ Ready │       │            │
│         │   │ Skill    │ .claude/skills/baz.md │ ✓ Ready │       │            │
│         │   │ Rule     │ .claude/rules/lint.md │ ✓ Ready │       │            │
│         │   │ Subagent │ .claude/subagents/qa  │ ✓ Ready │       │            │
│         │   └──────────┴───────────────────────┴─────────┘       │            │
│         │                                                        │            │
│         │   Auth: Auto-detect (subscription)                     │            │
│         │   Config: .harness-test.yml                            │            │
│         │                                                        │            │
│         │   ○ ○ ○ ●                                              │            │
│         │                                                        │            │
│         │             [ Back ]  [ Create Config ]  [ Cancel ]    │            │
│         ╰────────────────────────────────────────────────────────╯            │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│  Tab navigate  Enter confirm  Esc cancel  ? help                             │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Layout Structure

```
Screen (80x24 minimum)
├── Header (1 row, full width)
│   ├── App title: "Harness Test" (left-aligned)
│   └── Step indicator: "Step N/4" (right-aligned)
├── Body (flexible height, full width)
│   └── WizardContainer (centered, max-width: 60 cols, vertical padding: 2)
│       ├── StepTitle (Static, bold)
│       ├── StepDivider (Static, "────")
│       ├── StepContent (varies per step)
│       │   ├── Step 1: Static (welcome text)
│       │   ├── Step 2: RadioSet + conditional Input
│       │   ├── Step 3: ProgressBar + RichLog (scan results)
│       │   └── Step 4: DataTable (components) + Static (summary)
│       ├── StepIndicator (Static, "● ○ ○ ○" dots)
│       └── ButtonBar (Horizontal: Back, Continue/Confirm, Cancel)
└── Footer (1 row, full width)
    └── Contextual keybinding hints
```

**Textual CSS sketch:**

```css
WizardContainer {
    width: 60;
    max-width: 80%;
    align: center middle;
    padding: 2 4;
    border: round $primary;
    background: $surface;
}

StepIndicator {
    text-align: center;
    color: $primary;
    margin: 1 0;
}

ButtonBar {
    align: right middle;
    height: 3;
    margin-top: 1;
}
```

---

## 5. Components

| Widget ID              | Textual Widget   | Purpose                                 | Design Token               |
|------------------------|------------------|-----------------------------------------|-----------------------------|
| `header`               | Header           | App title + step counter                | bg: $surface (#1E293B)      |
| `footer`               | Footer           | Contextual key hints                    | bg: $surface (#1E293B)      |
| `wizard-container`     | Container        | Centered wizard card                    | bg: $surface, border: $primary (#6366F1) |
| `step-title`           | Static           | Current step name                       | color: $text (#F8FAFC), bold |
| `welcome-banner`       | Static           | ASCII art / app name + version          | color: $primary (#6366F1)   |
| `welcome-text`         | Static           | Description of wizard steps             | color: $text (#F8FAFC)      |
| `auth-radio`           | RadioSet         | Auth method selection                   | highlight: $primary (#6366F1) |
| `api-key-input`        | Input            | API key entry (masked)                  | border-focus: $primary, password: true |
| `scan-progress`        | ProgressBar      | Scanning progress indicator             | color: $accent (#06B6D4)    |
| `scan-log`             | RichLog          | Live scan results (found/pending items) | color: $text, ✓: $success (#6EE7B7) |
| `components-table`     | DataTable        | Summary of detected components          | header-bg: $elevated (#334155) |
| `summary-text`         | Static           | Auth method + config path recap         | color: $muted (#94A3B8)     |
| `step-indicator`       | Static           | Dot-based progress (● ○ ○ ○)           | ●: $primary (#6366F1), ○: $muted (#94A3B8) |
| `btn-back`             | Button           | Go to previous step                     | variant: default            |
| `btn-continue`         | Button           | Proceed to next step                    | variant: primary            |
| `btn-cancel`           | Button           | Abort wizard                            | variant: error              |
| `btn-confirm`          | Button           | Create config and exit                  | variant: success            |

---

## 6. States

### 6.1 Default / Welcome (Step 1)

- Step indicator: ● ○ ○ ○
- Buttons: Continue (enabled, focused), Cancel (enabled)
- No Back button on first step

### 6.2 Auth Selection (Step 2)

- RadioSet defaults to "Auto-detect"
- API Key input hidden unless "API Key" radio selected
- When "API Key" selected: Input appears with focus, placeholder "sk-ant-..."
- Buttons: Back, Continue, Cancel

### 6.3 Auth Error

- Triggered when "Auto-detect" fails or invalid API key is provided
- Error banner appears below RadioSet:
  ```
  ┌─ Error ──────────────────────────────────────────┐
  │ Could not detect Claude subscription.            │
  │ Please select a different auth method.           │
  └──────────────────────────────────────────────────┘
  ```
- Border color: $error (#FCA5A5)
- Continue button disabled until valid auth

### 6.4 Scanning (Step 3)

- ProgressBar animates from 0-100%
- RichLog appends lines as components are found:
  - `✓` prefix in $success (#6EE7B7) for found items
  - `◌` prefix in $accent (#22D3EE) for currently scanning
  - `·` prefix in $muted (#94A3B8) for pending items
- No interactive buttons during scan (only Esc to cancel)
- Auto-advances to Step 4 when complete

### 6.5 No Components Found

- DataTable empty state message replaces table:
  ```
  No harness components detected in this project.

  Expected locations:
    CLAUDE.md, AGENTS.md
    .claude/skills/, .claude/rules/
    .claude/subagents/

  [ Create Sample Components ]  [ Back ]  [ Cancel ]
  ```
- Warning color: $warning (#FCD34D) on message

### 6.6 Success / Summary (Step 4)

- DataTable populated with detected components
- All rows show "✓ Ready" status in $success (#6EE7B7)
- Summary text shows selected auth method and output config path
- Confirm button focused (primary action)

### 6.7 Config Created (Post-Confirmation)

- Wizard replaced with success message:
  ```
  ✓ Configuration created: .harness-test.yml

  Next steps:
    harness-test explore    Browse detected components
    harness-test generate   Generate test plans

  Press Enter to exit or Esc to return to wizard.
  ```
- Success color: $success (#6EE7B7)

---

## 7. Interactions

### Keyboard

| Key           | Context         | Action                                    |
|---------------|-----------------|-------------------------------------------|
| `Tab`         | All steps       | Move focus to next interactive widget      |
| `Shift+Tab`   | All steps       | Move focus to previous interactive widget  |
| `Enter`       | Button focused  | Activate focused button                    |
| `Enter`       | Radio focused   | Select radio option                        |
| `Space`       | Radio focused   | Select radio option                        |
| `Up/Down`     | RadioSet        | Navigate between radio options             |
| `Escape`      | All steps       | Cancel wizard (with confirmation prompt)   |
| `?`           | All steps       | Toggle help overlay                        |
| `Backspace`   | Step 2-4        | Go to previous step (same as Back button)  |
| `Up/Down`     | DataTable       | Navigate table rows                        |
| `Ctrl+C`      | All steps       | Force quit                                 |

### Mouse

| Target          | Action          | Result                              |
|-----------------|-----------------|-------------------------------------|
| Button          | Click           | Activate button action              |
| Radio option    | Click           | Select that auth method             |
| Input field     | Click           | Focus input for text entry          |
| Table row       | Click           | Highlight row (visual only)         |

### Navigation Flow

```
Step 1 (Welcome) ──Continue──> Step 2 (Auth)
                               ──Continue──> Step 3 (Scan)
                               <───Back───
                                             ──auto──> Step 4 (Summary)
                                             <──Back──
                                                        ──Confirm──> Done
```

---

## 8. Terminal Size Adaptation

| Property             | Value                                     |
|----------------------|-------------------------------------------|
| Minimum columns      | 60                                        |
| Minimum rows         | 20                                        |
| Recommended          | 80x24                                     |
| Maximum width used   | 100 (wizard card caps at 70 cols content)  |

### Resize Behavior

| Terminal Width   | Adaptation                                              |
|------------------|---------------------------------------------------------|
| < 60 cols        | Show error: "Terminal too narrow. Minimum: 60 columns." |
| 60-79 cols       | Wizard card fills 90% width, table columns truncated    |
| 80-120 cols      | Wizard card fixed at 60 cols, centered                  |
| > 120 cols       | Same as 80-120, extra horizontal padding                |

| Terminal Height  | Adaptation                                              |
|------------------|---------------------------------------------------------|
| < 20 rows        | Show error: "Terminal too short. Minimum: 20 rows."     |
| 20-24 rows       | Reduce vertical padding, compact step content           |
| 25-40 rows       | Default layout with comfortable spacing                 |
| > 40 rows        | Extra vertical centering of wizard card                 |

### DataTable Column Priority (Step 4)

| Priority | Column   | Min Width | Truncation      |
|----------|----------|-----------|-----------------|
| 1        | Type     | 8         | Never truncated |
| 2        | Status   | 7         | Never truncated |
| 3        | Path     | 20        | Ellipsis right  |

---

## 9. Accessibility

### Focus Order

1. Header (read-only, announced)
2. Step title (read-only, announced)
3. Step content (interactive widgets in DOM order):
   - Step 1: Continue button, Cancel button
   - Step 2: RadioSet options, Input (conditional), Back, Continue, Cancel
   - Step 3: No interactive focus (scanning in progress)
   - Step 4: DataTable, Back, Confirm, Cancel
4. Footer (read-only, announced)

### Screen Reader Announcements

| Event                    | Announcement                                        |
|--------------------------|-----------------------------------------------------|
| Wizard opens             | "Harness Test Init Wizard. Step 1 of 4: Welcome."   |
| Step change              | "Step N of 4: [Step Name]."                          |
| Scan starts              | "Scanning project for harness components."           |
| Component found          | "[Type] found: [path]."                              |
| Scan complete            | "Scan complete. [N] components found."               |
| Auth error               | "Error: [error message]."                            |
| Config created           | "Configuration file created successfully."           |
| No components            | "Warning: No harness components detected."           |

### Keyboard Navigation

- All interactive elements reachable via Tab
- RadioSet navigable with arrow keys
- Escape always available as cancel/back
- No keyboard traps: focus cycles through available widgets
- Visual focus indicator: border changes to $primary (#6366F1)

### Color Independence

- All status indicators use both color AND symbol:
  - Success: green (#6EE7B7) + "✓"
  - Scanning: cyan (#22D3EE) + "◌"
  - Pending: gray (#94A3B8) + "·"
  - Error: red (#FCA5A5) + "✗"
- Step indicator uses filled/empty circles (● / ○), not just color

---

## 10. Content

### Labels and Headings

| ID                 | Text                                                      |
|--------------------|-----------------------------------------------------------|
| `app-title`        | Harness Test                                              |
| `step-counter`     | Step {n}/4                                                |
| `step-1-title`     | Welcome                                                   |
| `step-2-title`     | Authentication                                            |
| `step-3-title`     | Scanning Project                                          |
| `step-4-title`     | Detected Components                                       |

### Body Text

| ID                 | Text                                                                          |
|--------------------|-------------------------------------------------------------------------------|
| `banner-name`      | Harness Test v{version}                                                       |
| `banner-tagline`   | CLI testing tool for Claude Code harness components                           |
| `wizard-intro`     | This wizard will:\n  1. Configure authentication\n  2. Scan your project for harness components\n  3. Generate a test configuration |
| `auth-instruction` | Select authentication method:                                                 |
| `scan-searching`   | Searching for harness components...                                           |

### Radio Options

| ID                 | Text                                         |
|--------------------|----------------------------------------------|
| `auth-auto`        | Auto-detect (Claude subscription)            |
| `auth-api-key`     | API Key                                      |
| `auth-env-var`     | Environment variable (ANTHROPIC_API_KEY)     |

### Input Fields

| ID                 | Placeholder          | Label    | Validation                    |
|--------------------|----------------------|----------|-------------------------------|
| `api-key-input`    | sk-ant-...           | API Key  | Required when selected, min 20 chars, starts with "sk-" |

### Button Labels

| ID                 | Text              | Shortcut     |
|--------------------|--------------------|-------------|
| `btn-continue`     | Continue           | Enter        |
| `btn-back`         | Back               | Backspace    |
| `btn-cancel`       | Cancel             | Esc          |
| `btn-confirm`      | Create Config      | Enter        |
| `btn-sample`       | Create Sample Components | Enter   |

### Table Headers (Step 4)

| Column    | Header Text |
|-----------|-------------|
| Column 1  | Type        |
| Column 2  | Path        |
| Column 3  | Status      |

### Status Messages

| ID                    | Text                                                              |
|-----------------------|-------------------------------------------------------------------|
| `scan-found`          | ✓ {path}  {detail}                                                |
| `scan-active`         | ◌ {path}  scanning...                                             |
| `scan-pending`        | · {path}  pending                                                 |
| `err-auth-detect`     | Could not detect Claude subscription. Please select a different auth method. |
| `err-auth-key`        | Invalid API key format. Key must start with "sk-".                |
| `err-terminal-cols`   | Terminal too narrow. Minimum: 60 columns.                         |
| `err-terminal-rows`   | Terminal too short. Minimum: 20 rows.                             |
| `warn-no-components`  | No harness components detected in this project.                   |
| `success-config`      | Configuration created: {config_path}                              |

### Footer Hints

| Context        | Text                                          |
|----------------|-----------------------------------------------|
| Steps 1,2,4   | Tab navigate  Enter confirm  Esc cancel  ? help |
| Step 3         | Scanning in progress...  Esc cancel            |
| Post-confirm   | Press Enter to exit or Esc to return to wizard. |

### Next Steps (Post-Confirmation)

| Command               | Description                  |
|------------------------|------------------------------|
| `harness-test explore` | Browse detected components   |
| `harness-test generate`| Generate test plans          |
