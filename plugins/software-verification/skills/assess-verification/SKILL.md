---
name: assess-verification
description: |
  Assess the current verification maturity of a codebase, whether its checks are shown to work, and identify gaps.
  Trigger phrases: "assess verification", "verification maturity",
  "how is my testing", "verification strategy assessment",
  "what is my verification coverage", "audit my tests", "verification effectiveness", "do my checks work"
  Optional argument: [path-to-codebase] (defaults to current directory)
allowed-tools: Read Glob Grep
---

# Software Verification Assessment

Assess the current verification maturity of a codebase. Produce a `verification-report.md` with maturity tier, component breakdown, bug-surface classification, missing oracles, exactness analysis, human review requirements, autonomy candidates, feedback loop completeness, workflow gate assessment, shift-left assessment, documentation verification, AgentOps telemetry, requirement traceability, verification effectiveness and assurance, and verification debt.

## Workflow

### Step 1: Inventory existing verification

Search the codebase given as argument (default: current directory) for verification artifacts. Record each method's
status: **present** (artifact or config on disk), **live** (a CI job or hook runs it and can fail) or **gating** (live in a required check, or wired to an automated promote/abort or alert);
present but not live is a gap. Each group lists headline signals: load its reference for per-ecosystem signals and liveness evidence. The assessment is read-only apart from writing the report: run only commands that search or read (the `grep`, `find`, `git log`, `git diff`, `git ls-files` and `gh` commands the references give; with `gh`, GET requests and GraphQL queries only); do not run the project's build, tests, scanners or verifiers, and do not edit, stage, commit or push. One exception: the artifact read of `references/verification-effectiveness-signals.md` (Step 15) fetches a report artifact, within the limits stated there, to a temporary file outside the working tree, streams it through that reference's filter and removes the file in the same command; never unpack an artifact or fetch one outside those limits. Where a reference describes a boundary probe, a secret canary, a planted violation or a mutation of code or specs, look for a job that performs it; never perform it yourself. Report a credential by file and key name; never copy a token, password or connection string into the report.

**Testing** (load `references/dynamic-testing-signals.md`):
- Test files and config: `*_test.*`, `*.test.*`, `*_spec.*`, `*.spec.*`, `test_*.*`, `test/`, `tests/`, `__tests__/`, `src/test/`; `jest.config.*`, `pytest.ini`, `pyproject.toml [tool.pytest]`, `vitest.config.*`
- Property tests: imports of `hypothesis`, `fast-check`, `proptest`, `rapid`, `QuickCheck`; stateful (reference-model) use: `RuleBasedStateMachine`, `fc.commands`, `prop_state_machine!`, `StateMachineActions`
- Fuzzing: `fuzz/fuzz_targets/` (cargo-fuzz), Go `func FuzzXxx(f *testing.F)` with `testdata/fuzz/`, libFuzzer (`-fsanitize=fuzzer`) or AFL++ (`afl-fuzz`) in build or CI config, `.clusterfuzzlite/`
- Mutation testing and coverage gates: `mutmut`, `stryker.conf.*` / `stryker.config.*`, `cargo-mutants`, `pitest` plugin (is a break threshold set?); `codecov.yml` (project and `patch` status), `diff-cover` in CI
- Concurrency and simulation: schedule exploration (`loom`, `shuttle`, `lincheck`, Coyote), deterministic simulation testing (`turmoil`, `madsim`, Antithesis); confirm a CI job enables each harness
- End-to-end, UI and non-functional budgets: `playwright.config.*`, `cypress.config.*`, visual baselines (`*-snapshots/`), accessibility checks (`@axe-core/*`, `.pa11yci`), load tests, benchmarks, Lighthouse CI or size budgets; a job that only uploads a report is a dashboard, not an oracle
- Dependencies and data: stand-ins (`moto`, WireMock `mappings/`, emulator images in compose files or CI `services:`, Testcontainers, vendor sandbox keys); data-quality tests (dbt `data_tests:`, Great Expectations, Soda, `datacontract.yaml`)
- Persisted counterexamples: `proptest-regressions/` and `testdata/fuzz/` committed (not git-ignored), fuzz crash artifacts uploaded from CI or promoted to tests

**Static analysis and formal artifacts** (load `references/static-and-formal-signals.md`):
- Linters: `eslint.config.*` (flat config; ESLint 10 no longer reads `.eslintrc*`), `biome.json`, `ruff.toml` or `[tool.ruff]` in `pyproject.toml`, `.golangci.*`, `clippy.toml`, `.clang-tidy`; glue-file linters (`shellcheck`, `hadolint`, `actionlint`, `sqlfluff`)
- Type checkers: `tsconfig.json`, `mypy.ini` or `[tool.mypy]`, `pyrightconfig.json` or `[tool.pyright]`, NullAway (Java), `<Nullable>enable</Nullable>` (C#)
- SAST / code scanning: `.semgrep/` or `.semgrep.yml`, CodeQL (`github/codeql-action/init` or default setup), `sonar-project.properties`
- Sanitizers and profiling: `-fsanitize=` flags in build configs or CI, `go test -race`, `cargo miri test`, Valgrind steps (can each fail the job?); `pprof`, `perf`, `py-spy` configurations or scripts
- Schemas and compatibility gates: `*.schema.json`, `*.proto`, `openapi.*`, `asyncapi.*`, `*.graphql`, `*.avsc`; breaking-change gates (`oasdiff breaking`, `buf breaking`); migration lint (`.squawk.toml`, `strong_migrations`)
- Contracts: assertions, `icontract`, `deal`, `invariant`; consumer-driven contracts (`pact/`, `pacts/`, Pact broker config, Stubborn Contract or Spring Cloud Contract stubs) with provider verification
- Formal specs and proofs: `*.tla` (a `*.cfg` only beside a `*.tla`), `*.als`, `*.qnt`, `*.pproj`, `*.dfy`, Lean `lakefile.*`, Rocq `_CoqProject` / `_RocqProject`, `#[kani::proof]`, `verus!`; record the CI step that runs each

**Security and supply chain** (load `references/security-signals.md`; each applicable position with no method is verification debt):
- Dependency / SCA scanning: Dependabot (`.github/dependabot.yml`), Renovate, Snyk, `npm audit`, `pip-audit`, `osv-scanner`, `govulncheck` in CI; release-age cooldown; new-dependency review; install-script policy
- Secret scanning: `gitleaks`, `betterleaks`, `detect-secrets`, `trufflehog` configs or hooks; server-side push protection
- IaC checks: scanners (`checkov`, `kics`, `trivy config`, `tflint`, `cfn-lint`), policy (`conftest`, `*.guard`, `cdk-nag`), tests (`*.tftest.hcl`); `tfsec` and `terrascan` are legacy signals
- Design-time and running-system checks: threat model files (`*.tc.json`, `ThreatDragonModels/`, pytm), dynamic security testing (ZAP, Nuclei), LLM red teaming (`garak`, `pyrit`, `promptfoo redteam`), `SECURITY.md`
- Pipeline and release: workflow lint (`zizmor`), actions pinned by full commit SHA or a workflow lockfile, least-privilege `permissions:`, trusted publishing, SBOM and provenance steps

**CI and operational** (load `references/operational-signals.md`; record each method as present, gating or absent):
- CI config: `.github/workflows/`, `.gitlab-ci.yml`
- Progressive delivery and shadow: `kind: Rollout` / `AnalysisTemplate`, Flagger `Canary`, feature-flag SDKs, traffic mirroring; note whether configuration, flag and reference-data changes take the same staged path
- Production oracles and resilience: SLOs as code, burn-rate alert rules, post-deploy smoke, synthetic checks; fail points, Toxiproxy, chaos experiments with a steady-state hypothesis, scheduled restore tests
- Evals for LLM features and agent workflows: `promptfooconfig.yaml`, `inspect_ai` tasks, `deepeval test run`, Harbor task directories (`task.toml` + `instruction.md`), `evals/`; a CI job that fails on a threshold or on a drop against a stored baseline; prompts and model IDs versioned in the repository
- Human validation channels: beta distribution (`upload_to_testflight`, `firebase_app_distribution`), preview deployments people review, exploratory test charters under `docs/`

### Step 2: Classify components

Load `references/decision-framework.md` for classification guidance, `references/verification-taxonomy.md` to name methods consistently, and `references/method-failure-modes.md` to understand risks of current methods and gaps in assurance.

Identify distinct components or modules. For each, determine (Determinism has no report column: it drives the Exactness Analysis in Step 6):

| Property | Options |
|----------|---------|
| **Archetype** | Deterministic library, CRUD/API service, User interface (web/mobile), Distributed/stateful, Safety/security kernel, ML-backed, Data pipeline, Infrastructure/IaC, Legacy monolith, Agent-written |
| **Criticality** | High (safety, security, money, core data), Medium (business logic, user-facing flows), Low (internal tools, utilities, cosmetic UI) |
| **Determinism** | Deterministic, Concurrent/distributed, Probabilistic/learned |
| **Current verification** | List which methods are already applied |

### Step 3: Classify bug-surface

Load `references/bug-surface-routing.md`. For each component from Step 2, assign a primary bug-surface
class (A–E):

| Class | Name | Route formal/sim tools? |
|-------|------|------------------------|
| A | Local invariant | Usually no — ceremony risk |
| B | Arithmetic / conservation | Yes — property tests, checked ops, bounded proofs |
| C | Protocol / concurrency | Yes — model check, deterministic simulation testing (DST), schedule exploration |
| D | Untrusted input | Yes — fuzz + sanitizers (native parsers); authorization tests + DAST (deployed HTTP/API) |
| E | Probabilistic / learned | Operational oracles, not unit formal stack |

Record evidence (spec language, domain type, failure modes), recommended verification **depth**
(floor / standard / deep, defined in the reference), and **ceremony risk** when maturity tier 4+
formal-method tools exist on Class A with no gap. Load `references/formal-evidence.md` to name the next
rung on the formality ladder (one rung at a time) and to check spec reuse before adding a second spec.

Use bug-surface to calibrate maturity expectations: Class C at maturity tier 2 with no formal path is a
critical gap; Class A at maturity tier 4 with full formal stack may be over-investment. A component is
**under-instrumented** when it is Class B, C or D and either below its mandatory floor or at maturity tier < 3.

### Step 4: Score verification maturity

Load `references/maturity-model.md` and assign a tier (0-5):

- **Tier 0**: No automated verification
- **Tier 1**: Basic tests exist, may be unreliable
- **Tier 2**: Reliable test suite with CI gating
- **Tier 3**: Generative testing + contracts/schemas
- **Tier 4**: Formal methods for critical paths + operational validation
- **Tier 5**: Evidence pipeline with replay, shadow, canary, automated promotion

Score both the overall codebase and each individual component. **Apply Step 3 bug-surface when scoring:**
list under-instrumented components on the Under-instrumented line of the Bug-Surface section; Class A at
maturity tier ≥ 4 with no identified gap → note ceremony risk. The maturity tier column and Bug-Surface section
must be consistent — do not assign tier 4 to a Class A counter without documenting why.

Count evidence, not files: an operational method counts toward Tier 4-5 only when Step 1 recorded it as
gating, and a formal artifact only when it passes **Qualifying formal evidence** in `references/formal-evidence.md`. Qualification (Step 15) is not a tier input: a tier is a ceiling, and the reference's Scoring rule says how a material qualification gap is cited on the Overall tier line and what it limits.

### Step 5: Identify missing oracles

For each component, answer: "Can we determine if the output is correct?"

Load `references/verification-taxonomy.md` for the eleven oracle types (exact, metamorphic, differential,
contract, temporal, statistical, performance envelope, replay, behavioral twin, LLM-as-Judge, human) and
when each applies.

For components with third-party integrations, load `references/dependency-twins.md` and assess:
- Which stand-in kind verifies each integration (interface mock through vendor sandbox), and what fidelity evidence exists?
- Are integration scenarios stored externally as holdout sets (inaccessible to agents)?
- Is verification measured as satisfaction (probabilistic) or boolean pass/fail?

Flag components with **no oracle at all** as critical gaps. Flag third-party integrations verified only via interface mocks as oracle weakness — agents can fabricate plausible API behavior that mocks will not catch.

For user-facing components, load `references/validation-evidence.md` and record whether the evidence is
verification-only, validation-only or both. Check the non-functional attributes table in
`references/decision-framework.md`: an attribute with no budget that can fail the build is a missing oracle.

For each oracle that exists, also rate its **strength**, not just its presence (see the "Oracle
strength" section in `references/verification-taxonomy.md`):

- **Strong**: machine-checkable, deterministic, and generalizing (property checks, contracts,
  reference/differential comparison; exact input/output only while its expectation is traced to a
  current requirement). Scales without a human in the loop.
- **Weak**: brittle or unverified (hardcoded expected values that rot as requirements change, an
  oracle copied without checking it is itself correct, satisfaction thresholds with no ground truth).
- **Reach**: an oracle the code-writing agent can also edit (no CODEOWNERS or agent deny rule on test, spec and verifier-config paths, no holdout) is not strong: write `weak (agent-writable)` in the Strength column.
  Check reach once for the repository's test, spec and verifier-config paths; where protection is missing, file one `Weak oracle` debt row naming the unprotected paths (remedy: protect them), not one row per component (Step 15 rates every judge path and reuses this row). The controls are design material ("Oracle reach" in `../design-strategy/references/gate-design-patterns-integrity.md`): do not load it to rate strength.

This matters because autonomy is capped by oracle strength: a component can have an oracle and still
be unsafe for autonomous change if that oracle is weak. Flag **oracle rot** — tests that keep passing
while no longer checking anything meaningful — as a distinct gap from "no oracle"; it is more
dangerous because it gives false confidence. Record its form: weak assertion (mutation testing finds
it) or stale expectation (only a requirement trace or a review of the expectation finds it).

### Step 6: Classify correctness feasibility

For each component, determine:

- **Exact correctness possible**: Deterministic, well-specified, finite inputs — amenable to proof or exhaustive testing
- **Statistical/empirical only**: Learned, stochastic, environment-dependent — requires approximation
- **Mixed**: Core logic is deterministic (provable) but integration is non-deterministic (empirical)

### Step 7: Determine human review requirements

Components that require human review:
- No automated oracle exists
- High blast radius (affects users, data, money)
- Ambiguous requirements (underspecified intent)
- Security/compliance boundaries
- Novel code with no regression baseline

Separate **review** (a person reads the change) from **validation** (a person uses the running product) and
record the validation channel for user-facing components. Where no automated oracle exists, load `references/agent-containment.md`
and record **containment**: its level (0-3) and what bounds it (write scope, runtime scope, reversibility), or "not inspectable". No oracle with containment below level 2 ranks first in the debt.

### Step 8: Identify autonomy candidates

Components where AI agents could iterate autonomously:
- Strong test coverage with reliable CI gating
- Type-checked boundaries preventing interface errors
- Property tests or contracts covering key invariants (for a component whose only class is A, at its mandatory floor with no identified gap: its focused unit tests)
- Low blast radius or easy rollback
- Clear, well-scoped responsibilities
- At least one strong oracle, no oracle rot flagged in Step 5, no material qualification gap (Step 15) and, for user-facing behavior, one explicit
  **validation** oracle (traced acceptance criterion, SLO or thresholded domain metric)

Load `references/agent-containment.md` and record the containment level (0-3) of the boundary the agent
would run in. A component with a weak or missing oracle is a candidate only inside a level 2+ boundary,
and then for iteration, never for unreviewed merge. Readiness: Ready = all criteria met; Near-ready = one
quick-win gap; Not ready = no strong oracle, a High-criticality component with open gaps, or a material qualification gap. Confidence =
share of the evidence inspected rather than inferred; qualification evidence that is not inspectable lowers Confidence, not Readiness.

### Step 9: Assess feedback loop completeness

Evaluate whether verification outputs can be consumed by agents for self-correction.

Load `references/feedback-loop-model.md` for maturity levels and assessment criteria, and
`references/evidence-formats.md` for the producer and consumer signals of each standard format.

Search for indicators:
- **Structured output formats**: a standard format per evidence type (SARIF, JUnit XML or CTRF, LCOV or Cobertura, CycloneDX or SPDX; tool-specific JSON still counts; ITF traces or Kani concrete-playback tests for formal tools) **and** a step that consumes it; a report nothing reads is write-only evidence
- **CI artifact storage**: Upload steps in CI config (actions/upload-artifact, artifacts: paths)
- **API accessibility**: GitHub Checks API usage, status check webhooks, CI notification configs
- **Agent re-execution triggers**: Workflow dispatch events, re-run-failed-jobs triggers, bot-triggered re-runs (not test-level auto-retries)
- **Failure attribution**: Error formatters that include file paths and line numbers, PR annotations
- **Reproducibility and output budget**: seeds, schedules, traces or recordings stored for randomized, concurrent and end-to-end failures; quiet or summary reporters with a fixed greppable failure prefix and detail in log files
- **Agent-accessible observability**: Local observability stack (Loki, Prometheus, Tempo, Vector), queryable logs/metrics/traces, per-worktree app isolation
- **Agent-observable UI and scanners**: browser or device automation exposed to the agent (Playwright MCP or CLI, Chrome DevTools MCP, Maestro MCP) with UI evidence (trace, video, screenshots) stored as CI artifacts; a scanner MCP server in the project MCP config, or a post-write hook running the scanner

For each verification method found in Step 1, classify its feedback loop level (0-3):

| Method | Output format | Routable? | Feedback loop level |
|--------|--------------|-----------|---------------------|
| ... | ... | ... | ... |

Overall level = the lowest level among merge-gating checks (tests, types, lint). Flag methods at Level 0-1 as gaps: verification exists but agents cannot act on its results.

### Step 10: Assess workflow gate placement

Identify all human review and approval checkpoints in the development workflow:

- **PR review requirements**: Branch rules (rulesets or classic branch protection), CODEOWNERS and whether owner review is required, required approvals count
- **Deployment gates**: Manual approval steps in CI/CD, environment protection rules
- **Change advisory**: CAB processes, architecture review boards referenced in docs
- **Compliance gates**: Security review requirements, audit sign-offs
- **Agent review**: reviewer config in the tree (`.coderabbit.yaml`, `REVIEW.md`, `.cursor/BUGBOT.md`, `.pr_agent.toml`, a `## Code Review Rules` section in `AGENTS.md`, `.claude/approvals.yml`: a rule with `claude: approves` lets the agent's approval count, `claude: blocks` fails the check, `mode: observe` enforces nothing), a review action in CI, or a `copilot_code_review` rule. Classify each as **advisory** (comments only, the default for hosted reviewers) or **enforcing** (a required check fails on its findings, or policy counts its approval); only enforcing review is a gate
- **Agent approval prompts**: per-action permission prompts, allow/deny rules, auto-approval and sandbox settings in agent config (e.g. `.claude/settings.json` `permissions`); read them with `references/agent-containment.md`

Load `references/gate-integrity.md`. Branch rules and required-approval counts live in the hosting
platform, not the working tree: read them with the `gh api` probes in that reference (rulesets first,
then classic branch protection). If `gh`/network is unavailable, mark these "not inspectable from
working tree" rather than assuming they are absent.

For each gate, evaluate (risk class: Criticality High with a safety, regulatory or irreversible effect → Critical; other High → High; Medium → Medium; Low → Low):

| Gate | Risk class | Enforced or advisory | Throughput concern (review latency and rejection rate if estimable) | Actionable feedback? | Recommendation |
|------|------------|----------------------|---------------------------------------------------------------------|----------------------|----------------|
| ... | ... | ... | ... | ... | Keep / Automate / Remove / Add |

Identify:
- **Bottleneck gates**: Required human review on low-risk changes where CI is authoritative
- **Missing gates**: High-risk components with no human checkpoint; configuration, flag, policy-data or generated-file
  changes that reach production without validation, staged rollout or review (`../design-strategy/references/config-change-safety.md`)
- **Duplicate gates**: Same validation done by both CI and human reviewer
- **Bypassable gates**: Local-only checks an agent can skip (`git commit --no-verify`, push without CI).
  A gate that only fires client-side is not enforceable — the authoritative gate must be server-side
  (ruleset or branch protection + required status checks). Flag any check that exists only as a skippable local hook.
- **Masked and unreliable gates**: failure masks (the "Binding: unmasked" list in `references/gate-integrity.md`), skipped
  required jobs, stale-base gates and retry-masked flakes; estimate flake rate from run history, never from configuration
- **Theater gates**: Approvals the human cannot realistically evaluate (near-100% approval rate, high-volume agent
  permission prompts, diffs too large to read)
- **Agent-only or LLM-only gates**: an agent's approval can satisfy the only required approval on a High or Critical path,
  or a risk class (for example security) is checked only by an LLM reviewer; require a deterministic check underneath

### Step 11: Assess shift-left positioning

Evaluate whether checks run at the earliest possible point in the development loop.

Load `references/shift-left-model.md` for the tier model and indicators.

Search for shift-left indicators:
- **Pre-commit and pre-push hooks**: `.pre-commit-config.yaml`, `prek.toml`, `.husky/`, `lefthook.yml`, `.git/hooks/`
- **Post-tool-use and completion hooks**: Agent hook configs running checks after each file write; a hook that blocks "done" until checks pass (e.g. a `Stop` hook in `.claude/settings.json`)
- **Watch mode / focused tests**: `jest --watch`, `vitest`, `bacon` or `watchexec` (legacy: `cargo-watch`), `pytest-watcher`, scripts for changed-files-only test runs
- **Editor-time checks**: LSP config, IDE settings running type checker on save

For each verification method found in Step 1, classify its current execution tier (T1-T4):

| Check | Current tier | Ideal tier | Shift-left gap? |
|-------|-------------|-----------|-----------------|
| ... | ... | ... | ... |

Flag checks that run only at T3-T4 but could run at T1-T2 (e.g., type checking only in CI, no pre-commit hooks, no focused test mode).
Then map the inventory to the eight lifecycle stages (same reference) and list every applicable stage with no check as a gap.

### Step 12: Assess documentation verification

Evaluate whether documentation stays synchronized with code through automated checks.

Load `references/documentation-verification.md` for assessment dimensions and maturity levels.

Search for indicators:
- **Auto-generation**: OpenAPI/Swagger from annotations, TypeDoc, rustdoc, Sphinx autodoc, `protoc-gen-doc`
- **Doc build in CI**: Docs site build step that fails on errors, broken refs, missing pages
- **Link validation**: `lychee`, `markdown-link-check`, `linkinator`; internal links gated per PR, external links on a schedule
- **Example and procedure testing**: `doctest` (Python/Rust), tested code blocks in Markdown (Sybil / `pytest --markdown-docs`, Twoslash, `markdown-exec`); README quickstart or runbook commands executed in CI
- **Schema-doc sync**: OpenAPI validated against implementation, generated client docs
- **Deterministic drift checks**: generated docs regenerated and diffed in CI (`git diff --exit-code`, `terraform-docs --output-check`, `cog --check`); doc-comment lint (`eslint-plugin-jsdoc`, `pydoclint`, `#![deny(missing_docs)]`)
- **Doc freshness**: PRs requiring doc updates alongside code changes, stale-doc detection
- **ADR/changelog enforcement**: ADR templates for architectural changes, changelog entries per PR
- **Agent instruction files**: `AGENTS.md` / `CLAUDE.md` / rules files validated against the repo (an instruction-file linter, or CI running the documented commands); run the self-check in the reference and list missing paths

Classify the overall documentation verification level (0-3) with the maturity table in the reference.
Flag Level 0-1 as a risk: stale docs become a fabrication vector for agents relying on them for context.

### Step 13: Assess AgentOps telemetry

Evaluate whether verification outputs are observable and measurable at the operational level.

Load `references/agentops-telemetry.md` and `references/agentops-telemetry-assessment.md` for telemetry streams and assessment criteria.

Search for indicators of operational visibility into verification:

- **Trajectory telemetry**: OpenTelemetry GenAI spans or ATIF trajectories, OTLP collector config, tool call tracking, session metadata (agent CLI telemetry is ignored in project settings and read from user or managed settings or the launch itself: check CI workflow `env:` and agent launch flags; when it is not set there, record "not inspectable", do not score it absent)
- **Cost telemetry**: CI timing visibility, token usage tracking, billing alerts or budget configs
- **Quality telemetry**: Coverage trend tracking, flake dashboards, defect rate monitoring, mutation testing reports
- **Autonomy compliance telemetry**: Audit logs, override tracking, escalation frequency logging
- **Domain telemetry**: Business-outcome instrumentation, funnel/conversion analytics, anomaly thresholds on domain KPIs — the stream that catches silent failures (green infra, broken behavior)

For each of the five streams, classify the current level (0-3) with the per-stream rubric in the assessment reference, record its
key gaps and their impact on verification improvement, then assign the overall observability level (0-3) from the same reference.

Flag critical gaps: verification that cannot be improved because there is no measurement of its effectiveness.
Observability is not evaluation: traces without an eval gate make an agent workflow visible, not decidable.

### Step 14: Assess requirement traceability

Evaluate whether intent traces to evidence: requirement → acceptance criterion → test → code → result.
**Load `references/traceability-model.md` before scoring** — it defines the 0-3 maturity levels and the
three RTM properties; do not invent your own scale.

Search for these signals:

- **Requirement anchors**: `docs/requirements/`, `docs/specs/`, `.kiro/specs/*/requirements.md`, `specs/*/spec.md`, `openspec/specs/`, EARS-style statements, structured issue templates
- **Executable acceptance criteria**: Gherkin `.feature` files and BDD step definitions (Cucumber, Behave, godog, Reqnroll; SpecFlow packages are a legacy signal); tests whose name or tag carries the requirement ID; property-based tests linked to the acceptance criterion they check
- **PR → issue links**: this lives in git history, not the working tree — use `git log` (e.g.
  `git log --oneline -50`) and, if available, `gh pr list`. A valid link is a closing keyword
  (`Closes #123`, `Fixes #123`), a bare `#123`/`Refs:`, or a tracker key (e.g. `PROJ-123`). Sample
  recent merges and report the fraction lacking any link rather than asserting a number you cannot compute.
  If git history or `gh` is unavailable, mark this signal "not inspectable" rather than guessing.
- **Coverage-by-requirement**: any report mapping requirements to tests (not just lines to tests)
- **Trace tooling**: Kiro (`.kiro/specs/<feature>/`), Spec Kit (`.specify/`, `specs/<NNN-feature>/`), OpenSpec (`openspec/specs/`, `openspec/changes/`), BMAD Test Architect `bmad-tea-trace`, AI-DLC; docs-as-code tracers (OpenFastTrace tags, StrictDoc `*.sdoc`, Sphinx-Needs, TRLC `*.rsl`); compare last-commit dates of specs and the code they govern

Classify the overall level (0-3). Assess the three RTM properties (scope verification, impact analysis,
test sufficiency) and flag the failure each gap allows. Flag Level 0-1 as critical: **intent drift** is
caught only by slow, fully-human review, which cannot keep pace with agents.

### Step 15: Assess verification effectiveness and assurance

Steps 1-14 established which checks exist and are enforced; this step asks what retained evidence shows that they work. Load `references/verification-effectiveness.md` for the qualification statuses, the rows to rate, the depth each risk class and bug-surface class calls for and the evidence rules, and `references/verification-effectiveness-signals.md` for the inspection signals and gap rules of the seven dimensions (execution completeness, fault-detection effectiveness, behavioral discrimination, gate independence, reviewer qualification, evidence traceability and freshness, verification boundedness).
For each row the first reference selects (the checks a Critical or High risk component or an autonomy candidate rests on, each enforcing reviewer, the protection of the judge paths, each agent loop), keep its enforcement status and record one qualification status (`unqualified`, `partially qualified`, `qualified`, `stale`, `not inspectable`, `not applicable`) with its scope, evidence reference and revision, last qualified date, observed scope, gap and remediation. Work from versioned configuration, history and retained evidence only (Step 1 rule): never run a test, mutant, probe, baseline comparison or fault injection to produce evidence, and never record a result you did not read. Then apply the qualification rules of `references/maturity-model.md` to the Overall tier line (Step 4) and to the Readiness of each candidate (Step 8).

### Step 16: Consolidate verification debt

Roll up every gap surfaced in Steps 1-15 (methods present but not live, unchecked security positions, missing/weak oracles, oracle rot, validation gaps, under-instrumented bug-surfaces, missing or bypassable gates, feedback-loop gaps, shift-left and stage gaps, doc-verification gaps, telemetry blind spots, traceability gaps, qualification gaps) into a single ticketable backlog. This is consolidation, not new analysis — collect findings already made.

For each entry produce: ID, component, debt type, severity, current → required state, and remediation. One row = one liability = one fileable issue: a liability that several sections surfaced (oracle, gate, effectiveness) is one row under the type that already names it, cited by its ID from each. If a `verification-report.md` already exists at the root, read its debt table and its Highest ID issued line first: an open liability keeps its ID, a new one takes the next number after the highest ID on that line or in the table (a report from an earlier version has the table only), and no ID is reused or renumbered. Write that line in the new report with the highest ID issued so far, never lower than the value read.
Severity: High = high-criticality component with no/weak oracle, a gap that lets silent regressions ship, or a material qualification gap; Medium = business logic with partial coverage; Low = utilities/cosmetic. A row that Step 15 surfaced takes the Severity rule of `references/verification-effectiveness.md`. Order the backlog by severity. Note that rows can be exported as issues/Jira tickets with a `verification-debt` label.

### Step 17: Write the report

Load `references/report-template.md` for the output structure.

Write `verification-report.md` at the root of the assessed codebase, following the template and including all sections assessed in Steps 1-16 (maturity tier through verification debt). Create it with the file-write tool, not shell redirection, so the report validator hook runs; if it reports a problem, fix the report and write it again. Before finishing, check that all fifteen `##` sections are present with their exact headings, that the Verification Effectiveness and Assurance rows sit in one table with the template's columns, that every Qualification cell starts with one of the six statuses, that on every row except a `not applicable` one the Risk class starts with Critical, High, Medium or Low and the Enforcement with `live`, `gating` or `enforcing`, that every `qualified`, `partially qualified` or `stale` row has a qualified scope, an evidence reference and a last qualified date, that every `unqualified` row whose Gap starts `failed:` has an evidence reference, that every count on the Qualified checks line matches the rows (N excludes `not applicable`), that the Verification Debt section has its Highest ID issued line with an ID (never `VD-n`) no lower than the value read in Step 16 or any ID in the table, that each material qualification gap is cited by its debt ID on the Overall tier line and makes its component Not ready, and that no template placeholder (`X/5`, `X/3`, `X/N`, `[Tier Name]`, `[Level Name]`) remains.
