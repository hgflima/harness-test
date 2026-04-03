# Logo Specification

Last updated: 2026-04-03

## Brand Identity

**Name:** Harness Test
**Tagline:** Test your harness.
**Description:** CLI testing tool for Claude Code harness components (skills, rules, subagents).

## Style Direction

**Logo Type:** ASCII Art — block letters (figlet-style) + animated terminal prompt
**Style:** Monospace block characters, engineering aesthetic, terminal-native
**Mood:** Professional, technical, confident

**Do:**
- Use Unicode box-drawing and block characters
- Keep it monospace-compatible (works in any terminal)
- Support animation in Textual TUI
- Include terminal prompt metaphor (>_)

**Don't:**
- Gradients, shadows, or web-only effects
- Non-monospace fonts
- Overly decorative or playful elements
- Clip at 80 columns

## Colors (Terminal)

**Primary text:** `#6366F1` (Indigo) — HARNESS block letters
**Accent:** `#06B6D4` (Cyan) — `>_` prompt symbol
**Success:** `#6EE7B7` (Emerald) — checkmarks in results line
**Results text:** `#F8FAFC` (Slate 50) — command and results text
**Muted:** `#94A3B8` (Slate 400) — version number, secondary info

**Background:** Terminal default (dark)

---

## Logo Variants

### Variant 1: Full (Primary — with animation)

**Static final state:**

```
 ██╗  ██╗ █████╗ ██████╗ ███╗  ██╗███████╗███████╗███████╗
 ██║  ██║██╔══██╗██╔══██╗████╗ ██║██╔════╝██╔════╝██╔════╝
 ███████║███████║██████╔╝██╔██╗██║█████╗  ███████╗███████╗
 ██╔══██║██╔══██║██╔══██╗██║╚████║██╔══╝  ╚════██║╚════██║
 ██║  ██║██║  ██║██║  ██║██║ ╚███║███████╗███████║███████║
 ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚══╝╚══════╝╚══════╝╚══════╝
 >_ harness-test run
 ✓ 4 skills  ✓ 2 rules  ✓ 1 subagent  ALL PASS
```

**Dimensions:** 58 cols x 8 rows
**Fits in:** 60+ col terminals

### Variant 2: Compact (README, small terminals)

```
 ██╗  ██╗ █████╗ ██████╗ ███╗  ██╗███████╗███████╗███████╗
 ███████║███████║██████╔╝██╔██╗██║█████╗  ███████╗███████╗
 ██╔══██║██╔══██║██╔══██╗██║╚████║██╔══╝  ╚════██║╚════██║
 ██║  ██║██║  ██║██║  ██║██║ ╚███║███████╗███████║███████║
 ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚══╝╚══════╝╚══════╝╚══════╝
 >_ harness-test run ·················· ✓ ALL PASS
```

**Dimensions:** 58 cols x 6 rows

### Variant 3: Minimal (inline, --help output)

```
 >_ HARNESS TEST  v0.1.0
    Test your harness.
```

**Dimensions:** 26 cols x 2 rows

### Variant 4: Badge/Icon (npm, GitHub avatar)

```
┌────┐
│ >_ │
│ HT │
└────┘
```

**Dimensions:** 6 cols x 4 rows

---

## Animation Specification

### Sequence (Textual TUI)

The animation plays once on app startup (first run or `harness-test` without subcommand).

**Total duration:** ~3.5 seconds

| Frame | Time | Content | Notes |
|-------|------|---------|-------|
| 0 | 0.0s | (empty) | Screen clear |
| 1 | 0.1s | Block letters appear line by line | 6 lines, 50ms each = 300ms fade-in |
| 2 | 0.4s | `>_█` | Cursor blinks (300ms on/off) |
| 3 | 0.7s | `>_█` → `>_ h█` | Start typing |
| 4 | 0.7-1.5s | `>_ h█` → `>_ harness-test run█` | Type at 50ms per char (19 chars = 950ms) |
| 5 | 1.5s | `>_ harness-test run` | Cursor disappears, command "executes" |
| 6 | 1.7s | `✓ 4 skills` | First result appears |
| 7 | 1.9s | `✓ 4 skills  ✓ 2 rules` | Second result |
| 8 | 2.1s | `✓ 4 skills  ✓ 2 rules  ✓ 1 subagent` | Third result |
| 9 | 2.5s | `✓ 4 skills  ✓ 2 rules  ✓ 1 subagent  ALL PASS` | Final state, ALL PASS flashes once |
| 10 | 3.5s | Hold final state | Animation complete |

### Color Sequence

| Element | Color | Token |
|---------|-------|-------|
| Block letters (HARNESS) | Indigo `#6366F1` | `color.primary.500` |
| `>_` prompt | Cyan `#06B6D4` | `color.accent.500` |
| Cursor `█` | Cyan `#22D3EE` | `color.accent.400` |
| Typed command text | White `#F8FAFC` | `color.text.default` |
| `✓` checkmarks | Emerald `#6EE7B7` | `color.success.text` |
| Result counts | White `#F8FAFC` | `color.text.default` |
| `ALL PASS` | Emerald `#6EE7B7` (bold) | `color.success.text` |

### Skip Animation

- **Any keypress** during animation → jump to final static state
- **`--no-banner`** flag → skip entirely
- **Subsequent runs** → show static variant (no re-animation)
- **CI/non-interactive** → skip automatically (detect `$CI` or no TTY)

---

## Textual Implementation Hint

```python
from textual.app import ComposeResult
from textual.widgets import Static
from textual.timer import Timer

LOGO_LINES = [
    " ██╗  ██╗ █████╗ ██████╗ ███╗  ██╗███████╗███████╗███████╗",
    " ██║  ██║██╔══██╗██╔══██╗████╗ ██║██╔════╝██╔════╝██╔════╝",
    " ███████║███████║██████╔╝██╔██╗██║█████╗  ███████╗███████╗",
    " ██╔══██║██╔══██║██╔══██╗██║╚████║██╔══╝  ╚════██║╚════██║",
    " ██║  ██║██║  ██║██║  ██║██║ ╚███║███████╗███████║███████║",
    " ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚══╝╚══════╝╚══════╝╚══════╝",
]

COMMAND = "harness-test run"

RESULTS = [
    ("✓", "4 skills"),
    ("✓", "2 rules"),
    ("✓", "1 subagent"),
]

class LogoBanner(Static):
    """Animated ASCII logo banner for Harness Test."""

    def on_mount(self) -> None:
        self.animate_logo()

    def animate_logo(self) -> None:
        # Phase 1: Reveal block letters line by line
        # Phase 2: Type command with blinking cursor
        # Phase 3: Show results one by one
        # Phase 4: Flash ALL PASS
        ...

    def on_key(self) -> None:
        # Skip to final state on any keypress
        self.show_static()
```

### CSS

```css
LogoBanner {
    width: 100%;
    height: auto;
    padding: 1 2;
    background: $background;
}

.logo-text {
    color: $primary;
}

.logo-prompt {
    color: $accent;
}

.logo-cursor {
    color: $accent;
}

.logo-command {
    color: $text;
}

.logo-check {
    color: $success;
}

.logo-result {
    color: $text;
}

.logo-pass {
    color: $success;
    text-style: bold;
}
```

---

## Usage Guidelines

### Where to Use Each Variant

| Context | Variant | Animated |
|---------|---------|----------|
| First run / main screen | Full (Variant 1) | Yes |
| `--help` output | Minimal (Variant 3) | No |
| README.md header | Full (Variant 1) static | No |
| npm / PyPI page | Full (Variant 1) static | No |
| GitHub avatar / social | Badge (Variant 4) | No |
| Error screens | Minimal (Variant 3) | No |
| Small terminals (<60 cols) | Minimal (Variant 3) | No |

### GitHub README Rendering

For README.md, wrap in a code block with no language tag for monospace rendering:

````markdown
```
 ██╗  ██╗ █████╗ ██████╗ ███╗  ██╗███████╗███████╗███████╗
 ██║  ██║██╔══██╗██╔══██╗████╗ ██║██╔════╝██╔════╝██╔════╝
 ███████║███████║██████╔╝██╔██╗██║█████╗  ███████╗███████╗
 ██╔══██║██╔══██║██╔══██╗██║╚████║██╔══╝  ╚════██║╚════██║
 ██║  ██║██║  ██║██║  ██║██║ ╚███║███████╗███████║███████║
 ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚══╝╚══════╝╚══════╝╚══════╝
 >_ harness-test run
 ✓ 4 skills  ✓ 2 rules  ✓ 1 subagent  ALL PASS
```
````

---

## Favicon / Web Presence

For web presence (docs site, GitHub), generate a simple icon from the badge variant:

**Prompt for AI image generator (if needed for web favicon):**

> A minimal square app icon. Dark background (#0F172A). Two characters ">_" in cyan (#06B6D4) monospace font, centered. Below them, "HT" in indigo (#6366F1) bold monospace. Clean, flat, no shadows. Developer tool aesthetic. 512x512px.

**Favicon sizes needed:**

| Size | Use |
|------|-----|
| 16x16 | Browser tab |
| 32x32 | Browser tab (retina) |
| 180x180 | Apple touch icon |
| 192x192 | Android chrome |
| 512x512 | Android splash / OG image |
