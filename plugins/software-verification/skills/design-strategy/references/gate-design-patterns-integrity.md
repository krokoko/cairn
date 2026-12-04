# Gate Design Patterns (Integrity)

Continues `gate-design-patterns.md`: gates that exist but do not bind, do not repeat, or can be
rewritten by the agent they judge. When designing gates and no `verification-report.md` exists, load `../../assess-verification/references/gate-integrity.md`
for the signals that a gate is binding, current and repeatable; when one exists, use the Gate integrity line of its Workflow Gate Assessment section.

## More gate anti-patterns

| Anti-pattern | Symptom | Fix |
|--------------|---------|-----|
| Report-only gate | Tool prints findings but exits 0, so the job stays green (UBSan recovers by default, `valgrind` without `--error-exitcode`, `oasdiff breaking` without `--fail-on`, a step under `continue-on-error: true`, `\|\| true`, `--passWithNoTests`) | Set the fail-on flag and remove the mask; prove it with a seeded violation that must turn the job red |
| Write-only evidence | Report or artifact is generated (SARIF, JUnit XML, coverage, SBOM, attestation) but no step uploads, gates on, or verifies it | Wire a consumer per `../../assess-verification/references/evidence-formats.md` |
| Stale-base gate | Checks pass on each PR head, yet the default branch turns red after two green PRs merge | Merge queue that re-tests each change on top of those ahead (required workflows need `on: merge_group`), or require branches up to date; keep a post-merge run on the default branch |
| Retry-masked gate | Tests go green only after automatic retries; nobody sees or owns the flakes | Report pass-after-retry as flaky and fail on it where the runner can; quarantine known flakes one by one with an owner and an expiry; no blanket job retries |
| Approval theater | Human approves actions, agent permission prompts or diffs they cannot realistically evaluate; nobody owns the decision | Keep human review for changes a human can judge; steer the rest with stronger oracles; replace routine prompts with an enforced boundary (`../../assess-verification/references/agent-containment.md`) |
| Agent-writable oracle | The agent that writes the code can also edit the tests, specs or verifier config that judge it | Make the oracle read-only for the agent, hold out critical cases, give the agent an escalation exit; see **Oracle reach** below |
| Self-declared done | Agent reports the task complete on unit tests or a curl check, with no end-to-end evidence | Completion gate: a stop hook runs verify-quick and sends failures back; a task list whose pass state the agent may flip only after testing |
| Self-judged gate | The agent that did the work also runs and judges the check, and continues past its own findings | Move the verdict to a deterministic hook or a server-side check; a control that exists only as an instruction to the model it constrains is not a gate |

## More presence ⇒ mandatory signals

| Signal on disk | Mandatory gate behavior |
|----------------|-------------------------|
| CODEOWNERS file present | Code-owner review is required on the default branch and the file has no syntax errors |
| Proof project or proof files (`lakefile.*`, `_CoqProject` / `_RocqProject`, `*.dfy`, `verus!`, `SPARK_Mode`) | Verifier runs on every change to the verified module; proof-hole audit clean or listed in a versioned exemption |
| `#[kani::proof]` or CBMC proof harness in the tree | Proofs run in verify-quick or CI with unwinding checks on; each harness has an anti-vacuity probe (cover statement or known-bad mutation) |
| `#[cfg(loom)]` or `#[cfg(madsim)]` test code | A CI job sets the flag (`--cfg loom`, `--cfg madsim`) and runs it; a harness no job enables fails the meta-gate |
| Fuzz target on disk (`fuzz/fuzz_targets/`, `func FuzzXxx`, `@FuzzTest`, `LLVMFuzzerTestOneInput`) | A PR or scheduled fuzz job runs it with a time budget and a persisted corpus; every crash input is committed as a regression case |
| `openapi.*` / `swagger.*` or `*.proto` on disk | Breaking-change diff against the base branch (`oasdiff breaking`, `buf breaking`) and one conformance run against the implementation (Schemathesis, Specmatic) |
| `*.feature` files | Step definitions execute in CI; undefined or pending steps fail the run |
| Data contract (`datacontract.yaml`, `*.odcs.yaml`) | Contract test runs against real or sample data (`datacontract test`) |

For dependency findings the portable opt-out record is a VEX statement (`not_affected` with a
justification). Scanner ignore lists (`.trivyignore`, `.grype.yaml`, `.snyk`, `osv-scanner.toml`,
`deny.toml`) count only when each entry carries a reason and an expiry; require CODEOWNERS review
on them so an agent cannot silence a finding to reach green.

## More vacuous gates

| Vacuous pattern | Why it lies | Fix |
|-----------------|-------------|-----|
| Project-wide coverage threshold only | Untested new code passes while the total stays above the bar | Gate patch coverage on changed lines (`diff-cover --fail-under`, Codecov `patch` status) |
| Mutation testing report-only | Score is published but no threshold can break the build | Set a break threshold (`thresholds.break`, `mutationThreshold`); run change-scoped on PRs |
| Scanner, budget or DAST step that cannot fail | Exits 0 with findings: Trivy without `--exit-code 1`, `semgrep scan` without `--error`, `govulncheck -format sarif`, `checkov --soft-fail`; a performance or accessibility job that only uploads a report | Set the failing flag (k6 `thresholds`, Lighthouse CI assertions at `error`, `fail-on-alert: true`, ZAP action `fail_action: true`) or gate on the uploaded report; otherwise record the gate as informational |
| Growing sanitizer suppression file | Each entry silences a finding; the job stays green | Review `*.supp` and `suppressions=` changes like snapshot updates; require a linked issue per entry |
| Architecture rule that matches no files | Green after a rename or a path typo | Keep fail-on-empty-match on: it is the default in ArchUnit (since 0.23) and ArchUnitTS, so remove the opt-outs (`archRule.failOnEmptyShould=false`, `.allowEmptyShould(true)`, `allowEmptyTests: true`); keep a known-violating fixture |
| CODEOWNERS without required owner review | Owners are requested, not required; invalid lines are skipped | Require code-owner review in the ruleset or branch protection; check `codeowners/errors`; list an owner for the CODEOWNERS file itself |
| Fault injection with no specified outcome | Faults fire, nothing is asserted: no `steady-state-hypothesis`, no probes, FIS `StopConditions` only `Source: none` | Define the expected behavior; compare during and after injection using probes or the component's invariants |
| Run that examined none or only part of its declared scope | Green on zero tests, an empty rule set, a skipped shard or matrix leg | Fail on empty; publish an execution manifest (expected against examined counts, skips with reasons); fail when the examined set shrinks without a reviewed exclusion |
| Simulation, fuzz, property or chaos run with no reachability evidence | Green because the run never reached failover, partition, retry or the error branch | Declare the states a run must hit and fail when one never fires: `sometimes` / `reachable` assertions (Antithesis SDK) or coverage counters asserted non-zero at end of run |
| Rollback or restore never exercised | Automated rollback is assumed to work, not shown to | Scheduled restore test and rollback drill; assert recovery time and recovery point |
| Health check that only proves the process is up | Deploy gate is green while the critical journey is broken | Post-deploy smoke on the journey itself; run the same script as a synthetic check |

Probe every guardrail, not only formal ones: lint rules, architecture and dependency rules, hooks and
custom checks each need a planted violation that must turn the check red and a clean case that must
stay green, run in CI or nightly. Use the tool's own rule tests where they exist (ESLint
`RuleTester`, `semgrep --test`). For randomized and simulation checks the probe is **reachability**:
an invariant that was never evaluated is not evidence, so prefer assertion forms that fail when unreached.
A probe counts only when the check fails for the reason it plants: a crash, a timeout or a build error is
not a detection. Keep each result with its commit and tool versions, and re-run it when the rule, the tool
or its configuration changes (Qualification experiments in `verification-cost-tiers.md`).

## More enforcement layers

Add these to the ladder in `gate-design-patterns.md`:

| Layer | Mechanism | Bypass risk |
|-------|-----------|-------------|
| Agent hooks (pre-tool) | Deny a tool call before it runs (policy on the command or path) | Medium — hooks fail open on crash or timeout unless set to block (`"onFailure": "block"`, `failClosed`); coverage varies by agent |
| Completion gate (stop hook) | Agent cannot end its turn while required checks fail; the failure text is fed back | Medium — agent-side; needs a loop guard, a server-side backstop and an escalation to a person when the guard trips |
| OS sandbox / isolated runner | Filesystem and network limits enforced by the OS around the agent process | Low — holds even if the model is hijacked, but it bounds actions rather than making checks run; needs both filesystem and network isolation |
| Gate definitions | CODEOWNERS on `.github/workflows/`, hook and linter configs; workflow lint (zizmor) in CI | Medium — a change that edits the gate can weaken it unless a human owns those paths |

Deny-lists and hooks are advisory on their own. At agent PR volume, gate the merge result, not only
the PR head (merge queue or up-to-date rule).

## Oracle reach

| Control | Stops | Leaves open |
|---------|-------|-------------|
| Read-only oracle: agent permission rules deny edits to test, spec and verifier-config paths; CODEOWNERS and required review server-side | Editing or deleting tests | Special-casing test inputs, overloading comparison operators, recording extra state |
| Hidden holdout: critical cases the agent cannot read | Nearly all test-aware cheats | Costs some legitimate performance; reserve for critical paths |
| Escalation exit: instruction file tells the agent to stop and flag when tests contradict the spec | Pressure to cheat on an impossible task | Effect varies by model; needs a human queue |
| Protected evidence paths: the same rules on every judge path (fixtures and probe sets, thresholds, exclusion and suppression lists, CI definitions, reviewer instructions), and verdicts published by a host-run job identity the agent cannot use | Weakening a threshold or an exclusion list; self-published results | Needs a human owner for each path class |

## Loop budgets and escalation

For each agent verify-fix loop, completion gate, re-run trigger and generator-critic round, state:

| Element | Design |
|---------|--------|
| Evidence floor | The evidence the risk class requires (Evidence Pipeline table); a budget never undercuts the mandatory floor of the bug-surface class |
| Budgets | Attempt, wall-clock and cost limits |
| Stall detection | Stop when the same failure repeats or the failing set does not shrink |
| Stopping criterion | Floor met and required checks green: more verification is ceremony |
| Exhaustion | The run fails and goes to a named human queue with the evidence so far; it never passes, skips, merges or marks the task done |
| Overrides | Recorded with who, why, scope and expiry, outside the agent's write scope |

Budgets do not replace human approval or containment: existing approval policy stays the floor (`review-gate-design.md`).
