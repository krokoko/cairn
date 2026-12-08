# Level Transitions

Requirements for advancing from one autonomy level to the next.

## Category floors

The assessment sets the level from the weighted overall score and then applies its caps, so a
transition is planned against three conditions:

1. The overall score reaches the lower bound of the target level's band: **16** for L1, **36** for L2, **56** for L3, **76** for L4, **91** for L5 (category weights: `../../assess-readiness/references/scoring-rubric.md`).
2. Each gating category of every transition crossed reaches that same bound (its floor). A target of L5 uses the floors stated under "L4 to L5" instead: they are minimums, and condition 1 (91+) still applies. Raise the other categories only as far as the overall score needs.
3. Every cap and missing prerequisite the report names is cleared.

"Below the floor for the target level" in the skill and its references compares the named category
with the bound in condition 1 (for L5, with its floor under "L4 to L5"), whether or not it gates the
transition.

The minimum requirements under each transition do not set the level: the score and the caps do.
The report lists under Blockers each one that is not met, at every level up to and including the
next one, and the roadmap puts those up to its target level on the critical path; for a transition
the Blockers do not cover (one past the next level, or a report that lists no minimum requirement)
it checks the requirements in the codebase first. Leave out a requirement that does not apply to
the codebase (deployment and delivery for a library or CLI), write "to confirm" beside one whose
evidence cannot be read (branch rules without access, a review practice, an acceptance rate), and
do not repeat a gap that a cap, a prerequisite or a `VD-n` blocker already names.

## L0 to L1: Human only -> Assisted

**Minimum requirements:**
- README exists with basic project description
- At least one source file has type annotations or docstrings
- Project can be built/run with documented steps

**Gating categories:** Documentation, Structure and modularity

## L1 to L2: Assisted -> Reviewed

**Minimum requirements:**
- CI pipeline exists and runs on PRs
- Test suite exists with at least basic coverage
- Linting or formatting enforced in CI
- Agent changes arrive as reviewable pull requests (a PR template or a protected default branch exists)

The assessment enforces the first two together: where it can read that no CI job runs the test
suite before merge, the level is capped at L1 (Missing basics in
`../../assess-readiness/references/autonomy-levels.md`).

**Gating categories:** CI reliability, Testable boundaries

## L2 to L3: Reviewed -> Bounded iteration

**Minimum requirements:**
- Tests are reliable: no blanket retries, flaky tests quarantined or tracked (flake rate below 5% where run history is available)
- Type checking is enforced (strict mode)
- Clear module boundaries that scope agent changes
- Integration tests cover critical paths
- Required checks block merge on failure

**Gating categories:** Typing strength, Testable boundaries, CI reliability

**Collaboration:** Begin estimating iteration cycles on agent-assisted PRs; optional workflow
artifact dir for active plans.

**L2→L3 hinge:** This transition requires explicit investment — it does not happen organically.
Load `l2-to-l3-hinge.md` for the paired codebase + repo-enabler checklist.

## L3 to L4: Bounded iteration -> Verified autonomy

**Minimum requirements:**
- Property-based tests or contracts cover critical invariants (for a component whose only bug-surface class in a verification report is A, a local invariant, at its mandatory floor with no gap that report names: its focused unit tests)
- Coverage is tracked and enforced above a threshold; mutation testing on critical modules checks that those tests can fail (coverage alone can be met by tests that assert nothing)
- Deterministic environment and deployment (reproducible environment, infrastructure as code)
- Architecture decisions are documented
- CI is the authority for merge decisions: required checks cannot be masked and test the merge result
- No material qualification gap: where a verification report exists, no gating check on a Critical or High risk component is unqualified or stale (retained evidence shows that the check works)
- Strong feedforward surfaces: concise instruction file with verified commands and no configuration smells, module boundary enforcement, pre-commit hooks
- Agents run inside an enforced boundary (OS sandbox or isolated runner, deny-by-default network, scoped credentials); always-on permission bypass is disabled outside it
- Compound engineering in practice: corrections feed back into durable surfaces
- Workflow artifacts for in-flight work (plans or specs) linked from the instruction file
- First-pass acceptance estimated or tracked; iteration cycles decreasing on bounded tasks

**Gating categories:** Machine-readable intent, Testable boundaries, CI reliability, Deterministic environment and deployment, Architecture decisions, Progressive context disclosure, Feedforward surfaces, Compound engineering readiness

## L4 to L5: Verified autonomy -> End-to-end autonomous

**Minimum requirements:**
- Machine-readable specifications for all critical behavior
- Oracles exist for all critical paths; statistical or LLM-as-judge oracles count only as supplementary evidence, never as the sole oracle on a critical path
- Evidence pipeline: structured verification evidence feeds merge/deploy decisions
- Progressive delivery with automated rollback
- Human review limited to exceptions and architecture changes
- All hidden state documented and config validated
- Consistent naming and patterns across entire repository
- Structured errors with actionable messages everywhere
- Regenerative components: key modules rebuildable from specs/tests without knowledge loss
- Comprehensive feedforward: computational and document-based controls prevent most errors proactively
- Mature compound engineering: feedback flywheel operational, first-pass acceptance high
- Excellent context friendliness: files sized for agent windows, layered docs, retrieval-optimized naming

**Gating categories:** Machine-readable intent (must be 90+), Feedforward surfaces (must be 85+), all other categories 76+

**Hard prerequisites (all required — L5 is gated by the weakest, not the average):**
At L5 humans leave the code-review loop entirely, so the safety net is the oracle, not a reviewer.
Treat these as pass/fail gates, not scored categories:

- [ ] Codified, **executable** specifications for all critical behavior (not prose — runnable: BDD/Gherkin or tests whose name or tag carries the requirement ID, contracts, schemas)
- [ ] A **strong oracle on every critical path** (machine-checkable and deterministic — see the verification plugin's oracle analysis; weak/brittle oracles do not count, and neither does a check with a material qualification gap; the verification report must rate the check that carries each critical component's strong oracle gating, and qualified or partially qualified)
- [ ] A **reliable simulation/staging environment** that mirrors production closely enough to trust pre-merge validation
- [ ] Telemetry rich enough to detect **silent failures** — wrong-but-not-crashing behavior — not just exceptions and downtime
- [ ] Progressive delivery with **automated rollback** triggered by that telemetry
- [ ] An **agent boundary outside the model's control** (policy the agent cannot edit, tested with a known-bad action) — it caps damage where oracles are silent

If any prerequisite is missing, the codebase is not L5-ready regardless of score: agents would ship
defects faster than the (now absent) human reviewer could have caught them. Recommend staying at L4
and closing the missing prerequisite first.

For staging, telemetry and delivery the assessment needs a record that each ran, not only its
configuration: plan the first run or drill and keep its record where the assessment can read it.
