# Fitness Functions (Implementation)

Continues `fitness-functions.md`. Structural and security rules, maintainability budgets, implementation principles, and maturity guidance.

## Types of fitness functions (continued)

### 4. Structural rules

Organization checks that enforce codebase consistency.

| Rule type | Implementation | Example |
|-----------|---------------|---------|
| File-to-test mapping | Custom script or CI check | Every file in `src/` has corresponding test |
| Naming conventions | Custom linter rule | All repository service files end in `.repository.ts` |
| Layer compliance | ArchUnit, custom lint | Domain models have no framework imports |
| Single responsibility | File length + export count checks | No file exports more than 5 public symbols |
| Documentation coverage | `eslint-plugin-jsdoc`, TypeDoc `validation.notDocumented`, `pydoclint`, rustc `missing_docs` | Every exported function has a doc comment that matches its signature |

### 5. Security invariants

Automated checks for security-critical properties.

| Invariant | Tool | Example |
|-----------|------|---------|
| No secrets in code | gitleaks or its successor Betterleaks, detect-secrets | Pre-commit and CI check, plus server-side push protection |
| Dependency vulnerabilities | OSV-Scanner or the ecosystem audit (govulncheck, pip-audit, cargo-audit, npm audit) | Block on the signals below, not on severity alone |
| Vulnerability exceptions | `[[IgnoredVulns]]` in `osv-scanner.toml`, `.trivyignore.yaml`, OpenVEX | Every ignore carries a reason and an expiry |
| Input validation | Semgrep rules, CodeQL | All external inputs validated at boundary |
| Auth checks present | Custom Semgrep rules | Every API endpoint has auth middleware |
| Threat model current | CI script: last commit touching the model (`*.tc.json`, `ThreatDragonModels/`, pytm script) vs last commit touching the code it describes (pytm `sourceFiles`, or a declared path list) | Code changed since the model was last reviewed: warn, and fail on High/Critical paths |

Derive security invariants from the threat model: each mitigation maps to one automated check or a
named human gate; a mitigation with neither is verification debt.

**Vulnerability gate signals** — a severity-only gate fires on findings nobody can exploit, trains
people and agents to ignore it, and makes an ignore entry the cheapest route to green.

| Signal | What it says | Gate use |
|--------|--------------|----------|
| CVSS | Severity if exploited | Orders the backlog; a weak blocker on its own |
| EPSS | Probability of exploitation in the next 30 days, refreshed daily | Block above a team-set threshold |
| CISA KEV | Already exploited in the wild | Block; only a VEX `not_affected` lifts it |
| Reachability | Your code can call the vulnerable function (`govulncheck`, call-graph SCA) | Unreachable findings become tracked updates, not blockers |
| VEX `not_affected` with a justification | Supplier or team statement that the finding does not apply | Preferred suppression record: portable and auditable |

Without a reachability signal, keep the severity threshold and triage by exception.

### 6. Maintainability budgets (ratchets)

Agents copy the patterns a repository already holds and add code faster than anyone removes it. Prose
guidance alone does not slow that drift: enforce a budget that fails the build. Baseline existing debt
and fail only on new violations, so the budget lands without a clean-up sprint.

| Budget | Signal to detect | Canonical tools |
|--------|------------------|-----------------|
| Function complexity and size | Numeric limit in linter config: ESLint `complexity`, `max-depth`, `max-lines-per-function`; Ruff `C901` with `lint.mccabe.max-complexity`; golangci-lint `gocyclo` or `gocognit` | Built-in linter rules |
| Duplication | `.jscpd.json` with `threshold`, or `--baseline` with `--fail-on-new-clones` in CI | jscpd |
| Dead code and unused dependencies | `knip.json` or a `knip` key in `package.json`; vulture, deadcode, or cargo-machete step in CI | Knip (JS/TS), vulture (Python), deadcode (Go), cargo-machete (Rust) |
| Ratchet baseline | `eslint-suppressions.json` committed; baseline file or new-code-only gate next to the tool config | ESLint bulk suppressions |
| Scheduled clean-up | Recurring job that opens small refactoring PRs against the budgets | Codemods or a background agent |

Budgets are proxies for changeability, not correctness: do not meet a size limit by splitting
cohesive code. Example rule: "No function above complexity 10 in new or changed code."

## Implementation principles

1. **Executable assertions** — Run in the build pipeline; automated, deterministic, fast.
2. **One property per function** — Clear, specific error messages for agents.
3. **Include in agent verification commands** — Same command locally and in CI.
4. **Actionable failures** — e.g. "domain layer cannot depend on infrastructure" not "architecture violation".

## Fitness function maturity levels

| Level | Description | Agent impact |
|-------|-------------|-------------|
| 0 | No fitness functions | Agents freely violate architecture |
| 1 | Manual enforcement (code review) | Agents unaware of constraints |
| 2 | CI-only checks | Agents discover violations after push |
| 3 | Local + CI checks, actionable messages | Agents self-correct within iteration loop |
| 4 | Pre-commit + agent hooks, comprehensive | Violations caught per-file; near-zero drift |

## Calibration and execution cost

Fitness functions enforce architectural decisions that have *already been made* — they do not make
architectural judgments. Use them to hold a line a human or ADR has drawn, not to discover where the
line should be.

**Calibration tension** — a rule too strict blocks legitimate changes (and agents tend to route
around a hard blocker rather than rethink the change); too loose lets drift through unnoticed. Start
permissive and tighten on observed violations rather than front-loading speculative rules. Each rule
needs ongoing maintenance as the architecture evolves; a stale rule is its own form of drift.

**Ratchet adoption** — on code with existing violations, do not choose between switching the rule
off and a big-bang clean-up. Record current violations as a baseline, fail only on new ones, and
shrink the baseline over time. A baseline that only grows is a suppression list, and a rule that
matches no files passes vacuously. When recommending a ratchet, the per-tool baseline signals are in the
"Ratchet" table of `../../detect-ai-smells/references/ci-integration.md`; that table is the only part of the file needed here.

**Execution cost** — keep per-commit fitness functions fast (seconds). Functions that take minutes
(full Lighthouse runs, large benchmark harnesses, deep dependency scans) belong in nightly or
scheduled builds, not the per-commit path, so they do not slow the agent's fast feedback loop. Match
placement to cost: fast structural checks at pre-commit/per-commit; slow envelope checks nightly.

## Recommendations by archetype

| Component archetype | Priority fitness functions |
|--------------------|---------------------------|
| Deterministic library | API surface stability, dependency constraints, performance budget |
| CRUD/API service | Schema compatibility, layer compliance, auth invariants |
| User interface (web/mobile) | Bundle and page-load budgets, accessibility rules, reviewed visual baselines, UI-to-data-layer dependency constraints |
| Distributed/stateful | Dependency constraints, protocol compatibility, timeout budgets |
| Safety/security kernel | All security invariants, dependency isolation, no-magic rules |
| ML-backed | Performance envelope, API surface, model version pinning |
| Data pipeline | Schema compatibility, data-quality thresholds, freshness/volume bounds |
| Infrastructure/IaC | Policy-as-code rules, no-secrets, drift detection, blast-radius limits, cost-delta budget |
| Legacy monolith | Characterization-test coverage on files being changed, strangler-edge API compatibility, no new inbound dependencies on the monolith |
| Agent-written | Structural rules, naming conventions, test-to-source ratio, maintainability budgets as ratchets |
