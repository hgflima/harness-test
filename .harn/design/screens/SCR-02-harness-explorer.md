# SCR-02: Harness Explorer

## 1. Meta

| Field         | Value                                          |
|---------------|------------------------------------------------|
| Command/View  | `harness-test explore`                         |
| Status         | Draft                                          |
| Date           | 2026-04-02                                     |
| Author         | Design System                                  |
| Journey Phase  | Init / Iterate                                 |
| Depends On     | SCR-01 (Init Wizard -- config must exist)      |
| Leads To       | SCR-03 (Test Plan Viewer)                      |

---

## 2. Purpose

The Harness Explorer provides a navigable tree view of all detected harness components in the project. Users can browse components grouped by type (Skills, Rules, Subagents, Config Files), select any component to inspect its content and metadata in a detail pane, and launch test generation for individual components.

**User goal:** Understand what harness components exist in the project, inspect their content, and verify detection accuracy before generating tests.

**Success criteria:** User can locate any harness component, read its contents, and confirm the component inventory is correct.

---

## 3. Wireframe

### Default State -- Component Selected

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test  >  Explorer                                  7 components    │
├─────────────────────────┬────────────────────────────────────────────────────┤
│                         │                                                    │
│  Harness Components     │  .claude/skills/commit.md                          │
│  ─────────────────      │  ──────────────────────────────────                │
│                         │                                                    │
│  ▼ Skills (3)           │  ╭─ Metadata ──────────────────────────────────╮   │
│    ├─ commit.md    ◄    │  │ Type:     Skill                             │   │
│    ├─ review-pr.md      │  │ Path:     .claude/skills/commit.md          │   │
│    └─ deploy.md         │  │ Size:     1.2 KB                            │   │
│  ▼ Rules (2)            │  │ Modified: 2026-03-28 14:30                  │   │
│    ├─ lint.md           │  │ Lines:    42                                │   │
│    └─ style.md          │  ╰─────────────────────────────────────────────╯   │
│  ▼ Subagents (1)        │                                                    │
│    └─ qa-agent/         │  ╭─ Content Preview ───────────────────────────╮   │
│  ▼ Config Files (1)     │  │                                             │   │
│    └─ CLAUDE.md         │  │  # Commit Skill                             │   │
│                         │  │                                             │   │
│                         │  │  Creates conventional commits from staged   │   │
│                         │  │  changes. Analyzes diffs, generates         │   │
│                         │  │  commit messages following the project's    │   │
│                         │  │  commit conventions.                        │   │
│                         │  │                                             │   │
│                         │  │  ## Trigger                                 │   │
│                         │  │  When user asks to commit, create a         │   │
│                         │  │  commit, or save changes...                 │   │
│                         │  │                                             │   │
│                         │  │  ── 42 lines total (showing 1-15) ──       │   │
│                         │  ╰─────────────────────────────────────────────╯   │
│                         │                                                    │
│                         │  [ Generate Tests ]  [ Open in Editor ]            │
│                         │                                                    │
├─────────────────────────┴────────────────────────────────────────────────────┤
│  ↑↓ navigate  Enter expand/collapse  Tab switch pane  g generate  q quit     │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Empty State -- No Components

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test  >  Explorer                                  0 components    │
├─────────────────────────┬────────────────────────────────────────────────────┤
│                         │                                                    │
│  Harness Components     │                                                    │
│  ─────────────────      │         No component selected.                     │
│                         │                                                    │
│  No components found.   │         Select a component from the tree           │
│                         │         on the left to view its details.           │
│  Run harness-test init  │                                                    │
│  to scan your project.  │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
├─────────────────────────┴────────────────────────────────────────────────────┤
│  q quit  ? help                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Loading State

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Harness Test  >  Explorer                                                   │
├─────────────────────────┬────────────────────────────────────────────────────┤
│                         │                                                    │
│  Harness Components     │                                                    │
│  ─────────────────      │                                                    │
│                         │                                                    │
│  Loading components...  │         Loading component details...               │
│  ◌◌◌                    │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
│                         │                                                    │
├─────────────────────────┴────────────────────────────────────────────────────┤
│  Loading...  Esc cancel                                                      │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Layout Structure

```
Screen (80x24 minimum)
├── Header (1 row, full width)
│   ├── Breadcrumb: "Harness Test > Explorer" (left-aligned)
│   └── Component count: "N components" (right-aligned)
├── Body (flexible height, full width, horizontal split)
│   ├── TreePanel (left, 25 cols fixed / 30% width, min 20 cols)
│   │   ├── PanelTitle (Static: "Harness Components")
│   │   └── ComponentTree (Tree widget)
│   │       ├── Skills (group node, collapsible)
│   │       │   └── [leaf nodes: file names]
│   │       ├── Rules (group node, collapsible)
│   │       │   └── [leaf nodes: file names]
│   │       ├── Subagents (group node, collapsible)
│   │       │   └── [leaf nodes: directory names]
│   │       └── Config Files (group node, collapsible)
│   │           └── [leaf nodes: file names]
│   └── DetailPanel (right, remaining width)
│       ├── ComponentTitle (Static: file path)
│       ├── MetadataSection (Collapsible)
│       │   └── MetadataGrid (Static: key-value pairs)
│       ├── ContentPreview (Collapsible)
│       │   └── PreviewText (Static: file contents, scrollable)
│       └── ActionBar (Horizontal: Generate Tests, Open in Editor)
└── Footer (1 row, full width)
    └── Contextual keybinding hints
```

**Textual CSS sketch:**

```css
TreePanel {
    width: 25;
    min-width: 20;
    dock: left;
    border-right: solid $border;
    background: $background;
    padding: 1 1;
}

DetailPanel {
    width: 1fr;
    background: $surface;
    padding: 1 2;
    overflow-y: auto;
}

MetadataSection {
    border: round $border;
    margin: 1 0;
    padding: 0 1;
}

ContentPreview {
    border: round $border;
    margin: 1 0;
    padding: 0 1;
    max-height: 50%;
    overflow-y: auto;
}

ActionBar {
    dock: bottom;
    height: 3;
    align: left middle;
    padding: 0 1;
}
```

---

## 5. Components

| Widget ID              | Textual Widget   | Purpose                                       | Design Token                   |
|------------------------|------------------|-----------------------------------------------|--------------------------------|
| `header`               | Header           | Breadcrumb navigation + component count        | bg: $surface (#1E293B)         |
| `footer`               | Footer           | Contextual keyboard shortcut hints             | bg: $surface (#1E293B)         |
| `tree-panel`           | Container        | Left panel housing the tree                    | bg: $background (#0F172A), border-right: $border (#334155) |
| `panel-title`          | Static           | "Harness Components" heading                   | color: $text (#F8FAFC), bold   |
| `component-tree`       | Tree             | Hierarchical component browser                 | highlight: $primary (#6366F1), guide: $border (#334155) |
| `detail-panel`         | Container        | Right panel for component details              | bg: $surface (#1E293B)         |
| `component-title`      | Static           | Selected component file path                   | color: $text (#F8FAFC), bold, size: large |
| `metadata-section`     | Collapsible      | Expandable metadata card                       | border: $border (#334155), title-color: $muted (#94A3B8) |
| `metadata-grid`        | Static           | Key-value metadata pairs                       | label: $muted (#94A3B8), value: $text (#F8FAFC) |
| `content-preview`      | Collapsible      | Expandable content preview card                | border: $border (#334155)      |
| `preview-text`         | Static           | Raw file content (syntax highlighted if possible) | color: $text (#F8FAFC), font: JetBrains Mono |
| `preview-scroll-hint`  | Static           | Line count and visible range                   | color: $muted (#94A3B8), center |
| `btn-generate`         | Button           | Launch test generation for component           | variant: primary               |
| `btn-open-editor`      | Button           | Open file in system $EDITOR                    | variant: default               |
| `empty-tree-msg`       | Static           | Message when no components found               | color: $muted (#94A3B8)        |
| `empty-detail-msg`     | Static           | Message when no component selected             | color: $muted (#94A3B8), center |
| `loading-indicator`    | Static           | Animated dots during load                      | color: $accent (#06B6D4)       |
| `selection-marker`     | (Tree highlight) | Triangle marker on selected tree node          | color: $primary (#6366F1)      |

---

## 6. States

### 6.1 Loading

- Tree panel shows "Loading components..." with animated dots (`◌◌◌`)
- Detail panel shows "Loading component details..."
- Footer: "Loading... Esc cancel"
- Duration: typically < 500ms for local file reads

### 6.2 Default (Components Loaded, None Selected)

- Tree populated with grouped components, all groups expanded by default
- Detail panel shows placeholder: "No component selected. Select a component from the tree on the left to view its details."
- First tree node receives focus
- Footer shows full keybinding hints

### 6.3 Component Selected

- Selected tree node highlighted with $primary (#6366F1) background
- Arrow marker (◄) appears beside selected node
- Detail panel populated:
  - Component title: full relative path
  - Metadata section: Type, Path, Size, Modified date, Line count
  - Content preview: first 15-30 lines of file (depending on terminal height)
  - Scroll hint at bottom: "-- N lines total (showing 1-M) --"
  - Action buttons visible
- Footer shows full keybinding hints including `g generate`

### 6.4 Component Preview Scrolled

- Content preview text scrolls vertically within its container
- Scroll hint updates: "-- N lines total (showing X-Y) --"
- No horizontal scrolling; long lines wrapped

### 6.5 Empty (No Components)

- Tree panel shows:
  ```
  No components found.

  Run harness-test init
  to scan your project.
  ```
- Detail panel shows empty state message
- Action buttons hidden
- Footer: "q quit  ? help"

### 6.6 Tree Group Collapsed

- Group node shows `▶` instead of `▼`
- Children hidden
- Component count still visible: e.g., `▶ Skills (3)`
- Detail panel unchanged (stays on last selected component)

### 6.7 Tree Group Expanded

- Group node shows `▼`
- All child nodes visible
- Default state on screen load

### 6.8 Subagent Directory Selected

- Special detail view for directories (subagent type):
  - Shows directory listing instead of file content
  - Metadata includes file count, total size
  - Content preview shows directory tree:
    ```
    qa-agent/
    ├── agent.md
    ├── tools/
    │   ├── lint.py
    │   └── test.py
    └── config.yml
    ```

---

## 7. Interactions

### Keyboard

| Key           | Context             | Action                                          |
|---------------|---------------------|--------------------------------------------------|
| `Up` / `k`    | Tree focused        | Move selection up in tree                        |
| `Down` / `j`  | Tree focused        | Move selection down in tree                      |
| `Enter`       | Tree group node     | Toggle expand/collapse group                     |
| `Enter`       | Tree leaf node      | Select component, populate detail panel          |
| `Space`       | Tree node           | Toggle expand (group) or select (leaf)           |
| `Tab`         | Any                 | Switch focus between tree and detail panel       |
| `Shift+Tab`   | Any                 | Switch focus in reverse direction                |
| `g`           | Component selected  | Generate tests for selected component            |
| `e`           | Component selected  | Open component in $EDITOR                        |
| `r`           | Any                 | Refresh / rescan components                      |
| `f` / `/`     | Any                 | Open search/filter input                         |
| `Escape`      | Search active       | Close search, clear filter                       |
| `Escape`      | Normal              | Quit explorer (same as q)                        |
| `q`           | Any                 | Quit explorer                                    |
| `?`           | Any                 | Toggle help overlay                              |
| `Ctrl+C`      | Any                 | Force quit                                       |
| `Page Up`     | Detail panel        | Scroll content preview up                        |
| `Page Down`   | Detail panel        | Scroll content preview down                      |
| `Home`        | Detail panel        | Scroll to top of content preview                 |
| `End`         | Detail panel        | Scroll to bottom of content preview              |
| `1`           | Tree focused        | Jump to Skills group                             |
| `2`           | Tree focused        | Jump to Rules group                              |
| `3`           | Tree focused        | Jump to Subagents group                          |
| `4`           | Tree focused        | Jump to Config Files group                       |

### Mouse

| Target            | Action          | Result                                       |
|-------------------|-----------------|----------------------------------------------|
| Tree node         | Click           | Select component, show in detail panel       |
| Tree group        | Click           | Toggle expand/collapse                       |
| Tree group icon   | Click           | Toggle expand/collapse                       |
| Detail scroll     | Scroll wheel    | Scroll content preview                       |
| Generate button   | Click           | Navigate to test generation (SCR-03)         |
| Open Editor btn   | Click           | Launch $EDITOR with component file           |
| Panel divider     | Drag (future)   | Resize panels (stretch goal)                 |

### Search/Filter Flow

```
Press / or f  →  Filter input appears at top of tree panel
                 ┌──────────────────────┐
                 │ Filter: ●            │
                 └──────────────────────┘
                 Tree nodes filtered to match query (fuzzy)
Press Escape  →  Filter cleared, full tree restored
Press Enter   →  Select first matching node, close filter
```

---

## 8. Terminal Size Adaptation

| Property             | Value                                       |
|----------------------|---------------------------------------------|
| Minimum columns      | 60                                          |
| Minimum rows         | 16                                          |
| Recommended          | 100x30                                      |
| Maximum width used   | Unbounded (panels stretch)                  |

### Resize Behavior -- Horizontal

| Terminal Width   | Adaptation                                                |
|------------------|-----------------------------------------------------------|
| < 60 cols        | Show error: "Terminal too narrow. Minimum: 60 columns."   |
| 60-79 cols       | Tree panel: 20 cols. Detail panel: remaining. Content preview truncated. Metadata section collapsed by default. |
| 80-99 cols       | Tree panel: 25 cols. Detail panel: remaining. Full layout. |
| 100-140 cols     | Tree panel: 30 cols. Detail panel: remaining. Comfortable spacing. |
| > 140 cols       | Tree panel: 35 cols max. Detail panel fills rest. Extra padding in metadata grid. |

### Resize Behavior -- Vertical

| Terminal Height  | Adaptation                                                |
|------------------|-----------------------------------------------------------|
| < 16 rows        | Show error: "Terminal too short. Minimum: 16 rows."       |
| 16-20 rows       | Content preview limited to 5 lines. Metadata collapsed.   |
| 21-30 rows       | Content preview: 10-15 lines. Metadata expanded.          |
| 31-50 rows       | Content preview: 20-30 lines. Generous spacing.           |
| > 50 rows        | Content preview: up to 40 lines. All sections expanded.   |

### Tree Node Truncation

| Available Width | Behavior                                   |
|----------------|--------------------------------------------|
| < 15 chars      | Show file name only, no extension          |
| 15-25 chars     | Show file name with extension              |
| > 25 chars      | Show relative path from project root       |

---

## 9. Accessibility

### Focus Order

1. Header (read-only, announced)
2. Tree panel:
   a. Panel title (read-only)
   b. Filter input (when active)
   c. Tree nodes (navigable with Up/Down)
3. Detail panel:
   a. Component title (read-only)
   b. Metadata section (collapsible, read-only)
   c. Content preview (scrollable, read-only)
   d. Generate Tests button
   e. Open in Editor button
4. Footer (read-only, announced)

### Screen Reader Announcements

| Event                     | Announcement                                              |
|---------------------------|-----------------------------------------------------------|
| Screen opens              | "Harness Explorer. {N} components found."                 |
| Component selected        | "{Type}: {name}. {size}. {line_count} lines."             |
| Group expanded            | "{Group name} expanded. {N} items."                       |
| Group collapsed           | "{Group name} collapsed."                                 |
| Filter activated          | "Filter components. Type to search."                      |
| Filter results            | "{N} matching components."                                |
| Filter cleared            | "Filter cleared. Showing all {N} components."             |
| Empty state               | "No harness components found. Run harness-test init."     |
| Loading                   | "Loading components."                                     |
| Content scrolled          | "Showing lines {X} to {Y} of {N}."                       |

### Keyboard Navigation

- Tree widget fully keyboard-navigable (Up/Down, Enter, Space)
- Tab cycles between tree panel and detail panel
- All buttons reachable via Tab within detail panel
- Vim-style navigation (j/k) supported as alternative to arrow keys
- Number keys (1-4) for quick jumps to component groups
- Focus indicator: solid $primary (#6366F1) border on focused widget

### Color Independence

- Tree structure uses Unicode box-drawing characters, not color alone
- Selected node uses both highlight color AND arrow marker (◄)
- Group expand/collapse uses `▼` / `▶` symbols
- Component types identifiable by group heading text, not icon color
- All interactive elements have visible focus borders

---

## 10. Content

### Labels and Headings

| ID                     | Text                                        |
|------------------------|---------------------------------------------|
| `breadcrumb`           | Harness Test > Explorer                     |
| `component-count`      | {n} components                              |
| `panel-title`          | Harness Components                          |
| `metadata-heading`     | Metadata                                    |
| `content-heading`      | Content Preview                             |

### Tree Group Labels

| ID                     | Text                                        |
|------------------------|---------------------------------------------|
| `group-skills`         | Skills ({n})                                |
| `group-rules`          | Rules ({n})                                 |
| `group-subagents`      | Subagents ({n})                             |
| `group-config`         | Config Files ({n})                          |

### Metadata Fields

| Field       | Label     | Example Value                    |
|-------------|-----------|----------------------------------|
| `type`      | Type      | Skill / Rule / Subagent / Config |
| `path`      | Path      | .claude/skills/commit.md         |
| `size`      | Size      | 1.2 KB                          |
| `modified`  | Modified  | 2026-03-28 14:30                 |
| `lines`     | Lines     | 42                               |

### Button Labels

| ID                 | Text              | Shortcut |
|--------------------|-------------------|----------|
| `btn-generate`     | Generate Tests    | g        |
| `btn-open-editor`  | Open in Editor    | e        |

### Status Messages

| ID                     | Text                                                           |
|------------------------|----------------------------------------------------------------|
| `loading-tree`         | Loading components...                                          |
| `loading-detail`       | Loading component details...                                   |
| `empty-tree`           | No components found.\n\nRun harness-test init\nto scan your project. |
| `empty-detail`         | No component selected.\n\nSelect a component from the tree\non the left to view its details. |
| `scroll-hint`          | -- {total} lines total (showing {from}-{to}) --                |
| `err-terminal-cols`    | Terminal too narrow. Minimum: 60 columns.                      |
| `err-terminal-rows`    | Terminal too short. Minimum: 16 rows.                          |
| `filter-placeholder`   | Filter: _                                                      |
| `filter-results`       | {n} matches                                                    |
| `filter-no-results`    | No matches for "{query}"                                       |

### Footer Hints

| Context               | Text                                                            |
|-----------------------|-----------------------------------------------------------------|
| Default               | Up/Down navigate  Enter expand/collapse  Tab switch pane  g generate  q quit |
| Component selected    | Up/Down navigate  Enter select  Tab switch pane  g generate  e editor  q quit |
| Filter active         | Type to filter  Enter select first  Esc clear filter            |
| Loading               | Loading...  Esc cancel                                          |
| Empty                 | q quit  ? help                                                  |

### Help Overlay Content

| Key          | Description                             |
|--------------|-----------------------------------------|
| `Up/Down`    | Navigate tree                           |
| `j/k`        | Navigate tree (vim)                     |
| `Enter`      | Expand/collapse or select               |
| `Tab`        | Switch between panels                   |
| `g`          | Generate tests for selected component   |
| `e`          | Open in external editor                 |
| `r`          | Refresh component list                  |
| `/ or f`     | Filter components                       |
| `1-4`        | Jump to component group                 |
| `q / Esc`    | Quit explorer                           |
| `?`          | Toggle this help                        |
