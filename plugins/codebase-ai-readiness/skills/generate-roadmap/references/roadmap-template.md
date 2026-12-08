# Readiness Roadmap Template

Write `readiness-roadmap.md` at the codebase root using this structure. `## Critical path` and
`## High-impact improvements` are required; include the other sections when their condition holds.
Text in [brackets] is an instruction: replace it or drop the section. Record in the Details cell what
an action depends on, the minimum requirement, cap or prerequisite it closes, and the `VD-n` ID of
the verification debt row it closes, when the report cites one. `**Score needed**` is the lower
bound of the target level's band (`level-transitions.md`). For a maintenance roadmap (current level
L5, or target at or below the current level) keep both required headings, write
`**Target level**: LX (maintain)` and list under Critical path the actions that keep each cap and
prerequisite satisfied and those that close a minimum requirement the report lists up to that
level, or one row stating none.

Prefix an Action with **[auto]** when an agent can do it from the repository alone and a check
shows that it works: commit a lockfile and install from it in CI, add the linter the project
already configures to CI, add a pre-commit configuration for the tools the project already runs.
An action whose content needs a decision (instruction file, `.env.example`, ADR, PR and issue
templates) is not `[auto]`: a skeleton closes no gap. Neither is one that edits source code,
tests or documentation (turning on strict type checking does: its fixes are source edits), adds a
linter, scanner or test tool the project does not use yet, or changes what agents are allowed to
do; an action of which only a part qualifies gets no label. `[auto]` says who can do the work. It
does not change the order, and it stays in the roadmap.

Fill the **Source report** line from git, from the codebase root, with `<report>` the report's path.
`git log -1 --format='%h %cs%d' --name-only --full-diff -- <report> | awk 'NR<=30; END {print NR " lines in total"}'`
prints the commit and day the report was last committed and the files committed with it (the first 30 lines, then the total: above 30 the list of files is cut): the report may be older than they
are, so name the scored ones on the line. `grafted` after the day marks the edge of a shallow clone:
the report may be older, so write "not inspectable (shallow clone)". `git diff --name-only <commit> -- .`
and `git ls-files -o --exclude-standard` list what changed since, new files included. When git holds
no commit of the report, or that diff lists the report itself (it was rewritten since), go by file
time instead: `git ls-files -z -co --exclude-standard | tr '\0' '\n' | while IFS= read -r f; do if [ "$f" -nt <report> ]; then printf '%s\n' "$f"; fi; done`
lists the files written after it. Where the codebase is not a git repository,
`find . -newer <report> -type f` lists them. Where the report names paths outside the codebase
root (they begin with `../`), add each to the diff and to the two `git ls-files` listings
(`-- . <path>` in the diff, `. <path>` in the listings): the report scored them too.

```markdown
# AI Readiness Roadmap

**Source report**: [path; "last committed at <commit> on <date>", with the scored files committed with it and "rewritten since" where they apply; "not committed" (commit a report by itself so that it can be dated); or "not inspectable (shallow clone)". Then, changed since: "nothing the report scored" (never on a shallow clone), or the areas that changed]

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
