# Generator-Evaluator Patterns

## Definition

The Generator-Evaluator pattern uses two agents in an adversarial loop: one writes
code (generator) and another judges it (evaluator). This creates verification
pressure beyond what self-review provides, since agents tend to be biased toward
their own output.

## Why self-verification is insufficient

An agent can write code and tests that agree with each other while both being wrong.
The generator and evaluator must use different perspectives, rubrics, or information
to provide genuine verification pressure.

## Pattern variants

### 1. Generator + Test-Writer (separation of concerns)

The generating agent writes implementation; a separate agent writes tests without
seeing the implementation. Tests express intent independently, catching cases where
implementation and tests silently agree on wrong behavior.

| Role | Input | Output | Key constraint |
|------|-------|--------|----------------|
| Generator | Spec/requirements | Implementation code | Cannot see evaluator's tests |
| Evaluator | Spec/requirements | Test suite (cases chosen per `test-design-techniques.md`) | Cannot see generator's implementation |
| Arbiter | Both outputs | Pass/fail + diagnostics | Runs tests against implementation |

### 2. Generator + Critic (adversarial review)

One agent generates code; another reviews it against a rubric, attempting to find
issues. The generator then fixes identified issues.

| Role | Input | Output | Key constraint |
|------|-------|--------|----------------|
| Generator | Task + context | Code change | Normal coding agent |
| Critic | Code change + rubric | Issue list | Must actively seek problems, not confirm quality; each blocking issue ships a reproducer (failing test or exploit) |
| Generator (round 2) | Issue list | Fixes | Addresses critic's findings |

### 3. Generator + Mutant (robustness testing)

After the generator produces code, a mutant agent deliberately introduces subtle bugs.
The test suite must catch them. A survivor on a stated invariant, with no recorded reason
(equivalent, irrelevant, out of scope), shows a weak test.

| Role | Input | Output | Key constraint |
|------|-------|--------|----------------|
| Generator | Task | Implementation + tests | Normal coding flow |
| Mutant | Implementation | Mutated versions | Subtle, realistic bugs only |
| Verifier | Tests + mutants | Kill rate and triaged survivors | Judges by survivors on stated invariants, not by the rate |

### 4. N-of-M Consensus (corroboration, not independence)

Multiple generator agents (N) produce solutions without sharing drafts; a comparator accepts when a
preset quorum of the N agree and flags divergence. Agreement is weaker evidence than the vote count
suggests: agents fail together where the specification is hard or ambiguous, and correlated errors
survive the vote.

| Role | Input | Output | Key constraint |
|------|-------|--------|----------------|
| Generator 1..N | Same spec | N implementations | Each works independently, no communication |
| Comparator | N implementations | Consensus areas + divergence | Flags disagreements for review |

Rules: compare versions against an external oracle or test campaign, never only against each other;
send **disagreement** to review as a pointer to hard or ambiguous specification clauses; vary model
family, language and prompt, but do not assume that removes shared failures; count N versions or N
judges as fewer than N independent checks; break ties with an external oracle, not a larger N.

## When to apply each variant

| Variant | Best for | Cost | Confidence gain |
|---------|----------|------|-----------------|
| Generator + Test-Writer | New features with clear specs | 2x generation cost | High (independent verification) |
| Generator + Critic | Complex changes, security-sensitive | 1.5x cost | Medium (reviewer bias possible) |
| Generator + Mutant | Testing test quality itself | 2-3x cost | High for test adequacy |
| N-of-M Consensus | Critical components that have an external oracle; surfacing specification ambiguity | Nx cost | Medium: failures correlate, so agreement corroborates but does not prove |

## Implementation guidance

### Making separation effective

The evaluator must genuinely bring independent perspective:
- Different system prompt / instruction set, and a different model family where possible
- Focus on failure modes, not confirmation
- Access to spec but NOT to generator's reasoning
- Calibrated rubrics with concrete criteria (not "looks good")
- Test cases derived with a case-selection technique (`test-design-techniques.md`), not by reading the implementation

### Cost management

Generator-evaluator is expensive. Apply selectively:
- High-criticality components only
- Security boundaries and auth logic
- Data migration and schema changes
- Public API surface changes

Reserve for cases where the cost of a missed bug exceeds the cost of dual generation.

### Integration with CI

Generator produces code; evaluator produces tests or critique; both merge into PR; standard CI validates; disagreements go to human review.

## Related patterns

Oracles: `oracle-patterns.md`. Gates and enforcement: `gate-design-patterns.md`. Measuring the loop: `eval-framework.md`. Manage cost by model routing (cheaper generator, stronger evaluator).
