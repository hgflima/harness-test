# Product Brief — MVP: Harness Test

> **Type:** MVP
> **Date:** 2026-04-02
> **Version:** 1.0
> **Status:** Draft

---

## Problem

Testing Claude Code harness components (skills, rules, subagents, CLAUDE.md / AGENTS.md) is hard. There is no mechanism today that definitively simplifies this problem. Product builders spend excessive time manually verifying whether their harness configurations behave as expected, with no structured feedback loop.

**Evidence:** No existing tool addresses harness testing in a deterministic, programmatic way.

---

## Target User

**Who:** Product Builders — people creating and maintaining Claude Code harness configurations (skills, rules, subagents).

**Usage context:** During development and iteration of harness components, when they need confidence that their configurations work correctly before shipping.

---

## Proposed Solution

A testing tool for Claude Code harness that lets product builders write test plans, execute harness components programmatically, and get structured reports on coverage, cost, and performance.

---

## Must-Haves

1. **Auth flexibility** — Support Claude Code subscription (Pro / Max) or API Key to write test plans
2. **Deterministic execution** — Run skills, subagents programmatically with minimal AI dependency, maximizing performance and reproducibility
3. **Reporting** — Test coverage, tokens spent, performance metrics, and overall harness health

### Out of scope (for now)
- [To be defined]

---

## Success Metrics

| Metric | Baseline | Target | Timeframe |
|--------|----------|--------|-----------|
| GitHub stars | 0 | [To be defined] | 30 days after launch |

---

## Constraints

- **Deadline:** 2026-04-02 (today)
- **Team:** Solo (solopreneur)
- **Technical:** Nothing exists yet — greenfield

---

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|:---:|:---:|------------|
| Not finding a simple enough solution to test harness components | High | Critical | The core value proposition depends on simplicity — if the testing experience isn't dramatically simpler than manual testing, the tool has no reason to exist |

---

## Stakeholders

| Role | Name | Responsibility |
|------|------|----------------|
| Owner | Henrique Lima | Everything |

---

## Next Steps

- [ ] Define target for GitHub stars metric
- [ ] Define out-of-scope items explicitly
- [ ] Start technical spike on deterministic execution approach
