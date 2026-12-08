---
name: generate-roadmap
description: |
  Generate a prioritized improvement roadmap to increase AI readiness.
  Trigger phrases: "generate roadmap", "what should I improve",
  "how to reach the next level", "autonomy improvement plan",
  "what are my next steps for AI readiness"
  Optional argument: [target-level] (L1-L5, defaults to next level above current)
allowed-tools: Read Bash Glob Grep
---

# Generate AI Readiness Roadmap

Produce a detailed, prioritized improvement plan to advance the codebase to the next autonomy level (or a specified target level).

## Workflow

### Step 1: Load prior assessment

Search for `readiness-report.md` in the codebase root; if it is not there, Glob for `**/readiness-report.md` (the assessment accepts a path argument), ask which one to use when several exist, and treat that report's directory as the codebase root. If a report exists, read it and extract:
- Current overall score
- Current autonomy level
- Category scores
- Existing blockers

Date the report before planning from it (`references/roadmap-template.md` gives the commands). When
files it scored changed since (source, tests, CI, instruction or requirement files under the
codebase root, or outside it where the report names them), its score and level describe an earlier
state: say so on the roadmap's **Source report** line and put re-running `/assess-readiness` first
on the critical path.

If no report exists, inform the user: "No readiness report found. Run `/assess-readiness` first to generate a baseline assessment." Then stop: do not build a roadmap without a baseline.

Also extract from the report: workflow artifacts summary, compound engineering score,
collaboration effectiveness recommendations, alignment note (if any), every autonomy cap that fired,
the verification debt IDs (`VD-n`) cited under Blockers, and the containment line. A report from an
earlier plugin version has no containment line and a yes/no cap line: treat containment as "not
recorded", read the cap from Blockers, and recommend re-running `/assess-readiness`. A report that
cites no debt ID gets none: never invent one. When it cites one and a `verification-report.md`
exists in the codebase, read the Remediation of that row in its Verification Debt table: it is the
action that closes the ID.

### Step 2: Determine target level

- If the user provided a target level argument (L1-L5), use that.
- Otherwise, use the next level above the current level.
- If the current level is L5, or the target is at or below the current level, produce a maintenance
  roadmap from the lowest-scoring categories instead of a transition plan.
- Load `references/level-transitions.md` for transition requirements and category floors.
- If **current level ≤ L2 and target level ≥ L3**, load `references/l2-to-l3-hinge.md` and add
  the **L2 → L3 hinge** section to the roadmap.

### Step 3: Identify gaps

Compare the overall score to the lower bound of the target level's band, and each gating category to its floor ("Category floors" in `references/level-transitions.md`). State the overall gap and check that the planned impacts, weighted, close it. Put on the critical path each minimum requirement listed under the report's Blockers, up to the target level. For a transition up to the target level that the Blockers do not cover (one past the next level, or a report that lists no minimum requirement), check its requirements in the codebase first and add those that fail. Load `references/improvement-actions.md` and `references/improvement-actions-agent.md` for common actions. Load `references/implementation-phases.md` for the strategic phasing model and prioritization principles.

If the report's alignment note indicates **codebase ahead of practices**, prioritize repo
enablers from `references/l2-to-l3-hinge.md` and collaboration actions from
`references/improvement-actions-agent.md`. If **practices ahead of codebase**, prioritize verification,
types, CI, and testable-boundaries actions before expanding agent workflows.

Focus on:
- Categories that are below the floor for the target level, and every cap or missing prerequisite the report names
- Categories with the highest weight in the scoring rubric (testable boundaries, CI reliability, machine-readable intent, structure)
- Quick wins: actions that have high impact relative to effort
- Sequence actions according to the 5-phase model (semantics -> fast loop -> deep evidence -> reality loop -> human repositioning)

### Step 3b: Dual-track gaps (compound engineering and context)

If compound engineering readiness or progressive context disclosure is below the floor for the
target level, or workflow artifacts are absent, load `references/workflow-and-surfaces.md`. Plan **paired** improvements:
Track A (CI, types, hooks, instruction files) and Track B (workflow artifact dirs, packaged
skills for repeatable agent workflows). Do not recommend only infrastructure fixes when session
context is absent.

If the readiness report lacks collaboration metrics or marks them "not measured", add roadmap
actions from the "Collaboration effectiveness" table of `references/improvement-actions-agent.md`
(cohort identification, PR template fields, post-review rule updates).

### Step 4: Build the roadmap

For each recommended action, specify:
- **Action**: Concrete, specific task (e.g., "Add pytest configuration with coverage reporting"); **[auto]** where `references/roadmap-template.md` allows it
- **Category**: Which assessment category it improves
- **Effort**: Small (hours), Medium (days), Large (weeks)
- **Impact**: Expected score improvement for the category
- **Dependencies**: Other actions that should happen first (record them in the Details column)
- **Details**: Specific files to create/modify, tools to install, configs to add; the `VD-n` ID when the action closes a verification debt row the report cites (cite it: never restate the row or mint an ID)

Order actions by: (1) unblock the next level first, and among actions that clear a cap, a blocker
or a missing prerequisite the smallest effort first, whatever their score impact, (2) alignment-driven
priority when the report flags a mismatch (see Step 3), (3) highest impact/effort ratio,
(4) foundational actions before dependent ones.

### Step 5: Write the roadmap

Load `references/roadmap-template.md`. Write a new `readiness-roadmap.md` file in the codebase root
with the file-write tool, not a shell redirect (the report validator only sees file-write events,
and it does not run in every client).

Then re-read the file and confirm that the `## Critical path` and `## High-impact improvements`
headings exist and that no bracketed instruction from the template is left (`[auto]` stays). Fix and rewrite if not.
