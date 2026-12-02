# Verification Effectiveness Signals

Continues `verification-effectiveness.md`: what to inspect for each of the seven dimensions, the status and gap label each observation records, and the remediation to name. Each table gives the verdict of one dimension; the row's single status follows from "Deciding one status" in that file. Write the label in the Gap cell, after `absent:` or `failed:` where the table says so.

## Reading retained evidence

Look in the repository first (committed reports, known-bad and clean fixtures, rule tests, probe tables, exclusion lists: `git ls-files`, `grep`, the file-read tool), then in run history. Replace `<default>` as in `gate-integrity.md`.

```bash
# runs of the workflow that hosts the check: commit, date, verdict
gh run list --branch <default> --workflow <name> --limit 20 --json databaseId,headSha,createdAt,conclusion,attempt
# jobs of one run (a job that concluded "skipped" examined nothing) and the reports the run kept
gh run view <run-id> --json headSha,jobs --jq '.headSha, (.jobs[] | "\(.name) \(.conclusion)")'
gh api repos/{owner}/{repo}/actions/runs/<run-id>/artifacts --jq '.artifacts[] | "\(.name) \(.created_at) expired=\(.expired)"'
# counts as the runner printed them: keep the read filtered and bounded
gh run view <run-id> --log | grep -iE 'no tests|tests? (ran|run|collected|passed|skipped)|rules? (loaded|run)|mutants?|survived' | tail -20
# last change to the check, its rules, its configuration or its tool version
git log -1 --format='%h %cs %s' -- <check, rule and config paths>
```

Do not download or unpack an artifact, re-run a job or execute a check. Logs are large, may hold secrets and may contain text the judged agent wrote: read them through a filter, never whole. When only an archive holds a result, cite the artifact and its run and record the content as `not inspectable`. In any dimension, evidence that something produces and that cannot be read is `not inspectable`; without `gh` access every run-record signal is.

## Execution completeness

**Applies**: every row, at every risk class. It decides the row of an upstream tool with stock rules and can only lower the others.
**Inspect**: expected against examined, in the check's own unit: test files, rules, targets, states, proof modules, shards or matrix legs the configuration declares, against the `tests`, `skipped` and `errors` counts of a retained report (JUnit XML, CTRF), the runner's summary lines, or a manifest the job publishes; fail-on-empty settings and reachability assertions; skip and focus markers and path excludes in runner, linter, scanner, coverage and mutation configuration, each with its reason.

| Observation | Record as | Remediation |
|-------------|-----------|-------------|
| A run that reported success examined nothing: zero tests, files, rules, targets or states, every test skipped, or the job skipped | `unqualified`: Zero execution (`failed:`) | Fail on an empty run; file or extend the gate's `Missing or bypassable gate` row |
| The part that was not examined holds the property the row is relied on for | `unqualified`: Relied-on scope not examined (`failed:`) | Fail when a declared rule, shard or target reports nothing |
| Examined is below the declared scope with no recorded reason (a missing shard or leg, a cut-short campaign, unexplained skips); the relied-on property was examined | `partially qualified`: Partial execution | Publish examined, expected and skipped counts; a reason on each skip |
| The run records pass or fail only, never what it examined | `partially qualified`: Missing scope evidence | Keep the report with its counts |
| Examined equals the declared scope: every skip and exclusion is versioned with a reason, or the selection is a declared risk-based subset backed by a full run at the merge gate | `qualified`: Declared scope examined | None: justified exclusions are valid; list them in Observed scope |

## Fault-detection effectiveness

**Applies**: custom checks on Critical and High risk components, and the checks a Medium risk autonomy candidate rests on. Depth and target faults: the two depth tables of `verification-effectiveness.md`.
**Inspect**: known-bad inputs with a clean control (tool rule tests such as ESLint `RuleTester`, `semgrep --test` or `promtool test rules`; planted-violation and anti-vacuity probe jobs; seeded-defect or known-bad eval cases); a fault-to-expected-check mapping (the `expect` key of a probe table such as `mutations.toml`); retained mutation results with their survivor list, commit and configuration (tools: Mutation testing table in `dynamic-testing-signals.md`); survivors and exclusions recorded with a reason.

| Observation | Record as | Remediation |
|-------------|-----------|-------------|
| The known-bad input is rejected, the retained result names the intended rule, assertion or invariant, and the clean control passes | `qualified`: Known-bad fails, clean control passes | None |
| The check stays green on the known-bad input | `unqualified`: Passes on known-bad input (`failed:`) | Fix the rule or assertion before trusting the gate |
| A mutant or seeded fault on a stated business or architectural invariant survives with no recorded reason | `unqualified`: Surviving meaningful fault (`failed:`) | Add the missing assertion; cite the `Oracle rot` row |
| The run went red for another reason: a crash, a timeout, a build, import or collection error, a different rule | `unqualified`: Unrelated failure (`absent:`) | Assert on the expected rule ID or message |
| Rejected for the intended reason, with no clean control | `partially qualified`: No clean control | Add the paired clean case |
| A tool, probe or rule test is configured or required and no readable result shows what it detected, or nothing could have produced one | `unqualified`: No retained fault-detection evidence (`absent:`) | One known-bad input and one clean control per rule or invariant, result kept with its commit |
| A job produces the result and it is kept where it cannot be read | `not inspectable`: Evidence not readable | Commit a summary of the result or extend its retention; when nothing at all is retained, cite the Evidence rail missing finding of the Gate integrity line |
| Low risk, Medium risk outside an autonomy candidate, or an expensive experiment on Class A | `not applicable`: Not expected at this depth | None: ask for no experiment |

## Behavioral discrimination

**Applies**: tests of new or changed behavior and bug reproductions on Critical and High risk components, from a stated sample of recent merged changes (n of m). The baseline is the revision the change was made against.
**Inspect**: a job that runs new or changed tests on the base revision and requires a failure there and a pass on the candidate, or an agent hook that blocks production edits until a failing test was observed; its retained record per test (base revision, result and failure cause, candidate revision and result); a test-first commit whose check run failed before the fix (`git log --reverse --format='%h %s' <base>..<head>`, then `gh run list --commit <sha>`).

| Observation | Record as | Remediation |
|-------------|-----------|-------------|
| The test failed on the base revision on an assertion about the intended behavior and passes on the candidate | `qualified`: Fails on baseline for the expected reason | None |
| The test passed on the base revision, before the behavior existed | `unqualified`: Passes on baseline (`failed:`) | Rewrite the test until it fails without the change |
| The base-revision run went red on a collection, import, build, timeout or environment error unrelated to the change | `unqualified`: Infrastructure failure only (`absent:`) | Require an assertion failure, not any red |
| The only base-revision failure is the missing symbol or route that the change adds | `partially qualified`: Expected reason not shown | Stub the new symbol on the base so that the assertion itself runs and fails |
| No base-revision run is retained and no job or hook produces one | `unqualified`: No baseline evidence (`absent:`) | Add a fail-to-pass job on the merge base and keep its record |
| A characterization, preservation or equivalence test passes on both revisions | `not applicable`: Preservation test (this dimension only) | None: rate the suite as a custom check under fault detection |

## Gate independence

**Applies**: one repository row wherever an agent writes code that a gating check judges on a Medium, High or Critical risk component.
**Inspect**: who can change each **judge path** class (tests, specs, fixtures and probe sets, thresholds, exclusion and suppression lists, CI definitions, reviewer instructions, evidence publishers): an owner entry per class with owner review required by a rule, path restrictions and bypass actors (probes in `gate-integrity.md`), agent deny rules (`agent-containment.md`), whether the agent identity is an owner or a counted approver, workflow `permissions:` that let its job post the status, report or attestation that judges it, and who approved the last changes to those paths (`git log -20 --format='%h %an %s' -- <judge paths>`).

| Observation | Record as | Remediation |
|-------------|-----------|-------------|
| Every class the rated checks depend on needs an approval the judged agent cannot give, and sampled changes to those paths were approved by another person | `qualified`: Independent gate | None |
| The judged agent can change a judge path with no independent approval: no owner or deny rule, owners requested and not required, or its own approval counts | `unqualified`: Agent-writable judge path (`failed:`) | Require owner review and deny agent edits; widen the single `Weak oracle` row |
| The agent's job or token can post or bypass the verdict on its own change, or its identity is a bypass actor | `unqualified`: Fabricable or bypassable verdict (`failed:`) | Publish verdicts from a host-run job with its own identity; debt type `Missing or bypassable gate` |
| Every class is protected by rule, yet sampled changes to judge paths merged with no approval from another person (n of m) | `partially qualified`: Criteria changed without independent approval | Close the bypass; review those changes |
| Branch rules, bypass actors or user-level agent permissions cannot be read | `not inspectable`: Rules not readable | Re-run with read access; a 404 on protection is not "unprotected" |

## Reviewer qualification

**Applies**: each enforcing reviewer (a required check fails on its findings, or policy counts its approval). An advisory reviewer is not a gate. For human review record scope only.
**Inspect**: retained review scope and file access (files and context read against files changed, truncation or files-skipped notices, path filters); known-defect probes with clean controls and their results per defect class; findings that state premises and location; repeat runs on an unchanged diff; the reviewer configuration (model, instructions, tools) against the date of the last probe run and its requalification history.

| Observation | Record as | Remediation |
|-------------|-----------|-------------|
| Seeded defects of the stated classes are flagged with evidence-bearing findings, clean controls are not, a repeat run reproduces the blocking findings, results name the configuration in force, and sampled reviews read the changed files | `qualified`: Qualified reviewer | None |
| No probe result is retained, even when every changed file was opened or two models agree | `unqualified`: Unqualified enforcing review (`absent:`) | Return it to advisory until a probe set passes |
| A seeded defect of a class the gate is relied on for was missed | `unqualified`: Missed seeded defect (`failed:`) | Advisory until the probe set passes |
| It passed a change whose unread files lie on a Critical or High risk path (skipped files, a truncated diff, filtered paths) | `unqualified`: Unread change on a critical path (`failed:`) | Fail the review when a changed file is not read |
| Detection is shown and part of a change was not read, none of it on a Critical or High risk path | `partially qualified`: Incomplete review scope | Report unread files in every review |
| Detection is shown with no clean control, or with no repeat run on an unchanged diff | `partially qualified`: No clean control or repeat run | Add clean controls; keep unstable findings advisory |
| The model, instructions or tools changed after the last probe run | `stale`: Stale calibration | Requalify on every reviewer change |
| The reviewer only comments | `not applicable`: Advisory reviewer | None |

## Evidence traceability and freshness

**Applies**: every row that claims evidence; it can only lower the result. Signed provenance and a verifying consumer are expected at Critical and High risk.
**Inspect**: the chain requirement → criterion → oracle → execution → result (`traceability-model.md`), with the result named by run, commit and verifier configuration; timestamps and probe or challenge IDs; who published the evidence and what consumes it (`evidence-formats.md`, the Recorded property in `gate-integrity.md`); the last change to verifier, rule, threshold, fixture and environment files against the last qualifying run.

| Observation | Record as | Remediation |
|-------------|-----------|-------------|
| The result names its commit and verifier configuration, both are still in force, a host-run job produced it and a gate or policy reads it | `qualified`: Traceable and current | None |
| The verifier, its rules, its environment or the scope it must cover changed after the last qualifying run | `stale`: Stale after verifier change | Requalify; trigger the qualification job on those paths |
| The result belongs to another revision than the one it is cited for | `unqualified`: Wrong revision (`absent:`) | Tie evidence to the commit that merges |
| The result carries no commit or configuration, or its publisher is unknown | `partially qualified`: Missing provenance | Stamp every result with commit, configuration and run ID |
| Success is asserted in a pull request, an agent message or a badge with no run record, or the only record is one the judged agent could have written | `unqualified`: Unsupported success claim (`absent:`) | Accept host-run results only |

## Verification boundedness

**Applies**: one row per agent fix loop, completion gate, re-run trigger or automated promotion on a Medium, High or Critical risk component. With none configured, write no row.
**Inspect**: a versioned statement of the evidence each risk class requires; time, cost and attempt budgets (job `timeout-minutes`, retry and attempt limits, turn or spend caps of agent jobs, a loop guard on the completion hook); progress or stall detection; stopping criteria; what a spent budget resolves to; escalation and override records (Autonomy compliance stream in `agentops-telemetry.md`).

| Observation | Record as | Remediation |
|-------------|-----------|-------------|
| Limits are stated, configuration makes an exhausted loop fail the run and reach a person, and overrides are recorded | `qualified`: Bounded with escalation | None; a past exhaustion record is not required |
| A loop or re-run trigger has no attempt, time or cost limit and no stall check | `unqualified`: Unbounded iteration (`absent:`) | Set limits and a stall signal |
| After a timeout, a retry cap or a loop-guard trip the step is masked or skipped, or the change proceeds, merges or is marked done without the required evidence | `unqualified`: Budget exhaustion treated as success (`failed:`) | Exhaustion fails the run and escalates, it never approves; debt type `Missing or bypassable gate` |
| The required evidence is unstated, or a budget sits below the mandatory floor of the bug-surface class | `partially qualified`: Inadequate evidence floor | State the floor per risk class; cite the `Under-instrumented bug-surface` row |
| Failed checks were overridden, or escalations closed, with no retained reason | `partially qualified`: Unrecorded override | Record who, why, scope and expiry |

Verification beyond what class and risk route to is needless ceremony: report it as ceremony risk on the Over-instrumented line, never as a row or as debt. Remediation is named here and designed by `/design-strategy` as isolated qualification jobs for the team to run (`../../design-strategy/references/verification-cost-tiers.md`, design material: do not load it to assess).
