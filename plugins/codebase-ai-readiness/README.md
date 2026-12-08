# Codebase AI Readiness Plugin

Assess how AI-friendly a codebase is and produce an autonomy maturity map.

## What it does

This plugin reviews an existing codebase and evaluates it across 15 categories that determine how safely and effectively AI agents can operate. It produces:

- **Overall score** (0-100)
- **Category breakdown** with per-category scores
- **Recommended autonomy level** (L0-L5)
- **Collaboration effectiveness** with optional **alignment note** when agent practices and codebase score diverge
- **Workflow artifact summary** and the **containment** state agents would run in
- **Blockers** preventing advancement to the next level
- **Prioritized roadmap** of improvement actions

## Skills

### `/assess-readiness`

Performs a full assessment of the codebase. Examines structure, documentation, tests, CI (including test impact analysis), typing, setup, architecture decisions, machine-readable intent (schemas, contracts, executable acceptance criteria, requirement traceability), progressive context disclosure, workflow artifacts, collaboration effectiveness metrics, hidden state, repository-scale reasoning, failure mode legibility, and feedforward surfaces (instruction-file quality, enforced prohibitions, agent containment, non-bypassable hooks). Outputs `readiness-report.md` with an alignment note when practices and score diverge.

### `/generate-roadmap`

Takes an existing readiness report and generates a detailed improvement plan to reach the next autonomy level (or a specified target). Outputs `readiness-roadmap.md` with an **L2 → L3 hinge** section when the plan crosses that boundary (current ≤ L2, target ≥ L3).

Commit `readiness-report.md` by itself, as soon as it is written. `/generate-roadmap` dates the report from git and names what changed since on the roadmap's **Source report** line; when scored files changed, re-running `/assess-readiness` comes first. A report that was never committed can only be compared by file time, and one committed later together with other changes, or through a squash merge, is dated at that commit: the roadmap names the files committed with it.

## Categories assessed

| Category | What it measures |
|----------|-----------------|
| Structure and modularity | Directory organization, module boundaries, naming, architectural isolation |
| Documentation | README, API docs, changelogs, commands and paths that still exist |
| Testable boundaries | Test-to-source ratio, isolation, seams and test doubles, mutation testing |
| CI reliability | Pipeline existence, required checks, flakiness handling, verdict integrity, feedback time |
| Typing strength | Annotations, strict mode, escape hatches |
| Deterministic environment and deployment | Containers, reproducible envs, pinned dependencies, seed data, Infrastructure as Code |
| Architecture decisions | ADRs, design docs, ownership |
| Machine-readable intent | Schemas, contracts, property tests, specs and their quality |
| Progressive context disclosure | Instruction files, layered docs, cross-linking |
| Hidden state and magic | Env var docs, config schemas, explicit defaults |
| Repository-scale reasoning | Naming consistency, predictable patterns |
| Failure mode legibility | Error handling, structured errors, fail-fast, alerts and runbooks |
| Feedforward surfaces | Concise, current instruction files; strict types; boundary linters; non-bypassable pre-commit hooks; agent containment |
| Compound engineering readiness | Instruction files maintained from corrections, custom skills, workflow artifacts, regression-from-bugs |
| Context engineering friendliness | File size distribution, layered docs, retrieval-friendly naming |

## Relationship to the Software Verification plugin

This plugin answers "where are we?"; the Software Verification plugin answers "what verification do we need?". When a `verification-report.md` exists, `/assess-readiness` reads its oracle findings and the rows of its Verification Effectiveness and Assurance table before recommending a level: a gating check on a Critical or High risk component that is unqualified or stale caps the level at L3; L5 is recommended only when that table rates the check that carries each critical component's strong oracle gating, and qualified or partially qualified; and the report's debt IDs (`VD-n`) are cited in blockers and roadmap. A report written before that section existed is read for oracles only: when the score maps to L4 or L5 the level is L4 at most and marked provisional, and qualification is listed as a blocker to confirm until `/assess-verification` is re-run. With no report the same holds until `/assess-verification` is run, and the level is also one below the score-mapped level unless property, contract or reference checks, or gating mutation testing, are found on critical modules. The two work well together but can be used independently.

## Changes in 0.8.0

No required heading or line changes. A `readiness-report.md` written by an earlier version meets two new checks of the report hook the next time it is written or edited: its score is the weighted sum of its fifteen row scores, and each row score is a whole number.

- The skills no longer pre-approve shell commands (`allowed-tools: Read Glob Grep`). In Claude Code and GitHub Copilot, expect a permission prompt for a shell command your own settings do not allow, and for the write of the report. To run an assessment unattended, allow the commands in your settings or run it in a sandbox.
- The report hook recomputes the score. It rejects a report whose score is not the weighted sum of the fifteen row scores, rounded to the nearest integer, a half up, and one whose row score is not a whole number (62.5). The finding gives the sum and lists the row scores it read.
- Requirement checks read every requirement file (`REQ-*.md` anywhere, any `requirements/` directory, Kiro `requirements.md` and `bugfix.md`, `specs/*/spec.md`) and look for requirement IDs wherever tests live. Expect numbers where an earlier version printed nothing: EARS-shaped statements, open questions, unmeasurable terms, and how many requirement IDs a test or scenario cites.
- Requirements kept beside the code (module or package documentation, a README beside the code) count as requirement files when the root README or an instruction file says where they are and what their IDs look like, and a test whose name or tag carries a requirement ID counts as an executable acceptance criterion beside a Gherkin/BDD scenario. Expect a higher Machine-readable intent score, and no spec-first cap, for a project that works this way.
- Prohibitions written with emphasis (`Do **not** …`) or with a typographic apostrophe are found, so the three prohibition counts can be higher than before. Prohibitions kept in project skills are reported as a second set of counts, which changes no score.
- Files are listed from git: ignored files and nested checkouts, such as agent worktrees under `.claude/worktrees/`, are no longer read, and a bypass flag in such a copy is no longer a blocker.
- An exact-value oracle counts as strong only while its expectation is traced to a current requirement, and an oracle that a verification report records as `weak (agent-writable)` counts as weak wherever a rule reads the rating.
- A list that a command cuts ends with its total, among them the files committed with a report when it is dated.

## Changes in 0.7.0

No required heading or line changes: reports written by earlier versions need no migration. `readiness-roadmap.md` gains an optional **Source report** line.

- A codebase with no CI job that runs the test suite before merge is recommended L1 at most, whatever its score: expect a lower level than earlier versions gave it. The cap needs something the assessment can read: no tests, a CI configuration with no test step or none that runs before merge, or no CI configuration and no merged pull request that carries a check of a CI system. What it cannot read (CI kept elsewhere, pull requests it cannot list) is a blocker to confirm, not a cap.
- The report lists under Blockers each minimum requirement that is not met, at every level up to and including the next one, and the roadmap puts them on the critical path.
- A roadmap action that an agent can do from the repository alone and that a check then verifies is marked `[auto]`, unless it needs a decision, edits source code, tests or documentation, adds a linter, scanner or test tool the project does not use yet, or changes what agents are allowed to do.
- The level line of the report also says what agents can safely do at that level.
- In a monorepo, tests, type checking, environment template, lockfile and setup script are counted per unit ("Tests exist: 11/12 units"), and a unit without tests or strict type checking is named as a blocker instead of setting the level of the whole repository.
- New signals: documentation that names commands and paths that no longer exist, the measured time of CI runs before merge, a lockfile that CI installs from and cannot change, and alert rules and runbooks for a deployed service. Maintainability budgets count in full only when a complexity or dead-code check can fail the build.
- The report hook now rejects a `readiness-report.md` whose level is above the level its score maps to, or above a limit named on its **Autonomy cap applied** line, and one whose category rows carry no score from 0 to 100.
- L5 needs a record that staging, telemetry and delivery ran, not only their configuration: a successful deploy or stand-in test run, an alert rule test or a fired alert, a rollback that ran. Expect L4 where no such record exists (a missing prerequisite) or where it cannot be read (a blocker to confirm).
- A `verification-report.md` older than a material change to a check it rates, its rules, its environment or the scope it must cover, or than a change to a requirement file, keeps its caps and establishes nothing: at a score that maps to L4 or L5 the level is provisional, and L5 is not recommended, until `/assess-verification` is re-run. Added tests and changes to the code under test alone do not count. The same holds where git cannot show the order: on a shallow clone (the default checkout of GitHub Actions; fetch the full history) and when such a change was committed together with the report.

## Installation

Install via the Cairn plugin marketplace in your AI agent (Claude Code, Codex, Cursor, Kiro, or any other Agent Plugins client). Per-client steps are in the [root README](../../README.md#getting-started). In Claude Code:

```bash
/plugin marketplace add krokoko/cairn
/plugin install codebase-ai-readiness@cairn
```

The report validators are Claude Code hooks: a PostToolUse hook checks the structure of each report as it is written. Codex, Cursor and Kiro do not load hooks from an Agent Plugins package, so the validators do not run there; every skill therefore ends with its own self-check.
