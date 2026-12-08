# Readiness Report Template

Write `readiness-report.md` at the codebase root using this structure:

```markdown
# AI Readiness Report

## Overall Score

**Score: XX/100**

## Recommended Autonomy Level

**Level: LX — [Level Name]: [what agents can safely do at this level, from the level table of `references/autonomy-levels.md`]**

**Autonomy cap applied:** [none, or each rule that fired from "Caps and prerequisites" in `references/autonomy-levels.md`; e.g. "Capped at L3: no requirement files or executable acceptance criteria", "L4, not L5: no telemetry that detects silent failures", "Capped at L3: unqualified gating check on a High risk component (VD-4)", "Provisional: qualification of critical checks to confirm" or "Missing basics to confirm: CI is kept outside the repository"]

**Containment:** [level 0-3 with evidence (sandbox, deny rules, pre-tool hooks, bypass flags found), or "not inspectable" — per `references/agent-containment.md`]

## Category Breakdown

| Category | Score | Notes |
|----------|-------|-------|
| Structure and modularity | XX | ... |
| Documentation | XX | ... |
| Testable boundaries | XX | ... |
| CI reliability | XX | ... |
| Typing strength | XX | ... |
| Deterministic environment and deployment | XX | ... |
| Architecture decisions | XX | ... |
| Machine-readable intent | XX | Spec-first: REQ files [y/n; where they are when kept beside the code], executable criteria [y/n], requirement IDs cited by a test or scenario M of N [or "not checked"], pure core [y/n], traceability gate [y/n]; cap rule applied [y/n]; requirement quality: constrained syntax [y/n], open questions N, unmeasurable terms N [file:line]; spec lifecycle [task-scoped / living / spec-as-source] ("n/a" for both without requirement files) |
| Progressive context disclosure | XX | ... |
| Hidden state and magic | XX | ... |
| Repository-scale reasoning | XX | ... |
| Failure mode legibility | XX | ... |
| Feedforward surfaces | XX | Instruction files: formats, lines and commits per always-loaded file, smells [file:line], cross-format conflicts, commands exercised [yes/no/not inspectable]; prohibitions: enforced N, unenforced N, advisory N (unenforced security rules named); prohibitions in project skills: enforced N, unenforced N, advisory N (unenforced security rules named; "n/a" without project skills) |
| Compound engineering readiness | XX | ... |
| Context engineering friendliness | XX | Source files under 300 lines: N%; over 500 lines: N; largest: path (N lines); ... |

## Workflow artifacts

| Artifact type | Present | Location / notes |
|---------------|---------|------------------|
| Requirements / specs | yes/no | ... |
| Design / blueprints | yes/no | ... |
| Execution plans | yes/no | ... |
| Review / retro notes | yes/no | ... |
| ADRs tied to features | yes/no | ... |

**Summary:** [One paragraph: maturity of session-scoped context; what is missing]

## Collaboration effectiveness

| Metric | Status | Notes |
|--------|--------|-------|
| First-pass acceptance | measured / estimated / not measured | ... |
| Iteration cycles per task | measured / estimated / not measured | ... |
| Post-merge rework (7-day) | measured / estimated / not measured | ... |

**Infrastructure:** [PR templates (agent/task metadata, evidence block, accountable owner), issue forms, triage and agent labels, PR size bound, AI contribution policy, review rubric, learning docs — present or missing]

**Agent cohort:** [markers found, PRs and commits in the window, or "not identifiable"]

**Recommendations:**

1. ...
2. ...

**Alignment note:** [Include only when mismatch detected — practices ahead of codebase or codebase ahead of practices. See `references/autonomy-levels.md`. Otherwise omit or write "Aligned."]

## Blockers

[List of specific blockers preventing advancement to next level; cite the `VD-n` debt ID when the verification report lists the liability]

## Roadmap

| Priority | Action | Category | Effort | Impact |
|----------|--------|----------|--------|--------|
| 1 | ... | ... | ... | ... |
```
