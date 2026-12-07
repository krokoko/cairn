# Verification Effectiveness and Assurance

Enforcement says a check exists, runs and can block. Qualification says what **retained evidence** shows that it works: it examined its declared scope, detects the faults it is relied on for and cannot be weakened by the agent it judges. The axes are independent: a `gating` check with no such evidence is `unqualified`.
Read evidence, never produce it: run no test, mutant, probe, baseline comparison or fault injection to obtain a result. Load `verification-effectiveness-signals.md` for the inspection signals and gap rules of the seven dimensions.

| Axis | Question | Values | Report section |
|------|----------|--------|----------------|
| Enforcement | Does the check exist, run and block? | present / live / gating; advisory / enforcing for a reviewer | Component Breakdown, Workflow Gate Assessment |
| Oracle strength | What kind of oracle does it rest on? | strong / weak / none | Missing Oracles |
| Qualification | Does retained evidence show that it works? | The six statuses below | Verification Effectiveness and Assurance |

A check that is absent, present but not live, or recorded as a Masked gate gets no row on this axis: that gap is an enforcement finding and keeps the debt row it already has. One exception: a required check whose retained run examined nothing gets its Zero execution row (Enforcement `gating`) whatever let the empty run pass (a failure mask, a job skipped on a run where it was due, an empty selection), and its debt is the gate's `Missing or bypassable gate` row, filed once. A job is due on a run of the event it gates (pull request or merge queue runs for a required check) whose change touches what the check is relied on for and can merge on that run's result; where its own `if:` skips it by design (default-branch runs, a change outside that scope, a draft that is tested again when marked ready) it left no empty run: read a run where it was due.

## Qualification status

| Status | Record when | The row carries |
|--------|-------------|-----------------|
| `unqualified` | No evidence is retained that the check works (absent), or retained evidence shows that it does not (failed) | Gap starting `absent:` or `failed:`; a debt ID |
| `partially qualified` | The property the row is relied on for is demonstrated and a secondary element is missing: a clean control, part of the declared scope, the commit or configuration of the result | Scope, evidence reference and date; the missing element; a debt ID |
| `qualified` | Every dimension that applies is shown, for the scope written beside it and no further | Qualified scope, evidence reference @ revision, last qualified date |
| `stale` | It was qualified, then a material change touched the verifier, its rules, its environment or the scope it must cover | The last qualifying run and its date, kept; the change; a debt ID |
| `not inspectable` | Something produces the deciding evidence and its result is kept where the assessment cannot read it | Gap starting `to confirm:` and naming each unread source; no debt |
| `not applicable` | The deciding dimension is not expected at this risk class and bug-surface class, or there is nothing to rate | The reason; outside the denominator; no debt |

A status describes evidence, never correctness: write "qualified for [fault class] under [configuration]", not "verified". Absent, failed, not inspectable and not applicable are four different findings. Missing access is never failure and never success: mark the conclusions that depend on it provisional.
Evidence is **absent** when every place it would be kept was readable and holds none, or when no versioned job, script or fixture could have produced it, whatever the access. It is **not inspectable** only when something produces it and the result cannot be read: no `gh` access, a 403, an external system, an expired log, a report held only in an artifact that the artifact read of `verification-effectiveness-signals.md` does not cover.

## What gets a row

Rate what a merge, a tier or an autonomy candidacy rests on, not every lint rule: one row per check and per property it is relied on for, split only when the properties have different statuses.

| Row | Deciding dimension | Can only lower the result |
|-----|--------------------|---------------------------|
| Custom check: test suite, custom rule or rule pack, scanner policy, eval gate | Fault-detection effectiveness | Execution completeness; Evidence traceability and freshness |
| Upstream tool with stock rules: compiler, type checker, stock lint rule set | Execution completeness | Evidence traceability and freshness |
| Tests of new or changed behavior and bug reproductions, from a stated sample of recent changes | Behavioral discrimination | Evidence traceability and freshness |
| Enforcing reviewer: one row per reviewer, at the risk class of the riskiest component it gates | Reviewer qualification | Evidence traceability and freshness |
| Judge-path protection: one row for the repository, and one per gap that reaches only some gates | Gate independence | None |
| Agent loop or automated promotion: one row per loop | Verification boundedness | None |

The last two rows describe the repository's own development workflow (a generator-evaluator loop that is the product is a component, rated through its eval gate). They take the risk class of the riskiest component they protect; their Enforcement is `gating` when a gating check depends on those paths or the loop can merge, promote or end a task without a person, otherwise `live`. A judge-path gap is rated on the gates it reaches (for a writable path, the gates that depend on that path; every gate when that cannot be told): when those are not every gate, it gets its own row, whose Component names the components those gates judge and whose Risk class is that of the riskiest of them, and the other gates keep the repository row; rows with one cause cite one debt ID.
Two lanes are rated with criteria they already have, and their rows go in the same report table. A formal artifact is `qualified` for its stated property and assumptions when the five checks of Qualifying formal evidence hold (`formal-evidence.md`), `unqualified` when one fails on an artifact that a job runs. An artifact that no job runs is present but not live and gets no row. An agent reviewer is `qualified` for the risk and defect classes of its probe set (criteria in `../../design-strategy/references/review-gate-design.md`, design material: do not load it to assess).

## Depth by risk class and bug surface

Risk class as in the Workflow Gate Assessment table: Criticality High with a safety, regulatory or irreversible effect is Critical, other High is High, Medium and Low keep their name. At any risk class, a required check whose retained run examined nothing gets its own row. A `not applicable` row is lowered only by a `failed:` finding.

| Risk class | Rows | Evidence expected |
|------------|------|-------------------|
| Critical | The checks that carry the mandatory floor of its bug-surface class (`bug-surface-routing.md`), any other live or gating check that a merge, its tier or its autonomy candidacy rests on, and each enforcing reviewer | Every dimension that applies; fault detection targeted at each stated critical invariant |
| High | The same rows | The same; fault detection may be change-scoped (rule tests, a known-bad fixture, diff-scoped mutation). Experiments beyond what class and risk route to are `not applicable` |
| Medium | The checks an autonomy candidate rests on; otherwise one grouped row | For a candidate's checks, complete execution and one cheap detection signal (tool rule tests, or one known-bad fixture with a clean control); the grouped row is `not applicable`. Never a material gap |
| Low | One grouped row; no judge-path or loop row when the riskiest component they protect is Low | `not applicable`: ask for no experiment |

| Bug-surface class | Faults a qualification should target |
|-------------------|--------------------------------------|
| A — local invariant | The rule itself: tool rule tests or one focused known-bad case. A mutation campaign, a simulation or a formal probe is never a missing qualification there, and is ceremony risk only beyond what class and risk route to: simulation and formal tools are, mutation on the core at High or Critical risk is not |
| B — arithmetic | Sign, bound, overflow and conservation faults on the stated totals |
| C — protocol | The declared states were reached (failover, partition, retry) and a violated invariant is rejected |
| D — untrusted input | A known crashing or hostile input replayed; scanner rule tests; a request that must stay denied |
| E — probabilistic | The grader checked both ways (reference passes, known-bad fails); a do-nothing baseline scores at the floor |

## Deciding one status

1. Take the status that the table of the row's deciding dimension records for what you observed (`verification-effectiveness-signals.md`). When several observations hold, the first of these wins: a failure, not expected at this depth, not inspectable, absent, stale, partial, shown.
2. Then apply the dimensions that can only lower it:

| The lowering dimension records | The row is |
|--------------------------------|------------|
| `unqualified` | `unqualified`, keeping its `failed:` or `absent:` |
| `stale` | `stale` |
| `partially qualified`, or its own evidence cannot be read | `partially qualified` at best |
| `qualified` | Unchanged |

- A dimension that does not apply never makes a row `not applicable`: a preservation suite needs no baseline failure and is still rated on fault detection.
- Complete execution alone never makes a row `qualified`, unless execution completeness is its deciding dimension.
- A shortfall on the property the row is relied on for is `unqualified` on that property's own row, never `partially qualified`.
- A row that is `partially qualified` only because a lowering dimension could not be read files no debt: write `to confirm:` in its Gap cell.

## Evidence rules

- A known-bad input (elsewhere: planted or seeded violation, known-bad mutation, known-violating fixture, seeded defect) must fail **for the intended reason** and its clean control must pass. A run that went red for another reason (crash, timeout, build, import or collection error, a different rule) is neither a detection nor a failed qualification: the evidence is absent. Such a run never displaces a retained qualifying run, which still counts with its date.
- Prefer a few faults tied to stated business or architectural invariants. Survivors recorded as equivalent, irrelevant or out of scope with a reason are justified exclusions. Never require a universal mutation score or a perfect kill rate.
- Baseline-failure evidence applies to tests of new or changed behavior and to bug reproductions, never to characterization, preservation or equivalence tests, which pass on both revisions by design.
- Completeness is judged against the declared relevant scope, not the whole repository. Exclusions that are versioned, each with a reason, and risk-based selection are valid.
- For a reviewer, scope (what it read) and detection (what it caught) are separate signals and both are needed: files read is not detection, and detection on probes does not show that a change was read. Agreement between models earns no credit. Record scope only for human reviewers: never ask for seeded-defect probes of people.
- Requalification is due when a material change touches the verifier, its rules, its environment or the scope it must cover (for a reviewer: model, instructions, tools; for a test suite: tests or assertions of the stated invariant removed or weakened, or the runner, mutation or tool configuration changed). Keep the last qualifying run and record `stale`. Added tests and changes to the code under test do not make a qualification stale, and neither does a changed requirement: an expectation that no longer matches it is a failure (`unqualified`, Stale expectation), which no green rerun clears, and one that still matches is no gap.
- A result the judged agent could have written or altered without independent approval (an unprotected committed report, a pull-request or agent message, a status its own job posts) is a claim, never qualifying evidence. Evidence that a check failed counts wherever it is read.
- A verification budget (a time, cost or attempt limit) that runs out without the required evidence must escalate to a person: a loop whose spent budget reaches no one is `partially qualified` at best. A limit that lets the change merge, be promoted or be reported complete to an automated consumer without that evidence is a failed gate; the loop guard of an agent-side completion hook, which only ends the turn while a required server-side check still demands that evidence, is not.
- Human approval by risk class and containment requirements are unchanged: no status removes either.

## Existing findings on this axis

Do not derive again what another section established, and never file it twice.

| Finding the report already holds | Here | Debt row |
|----------------------------------|------|----------|
| Masked gate or a method present but not live (Component Breakdown, Gate integrity line); "boundary unprobed" (`agent-containment.md`); "fidelity unverified" (`dependency-twins.md`) | No row: the gap stays with its finding. Exception: a required check whose retained run examined nothing keeps its Zero execution row | The row it has (`Missing or bypassable gate`, `Present but not live`) |
| `weak (agent-writable)` in the Strength column of Missing Oracles | The judge-path protection row for the gates that depend on that oracle is `unqualified`. Conversely, when a judge-path row finds a test, spec or verifier-config path agent-writable where Missing Oracles counted a listed owner as protection (owner review is not required, or the agent's own approval counts), write `weak (agent-writable)` in the Strength column of each oracle that depends on that path, and of no other, and rate Autonomy Candidates on it | That single `Weak oracle` row: file it when Missing Oracles did not, otherwise widen its path list. Never a second row or a second cap |
| Oracle rot, asserts too little (Missing Oracles) | `unqualified` for the property whose fault survives | The `Oracle rot` row |
| Oracle rot, stale expectation (Missing Oracles) | `unqualified` (`failed:` Stale expectation) for the property whose expectation no longer matches its requirement, even when every mutant is killed; Evidence cites the expectation and the requirement at the commits read | The `Oracle rot` row, with no `Weak oracle` row beside it |
| A row of Qualifying formal evidence fails on an artifact that a job runs | `unqualified` | `Unqualified formal evidence` |
| Agent-only or LLM-only gate (Workflow Gate Assessment) | The reviewer row cites it | The `Missing or bypassable gate` row it has |
| Write-only evidence; Evidence rail missing (Gate integrity line) | Evidence nobody consumes or keeps qualifies nothing | `Unrouted feedback`; the row the gate finding has |
| Under-instrumented bug-surface; ceremony risk | The evidence floor is that finding; verification beyond what class and risk route to is ceremony risk, not debt | `Under-instrumented bug-surface`; none |
| Quality telemetry blind spot (AgentOps Telemetry) | That stream measures effectiveness as an aggregate trend (kill rate, false-positive rate): a trend never qualifies a check. When one unretained result causes both findings, keep one row | The per-check row, cited from the telemetry section |

## Maturity, candidates and debt

- A **material qualification gap** is a row of the Verification Effectiveness and Assurance table whose Enforcement is `gating` or `enforcing`, whose Risk class is Critical or High, and whose Qualification is `unqualified` or `stale`. It never changes a tier: `maturity-model.md` says what it limits.
- Autonomy Candidates: a component with a material qualification gap is Not ready. Any other `unqualified`, `stale` or `partially qualified` row is an open gap, except a `partially qualified` row whose Gap cell starts `to confirm:`. That row and evidence that is `not inspectable` lower Confidence, never Readiness.
- Debt: one cause and one fix are one row, cited by its ID from every section that surfaced it. Use the row the table above names. File the type `Qualification gap` only when no existing type names the liability, with the status in Current → Required (`gating, unqualified → qualified for [scope]`; `stale since [revision] → requalified`). `qualified`, `not inspectable` and `not applicable` rows are never debt.
- Severity of a debt row that the Verification Effectiveness and Assurance table surfaced, whatever its type (this rule takes the place of the report template's rubric for that row): High for a material qualification gap; Medium for any other `unqualified` or `stale` row and for `partially qualified` on a Critical or High risk component; Low for the rest. A row that another section also surfaced keeps the higher of the two severities.

## Report fields

Fill the Verification Effectiveness and Assurance table of `report-template.md`. Enforcement repeats the status already recorded (`enforcing` for a reviewer); when the required checks could not be read, write `live (required checks not inspectable)` for a `live` check. Qualification starts with one of the six statuses. Qualified scope is the fault class and the configuration (tool and rule-set version, thresholds, environment; for a reviewer, model and instructions). Observed scope is examined / expected in the check's own unit, with exclusions. Gap names the dimension and the rule label from the signals file; Remediation is the smallest step that would qualify the check, with its debt ID (`VD-n`).
Evidence is the retained record the status rests on, with the tested commit: the qualifying run, or the run that shows a `failed:` gap; for judge-path and loop rows, the rule or configuration read. Last qualified is the date of the last qualifying run (for those two rows, the date of the reading). For a `partially qualified` row it is the date of the run that showed the demonstrated part (for a row decided by execution completeness, the run that was read). Write `—` in a cell you have no evidence for: never fill it in.
On the **Qualified checks** line, N counts every row except `not applicable`; the five other statuses add up to N, so `not inspectable` stays visible as the unknown.

## Worked examples

| Example | Retained evidence | Status | Gap and debt |
|---------|-------------------|--------|--------------|
| Zero execution | A required job is green; its job log reports 0 tests since the test directory was renamed | `unqualified` | `failed:` Zero execution; `Missing or bypassable gate` |
| Partial execution | One of four shards uploaded no report and the job passed; the probe for the relied-on property ran in a reported shard | `partially qualified` | Partial execution; `Qualification gap` |
| Surviving meaningful fault | Mutation report: 38 killed, 2 survivors recorded as equivalent, 1 survivor moves the overdraft boundary | `unqualified` | `failed:` Surviving meaningful fault; the `Oracle rot` row. The 2 recorded survivors are no gap |
| Unrelated failure | The probe job is red on an install timeout; the planted violation was never evaluated and no qualifying run is retained | `unqualified` | `absent:` Unrelated failure; `Qualification gap` |
| Known-bad fails, clean control passes | Rule test: the violating fixture is flagged with the intended rule ID, the clean fixture is not | `qualified` | None; the scope is that rule, fault class and revision |
| Clean control rejected | Rule test: the violating fixture is flagged with the intended rule ID, and so is the paired clean fixture | `unqualified` | `failed:` Clean control rejected; `Qualification gap` |
| New-behavior test passes on baseline | The fail-to-pass record shows the new acceptance test passing on the base revision | `unqualified` | `failed:` Passes on baseline; `Qualification gap` |
| Preservation test | A characterization suite passes on both revisions by design; a retained seeded change fails it and the clean build passes | `qualified` | None: baseline failure is not expected of it |
| Agent-writable gate | No required owner review or deny rule covers tests, thresholds or workflows the agent can edit | `unqualified` | `failed:` Agent-writable judge path; the single `Weak oracle` row |
| Incomplete reviewer | An enforcing agent reviewer passed its probes, then approved a change after reading 12 of 41 files; unread files are on a High risk path | `unqualified` | `failed:` Unread change on a critical path; `Qualification gap` |
| Stale evidence | The last readable mutation result (committed report, retained job log or report artifact) predates a change to the mutation configuration and tool version | `stale` | Stale after verifier change; `Qualification gap`. The old run stays as the reference |
| Stale expectation | The requirement moved the loyalty discount from 10 to 15 percent; the suite still asserts 10 percent, is green and killed every mutant in a run made since | `unqualified` | `failed:` Stale expectation; the `Oracle rot` row. A green rerun changes nothing |
| Budget exhaustion | After the last allowed attempt the loop exits 0 and the change merges; nothing reaches a person | `unqualified` | `failed:` Budget exhaustion treated as success; `Missing or bypassable gate` |
| Inaccessible evidence | A job uploads a mutation report; `gh` returns 403 for run history and artifacts | `not inspectable` | `to confirm:` the unread source. No debt, no cap; dependent conclusions are provisional |
| Justified exclusions | The scan examined 412 of 440 files; the 28 others are generated clients excluded in versioned config, each with a reason; rule tests in the same job flag the violating fixtures and not the clean ones | `qualified` | None: the declared scope was examined |
| Low-risk non-applicability | Low risk, Class A at its mandatory floor; no mutation run or probe exists | `not applicable` | None: no debt, no experiment, outside the denominator |
| Required, never demonstrated | A custom rule pack is a required check; no rule test, known-bad fixture or probe exists and history is readable | `unqualified` | `absent:` No retained fault-detection evidence; `Qualification gap` |
