---
name: assess-readiness
description: |
  Assess the AI readiness of a codebase and produce an autonomy maturity map.
  Trigger phrases: "assess readiness", "how AI-friendly is this codebase",
  "autonomy maturity", "readiness score", "AI readiness assessment",
  "how ready is my codebase for AI agents"
  Optional argument: [path-to-codebase] (defaults to current directory)
allowed-tools: Read Bash Glob Grep
---

# Codebase AI Readiness Assessment

Produce an autonomy maturity map for the target codebase. The output is a `readiness-report.md` file containing a numeric score, category breakdown, workflow artifact summary, collaboration effectiveness assessment (including an alignment note when practices and score diverge), recommended autonomy level, blockers, and a prioritized roadmap.

## Workflow

### Step 1: Discover the codebase

Use Glob and Grep to understand the project. Treat the optional `[path-to-codebase]` argument as the root for discovery and for the report (default: current directory). The assessment is read-only apart from writing the report: run only commands that search or read (the `grep`, `find`, `git log`, `git diff`, `git ls-files` and `gh` GET commands the references give); do not run the project's build, tests, scanners or verifiers, and do not edit, stage, commit or push. Where a reference describes a boundary probe, a secret canary, a planted violation or a mutation of code or specs, look for a job that performs it; never perform it yourself. Report a credential by file and key name; never copy a token, password or connection string into the report.

- Identify language(s) and framework(s) from package manifests (`package.json`, `Cargo.toml`, `go.mod`, `pyproject.toml`, `pom.xml`, `*.csproj`); several units with their own manifest, or a root below the repository root: see Monorepos in `references/scoring-rubric.md`
- Find CI configuration (`.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`, `.circleci/`)
- Find pre-commit hooks (`.pre-commit-config.yaml`, `.husky/`, `lefthook.yml`, a versioned hooks directory set by `core.hooksPath` such as `.githooks/`)
- Find tests (`test/`, `tests/`, `__tests__/`, `src/test/`, `*_test.*`, `*.test.*`, `*_spec.*`, `*.spec.*`, `test_*.py`)
- Find documentation (`README.md`, `docs/`, `CHANGELOG.md`, `ADR/`, `adr/`)
- Find type configuration (`tsconfig.json`; Python: `mypy.ini`, `pyrightconfig.json`, or `[tool.mypy]` / `[tool.pyright]` in `pyproject.toml`; Java: NullAway or JSpecify in the build file; C#: `<Nullable>` in `*.csproj`)
- Find containerization (`Dockerfile`, `compose.yaml` or legacy `docker-compose.yml`, `.devcontainer/`, `flake.nix`, `mise.toml`)
- Find Infrastructure as Code (`cdk.json`, `cdktf.json`, `terraform/`, `*.tf`, `*.tofu`, `Pulumi.yaml`, `template.yaml` (SAM), `*.bicep`, `cloudformation/`, `Chart.yaml`, `kustomization.yaml`, Kubernetes manifests) and its tests (`*.tftest.hcl`, CDK assertions, `*.guard`)
- Find schemas and contracts (`*.proto`, `openapi.*`, `asyncapi.*`, `*.graphql`, `*.schema.json`, `swagger.*`)
- Find agent surfaces in every harness format (instruction files, rule files, skills, subagents, hooks, settings, MCP servers) — load `references/agent-surfaces.md` for the path table
- Find execution plans (`docs/plans/`, `docs/exec-plans/`, `PLANS.md`)
- Find workflow artifacts: requirements/specs (`docs/requirements/`, `docs/specs/`, `requirements/`, `specs/`, `.kiro/specs/`, `openspec/`), design (`docs/design/`, `design/`), review learnings (`docs/reviews/`, `docs/learnings/`) — load `references/workflow-artifacts.md`
- Find config documentation (`.env.example`, `config.schema.json`)
- Find ownership files (`CODEOWNERS`, `OWNERS`)
- Find module boundary enforcement (boundary-linter configs, structural tests)
- Find templates and generators (`plop`, `hygen`, cookiecutter, `.template` files)
- Find agent containment config (sandbox and permission keys, pre-tool hooks, bypass flags in CI, scripts and docs) — load `references/agent-containment.md`
- Find agent environment setup (`.github/workflows/copilot-setup-steps.yml`, `.cursor/environment.json`) and task intake (`.github/ISSUE_TEMPLATE/` issue forms)
- Measure file size distribution: count lines across source files deterministically (glob source files + `wc -l`, excluding vendored/generated/build dirs), not by eyeballing a few. Report the share of files under 300 lines (the "good" target in category 2.15), the count over 500 lines, and the largest file. The two thresholds are distinct: 300 is the per-file comprehension target; 500 marks a file large enough to consider splitting.

### Step 2: Assess each category

Evaluate 15 categories. Load `references/category-definitions.md` and `references/category-definitions-agent.md` for detailed signals. Also load `references/agent-contributor-model.md` for the framing principles.

**2.1 Structure and modularity**
- Directory organization clarity
- Module/package boundaries (separate packages, clear exports)
- Naming conventions consistency
- Absence of circular dependencies
- Architectural isolation (sandboxed execution, containerized components, WASM modules)
- Separation of stable vs experimental services/components
- Mechanically-enforced boundaries (custom linters, structural tests, dependency direction checks in CI)
- Maintainability budgets (complexity, duplication and dead-code limits enforced in CI, ideally as ratchets)

**2.2 Documentation**
- README presence and completeness
- Inline documentation / docstrings
- API documentation (generated or manual)
- CHANGELOG or commit convention

**2.3 Testable boundaries**
- Test file count vs source file count (ratio)
- Test isolation (unit vs integration separation)
- Dependency injection or seam patterns
- Test doubles confined to system boundaries; fixtures or factories for test data
- Mutation testing on critical modules (coverage alone can be met by tests that assert nothing)

**2.4 CI reliability**
- CI config exists and is non-trivial
- Number of distinct checks/jobs
- Coverage reporting configured
- Required checks on the default branch (rulesets or branch protection, read with `gh api`; mark "not inspectable" without access)
- Flakiness handling: retries that hide flakes (`--reruns`, `jest.retryTimes`, CI `retry:`) count against reliability; flake reporting plus a tracked quarantine list counts for it
- Verdict integrity: no failure masks on required steps (`continue-on-error`, `allow_failure`, `|| true`); merge queue (`on: merge_group`) or branches required up to date before merge
- Shift-left checks present (pre-commit hooks, focused test scripts, watch mode configs)
- Test impact analysis (run only affected tests: pytest-testmon, Jest `--changedSince` in CI or `--onlyChanged` locally, CloudBees Smart Tests) — keeps feedback fast as agent-generated test volume grows

**2.5 Typing strength**
- Type annotations coverage
- Strict mode enabled (TypeScript `strict`, on by default from 6.0; `strict = true` in mypy; `typeCheckingMode = "strict"` in pyright; NullAway at error level; C# nullable context)
- Absence of escape hatches (`any`, `type: ignore`, `as unknown`)
- Typed API boundaries (request/response types)
- Domain invariants in types: newtype or branded IDs and amounts, parse-at-the-boundary, states as typestate or discriminated unions

**2.6 Deterministic environment and deployment**
- Reproducible environment (Docker, Nix, devcontainer, mise)
- Seed data or fixtures for local development
- Local stand-ins for external services (emulators, record/replay stubs, vendor sandboxes) so integration tests run inside the agent sandbox without production credentials
- Environment template (`.env.example`, `.env.template`)
- Single-command setup documented; unattended agents get the same environment (agent setup file or devcontainer installs dependencies and runs the test command)
- Infrastructure as Code (AWS CDK, Terraform/OpenTofu, Pulumi, CloudFormation, Bicep, Kubernetes manifests or Helm)
- IaC tested (module tests, policy rules, manifest validation; `cdk synth` or `terraform plan` alone is validation, not a test)
- Deployment codified in version control (not manually provisioned)

**2.7 Architecture decisions**
- ADR directory exists with entries
- Design documents or RFCs
- Clear ownership boundaries (CODEOWNERS)
- Enforced decisions: a documented decision traces to the mechanical check enforcing it (ADR ↔ fitness function/lint rule)
- Living decisions: ADRs carry Status + dates; superseded decisions linked, not deleted

**2.8 Machine-readable intent**

Load `references/spec-first-artifacts.md` for the spec-first checklist, scoring bands, and cap rule.

- Schemas (JSON Schema, protobuf, OpenAPI, GraphQL SDL)
- Contracts (pre/postconditions, invariants, assertions)
- Property-based tests
- Formal specifications and proofs (TLA+, Alloy, Dafny, Lean or Rocq projects, verifier annotations such as Kani harnesses)
- Executable acceptance criteria (EARS-style requirements turned into Gherkin/BDD scenarios, tests whose name or tag carries the requirement ID, or property tests linked to the criterion they check)
- **Spec-first artifacts**: stable requirement IDs (`REQ-*.md`, `spec/requirements/`, a spec-driven toolkit layout such as `.kiro/specs/`, `specs/*/spec.md` or `openspec/specs/`, or requirements kept beside the code where the root README or an instruction file declares them), executable criterion per active requirement, pure core separated from IO/adapters, determinism ports where simulation applies
- Requirement quality and lifecycle: criteria in a constrained syntax with no open questions; specs updated when the governed behavior changes — load `references/requirement-quality.md`
- Requirement traceability — guards against intent drift. File-based signals (requirement dirs, tests tagging requirement IDs, a requirement-coverage report) are found with Glob/Grep; the PR→issue link signal lives in git history, so check it with `git log` (closing keywords like `Closes #123`, bare `#123`, or tracker keys). If git history is unavailable, mark the PR-link signal "not inspectable" rather than scoring it absent.
- Regenerative readiness (components definable by specs/tests, rebuildable without loss)

Apply the **cap rule** from spec-first-artifacts when scoring: strong schemas/property tests without requirement files or executable criteria → cap 2.8 at 60.

**2.9 Progressive context disclosure**
- Agent instruction file in any harness format, with no shadowed copy (`references/agent-surfaces.md`); its size and contradictions between copies are scored once, under 2.13
- Layered documentation (root README -> CONTRIBUTING -> per-folder READMEs)
- Cross-links between documents
- Clear entry point for newcomers (human or agent)
- Plans as first-class versioned artifacts (execution plans, progress logs, decision logs in-repo)
- Instruction file links to the decision corpus (ADRs, specs, `.feature` files), not just file locations

**2.10 Hidden state and magic**
- Environment variables documented in one place (`.env.example`, config schema)
- No implicit defaults that change behavior across environments
- Feature flags and runtime config are explicit and documented
- No framework "magic" without corresponding documentation

**2.11 Repository-scale reasoning**
- Consistent naming across modules (same concept = same term)
- No synonyms for the same abstraction (handler/processor/manager)
- Predictable file patterns (same structure in each module)
- One canonical way to build, test and deploy (a single command each)

**2.12 Failure mode legibility**
- No swallowed exceptions or silent fallbacks
- Error messages include what failed, where, and what to do next
- Failures are loud and early (fail-fast patterns)
- Logging is structured and actionable
- Lint/CI error messages contain agent-targeted remediation instructions (what to fix, not just what failed)
- Machine-readable check output (JUnit XML, SARIF, coverage reports) stored per run

**2.13 Feedforward surfaces**

Load `references/feedforward-surfaces.md` for detailed scoring signals.

- Instruction files: verified commands, non-inferable project rules, no configuration smells — load `references/instruction-file-quality.md`; do not score by rule count
- Strict type checking with few escape hatches
- Module boundary enforcement via linter or structural tests
- Pre-commit hooks running type checker + linter + formatter per-file
- Non-bypassable hooks (agent config denies `--no-verify`; the server-side required checks are scored once, under 2.4)
- Agent containment: a boundary enforced outside the model (OS sandbox or isolated runner, deny rules, pre-tool hooks that can deny); report its level (0-3) from `references/agent-containment.md`
- Prohibitions written in instruction files are backed by an enforced control (permission rule, sandbox, hook, linter, CI check)
- Templates and generators for common file patterns
- Security scanners in pre-commit or per-file hooks

**2.14 Compound engineering readiness**

Load `references/compound-engineering.md` and `references/workflow-artifacts.md` for detailed scoring signals, and the infrastructure signals table of `references/collaboration-metrics.md` for the measurement enablers.

- Instruction file maintained from corrections (rules added after mistakes, obsolete rules removed, named paths and commands still resolve)
- Custom skills or packaged workflows for repeated tasks
- Workflow artifact directories (plans, specs, design, review notes) with recent, feature-scoped content
- Hooks that enforce conventions discovered through past mistakes
- Tests encoding past bugs as regression checks
- Evidence of maintenance (instruction files reviewed when tooling changes, hooks matching current tooling)
- Durable surfaces exist where lessons can land (not just ephemeral chat/PR comments)

**2.15 Context engineering friendliness**

Load `references/context-engineering.md` for detailed scoring signals.

- File size distribution: 90%+ files under 300 lines (good), many >500 lines (problematic)
- Layered documentation from root README to module-level docs
- Clear entry points and explicit module exports
- Retrieval-friendly naming: no generic names (utils, helpers, misc), consistent terms
- Structured headings in documentation for searchability

### Step 3: Score each category

Load `references/scoring-rubric.md` for scoring criteria.

Assign each category a score from 0-100, a whole number:
- 0-25: Absent or minimal
- 26-50: Basic, inconsistent
- 51-75: Good, mostly consistent
- 76-100: Excellent, systematic

### Step 4: Calculate overall score

The overall score is the weighted sum of the 15 category scores, rounded to the nearest integer, a
half up (0-100): multiply each score by its weight in `references/scoring-rubric.md` and add the
products. The Category Breakdown rows of the report carry the same 15 scores.

### Step 5: Determine autonomy level

Load `references/autonomy-levels.md` and map the overall score to L0-L5. Then apply every rule in its
**Caps and prerequisites** table and name each one that fired in the report. Rules do not stack:
recommend the lowest level any one rule allows.

- No CI job runs the test suite before merge (Missing basics, which caps only on what can be read): at most **L1**.
- **2.8 Machine-readable intent** below 51, or spec-first artifacts absent (no requirement files and
  no executable acceptance criteria per `references/spec-first-artifacts.md`): at most **L3**.
- **2.3 Testable boundaries** below 51: at most **L3**.
- If a `verification-report.md` exists in the codebase, date it ("Date the report" in the reference)
  and read its Missing Oracles section: a weak or missing oracle on a critical component means at
  most **L3**.
- In the same report, read the rows of its Verification Effectiveness and Assurance table, not the
  summary on its Overall tier line. A material qualification gap (Enforcement gating or enforcing,
  Risk class Critical or High, Qualification unqualified or stale) means at most **L3**. When the
  score maps to L3 or higher it is also a blocker with the row's `VD-n` debt ID; below L3 it blocks
  L4, not the next level, and the rule did not fire.
- When the score maps to **L4** or **L5** and no such gap is listed, qualification of the critical
  checks may not be established: no `verification-report.md`, a report with no such section (from an
  earlier plugin version: recommend re-running the verification assessment) or with no row in it,
  or a Critical or High risk row that is rated not inspectable, or that is unqualified or stale with
  Enforcement only live, also written `live (required checks not inspectable)` (cite its `VD-n`).
  Do not cap: name the level provisional on the cap line and list "qualification of critical checks
  to confirm" as a blocker. At a score of 91+ the L5 prerequisite "Strong oracle on every critical
  path" is then not inspectable: **L4**.
- Oracle strength unknown (no `verification-report.md`, and 2.3 and 2.8 found no property, contract
  or reference checks and no gating mutation testing on critical modules): one level below the
  score-mapped level.
- Score 91+ but an L5 hard prerequisite is missing: recommend **L4**. "Strong oracle on every
  critical path" is not met while a component the verification report rates Criticality High has
  no matching qualification, as that prerequisite defines it (a row for another component, check
  or property does not count, and neither does a missing row): name the component under Blockers.

Containment (`references/agent-containment.md`) is scored inside 2.13 only. Here it never raises or
lowers the mapped level, except as the L5 hard prerequisite (containment level 3): record its level
and evidence. No in-repo containment config is "not inspectable", not absent.

### Step 6: Identify blockers

For the current autonomy level, identify what specifically prevents moving to the next level. Be concrete: name missing files, missing configurations, weak categories, and each minimum requirement that is not met, at every level up to and including the next one (`../generate-roadmap/references/level-transitions.md`).

Always list: each rule that lowered the level in Step 5 and the gap behind it; when the score maps
to L3 or higher, each material qualification gap by its `VD-n` debt ID (once, when the same ID also
fired the weak-oracle rule), and below L3 one closing line "Blocks L4, not the next level: VD-n, …";
any qualification still to confirm; when the score is 91
or higher, each missing L5 hard prerequisite; when the recommended level is L3 or higher,
containment below level 2 or not inspectable (a blocker for unattended operation, L4+); and, at any
level, a bypass flag outside an isolated runner or agent jobs with unrestricted network and deploy
credentials (`references/agent-containment.md`).

### Step 7: Assess collaboration effectiveness

Load `references/collaboration-metrics.md`. Identify the agent cohort from explicit markers (author,
branch prefix, co-author trailer, disclosure) before measuring; never infer authorship from style.
Measure, estimate or mark "not measured" for first-pass acceptance, iteration cycles per task, and
post-merge rework. Note infrastructure enablers (PR templates with evidence and owner fields, issue
forms, triage and agent labels, PR size bound, AI contribution policy, review rubrics, learning docs). Produce 2-4 recommendations to start
or improve tracking aligned with the recommended autonomy level. Apply the **Alignment note**
from `references/autonomy-levels.md` when collaboration signals and score diverge.

### Step 8: Generate roadmap

Produce a prioritized list of 5-10 recommended actions. For each action:
- What to do (specific and actionable)
- Which category it improves
- Estimated effort (small/medium/large)
- Expected score impact

When a blocker carries a verification debt ID (`VD-n`), cite the ID in the action instead of
restating the liability, and rank first the smallest action that clears a cap or a blocker of the next level.

When the recommended autonomy level is **L2**, load
`../generate-roadmap/references/l2-to-l3-hinge.md` and prioritize paired codebase +
repo-enabler items in the roadmap table.

If Step 7 flagged **practices ahead of codebase**, weight actions toward verification, types,
and CI. If **codebase ahead of practices**, load `../generate-roadmap/references/l2-to-l3-hinge.md`
if it is not loaded yet and weight toward an instruction file, a plans dir, and collaboration
tracking from its repo-enabler table.

### Step 9: Write the report

Load `references/report-template.md` for the required sections and tables. Write `readiness-report.md`
in the codebase root with the file-write tool, not a shell redirect (the report validator only sees
file-write events, and it does not run in every client). Write the **Alignment note** under
**Collaboration effectiveness** after completing Step 7.

Then re-read the file and confirm: the seven H2 headings exactly as in the template, a
`**Score: N/100**` line, a `**Level: L0-L5 …**` line, the `**Autonomy cap applied:**` and
`**Containment:**` lines, all 15 category rows under their template names with a 0-100 score, a
score that is the weighted sum of those 15 row scores, rounded to the nearest integer, a half up
(add them up again from the rows as written, with the weights of `references/scoring-rubric.md`), and a
level that is above neither the level the score maps to nor a limit named on the cap line. Fix and
rewrite if anything is missing or inconsistent.
