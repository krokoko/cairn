---
name: design-strategy
description: |
  Design a verification strategy for specific components to unlock more autonomy.
  Trigger phrases: "design verification strategy", "what verification do I need",
  "verification plan", "how to verify this component",
  "unlock autonomy for this module", "what tests should I add"
  Optional argument: [component-name-or-path] (defaults to full codebase)
allowed-tools: Read Bash Glob Grep
---

# Design Verification Strategy

Design a tailored verification strategy for specific components or the full codebase. Produces a `verification-strategy.md` with per-component recommendations, oracle strategies, evidence pipeline design, and an implementation roadmap.

## Workflow

### Step 1: Load prior assessment

Search for `verification-report.md` in the codebase. If it exists, read the component breakdown, maturity tier, and identified gaps. Date it first (`git log -1 --format='%h %cs' -- verification-report.md`; what changed since: `git diff --stat <commit>`; no commit of it, or edited since: `find . -newer verification-report.md -type f -not -path './.git/*'`): when checks, CI or the components in scope changed after it, say so on the strategy's **Source report** line and recommend re-running `/assess-verification` first. Each later step names the report section it consumes; the Verification Debt rows seed the roadmap (keep their IDs). Load `../assess-verification/references/verification-effectiveness.md` for the qualification statuses and evidence rules, and read the report's Verification Effectiveness and Assurance section: its `unqualified`, `partially qualified` and `stale` rows seed the qualification experiments (Step 7). A report without that section comes from an earlier plugin version: treat qualification as not assessed (neither qualified nor unqualified), say so and recommend re-running `/assess-verification`. This skill designs and never runs the project's build, tests, scanners, mutation or fault injection: qualification experiments are recommendations for the team to run as isolated jobs.

If no report exists, perform a lightweight discovery:
- Identify main components/modules from directory structure
- Check for existing tests, CI, type checking
- Classify each component by archetype and criticality

### Step 2: Scope target components

- If the user specified a component path or name, focus on that component.
- Otherwise, prioritize components by: (1) high criticality with low verification, (2) hotspots — files that are large or complex and change often, where the next changes are most likely to land, (3) autonomy candidates that need one more layer, (4) components with missing oracles.
- Rank hotspots from history, not opinion: `git log --since="12 months ago" --name-only --pretty=format: | grep -v '^$' | sort | uniq -c | sort -rn | head -20`, crossed with file size (`wc -l`) or a complexity report where one exists. If `git rev-parse --is-shallow-repository` prints `true`, mark the signal "not inspectable".
- Assign each component a **risk class**: Criticality High with a safety, regulatory or irreversible effect → Critical; other High → High; Medium → Medium; Low → Low.

### Step 3: Apply decision framework

Load `references/hybrid-strategies.md` for archetype-to-stack mappings.
Load `references/toolchain-catalog.md`, `references/toolchain-catalog-ecosystems.md` and `references/toolchain-catalog-operate.md` for ecosystem-specific tool recommendations.
Load `references/formal-proof-routes.md` before recommending SMT-backed or deductive proof: state the proof-depth rung (1-3), how the proof attaches to the shipped code, and the trusted base.

For each target component:

1. **Identify archetype**: Deterministic lib, CRUD service, user interface, distributed/stateful, safety kernel, ML-backed, data pipeline, infrastructure/IaC, legacy monolith, agent-written
2. **Look up recommended stack**: From the hybrid strategies reference
3. **Diff current vs recommended**: What already exists? What is missing?
4. **Produce specific recommendations**:
   - Which tools/libraries to add
   - Which files to create or modify
   - Estimated effort (small/medium/large)
   - Expected impact on verification maturity

### Step 4: Design oracle strategy

Load `references/oracle-patterns.md`. Load `references/test-design-techniques.md` to choose the
cases each oracle is exercised with (boundaries, decision rules, state transitions, pairs), and
`references/oracle-patterns-sourcing.md` when no oracle exists yet, for rewrites and ports, and for
the rule on which findings may gate. For third-party integrations, also load
`../assess-verification/references/dependency-twins.md` and recommend the cheapest sufficient
stand-in kind before proposing a custom twin. If `verification-report.md` exists, read its Missing Oracles section.

For each component, recommend the best oracle type:

| Component type | Recommended oracle approach |
|---------------|----------------------------|
| Pure functions | Exact expected output + property-based |
| User-facing behavior | Executable acceptance criteria (Gherkin/BDD) linked to requirements |
| API endpoints | Schema validation + schema-derived property tests + contract tests |
| Data pipelines | Metamorphic relations + replay |
| ML models | Differential + statistical + human |
| State machines and stateful components | Stateful property tests against a small reference model (valid and invalid transitions) + replay; model checking once schedules, partitions or failover matter |
| UI components | Visual regression against reviewed baselines + automated accessibility rules + human validation |

For each recommendation, specify:
- The oracle type
- How to implement it (specific library, pattern, or technique)
- What properties or relations to check
- How to handle cases where no oracle exists yet

### Step 5: Design architecture fitness functions

Load `references/fitness-functions.md` and `references/fitness-functions-implementation.md` for types, tools, and maturity levels.

For each target component, identify architectural invariants that should be automated:

1. **Dependency constraints**: Which module boundaries must be enforced? What unauthorized imports would indicate drift?
2. **API surface checks**: Are there public interfaces that must remain backward-compatible?
3. **Performance, accessibility and cost budgets**: Are there latency, size, resource, accessibility or cost thresholds that must hold?
4. **Structural rules**: Are there organizational invariants (file-to-test mapping, naming, export limits)?
5. **Security invariants**: Are there security properties that must always hold (auth, input validation, no secrets)?
6. **Maintainability budgets**: Which complexity, duplication, and dead-code ceilings should be enforced as ratchets (fail only on new violations)?

For each recommended fitness function, specify:
- The property being protected
- The tool to implement it
- Where it runs, matched to execution cost: fast checks (seconds) at pre-commit/per-commit; slow checks (minutes — full Lighthouse, large benchmarks, deep scans) in nightly/scheduled builds so the agent's fast loop stays fast
- The error message format (actionable for agents)
- Current maturity level and target level

Calibrate deliberately (see "Calibration and execution cost" in the implementation reference): start permissive and tighten on observed violations; fitness functions enforce decisions already made, they do not replace architectural judgment.

### Step 6: Design evidence pipeline

Load `references/harness-architecture.md` for the five-lane model, interface schemas, and harness metrics.

Recommend how verification evidence should flow through CI/CD:

**Per risk level:**
- **Low risk** (utilities, internal tools): Unit tests pass, linter clean, types check
- **Medium risk** (business logic, APIs): Above + integration tests + coverage threshold
- **High risk** (payments, auth, data): Above + property tests and contract checks where the bug-surface class routes to them (Step 7) + human approval
- **Critical** (safety, security): Above + formal verification evidence where the bug-surface class routes to it (Step 7; proof-hole audit clean, independently re-checked where the toolchain supports it) + shadow validation

**Promotion policies:**
- What checks must pass before merge
- What checks must pass before deploy
- When to require human approval
- Rollback triggers and thresholds
- What a spent error budget blocks (error-budget policy: freeze all but fixes until the service is back within its SLO)
- What an exhausted verification budget (a time, cost or attempt limit) does: it escalates to a person with the evidence gathered; it never passes, skips or approves
- For high/critical risk, require a signed evidence attestation (in-toto/SLSA via Sigstore/Cosign or GitHub artifact attestations) as the evidence rail — it records what ran on which commit with what verdict, not output correctness

Check rail coverage (see `references/harness-architecture.md`): the stack should have one pre-merge rail, one boundary rail, one production-proximate rail, and one evidence rail, or say why a rail does not apply.

### Step 7: Design verification cost tiers

Load `references/verification-cost-tiers.md` and `../assess-verification/references/bug-surface-routing.md`.
If `verification-report.md` exists, read its Bug-Surface Classification section.

For each target component, assign **Check**, **Verify-quick**, and **Verify-full** command sets (or CI
jobs) matched to bug-surface class and risk class:

| Component | Class | Check (seconds) | Verify-quick (~min) | Verify-full | Skip justification |
|-----------|-------|-----------------|----------------------|-------------|-------------------|
| ... | A–E | ... | ... | required / nightly / skip | ... |

Recommend:
- Post-write hooks for **Check** tier (T1 execution; a pre-commit hook is the T2 fallback)
- Pre-commit or pre-push hook, or CI, for **Verify-quick**
- Required CI check or nightly for **Verify-full**, with contents per the routing table: A mutation and full integration when verify-full is required, no formal or simulation tools by default; B mutation; C simulation and schedule exploration; D fuzzing and sanitizers; E eval and operational jobs
- Explicit auditable opt-outs for Class A + Low risk (never silent skip)
- **Qualification experiments** (section of that name in the cost-tier reference): one scoped experiment per `unqualified`, `partially qualified` or `stale` row of the report's Verification Effectiveness and Assurance table, keyed by its debt ID, with its cost tier, the evidence to retain and what triggers requalification, except the rows the reference routes to a control (Step 10) or treats like `not inspectable`; an action that makes the evidence readable for a `not inspectable` row; nothing for `not applicable`. With no report, or one without that section, write that qualification was not assessed: plan no experiment from a guess

Flag components where verify-full tools run on every save (blocks agents) or Check tier runs only in
CI (late feedback).

Risk class decides review depth and whether verify-full is a required check; bug-surface class
decides what verify-full contains (e.g. Low risk + Class C → verify-full with simulation or model
checking, nightly; High risk + Class A → required verify-full = mutation + full integration, no
model checking).

### Step 8: Design feedback loop improvements

Load `../assess-verification/references/feedback-loop-model.md` for feedback loop maturity levels and assessment criteria.
Load `../assess-verification/references/evidence-formats.md` for the reporter flag and consumer step to recommend per format.

If `verification-report.md` exists, read the Feedback Loop Completeness section. Otherwise, do a lightweight check:
- Look for structured output configs in CI (JUnit XML reporters, SARIF output, JSON formatters)
- Check if CI results are accessible via API or stored as retrievable artifacts
- Look for agent re-execution patterns (workflow dispatch, retry configs, bot triggers)

For each verification method at Level 0-1, recommend how to close the loop:

| Current state | Recommended action | Tools/config |
|---------------|-------------------|--------------|
| Plain text logs only | Add structured reporter | JUnit XML, SARIF, JSON formatter |
| Structured output not stored | Add artifact upload step | actions/upload-artifact, S3, GCS |
| Artifacts not accessible to agents | Expose via API or webhook | GitHub Checks API, CI notification |
| No re-execution trigger | Add a dispatch mechanism so the agent can re-run checks after a fix (not automatic test retries, which hide flakes) | workflow_dispatch, re-run failed jobs |

For each recommendation, specify the concrete config change or tool addition needed.

### Step 9: Design shift-left repositioning

Load `../assess-verification/references/shift-left-model.md` for the tier model.

If `verification-report.md` exists, read the Shift-Left Assessment section. Otherwise, check whether
type checking / linting run only in CI (should be per-file via pre-commit or hooks), whether pre-commit
hooks exist (`.pre-commit-config.yaml`, `.husky/`, `lefthook.yml`), and whether focused/affected-only
test runs are available.

For each check running later than its ideal tier, recommend how to shift it earlier:

| Check | Current | Target | Action |
|-------|---------|--------|--------|
| Type checking | T3 (CI only) | T1 (per-file) | Add pre-commit hook or agent post-write hook running `tsc --noEmit` |
| Linting | T3 (CI only) | T1 (per-file) | Add pre-commit hook; configure agent to run linter after each write |
| Secret scanning | T3 (CI) | T1-T2 (post-write hook or pre-commit) | Add `detect-secrets` or `gitleaks` pre-commit hook; enable server-side push protection as the copy `--no-verify` does not skip, with delegated bypass where the plan offers it (by default anyone with write access can bypass a block by giving a reason) |
| Focused / affected tests | T3 (full suite) | T2 (per-module) | Changed-file selection (Jest `--onlyChanged`), coverage-map TIA (`pytest-testmon`) or predictive selection (CloudBees Smart Tests); keep the full suite as the T3 merge gate |

For each recommendation, specify the concrete tool and config to add.

### Step 10: Design workflow gate optimization

Load `references/gate-design-patterns.md`, `references/gate-design-patterns-integrity.md` and `references/review-gate-design.md`.

If `verification-report.md` exists, read the Workflow Gate Assessment section. Otherwise, identify gates from:
- Branch rules on the default branch: rulesets and classic branch protection (`gh api repos/{owner}/{repo}/rules/branches/<default>`, then `gh api repos/{owner}/{repo}/branches/<default>`, with `<default>` from `gh api repos/{owner}/{repo} --jq .default_branch` — a literal `{branch}` expands to the checked-out branch; `.github/settings.yml` or exported ruleset JSON if versioned)
- CODEOWNERS file
- CI approval steps (environment protection, manual gates)
- Documented review processes

Recommend gate consolidation toward the three-checkpoint model:

1. **Gates to remove or automate**: Low-risk reviews where CI is authoritative, rubber-stamp approvals on Low or Medium risk paths; never where the check that would replace the review is `unqualified`, `partially qualified`, `stale` or `not inspectable` in the report, or, on a Medium risk path, where qualification was not assessed (no report, or one without the Verification Effectiveness and Assurance section)
2. **Gates to add**: High-risk components lacking human checkpoints
3. **Gates to reposition**: Checks happening too late (at deploy) that should be at PR time
4. **Feedback improvements**: Gates that reject without actionable context for agents
5. **Review routing**: Tier review depth by change risk; qualify any agent reviewer before its verdict gates
6. **Gate integrity**: Gates that can be skipped, masked, retried to green or edited by the agent they judge; protected evidence paths for every judge path, and a budget with an escalation exit for every agent loop (Oracle reach, Loop budgets and escalation in the integrity reference)

For each recommendation:
- State which gate to change
- What the current and proposed states are
- What risk class it serves
- Whether the change increases or decreases agent throughput

### Step 11: Design eval framework

Load `references/eval-framework.md` and `references/eval-framework-operations.md` for eval components, measurement dimensions, and building strategy.

Recommend an eval framework appropriate for the codebase:

1. **Identify 5-10 seed tasks** drawn from recent project history (bug fixes, features, refactors, config changes)
2. **Calibrate difficulty** — annotate each with estimated human-expert time
3. **Define success criteria** — for each task, what must pass (tests, types, lint, behavior), plus a reference solution that passes every grader
4. **Recommend automation** — how to run evals (scripts, CI workflow, scheduled job)
5. **Map to verification gaps** — low eval scores indicate weak oracles, poor feedforward, or exceeded horizons
6. **Audit the tasks and graders** — reference solution passes, a known-bad solution fails, the prompt states every graded requirement; split tasks into a capability suite and a regression suite
7. **Protect eval integrity** — isolate the grader from the agent, close answer channels (history, remote, network), run a null-agent probe, keep tasks held out; treat public leaderboards as a screening signal, never the autonomy gate

For each recommended eval task:
- Source (issue, PR, or synthetic scenario)
- Difficulty tier (trivial/easy/medium/hard/beyond horizon)
- Files that should change
- Success criteria (which checks must pass)
- Measurement dimensions (correctness, convention, efficiency, integrity, security, failure severity)

### Step 12: Design generator-evaluator strategy

Load `references/generator-evaluator.md` for pattern variants and application guidance.

For high-criticality components, recommend whether generator-evaluator patterns apply:

| Variant | Apply when | Cost |
|---------|-----------|------|
| Generator + Test-Writer | New features with clear specs | 2x |
| Generator + Critic | Security-sensitive or complex changes | 1.5x |
| Generator + Mutant | Assessing test adequacy | 2-3x |
| N-of-M Consensus | Critical components with an external oracle; surfacing spec ambiguity (agreement is not independent evidence) | Nx |

For each recommended application:
- Which component/change type it applies to
- Which variant to use
- How to separate generator and evaluator perspectives
- How to integrate into existing CI (independent tests merge, disagreements escalate)
- Cost-management strategy (when to use, when to skip), with a round limit and escalation to a person when it is reached without agreement
- For critic or security-agent findings: require a reproducer (failing test or working exploit) before a finding blocks merge (see `references/oracle-patterns-sourcing.md`)

### Step 13: Design documentation verification

Load `../assess-verification/references/documentation-verification.md` for dimensions, levels and per-language tools.
If `verification-report.md` exists, read the Documentation Verification section. Otherwise, check:
- Whether API docs are auto-generated from code or manually maintained
- Whether doc builds run in CI with strict mode (fail on broken refs)
- Whether code examples in docs are tested

Recommend documentation-as-code practices based on current gaps:

| Current state | Recommendation | Tools |
|---------------|---------------|-------|
| No auto-generated docs | Add doc generation from code annotations | TypeDoc, Sphinx autodoc, rustdoc, springdoc |
| Docs exist but not in CI | Add strict doc build + link checking to CI (internal links per PR, external links on a schedule) | `mkdocs build --strict`, lychee |
| Examples not tested | Add doctest or tested snippet pipeline; run the README quickstart in CI | `pytest --doctest-modules`, `cargo test` (doc examples), Sybil, Twoslash |
| No schema-doc sync | Validate API spec against implementation | schemathesis, Specmatic, prism mock validation |
| Generated or reference docs drift | Regenerate in CI and fail on diff; lint doc comments against signatures | `git add -A && git diff --exit-code --cached` after generation (plain `git diff --exit-code` passes when the generator writes a new, untracked file), `terraform-docs --output-check`, `eslint-plugin-jsdoc`, `pydoclint` |
| Instruction files unvalidated | Check instruction files against the repo; keep one source of truth | CI job running the documented commands; path self-check; an instruction-file linter |
| Docs not updated with code | Add freshness enforcement (co-change requirements) | CODEOWNERS on docs, CI check for doc-alongside-code |

For each recommendation, specify the concrete tool and config needed. Priority: schema-doc sync and instruction-file checks (prevent fabrication) > example testing, regenerate-and-diff and doc-comment lint (deterministic drift checks) > co-change freshness (process-level).

### Step 14: Produce implementation roadmap

Order recommendations by priority:

1. **Quick wins** (small effort, high impact): pre-commit hooks, shift type checking/linting per-file, structured CI reporters, first fitness function, doc link checking, TIA for affected tests
2. **Foundation** (medium effort, enables future): property tests, contract testing, close feedback loops, focused test scripts, seed eval suite, schema-doc sync, requirement-coverage check, vendor emulators or record/replay stubs for third-party integrations
3. **Deep investment** (large effort, high assurance): formal specs, model checking, shadow testing, gate redesign, generator-evaluator for critical paths, behavioral twins, pipeline-enforced RTM

For each item specify: debt ID, action, component, effort, dependencies, tools to install. Copy debt IDs from the report's Verification Debt rows: leave the cell empty when there is none and never mint one. One liability is one roadmap row, however many sections recommended it, and among items that clear a material qualification gap the smallest effort goes first. Complete Steps 15 and 16 before writing the roadmap: their outputs are roadmap items.

### Step 15: Design requirement traceability

Load `references/traceability-design.md`. Read the report's Requirement Traceability section if present;
otherwise check for stable requirement IDs, executable acceptance criteria (Gherkin/BDD), PR→issue links,
and a requirement-coverage report. Recommend the next maturity step plus three explicit deliverables:

1. **Linking conventions**: stable requirement IDs, criterion→test tags, and code→requirement commit trailers.
2. **The gate**: a CI step that reports uncovered requirements and untraced changes, blocking vs warning per risk class.
3. **The human role**: comparing implementation to intent only where the trace is ambiguous.

**Load-bearing constraint**: the gap *check* must be a deterministic script that parses IDs/tags — not
an agent re-reading the spec. An agent re-reading the spec to "verify" the trace reintroduces the exact
indeterminism the RTM exists to remove (an agent verifying agents). Make this explicit in the recommendation.

### Step 16: Design safe-evolution strategy

For components facing breaking or large-scale change (renames, API/schema reshapes, convention
migrations), or changes to configuration, feature flags, policy data or generated files, load
`references/safe-evolution.md` and recommend a staged approach instead of a one-shot diff — the
failure mode agents default to.

- **Parallel Change** for interface/shape changes: expand (add new form alongside old) → migrate
  callers incrementally → contract (remove old). Callers see no breaking window; a rollback does
  not undo written data. State how equivalence of old and new is checked in each phase (in-process
  experiment, shadow or replay diff) and when the old form may be removed.
- **Sweep** for one-rule-many-files changes: prefer codemods over regex; write the rule down, sample
  3-4 sites, execute in small batches, and gate each batch on tests + diff review.
- **Migration lint** for schema changes: gate each migration on Squawk, strong_migrations or Atlas
  lint so expand/contract is enforced, not assumed.
- **Config as release**: load `references/config-change-safety.md`. Generated config, policy data
  and flag changes are deployments: recommend ingestion validation, staged propagation, a kill
  switch and a protected rollback target for every artifact that changes runtime behavior without a
  code deploy.

Recommend the staged patterns wherever the assessment flagged a large refactor, migration, or
cross-cutting rename, and the configuration checks wherever pushed config or data steers runtime
behavior. Tie the gate back to the evidence pipeline (Step 6): each incremental step passes the same
checks. Report under `## Safe Evolution`; if nothing applies, write one row "N/A — no breaking or
large-scale change in scope".

### Step 17: Write the strategy

Load `references/strategy-report-template.md`. Write `verification-strategy.md` at the root of the
codebase, following the template and covering all sections from Steps 1-16 (component strategies
through roadmap, including traceability and safe evolution). When the strategy targets one component,
say so in the first line of Component Strategies and keep every section, writing "Out of scope" where
a section does not apply. Create the file with the file-write tool, not shell redirection, so the
report validator hook runs; if it reports a problem, fix the report and write it again. Before
finishing, check that all fourteen `##` sections of the template are present with their exact headings,
that the Qualification experiments table is filled or says why it is empty, and that no template
placeholder (`X/3`, `Y/3`, `[Component Name]`) remains.
