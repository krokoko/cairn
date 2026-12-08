# Verification Maturity Model

## Maturity tiers

| Tier | Name | Description | Key indicators |
|------|------|-------------|----------------|
| 0 | None | No automated verification | No test files, no CI, no linting |
| 1 | Basic | Tests exist but may be unreliable | Test files present, may not run in CI, possibly flaky |
| 2 | Reliable | Consistent test suite with CI gating | CI runs tests on every PR, required checks, low flake rate |
| 3 | Generative | Broad input exploration + explicit contracts | Property tests or fuzzing, schemas/contracts at boundaries |
| 4 | Formal + Operational | Proofs for critical paths, runtime validation | Model checking or deductive proofs, shadow/canary deployment |
| 5 | Evidence pipeline | Full verification loop with automated promotion | Structured evidence, replay labels, automated deploy decisions |

## Tier assessment criteria

### Tier 0 indicators
- No `test/`, `tests/`, or `*_test.*` files
- No CI configuration
- No linting or type checking configured

### Tier 1 indicators
- Test files exist (any count)
- Test framework configured (jest.config, pytest.ini, etc.)
- Tests may not run in CI or may be frequently skipped

### Tier 2 indicators
- CI pipeline runs tests on every PR
- Required checks block merge on failure and, once merges are frequent, test the merge result (strict base or merge queue)
- Flake rate < 5%, estimated from run history; flakes are surfaced and quarantined with an owner, not hidden by suite-wide retries (`gate-integrity.md`)
- Coverage is measured (not necessarily enforced)

### Tier 3 indicators
- Property-based tests exist (Hypothesis, fast-check, proptest)
- OR a fuzzing harness that runs per PR or on a schedule with a persisted corpus (a harness no job runs is Tier 1 capability, not Tier 3 evidence)
- Schemas or contracts enforce interface correctness, and contracts execute in the CI test run (a consumer contract counts only when the provider verifies it in CI)
- Stronger signal: stateful components tested against an executable reference model (stateful property tests)
- Type checking in strict mode

### Tier 4 indicators
- Formal specification exists for at least one critical component
- Model checking, bounded verification or deductive proof **runs in CI** (required check or scheduled verify-full job) and passes **Qualifying formal evidence** in `formal-evidence.md`
- Runtime verification or production monitors check invariants; deployed services have SLOs on user-facing paths with burn-rate alerts (not applicable to libraries)
- Shadow testing or canary analysis used for deployments, with pass/fail decided by automated metric analysis against stated thresholds (a traffic split advanced by hand and watched on a dashboard does not count)

### Tier 5 indicators
- All critical paths have machine-checkable specifications
- Verification evidence is structured and feeds deployment decisions
- Replay labels capture historical behavior for regression
- Automated promotion/rollback based on evidence thresholds
- For deployed services, a written error-budget policy gates releases (budget spent: only fixes ship until the service is back within its SLO), and each incident review adds a check, test or tighter objective
- Human review is exception-based, not routine-based

## Scoring rule

- Tiers are cumulative: a tier is met when all its applicable indicators hold and every lower tier is met.
- Tier 3 reads: (property tests or fuzzing) and boundary schemas or contracts, plus strict typing where the language has a strict mode.
- Overall tier = the lowest tier among High-criticality components (among all components when none is High). A component already at what its bug-surface class routes to (`bug-surface-routing.md`: Class A at its mandatory floor with no identified gap; Class E with its mandatory floor met) keeps its own tier but is left out of that minimum, unless no other component would remain.
- Count an operational method only when it is gating (`operational-signals.md`) and a formal artifact only when it qualifies (`formal-evidence.md`).
- Read required checks with the branch-rule probes in `gate-integrity.md` and flake rate from CI run history. When access is missing, record the indicator as "not inspectable": it neither meets nor fails its tier and is never reported as holding. Score the tier on the indicators you could inspect and mark it provisional, in the component row and on the Overall tier line, naming each unread indicator (for example `2/5 — Reliable (provisional: required checks and flake rate not inspectable)`).
- An indicator that does not apply (SLOs for a library) is skipped, not failed.
- Qualification (`verification-effectiveness.md`) is a second axis, not a tier input: an enforced check counts toward its tier as before, and a qualification gap never lowers a tier. A **material qualification gap** is a row of the Verification Effectiveness and Assurance table whose Enforcement is `gating` or `enforcing`, whose Risk class is Critical or High, and whose Qualification is `unqualified` or `stale`. Cite each one by its debt ID in the component row and, as a summary, on the Overall tier line, inside the same parenthesis as a provisional note: `4/5 — Formal + Operational (qualification gaps: VD-3, VD-7)`, or `2/5 — Reliable (provisional: flake rate not inspectable; qualification gaps: VD-3)`. Qualification evidence that is `not inspectable` leaves the tier as scored: name it in that parenthesis as `qualification to confirm: ...`; it makes the autonomy level the tier enables provisional (Mapping to autonomy levels), not the tier. A `not applicable` row is skipped, not failed.

## Agentic test pyramid

For agent-driven codebases, organize tests by **uncertainty tolerance** not just type:

| Layer | What belongs | Speed | Reliability |
|-------|-------------|-------|-------------|
| Base (most tests) | Deterministic tests on non-LLM components: validators, state machines, tool handlers | ms | High |
| Middle | Recorded tool interactions + LLM-as-judge evaluations against rubrics | seconds | Medium |
| Top (fewest tests) | Live staging simulations, agentic QA charters, human spot-checks | minutes | Variable |

Push determinism as low as possible — base-layer tests are cheap, fast, and trustworthy.

## Mapping to autonomy levels

| Verification tier | Enables autonomy level | Rationale |
|-------------------|----------------------|-----------|
| 0 | L0 | No safety net for agent actions |
| 1 | L1 | Agents can suggest; humans must verify |
| 2 | L2 | Agents can act; CI catches regressions; human reviews |
| 3 | L3 | Agents iterate within typed, tested, contracted bounds |
| 4 | L4 | Automated checks are authoritative; agents are gated |
| 5 | L5 | Full evidence loop; agents operate end-to-end |

A component whose only bug-surface class is A (`bug-surface-routing.md`: no secondary class, no
hand-rolled synchronization), at its mandatory floor with no identified gap (Scoring rule), keeps
its tier as scored. No identified gap means that every floor check is `live` and that the report
names no failure mode the floor misses; its qualification gaps are left to the limits below.
Property tests, contracts and formal methods are not routed to its class by default. So while
Missing Oracles rates its oracle strong (an exact oracle is strong only while its expectation is
traced to a current requirement and the agent cannot edit it), it is not held to this table above
Tier 2 for those methods: its Tier 2 or 3 enables up to L4 under the limits below, and so does the
overall tier when only such components set it. A deployed component reaches L4 only with the
operational indicators of Tier 4 that apply to it, and L3 without them. Otherwise this table
applies; a weak oracle is remedied by the trace or by protecting the test paths, not by a
higher-tier method.

The mapping is a ceiling, never an award. A tier enables L4 or L5 for a component only while that
component has no material qualification gap: a check that is required (`gating`, or `enforcing` for a reviewer) but has not
been shown to work enables at most L3 on that path, whatever the tier, and the same holds for the
overall tier. `partially qualified` does not cap, nor does an `unqualified` or `stale` row on a check that is only `live`: list both under Remaining gaps, except a `partially qualified` row whose Gap starts `to confirm:`, which lowers Confidence only.
`not inspectable` neither grants nor withholds a level: state the level the readable evidence
supports and mark it provisional. `not applicable` has no effect, and no status caps a Medium or Low
risk component. A tier enables L5 for a High-criticality component only while the check that carries its strong oracle has a row for that oracle whose Enforcement is `gating` and whose Qualification is `qualified` or `partially qualified`, and the overall tier only while every such component has one; without that row, as when the check gets none (absent, present but not live, or recorded as a Masked gate), it enables L4 at most. Nothing else changes: containment levels, bug-surface routing, oracle strength and
the human approval each risk class requires apply as before, and no qualification status substitutes
for any of them. A cap is lifted by qualifying the check, never by adding another unqualified one.
