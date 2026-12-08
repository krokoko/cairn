# Improvement Actions (Agent Surfaces)

Continues `improvement-actions.md`. Actions for failure mode legibility, feedforward surfaces, compound engineering readiness, collaboration effectiveness, and context engineering friendliness.

## Failure mode legibility

| Action | Effort | Impact | Notes |
|--------|--------|--------|-------|
| Audit and remove swallowed exceptions | Medium | +15-20 | No empty catch/except blocks |
| Add structured error types or codes | Medium | +10-15 | Error classes, not just strings |
| Write agent-targeted remediation in lint/CI error messages | Small | +10-15 | Errors tell agents what to fix, not just what failed |
| Emit machine-readable check output (JUnit XML, SARIF, coverage report) and store it per run | Small | +5-10 | Agents and gates parse results instead of scraping logs |

## Feedforward surfaces

| Action | Effort | Impact | Notes |
|--------|--------|--------|-------|
| Create a concise instruction file (`AGENTS.md`; other agent files import it or symlink to it): verified build/test/lint commands, change boundaries, constraints the code cannot show | Small | +20-30 | Single highest-impact feedforward action; keep always-loaded content short, style rules in the linter, procedures in skills |
| Check instruction files against the repo in CI and remove smells (stale paths and commands, lint-leaked rules, embedded procedures, cross-format conflicts) | Small | +5-15 | Agents follow a stale line over the code; shorter files are followed more consistently |
| Add a short, stack-specific security section and a conflict rule to the instruction file | Small | +5-10 | Extract only what applies; say what to do when file and code disagree (follow the code, report the mismatch) |
| Enable strict type checking and reduce escape hatches | Medium | +15-20 | tsconfig strict (already the default from TypeScript 6.0), mypy or pyright strict, eliminate `any`/`type: ignore` |
| Add module boundary linter to prevent unauthorized imports | Medium | +15-20 | eslint-plugin-boundaries, dependency-cruiser, Import Linter, ArchUnit |
| Add pre-commit hooks running type checker + linter per-file | Small | +15-20 | Catches errors before they compound |
| Add file/component templates for common patterns | Small | +10-15 | plop or simple template files |
| Add security scanner to pre-commit (Semgrep, bandit, gitleaks) | Small | +10-15 | Prevents security issues proactively |
| Make hooks non-bypassable (deny `--no-verify` and other skip flags in agent config) | Small | +10-15 | Agents route around blockers; pair with required checks (CI reliability), the gate an agent cannot skip |
| Commit an agent permission policy and back each checkable prohibition with a control (deny rule, hook, linter rule, CI check); set deny-capable pre-tool hooks to fail closed | Small | +10-15 | A prose "never" is advice; pattern deny rules are fragile, so pair with the next row |
| Run agents in an OS sandbox or isolated runner with deny-by-default egress and scoped, short-lived credentials | Medium | +10-15 | Prerequisite for unattended runs; state the boundary in the instruction file and test it with a known-bad action |
| Pin agent tool servers and narrow execution grants | Small | +5-10 | Exact versions for MCP packages; replace unrestricted shell or interpreter grants with the commands a task needs |
| Add a test-integrity norm and a stop-and-report rule to the instruction file | Small | +5-10 | Do not modify, skip or special-case tests; stop and report when a test looks wrong or a task looks impossible |

## Compound engineering readiness

| Action | Effort | Impact | Notes |
|--------|--------|--------|-------|
| After each correction add, amend or remove a rule in the instruction file and record why | Small | +15-25 | Begin the feedback flywheel without unbounded growth; creating the file is credited under Progressive context disclosure |
| Create first custom skill for a repeated workflow | Medium | +10-15 | Package a task agents perform repeatedly |
| Add `docs/plans/` (or team convention) with plan + decision log template | Small | +10-20 | Session context; pair with CI/types (dual track) |
| Add `docs/requirements/` or `docs/specs/` for feature-scoped specs before large changes | Medium | +10-15 | Design-first anchor; link from the instruction file |
| Add new-module/API scaffold checklist or generator | Medium | +10-15 | Handler + test + contract + docs; L2→L3 enabler |
| Add hooks that enforce recently-discovered conventions | Small | +10-15 | Convert corrections into automated enforcement |
| Add regression tests for each bug found during agent work | Small | +10-15 | Prevents re-introduction; compounds over time |
| Review instruction files when tooling or structure changes; prune stale or conflicting rules | Small | +5-10 | Maintenance prevents rot; a recent timestamp alone is not maintenance |

## Collaboration effectiveness

| Action | Effort | Impact | Notes |
|--------|--------|--------|-------|
| Identify the agent cohort from explicit markers, then sample its PRs for first-pass acceptance | Small | — | Baseline; no tooling required; report "not measured" when no marker is reliable |
| Add PR template field for agent-assisted / task id | Small | +5-10 | Enables later metric automation |
| Add an evidence block and an accountable owner to the PR template | Small | +5-10 | What was verified and how; which claims a human checked; who answers for the change |
| Publish an AI contribution policy: permitted tools, disclosure rule, accountability | Small | +5-10 | Ambiguity pushes agent use out of sight; disclosure also makes the metrics measurable |
| Set a PR size budget for agent changes and warn in CI | Small | +5-10 | Large generated diffs are harder to review and merge less often; decompose instead |
| Add an issue form with required acceptance criteria and validation steps for delegated tasks | Small | +5-10 | Many rejected agent changes trace to approach, requirement or CI problems a task description can prevent |
| Document agent review checklist in CONTRIBUTING or the instruction file | Small | +10-15 | Reduces iteration cycles |
| Document ops runbook links or add `docs/runbooks/` | Medium | +5-10 | Ops legibility for agent-assisted triage, scored under Failure mode legibility; link them from the README or the instruction file; L2→L3 enabler |
| After each major agent correction, add one rule or regression test | Small | +15-25 | Closes feedback flywheel |
| Set a first-pass acceptance target per task type, relative to the repository's human baseline | Small | — | Governance for L4 transition; a flat percentage ignores task mix |

## Context engineering friendliness

| Action | Effort | Impact | Notes |
|--------|--------|--------|-------|
| Split files >500 lines into focused, single-responsibility modules | Medium | +15-25 | Largest impact on agent comprehension; do not split cohesive code only to get under the count |
| Add per-module READMEs with purpose and API summary | Medium | +10-15 | Enables progressive context loading |
| Rename generic files (utils, helpers, common) to domain-specific names | Small | +10-15 | Improves search and retrieval |
| Add explicit module exports (barrel files, `__init__.py`) | Small | +10-15 | Clear public API surface |
| Add ARCHITECTURE.md with system-level structure | Small | +10-15 | Entry point for understanding module relationships |
| Standardize documentation headings for searchability | Small | +5-10 | Structured headings enable targeted retrieval |
