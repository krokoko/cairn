---
name: detect-ai-smells
description: |
  Assess whether a codebase has gates to detect AI-generated code smells and recommend what to add.
  Trigger phrases: "detect ai smells", "check for ai slop gates", "ai code quality gates",
  "do I have ai smell detection", "ai hygiene checks",
  "what checks catch ai slop", "ai quality gates assessment"
  Optional argument: [path-to-codebase] (defaults to current directory)
allowed-tools: Read Glob Grep
---

# Assess AI Smell Detection Gates

Assess whether a codebase has gates in place to catch AI-generated code smells — patterns indicating output was produced for plausibility rather than understanding. Produce an `ai-smells-gates-report.md` with coverage of the 11 AI smell categories, gap analysis, recommendations for missing gates, and human review heuristics for what automation can't catch.

## Workflow

### Step 1: Load smell taxonomy

Load `references/ai-smells-taxonomy.md` for the 11 AI smell categories and their detection approaches.

These are the categories of AI-generated quality problems the codebase should be protected against:
1. Plausible Fabrication
2. Cargo-Cult Patterns
3. Architecture Astronaut
4. Shallow Error Handling (including silent success masking and missing boundary validation)
5. Tests Mirroring Implementation
6. Symmetry Without Substance
7. Local Reasoning Violations (including hard-coded magic values)
8. Implicit Drift (unpinned references that silently resolve differently over time)
9. Happy-Path-Only Coverage (success path tested; error/edge/boundary paths unexercised)
10. Vacuous Tests (tests that execute code but verify nothing falsifiable)
11. Vacuous Formal Specs (formal specs, invariants, or gate configs that constrain nothing)

### Step 2: Inventory existing gates

Search the codebase given as argument (default: current directory) for mechanisms that would catch AI smells. The assessment is read-only apart from writing the report: run only commands that search or read (the `grep`, `git grep`, `find`, `git log`, `git diff`, `git ls-files`, `git merge-base`, `git rev-parse`, `git symbolic-ref` and `gh` GET commands the references give); do not run the project's build, tests, scanners or verifiers, and do not edit, stage, commit or push. Where a reference describes a boundary probe, a secret canary, a planted violation or a mutation of code or specs, look for a job that performs it; never perform it yourself. Report a credential by file and key name; never copy a token, password or connection string into the report. For each mechanism, note whether a CI job or hook runs it and whether it can fail:

**Static analysis rules:**
- Custom semgrep rules: `.semgrep/`, `semgrep.yml`, semgrep configs in CI
- Custom lint rules: eslint plugins or local rules, ruff `select` / `extend-select` families beyond the defaults, clippy lint levels in `[lints.clippy]` of `Cargo.toml`, `#![deny(clippy::…)]` attributes or `cargo clippy -- -D …` in CI (`clippy.toml` holds thresholds and `disallowed-*` lists; it cannot set levels)
- Complexity and size budgets: linter rules with explicit thresholds, import depth limits
- Architecture enforcement: dependency-cruiser, ArchUnit, import-linter, Nx module boundaries, Tach (deptry checks package hygiene and madge finds cycles; neither enforces layer rules)
- Suppression hygiene: unused-suppression and reason-required rules (ESLint `reportUnusedDisableDirectives`, Ruff `RUF100`, `nolintlint`)
- Load `references/maintainability-gate-signals.md` for the per-ecosystem config keys

**CI quality gates:**
- Coverage thresholds: record whether branch coverage is on and whether changed lines are gated (`diff-cover`, Codecov `patch` status); coverage alone says nothing about assertion quality
- Mutation testing: `stryker`, `mutmut`, `cargo-mutants`, `pitest`, `gremlins`, `mull-runner` — confirm a break threshold is set, not only that the tool runs (catches AI005, AI009, AI010)
- Dead code detection: `knip`, `ts-prune`, `vulture`, `deadcode` (catches AI002/AI003 — unnecessary abstractions)
- Duplication detection: `jscpd`, PMD `cpd` (catches AI006 — symmetry without substance)

**Type, contract and test-quality gates:**
- Type checking in CI (`tsc --noEmit`, `mypy`, `pyright`); schema and contract checks (OpenAPI lint, `buf build`, provider verification with Pact or Stubborn Contract, formerly Spring Cloud Contract: `sh.stubborn`, `spring-cloud-contract-*` or `spring-cloud-starter-contract-*` artifacts)
- Error-path assertions, assertion-presence lint (`expect-expect`), snapshot CI mode, property-based tests and their input budgets, skip/focus accounting (`forbidOnly`, `no-focused-tests`)

**Dependency/import validation:**
- Import boundary enforcement: eslint-plugin-boundaries, dependency-cruiser rules
- Unused and undeclared dependency detection: `knip`, `deptry`, `cargo-machete`, `go mod tidy -diff`
- Package existence validation in lockfiles
- New-dependency review and malicious-package blocking (`actions/dependency-review-action`, Socket Firewall, Safe Chain)
- Install-script policy: dependency lifecycle scripts blocked unless allowlisted (`allowScripts`, `allowBuilds`, `trustedDependencies`, `ignore-scripts`); bypass flags absent

**Error handling checks:**
- Linter rules for empty or blind catch blocks (eslint no-empty, ruff E722/BLE001/S110)
- Custom rules requiring error context propagation
- Silent success masking detection (catch blocks returning [], null, {}, or default values)
- Startup/boundary validation enforcement (config validated at init, not lazily)

**Security gates** (reported beside the 11 categories, not as a twelfth):
- SAST with security rules (Semgrep, CodeQL, `bandit`, `gosec`, `eslint-plugin-security`), secret scanning and dependency scanning, each able to fail the build
- Negative authorization tests (unauthenticated, wrong role, wrong tenant) on endpoints

**Pinning and drift prevention:**
- Lockfile enforcement (`npm ci`, `pip install --require-hashes`)
- Docker base image pinning (hadolint, Dockerfile lint)
- GitHub Action and pre-commit pinning by full commit SHA, or for actions by a committed workflow lockfile at `.github/workflows/actions.lock` (`zizmor` `unpinned-uses` detects; `pinact` or `pin-github-action` rewrites; `actionlint` checks workflow syntax, not pins)
- Version range restrictions (no `^`/`~`/`*` beyond patch)
- Automated update mechanisms (Dependabot, Renovate) with a release-age cooldown (`cooldown`, `minimumReleaseAge`, `min-release-age`, `exclude-newer`)
- Model ID version pinning (for AI-using codebases)
- Agent tool pinning: MCP servers in `.mcp.json`, `.cursor/mcp.json`, `.kiro/settings/mcp.json`, `.vscode/mcp.json`, `.codex/config.toml` or `.gemini/settings.json` carry an exact package version or image digest

**Hard-coded value detection:**
- Magic number linting (eslint `no-magic-numbers`, ruff `PLR2004`)
- Repeated string literal detection
- Config scatter patterns (same value in multiple files)

**Meta gates** (every repository; AI011 covers gate configs as well as formal specs):
- Non-empty secret-scanner ruleset; scanner, coverage and budget steps that can fail the build; a planted-violation probe for custom lint, architecture and hook rules

**Formal gates** (only when the presence checks in `references/detection-patterns-gates-formal.md` report a formal artifact: `*.tla`, `*.als`, `*.qnt`, `*.lean`, Rocq `_CoqProject` / `_RocqProject`, `*.dfy`, `*.fst`, Verus or Kani annotations, SPARK and the other kinds counted there, or `(verified=…)` markers):
- Verifier or model checker runs as a required CI check; anti-vacuity mutation table; presence⇒mandatory meta-gate
- Proof-hole audit: `dafny audit --compare-report`, Lean `lake check` / `#print axioms`, Rocq `Print Assumptions`, Verus `--no-cheating`
- Specification files (theorem statements, contracts) protected from the implementing agent (CODEOWNERS, separate path)

**Commit/PR hygiene:**
- Commit message linting: `commitlint`, `gitlint`, conventional commits config
- PR template enforcement: `.github/PULL_REQUEST_TEMPLATE.md`
- PR size limits or warnings
- Required test file changes with source changes (`dangerfile.js` / `dangerfile.ts` rule or a CI path filter)

**Review gates:**
- CODEOWNERS requiring review for high-risk paths
- Required approvals gating on diff size
- Bot checks that flag PRs without descriptions or tests
- Agent reviewer configured (`.coderabbit.yaml`, `REVIEW.md`, `.cursor/BUGBOT.md`, `.pr_agent.toml`, review action in CI); advisory unless a required check fails on its findings

### Step 3: Map gates to smell categories

Load `references/detection-patterns.md`, `references/detection-patterns-gates.md`, and
`references/detection-patterns-gates-formal.md` for what patterns each gate should catch,
`references/detection-patterns-agent-tests.md` for gates on the tests agents write or repair, and
`references/detection-patterns-gates-supply-chain.md` for dependency, pinning and security gates.
Assume agents write or repair tests in the assessed repository: who wrote a test is not inspectable.
Load `references/detection-patterns-gates-proofs.md` only when Step 2 found proof artifacts,
bounded-proof harnesses or model runs.

For each of the 11 AI smells, determine which existing gates provide coverage:

| Smell | Covered by | Coverage level |
|-------|-----------|----------------|
| AI001: Plausible Fabrication | [existing gates or "None"] | Full / Partial / None |
| AI002: Cargo-Cult Patterns | ... | ... |
| AI003: Architecture Astronaut | ... | ... |
| AI004: Shallow Error Handling | ... | ... |
| AI005: Tests Mirroring Implementation | ... | ... |
| AI006: Symmetry Without Substance | ... | ... |
| AI007: Local Reasoning Violations | ... | ... |
| AI008: Implicit Drift | ... | ... |
| AI009: Happy-Path-Only Coverage | ... | ... |
| AI010: Vacuous Tests | ... | ... |
| AI011: Vacuous Formal Specs | ... | ... |

Coverage levels:
- **Full**: Automated gate would block or warn on this smell category
- **Partial**: Some indicators caught but significant gaps remain
- **None**: No automated mechanism exists for this category

For AI001 (Plausible Fabrication) specifically: note that interface mocks alone do NOT protect against fabrication — an agent writing both code and mocks creates a closed loop of plausibility. Behavioral twins or contract tests against real API behavior are required for full coverage. Grade third-party stand-ins by fidelity (kinds in `../assess-verification/references/dependency-twins.md`): interface mocks, recorded stubs or spec-generated stubs only → "Partial" at best; community mock library (Moto), stateful emulator, vendor sandbox, fidelity-tested twin, real dependency in a container or provider-verified contract tests → "Full". Lockfile integrity alone is also "Partial": a hallucinated package name that an attacker has registered resolves and installs, so require review or install-time blocking of newly added dependencies.

For AI004 (Shallow Error Handling): assess both traditional empty-catch detection AND silent success masking. If only empty-catch rules exist but no detection of `catch { return [] }` / `catch { return null }` patterns, classify as "Partial". Full coverage requires startup validation enforcement and boundary validation checks. SAST rules tagged with the exception-handling CWEs of OWASP Top 10:2025 A10 (CWE-390, CWE-396, CWE-636 and related) count toward coverage; a handler that fails open on an authorization or payment path is the highest-severity case.

For AI005 (Tests Mirroring Implementation): mutation testing does NOT catch **fault-enforcing tests**, whose expected values were copied from the implementation's own output. They pass on a defect, fail on its fix, and can still kill mutants. Mutation testing alone is "Partial"; "Full" also requires an expectation-provenance check or a fail-to-pass proof for tests of new or changed behavior and bug reproductions (a failure on the base revision for the expected reason, then a pass on the change).

For AI008 (Implicit Drift): check for both the pin itself AND an automated update mechanism. Lockfile enforcement without Dependabot/Renovate is "Partial" — it prevents drift but accumulates staleness. An updater or package manager that adopts releases with no release-age cooldown is also "Partial" — it takes a compromised release within hours of publication (Dependabot, pnpm 11+ and Yarn 4.15+ apply a cooldown by default; check it is not set to 0). Full coverage requires pinning + deliberate update process + cooldown, including for the agent's own tool servers.

For AI009 (Happy-Path-Only Coverage): line coverage alone does NOT count — a suite can hit every line via success-case tests while never exercising an error branch. Require branch coverage or mutation testing plus the presence of error-path tests (`assertRaises`/`toThrow`/`pytest.raises`, JUnit `assertThrows`, a Go test that fails when `err == nil`; the test-file commands of `references/detection-patterns-gates.md` and `references/detection-patterns-agent-tests.md` hold the forms of each language they select). For tests in any other language, write "not checked" for the error-path tests in the Tool/mechanism cell of the AI009 row and grade the row on what was read: a part that was not checked counts neither for a grade nor against it. Line coverage only, with no error-path assertions, is "Partial" at best. Full coverage also requires a changed-line (diff or patch) coverage gate on each PR — a global threshold stays green while added lines go unexecuted; where the report allows, confirm that added error-handling lines are among the covered ones.

For AI010 (Vacuous Tests): assertion-presence linting (`eslint-plugin-jest` `expect-expect`, custom AST checks) catches the crudest case — test bodies with no assertion — and is "Partial". Full coverage requires mutation testing that can fail the build (a break threshold on the critical modules or on changed code: no universal score is asked), the only gate that catches tests which assert but cannot fail (asserting only on stubbed return values). Distinguish from AI005 (asserts on implementation mechanics) and AI009 (asserts only on the happy path): AI010 is the absence of any falsifiable assertion. A suite with high line coverage but a low mutation kill rate is the signature. In agent-written tests, also compare the assertion count with the `print`/`console.log` count as a cheap pre-screen, not a substitute (alone it is "Partial"): agents print values far more often than they assert on them. Treat self-healing output like auto-updated snapshots: a healed or newly skipped test is an oracle change that needs human review, and a rising skip/fixme count is a finding. The test-file commands of `references/detection-patterns-gates.md` and `references/detection-patterns-agent-tests.md` count test files with no assertion call only in the languages they select: for tests in any other language, write "not checked" for that count in the Tool/mechanism cell of the AI010 row, never zero.

For AI011 (Vacuous Formal Specs): presence of `*.tla`, invariants, or `(verified=…)` markers alone is "Partial" at best, and "None" when no pipeline runs or checks them. Full coverage requires **anti-vacuity probes** — a known-bad mutation each invariant must reject — plus **presence⇒mandatory** meta-gates so artifacts on disk cannot skip unwired. Empty secret-scanner rulesets, coverage scoped away from the verified core, budget or scan jobs that cannot fail the build, and hand-written specs with no spec↔code sync gate are vacuous-gate signatures. The same holds for bounded proofs and model runs: a harness with no symbolic input, an over-constrained assume, an `UNREACHABLE` property assertion, disabled unwinding checks, or simulation reported as model checking is vacuous. With no formal artifacts on disk, grade AI011 on the meta gates alone: "None" when nothing checks that scanners have rules and that gate steps can fail, "Partial" when some gates are checked, "Full" when every guardrail has a planted-violation probe. Distinguish from AI010 (tests with no assertion) and AI008 (unpinned versions): AI011 is a gate or spec that **runs green while checking nothing**. Where proof artifacts exist, verifier acceptance alone is "Partial": grade them with the Coverage levels in `references/detection-patterns-gates-proofs.md`. Load `../design-strategy/references/gate-design-patterns.md` for vacuous-gate patterns.

Effectiveness evidence (AI005, AI009, AI010, AI011): load `../assess-verification/references/verification-effectiveness-signals.md` and read the gates behind these four grades with its Execution completeness, Fault-detection effectiveness and Behavioral discrimination signals and its Stale after verifier change rule, from retained evidence only (never run a gate, a mutation or a probe; the artifact read of that reference is the one exception to the read-only rule of Step 2). Retained evidence that a gate failed its own qualification (a `failed:` observation in those tables) caps the smell at "Partial": a required test job that examined nothing, or not the part that holds the relied-on property; a known-bad input that passes; a clean control that is rejected; a fault on a stated invariant that survives with no recorded reason; a new-behavior test that passed on the base revision. Any other gap (an `absent:`, `partially qualified` or `stale` observation, such as a probe job whose runs go red on a crash, timeout or build error before the planted violation is evaluated, or an unexplained partial run that still examined the relied-on property) lowers no grade: list the gate under Unqualified gates in Gap Analysis with its qualification status, and cite the `VD-n` ID when a `verification-report.md` at the root lists the same liability. When that report has a Verification Effectiveness and Assurance row that covers the gate (the relied-on property and the part that holds it) and, for a `qualified` or `partially qualified` row, the Stale after verifier change rule finds no material change since its evidence, copy that row's Qualification status instead of deriving one, and do not list a gate it rates `qualified` or `not applicable`. Otherwise write the status those tables record for what you observed, with "risk class not assessed" beside it when no row covers the gate (this skill assigns no risk class, so it never records `not applicable` on that ground), and recommend `/assess-verification` to decide whether the gap calls for an experiment. A gate with a `failed:` observation is listed in both cases, with the status those tables record for it, whatever that row says. Evidence that cannot be read changes nothing: write "not inspectable". Do not penalize what the rules exempt: hardening tests (characterization, preservation, equivalence) are expected to pass on the base revision, a survivor recorded as equivalent or irrelevant with a reason is not a finding, and a break threshold makes a mutation gate able to fail without prescribing a score. This is evidence for the existing categories, not a twelfth one.

Security gates: green functional tests are not security evidence. SAST alone is partial; full needs blocking SAST with security rules, secret and dependency scanning, and negative authorization tests on changed endpoints. Report them under Gap Analysis, not as a twelfth category.

### Step 4: Assess gate maturity

Load `references/ci-integration.md` for pipeline positioning and fitness function patterns.

For each existing gate, evaluate:
- **Where it runs**: Pre-commit / CI / PR review / manual
- **Enforcement level**: Blocking (fails build) / Warning (annotation) / Informational (report only) — confirm the step can fail (exit-code flag set, no `continue-on-error`) before recording Blocking
- **Feedback quality**: Does it produce actionable output for agents? (file, line, fix suggestion)
- **Trend visibility**: Is there historical tracking of gate findings?
- **Ratchet state**: Is existing debt baselined so that only new violations block, and is the baseline shrinking?

Report the overall **gate maturity level** (0-3) defined in the reference.

### Step 5: Assess git history hygiene gates

Load `references/git-history-signals.md` for vibe-coding signal patterns.

Check for mechanisms that enforce commit/PR quality:
- Commit message format enforcement (commitlint, gitlint)
- PR description requirements (templates, bot checks)
- PR-to-issue linking enforcement (GitHub branch protection, bot checks requiring `Closes #`, `Fixes #`)
- PR size warnings or limits
- Required test additions with source changes
- Doc co-change rule: docs must change when API, CLI or config files change (`dangerfile.js` / `dangerfile.ts` rule or a CI path filter)
- Review requirements scaled to diff size
- Test-gaming controls — load `references/detection-patterns-gaming.md`: a test-integrity norm in the instruction file, protected CI and acceptance-test paths, required checks re-run from a clean checkout, a disclosure field in the PR template

Compute the vibe-coding risk level (Low / Medium / High) with the score in the reference, or write "not inspectable" when git history is unavailable.

### Step 6: Assess human review readiness

Check for mechanisms that support taste-based quality judgment:
- Review checklists or guidelines mentioning AI-generated code
- PR review templates with quality heuristic questions
- CONTRIBUTING.md or review guides with proportionality/clarity criteria
- ADRs (Architecture Decision Records) that capture "why" for reviewers
- Style guides that go beyond formatting to address design intent

If no human review heuristics exist, the report should recommend establishing them — these smells (proportionality, coherence, clarity, appropriateness) cannot be fully automated but can be systematized through review culture.

### Step 7: Write the report

Load `references/ai-smells-gates-report-template.md` and write `ai-smells-gates-report.md` at the root of the
assessed codebase, following that structure. Populate all sections with findings from Steps 1–6. Create the
file with the file-write tool, not shell redirection, so the report validator hook runs; if it reports a
problem, fix the report and write it again. Before finishing, check that the six `##` sections are present
with their exact headings and that no template placeholder (`X/11`, `X/3`) remains.
