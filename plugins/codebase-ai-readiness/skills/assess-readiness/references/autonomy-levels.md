# Autonomy Levels

## Level definitions

| Level | Name | Description | What agents can safely do |
|-------|------|-------------|---------------------------|
| L0 | Human only | No AI involvement. Fully manual workflows. | Nothing autonomous |
| L1 | Assisted | AI suggests or drafts fragments. Human owns all decisions. | Draft snippets, explain code |
| L2 | Reviewed | Agents make limited changes. Human review before merge. CI may be incomplete. | Small scoped PRs under full human review |
| L3 | Bounded iteration | Agents iterate inside guardrails (scoped tasks, green tests, typed boundaries). Selective human review. | Routine maintenance: bug fixes, tests, docs, dependency upgrades |
| L4 | Verified autonomy | Automated checks are the primary gate. Humans focus on intent and exceptions. | Features inside typed, tested modules; humans review intent |
| L5 | End-to-end autonomous | Machine-readable requirements and strong oracles. Agents plan, implement, and validate with high confidence. | Plan, implement, and validate on specified surfaces |

L3 is the target most teams should aim for first: it is the minimum bar for agents doing
production work on routine tasks with only selective human review. Unattended operation starts at
L4 and also needs containment (`agent-containment.md`).

## Score-to-level mapping

| Score range | Recommended level | Rationale |
|-------------|-------------------|-----------|
| 0-15 | L0 | No infrastructure for agent safety |
| 16-35 | L1 | Minimal scaffolding; agents can suggest but not safely act |
| 36-55 | L2 | Basic tests and CI exist; agents can act with human review |
| 56-75 | L3 | Strong tests, types, and CI; agents can iterate within bounds |
| 76-90 | L4 | Comprehensive verification; agents gated by automated checks |
| 91-100 | L5 | Full machine-readable intent and oracles; end-to-end autonomy feasible |

## Key differentiators between levels

- **L1 to L2**: CI exists and runs tests; agents can submit PRs for review
- **L2 to L3**: Tests are reliable (not flaky), types are enforced, scoping is clear
- **L3 to L4**: Property tests or contracts cover critical paths; CI is the authority
- **L4 to L5**: Machine-readable specs cover system behavior; oracles exist for all critical paths

## The autonomy ceiling

A high readiness score does **not** by itself justify a high autonomy level. The level a codebase
can safely operate at is **capped by the strength of its verification oracles** — agents inherit
oracle quality directly. Running agents above the ceiling turns the pipeline into an *accelerated
defect delivery system*: more autonomy simply ships wrong code faster.

> Effective autonomy = min(readiness score → level, oracle strength on the changed surface).

Practical rules:

- A category breakdown strong on structure/docs/context but **weak on testable boundaries,
  machine-readable intent, or oracles** caps the recommended level at L3 regardless of the weighted score.
- Autonomy is per-surface, not global: a well-tested core may sit at L4 while a weakly-tested
  integration sits at L2. The report states one repo-wide level: name in Blockers each surface that sits below it.
- When oracle strength is unknown or unverified, recommend the **lower** adjacent level and flag
  oracle assessment as the blocker. Pair this with the verification plugin's oracle analysis.

Oracle strength: **strong** = machine-checkable, deterministic and general (property checks,
contracts, reference comparison; exact I/O only while its expectation is traced to a current
requirement); **weak** = hard-coded expectations nobody re-checks, or thresholds with no ground
truth; **unknown** = not assessed. An oracle is not strong when the code-writing agent can also edit it:
no CODEOWNERS or agent deny rule on test, spec and verifier-config paths, and no holdout. A verification
report records it as `weak (agent-writable)`, and it counts as weak wherever a rule reads the rating.

Qualification is a second finding, read from a verification report and never assessed here: what
retained evidence shows that a check works. The report's Verification Effectiveness and Assurance
table gives each rated check one status: `unqualified` (no evidence that it works, or evidence that
it does not), `partially qualified` (demonstrated, with a secondary element missing), `qualified`
(shown for the scope written beside it and no further), `stale` (qualified before a material change to the check, its
rules, its environment or the scope it must cover), `not inspectable` (the evidence could not be read) or
`not applicable` (not expected at that risk). A required or configured check is not evidence that it works.

## Caps and prerequisites

Apply every rule after mapping the score. Rules do not stack: the recommended level is the lowest
level any one rule allows. A rule fired when it allows less than the score-mapped level or raises a
blocker; a cap whose trigger holds but whose limit is not below the score-mapped level did not fire,
unless it raises a blocker. Name every rule that fired in the report.

| Rule | Trigger | Effect |
|------|---------|--------|
| Missing basics | No CI job runs the test suite before merge. Cap only on what can be read: (a) the repository has no tests, or its CI configuration has no step that runs them; (b) nothing runs that step before merge, by a declared trigger or the CI tool's default (pull requests, merge requests, a merge queue, pushes to branches other than the default one); (c) the repository holds no CI configuration and its merged pull requests, if it has any, carry no check of a CI system (`gh pr list --state merged --limit 5 --json number,statusCheckRollup`; a deployment preview, a CLA or a scanner check is not one) (CI reliability, Testable boundaries). The rest is "not inspectable": no cap, a blocker to confirm, written on the cap line as "Missing basics to confirm" with no limit. That is a part of CI kept elsewhere (a trigger set on the CI server, as with a `Jenkinsfile` that declares none for branches or pull requests; the steps of a job that calls a workflow or includes a template from another repository; the job behind a check of a CI system that the merged pull requests carry and no configuration in the repository produces: read them before capping on a step or trigger that its configuration lacks) and, with no CI configuration, pull requests that cannot be read | At most L1 |
| Spec-first cap | Machine-readable intent below 51, or no requirement files and no executable acceptance criteria | At most L3 |
| Testable-boundaries cap | Testable boundaries below 51 | At most L3 |
| Weak oracles | A `verification-report.md` in the codebase rates the oracle weak or none on a critical component (its Missing Oracles table) | At most L3 |
| Assurance gaps | The Verification Effectiveness and Assurance table of a `verification-report.md` in the codebase has a material qualification gap: a row whose Enforcement is `gating` or `enforcing`, whose Risk class is Critical or High, and whose Qualification is `unqualified` or `stale` | At most L3. When the score maps to L3 or higher, one blocker per gap naming the check and its `VD-n` debt ID. Below L3 the rule did not fire: the gaps block L4, not the next level, and one closing line under Blockers lists their debt IDs as such |
| Unknown oracle strength | No `verification-report.md` in the codebase, and no property, contract or reference checks and no gating mutation testing found on critical modules (Testable boundaries, Machine-readable intent) | One level below the score-mapped level; oracle assessment is the blocker |
| Assurance not established | The score maps to L4 or L5 and the Assurance gaps rule did not fire, but qualification of the critical checks is not established: no `verification-report.md`, a report with no such section (written by an earlier plugin version) or with no row in it, or a Critical or High risk row that is rated `not inspectable`, or that is `unqualified` or `stale` and whose Enforcement is only `live` (also written `live (required checks not inspectable)`) | No cap; the level is provisional; blocker "qualification of critical checks to confirm", with the `VD-n` debt ID of a `live` row. At a score of 91+ the L5 prerequisite "Strong oracle on every critical path" is not inspectable: L4 |
| L5 hard prerequisites | Score 91+ but any prerequisite below is missing | L4; list each missing prerequisite under Blockers |
| Containment | Recommended level L3+ and containment below level 2 or not inspectable (`agent-containment.md`) | No cap; blocker for unattended operation (L4+) |

Assurance rules: read the table rows, not the summary on the report's Overall tier line. A row that
is `partially qualified` or `not applicable` never caps. A debt ID that fires both the Weak oracles
rule and the Assurance gaps rule is listed once. For a report with no such section, recommend
re-running the verification assessment: never infer a status here.

Date the report before reading it, from the codebase root, with `<report>` its path.
`git log -1 --format='%h %cs%d' --name-only --full-diff -- <report> | awk 'NR<=30; END {print NR " lines in total"}'`
prints the commit and day it was last committed and the files committed with it (the first 30 lines, then the total: above 30 the list of files is cut); `grafted` after the day marks the edge of
a shallow clone, where the report may be older. `git diff --name-only <commit> -- .` and
`git ls-files -o --exclude-standard` list what changed since, new files included. When git holds no
commit of the report, or that diff lists the report itself (it was rewritten since), go by file
time instead: `git ls-files -z -co --exclude-standard | tr '\0' '\n' | while IFS= read -r f; do if [ "$f" -nt <report> ]; then printf '%s\n' "$f"; fi; done`
lists the files written after it. Where the codebase is not a git repository,
`find . -newer <report> -type f` lists them. When a material change touched a check it rates, its
rules, its environment or the scope it must cover after the report, or a requirement file changed
(added tests and changes to the code under test alone are not material), or git cannot show that
none did (a shallow clone whose report was not rewritten since; such a change committed with the
report), its rows describe an earlier state: keep any cap they fire, but let them establish nothing.
For the Assurance not established rule the report then counts as one with no such section; no other
rule changes. Each cap or blocker that rests on such a report names its commit and date and the
change that outdates it, and recommends re-running the verification assessment. On a shallow clone
it says "not inspectable (shallow clone)" instead and recommends fetching the full history.

L5 hard prerequisites and where to look. Mark a row "not applicable" for libraries and CLIs with
no deployment; mark it "not inspectable" when the evidence lives outside the repository. A "not
inspectable" prerequisite is not met: recommend L4 and list it as a blocker to confirm. For the
staging, telemetry and delivery rows, configuration alone does not meet the prerequisite: it needs a
record that it ran (a successful deploy run to the pre-production environment or test run on the
simulation or stand-ins, a run of an alert rule test or a fired alert, a rollback drill or a rollout
that its analysis rolled back; read workflow runs with `gh run list --workflow <name> --limit 5`).
When every place the record would be kept was read and holds none, the prerequisite is missing; when
one cannot be read (no `gh` access, a system outside the repository), it is "not inspectable".

| Prerequisite | Repository evidence |
|--------------|---------------------|
| Executable specifications for critical behavior | Gherkin/BDD scenarios or tests whose name or tag carries the requirement ID, contracts or schemas that run in CI (`spec-first-artifacts.md`) |
| Strong oracle on every critical path | Property, contract or reference checks on critical modules; a `verification-report.md` in the codebase with no weak or missing oracle and no material qualification gap on them. Each critical component (Criticality High in the report's Component Breakdown) also needs a matching qualification: a row of the Verification Effectiveness and Assurance table for that component, on the check that carries the strong oracle the Missing Oracles table lists for it, whose Enforcement is `gating` and whose Qualification is `qualified` or `partially qualified`. A row for another component, check or property does not count, and neither does a missing row (as when the check is absent, present but not live, or masked): without a match the prerequisite is missing, and the blocker names the component. It is not inspectable rather than missing while the Assurance not established rule fires, or while a row would match but for an Enforcement of `live (required checks not inspectable)` |
| Staging or simulation environment | A deploy workflow to a pre-production environment; simulation or local stand-ins used by tests |
| Telemetry that detects silent failures | Telemetry SDK (OpenTelemetry) plus alert rules or SLO definitions in the repository; domain-outcome metrics |
| Progressive delivery with automated rollback | Rollout manifests or deploy config with automated analysis or alarms (Argo Rollouts, CodeDeploy); a feature-flag SDK counts only with a kill switch or rollback rule tied to an alert |
| Agent boundary outside the model's control | Containment level 3 (`agent-containment.md`) |

## Alignment note

Include under **Collaboration effectiveness** when a mismatch is detected (otherwise omit or
write "Aligned"):

- **Practices ahead of codebase** — Collaboration infrastructure is strong (PR template/labels,
  agent review rubric, multiple project-local agent skills) or
  estimated first-pass acceptance is high, but the score maps to L1–L2: warn that agent usage may
  outpace merge safety; prioritize verification, types, and CI before raising autonomy.
- **Codebase ahead of practices** — Score maps to L3+ but collaboration infrastructure is absent
  and workflow artifacts are missing: warn that raising agent autonomy without shared context
  will increase iteration cycles; prioritize an instruction file, plans dir, and collaboration tracking.

Do not infer org-wide maturity levels — only repo-observable signals.
