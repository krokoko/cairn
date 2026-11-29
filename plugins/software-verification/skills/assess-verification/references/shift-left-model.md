# Shift-Left Verification Model

## Principle

The earlier a defect is caught, the cheaper it is to fix. In agent workflows, errors
compound across steps — a mistake in one file leads to compensating workarounds in
subsequent files. Detecting issues immediately after each step prevents cascading cost.

## Execution tiers

| Tier | Timing | Latency | What belongs here |
|------|--------|---------|-------------------|
| T1: Per-file/per-write | After every file modification | Sub-second to seconds | Type checkers, formatters, linters |
| T2: Per-step/per-module | After a logical unit of work, or pre-commit | Seconds | Focused unit tests for modified modules, schema validation |
| T3: Per-PR/task boundary | Before merge or after full task | Minutes | Full test suite, integration tests, SAST, LLM review |
| T4: Per-deploy | Before or during deployment | Minutes-hours | System tests, canary, shadow, post-deploy smoke, runtime verification |

## Lifecycle-stage coverage

A check only catches what exists at its stage. Map every method from the inventory to a stage;
a stage with no check is a blind spot however many checks run elsewhere. Mark a stage that does
not apply (a library has no Operate stage) as not applicable rather than as a gap.

| Stage | What is checkable | Primary methods | Blind-spot signal |
|-------|-------------------|-----------------|-------------------|
| Specify | Intent, before code exists | Structured requirements, executable acceptance criteria, requirement-to-test trace | Criteria live only in chat or PR text |
| Design | Architecture and protocol decisions | Formal spec + model checking, threat model, API-first schema, ADR-linked fitness functions | Class C component with no model; interfaces defined only in code |
| Implement | Every edit | Types, lint, unit + property tests, contracts, bounded proofs | Type check and lint run only in CI |
| Integrate | The change, before merge | Required checks, coverage + mutation, contract tests, sanitizer run, supply-chain scans, review | No required status checks, or checks run on a stale base |
| Verify | The integrated system, before release | E2E and acceptance, fuzzing, simulation, performance and accessibility budgets, dynamic security testing, human validation | No job runs against a deployed build |
| Release | Exposure to real traffic | Canary or shadow with automated analysis, feature flags, automated rollback, signed provenance | Deploy step with no analysis or rollback trigger |
| Operate | Production | SLOs + error budgets, synthetic checks, runtime monitors, chaos experiments | No alert or SLO as code; incidents add no check |
| Agent loop | The agent's output, before a human sees it | Post-write hooks, focused tests, sandbox + permission boundary, agent evals | No agent hooks; agent runs unsandboxed |

Execution tiers map onto stages: Agent loop and Implement are T1-T2, Integrate is T3, Verify is
T3-T4 and Release is T4. Operate runs continuously after T4 and feeds back into Specify: an
incident that ends without a new requirement, test or monitor leaves the same hole open.

## Assessment: where checks currently run

For each verification method found in the codebase, classify its current tier:

| Check type | Ideal tier | Common misplacement |
|------------|-----------|---------------------|
| Type checking | T1 (per-file) | Often T3 (only in CI) |
| Linting/formatting | T1 (per-file) | Often T3 (only in CI) |
| Schema validation | T2 (per-step) | Often T3 (only in CI) |
| Unit tests (focused) | T2 (per-step) | Often T3 (full suite in CI) |
| Secret scanning | T1-T2 (post-write hook or pre-commit), plus server-side push protection | Often T3 (CI) or T4 (too late) |
| Dependency vulnerability | T3 (per-PR) | Often T4 (deploy/periodic) |
| Dynamic security scan (DAST) | T3 (passive baseline on an ephemeral environment); T4 or nightly for active scans (full, API) | Often absent, or only a periodic manual pentest |
| Doc examples and internal links | T2-T3 (per-step or per-PR) | Often absent |
| External link check | Scheduled, outside the PR path | Often a blocking PR check that flakes on the network |
| Integration tests | T3 (per-PR) | Appropriate placement |
| System/E2E tests | T3-T4 | Appropriate placement |
| Canary/shadow | T4 (per-deploy) | Appropriate placement |

## Indicators of shifted-left checks

| Signal | Where to find |
|--------|---------------|
| Pre-commit hooks | `.pre-commit-config.yaml` (pre-commit or prek), `prek.toml`, `.husky/`, `lefthook.yml`, `.git/hooks/` |
| Pre-push hooks | `.husky/pre-push`, lefthook `pre-push:`, pre-commit `stages: [pre-push]` or `default_install_hook_types` — runs verify-quick before the agent pushes |
| Editor-time checks | IDE config running tsc/eslint on save, LSP config |
| Post-tool-use hooks | Agent hooks running checks after each file write |
| Completion (stop) hooks | Agent hook that blocks the end of a turn until verify-quick passes, e.g. a `Stop` hook in `.claude/settings.json` |
| Focused test run scripts | Scripts to run only tests related to changed files |
| Test impact analysis | pytest-testmon (`.testmondata`), Jest `--onlyChanged`, Drill4J, Develocity Predictive Test Selection, CloudBees Smart Tests (formerly Launchable), build-graph selection (Bazel, Buck2, Pants) — run only tests a change can affect |
| Watch mode configs | `jest --watch`, `vitest`, `bacon` or `watchexec` (legacy: `cargo-watch`), `pytest-watcher` (legacy: `pytest-watch`) |

## Indicators of late-only checks

| Signal | Meaning |
|--------|---------|
| Type checking only in CI workflow | Agent writes many files before finding type errors |
| Linting only in CI workflow | Style violations accumulate until PR submission |
| No pre-commit hooks | Nothing catches issues before commit |
| Full test suite only (no focused mode) | Seconds-fast feedback unavailable; must wait minutes |
| Secret scanning only at deploy | Secrets may be committed and pushed before detection |

## Test-selection soundness caveat

Four mechanisms hide behind "run only affected tests", with different correctness guarantees:

| Mechanism | Examples | Guarantee |
|-----------|----------|-----------|
| Git-diff / import graph | Jest `--onlyChanged`, `--changedSince`, Vitest `--changed` | **Unsound** — a test that reaches the changed code without a static import path (dynamic loading, data or config files) is skipped |
| Per-test coverage map | pytest-testmon, Drill4J, Datadog Test Impact Analysis | Only as current as the map; blind to inputs it does not trace (data files, configuration, external services) |
| Predictive (learned from build history) | Develocity Predictive Test Selection, CloudBees Smart Tests | Probabilistic — a skipped test can be the one that would have failed |
| Build graph | Bazel, Buck2, Pants | Sound for declared inputs while builds are hermetic: a test re-runs whenever one changes, otherwise its cached result stands |

Use selection for the fast inner loop (T1-T2), but keep a **full suite at the PR/CI gate (T3)** or in
the merge queue as the authoritative check. Never recommend git-diff or predictive selection as the
sole merge gate.

## Cost tiers (wall-clock routing)

Execution tiers (T1–T4) answer **when in the lifecycle** a check runs. **Cost tiers** (Check,
Verify-quick, Verify-full) answer **how often** expensive checks run within implementation: Check
belongs at T1, Verify-quick at T2–T3, Verify-full at T3–T4. That mapping is enough to assess where
checks run: the cost-tier model and its routing by bug-surface class are design material in
`../../design-strategy/references/verification-cost-tiers.md`, which design-strategy loads.
