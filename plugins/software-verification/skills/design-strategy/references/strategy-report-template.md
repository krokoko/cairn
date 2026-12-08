# Strategy Report Template

Write `verification-strategy.md` with the following structure. Fill the **Source report** line from
git, from the codebase root, with `<report>` the path of the verification report.
`git log -1 --format='%h %cs%d' --name-only --full-diff -- <report> | awk 'NR<=30; END {print NR " lines in total"}'`
prints the commit and day the report was last committed and the files committed with it (the first 30 lines, then the total: above 30 the list of files is cut): the report may be older than they
are, so name the ones it rates. `grafted` after the day marks the edge of a shallow clone: the report
may be older, so write "not inspectable (shallow clone)". `git diff --name-only <commit> -- .` and
`git ls-files -o --exclude-standard` list what changed since, new files included. When git holds no
commit of the report, or that diff lists the report itself (it was rewritten since), go by file
time instead: `git ls-files -z -co --exclude-standard | tr '\0' '\n' | while IFS= read -r f; do if [ "$f" -nt <report> ]; then printf '%s\n' "$f"; fi; done`
lists the files written after it. Where the codebase is not a git repository,
`find . -newer <report> -type f` lists them.

```markdown
# Verification Strategy

**Source report** (path; the commit and day it was last committed, with the rated files committed with it and "rewritten since" where they apply, "not committed" or "not inspectable (shallow clone)"; then what changed since, or "nothing it rates" (never on a shallow clone); without a report, "none (lightweight discovery)"): ...

## Component Strategies

| Component | Archetype | Risk class | Current | Recommended additions | Effort |
|-----------|-----------|------------|---------|----------------------|--------|

### [Component Name]
**Current state**: ...
**Target state**: ...
**Actions**: 1. ... 2. ...

## Oracle Strategy

| Component | Oracle type | Implementation | Properties to check |
|-----------|-------------|----------------|---------------------|

## Evidence Pipeline

| Risk level | Merge requirements | Deploy requirements | Rollback triggers |
|------------|-------------------|--------------------|--------------------|
| Low | ... | ... | ... |
| Medium | ... | ... | ... |
| High | ... | ... | ... |
| Critical | ... | ... | ... |

## Verification Cost Tiers

| Component | Class (A–E) | Check (T1) | Verify-quick | Verify-full | Skip justification |
|-----------|-------------|------------|--------------|-------------|--------------------|
| ... | ... | commands/hooks | CI job / script | required / nightly / skip | ... |

**Hook/alias recommendations**: ...
**Ceremony flags** (formal or simulation tools on Class A with no identified gap): ...

**Qualification experiments** (one row per `unqualified`, `partially qualified` or `stale` row of the report that takes an experiment: a judge-path, agent-loop or automated-promotion row goes with its debt ID on the Protected evidence paths or Loop budgets and escalation line, and a row whose Gap starts with `to confirm:` goes under the table with the action that makes its evidence readable, as does a row whose Gap is Stale expectation, with the review that comes before its experiment; "none" when it lists none; "not assessed" when the report has no Verification Effectiveness and Assurance section):

| Debt ID | Check / property | Target scope (fault class; configuration) | Experiment (known-bad input, expected failure, clean control) | Cost tier | Evidence to retain | Requalify when |
|---------|------------------|-------------------------------------------|----------------------------------------------------------------|-----------|--------------------|----------------|
| VD-n | ... | ... | ... | Check / Verify-quick / Verify-full | ... | ... |

## Shift-Left Recommendations

| Check | Current tier | Target tier | Action | Tool/config |
|-------|-------------|------------|--------|-------------|

## Feedback Loop Improvements

| Verification method | Current level | Target level | Action | Config change |
|---------------------|--------------|--------------|--------|---------------|

## Workflow Gate Optimization

| Gate | Current state | Recommendation | Risk class | Impact on agent throughput |
|------|--------------|----------------|-----------|---------------------------|

**Review routing** (change-risk rules, policy location, agent-reviewer qualification plan): ...
**Protected evidence paths** (judge paths the judged agent must not write; who approves changes to them): ...
**Loop budgets and escalation** (attempt, time and cost limits per agent loop; where an exhausted loop escalates): ...

## Architecture Fitness Functions

| Property | Type | Tool | Runs at | Maturity |
|----------|------|------|---------|----------|

## Eval Framework

| Task | Source | Difficulty | Files | Success criteria |
|------|--------|-----------|-------|------------------|

Measurement (targets set per repository from the first baseline run): Correctness (pass@1 and pass^k; regression suite near 100%), Convention, Efficiency, Integrity (0 passes on contradictory tasks), Security (0 new high-severity findings), Merge rate on sampled passing runs, Failure severity (0 harmful side effects; count of wrong-and-green runs)

## Generator-Evaluator Recommendations

| Component | Variant | When to apply | Cost management |
|-----------|---------|--------------|-----------------|

## Documentation Verification

| Dimension | Current | Recommendation | Tool |
|-----------|---------|----------------|------|
| Auto-generation | ... | ... | ... |
| CI doc build | ... | ... | ... |
| Link validation | ... | ... | ... |
| Example and procedure testing | ... | ... | ... |
| Schema-doc sync | ... | ... | ... |
| Deterministic drift checks | ... | ... | ... |
| Freshness enforcement | ... | ... | ... |
| ADR/changelog enforcement | ... | ... | ... |
| Agent instruction files | ... | ... | ... |

## Requirement Traceability

**Current level**: X/3 → **Target level**: Y/3

| Linking convention | Current | Recommendation / mechanism | Gate (block vs warn by risk class) |
|--------------------|---------|----------------------------|-------------------------------------|
| Requirement IDs | ... | ... | ... |
| Criterion → test | ... | ... | ... |
| Code → requirement | ... | ... | ... |

## Safe Evolution

| Component | Change | Pattern (Parallel Change / Sweep / Config as release / Migration lint) | Phases or batches | Gate per step |
|-----------|--------|------------------------------------------------------------------------|-------------------|---------------|
| ... | ... | ... | ... | ... |

## Implementation Roadmap

### Phase 1: Quick wins (week 1)
| # | Debt ID | Action | Component | Effort | Dependencies | Tools |
|---|---------|--------|-----------|--------|--------------|-------|

### Phase 2: Foundation (weeks 2-4)
...

### Phase 3: Deep investment (month 2+)
...
```
