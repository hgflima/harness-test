# UI Decisions

## DEC-001: Style Direction — Precision Dark
**Date:** 2026-04-02
**Decision:** Precision Dark preset — high-contrast dark theme with indigo primary
**Rationale:** Best fit for a developer-focused CLI testing tool. Aligns with Textual TUI inspiration and dark mode requirement. Indigo provides clear visual hierarchy without being aggressive.

## DEC-002: Primary Color — Indigo (#6366F1)
**Date:** 2026-04-02
**Decision:** Indigo 500 as primary, with full 50-950 scale
**Rationale:** Professional, focused, works well on dark backgrounds. Good contrast ratios for accessibility.

## DEC-003: Typography — JetBrains Mono
**Date:** 2026-04-02
**Decision:** JetBrains Mono as primary font, monospace fallback
**Rationale:** Terminal-native monospace font. Excellent readability, ligature support, designed for code.

## DEC-004: Density — Compact (14px base)
**Date:** 2026-04-02
**Decision:** Compact spacing with 14px base font size
**Rationale:** Matches terminal convention. Maximizes information density for test results and metrics.

## DEC-005: Effects — Flat (borders only)
**Date:** 2026-04-02
**Decision:** No shadows. Border-based elevation hierarchy.
**Rationale:** Terminal environment doesn't support shadows. Textual uses border styles for visual hierarchy.

## DEC-006: Semantic Test Colors
**Date:** 2026-04-02
**Decision:** Pass=Emerald, Fail=Red, Skip=Amber, Running=Cyan
**Rationale:** Industry-standard test status colors. High contrast on dark backgrounds using 300-level tints.
