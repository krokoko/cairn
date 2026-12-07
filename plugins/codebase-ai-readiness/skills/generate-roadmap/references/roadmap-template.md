# Readiness Roadmap Template

Write `readiness-roadmap.md` at the codebase root using this structure. `## Critical path` and
`## High-impact improvements` are required; include the other sections when their condition holds.
Text in [brackets] is an instruction: replace it or drop the section. Record in the Details cell what
an action depends on and the `VD-n` ID of the verification debt row it closes, when the report cites
one. `**Score needed**` is the lower bound of the target level's band
(`level-transitions.md`). For a maintenance roadmap (current level L5, or target at or below the
current level) keep both required headings, write `**Target level**: LX (maintain)` and list under
Critical path the actions that keep each cap and prerequisite satisfied, or one row stating none.

```markdown
# AI Readiness Roadmap

**Source report**: [path; last committed at <commit> on <date>, or "not committed"; changed since: "nothing the report scored", or the areas that changed]

**Current level**: LX | **Target level**: LY | **Current score**: XX/100 | **Score needed**: YY/100

## Critical path (must-do for next level)

| # | Action | Category | Effort | Impact | Details |
|---|--------|----------|--------|--------|---------|
| 1 | ... | ... | ... | ... | ... |

## L2 → L3 hinge

[Include when current level ≤ L2 and target level ≥ L3. Split the codebase critical path from the
repo enablers, per `references/l2-to-l3-hinge.md`.]

**Codebase critical path:** ...
**Repo enablers:** ...

## Session infrastructure (dual track)

[Include when compound engineering readiness or progressive context disclosure is below the floor
for the target level, or workflow artifacts are absent. Pair one Track A action (durable surfaces /
CI) with one Track B action (workflow artifacts or packaged skill) per row.]

| # | Track A (durable surfaces) | Track B (workflow artifacts / skills) | Effort | Impact |
|---|----------------------------|---------------------------------------|--------|--------|
| 1 | ... | ... | ... | ... |

## Collaboration effectiveness

[Include when the report lacks collaboration metrics or marks them "not measured".]

| # | Action | Effort | Impact | Details |
|---|--------|--------|--------|---------|
| 1 | ... | ... | ... | ... |

## High-impact improvements

| # | Action | Category | Effort | Impact | Details |
|---|--------|----------|--------|--------|---------|
| 1 | ... | ... | ... | ... | ... |

## Nice-to-have

| # | Action | Category | Effort | Impact | Details |
|---|--------|----------|--------|--------|---------|
| 1 | ... | ... | ... | ... | ... |
```
