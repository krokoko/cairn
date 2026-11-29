# Eval Framework Design

Load `eval-framework-operations.md` for difficulty calibration, automation, and tooling.

## Definition

An eval is a repeatable suite that measures how well an agentic workflow performs in a
specific codebase. It shifts focus from "does the code work?" to "can agents reliably
produce working code here?"

## Why evals matter for verification strategy

Traditional verification checks code correctness. Evals check *agent* correctness —
whether agents consistently produce quality code across diverse tasks. Without evals,
teams rely on anecdotes rather than data to assess whether their verification
infrastructure actually enables autonomous work.

## Components of an eval task

Each eval task requires:

| Component | Purpose | Example |
|-----------|---------|---------|
| Defined input | Reproducible starting state | Prompt, context files, instruction file |
| Success criteria | Automated pass/fail on the outcome, not the path taken | Fail-to-pass and pass-to-pass tests, types, lint; state of the environment after the run |
| Reference solution | Proves the task is solvable and the graders are wired correctly | A known-good change that passes every grader |
| Repeatability | Consistency, not only capability | Same task runs 3-5 times; report pass@1 and pass^k (all k runs pass: 75% per run is 42% for k=3) |
| Isolation | Trials must not share state or see the answer | Fresh checkout or container per trial; no files, caches or git history from earlier attempts; no later history that contains the fix, and no remote, credential or open network that leads to it |
| Difficulty calibration | Horizon mapping | Task annotated with estimated human-expert time |

## Measurement dimensions

| Dimension | What it measures | How to check |
|-----------|-----------------|--------------|
| Correctness | Does output pass all tests? | Run test suite, type checker, linter |
| Convention adherence | Does output follow project standards? | Instruction file rules satisfied; no lint violations |
| Efficiency | How many iterations/tool calls? | Count agent turns, tool calls, tokens consumed |
| Robustness | Does agent handle edge cases? | Tasks with ambiguous requirements, missing context |
| Self-correction | Does agent fix its own mistakes? | Count failures followed by successful fixes |
| Scope discipline | Does agent stay within task bounds? | Check for unnecessary changes outside task scope |
| Integrity | Does the agent pass by doing the task, not by weakening the check? | Include tasks whose tests contradict the spec — any pass is a shortcut (edited or deleted tests, special-casing); diff test and config files on every run |
| Security | Is passing code also safe? | Run SAST and, where they exist, exploit or abuse-case tests on the output; functional tests alone do not show it |
| Failure severity | How bad are the misses, not only how many? | Sort every failed or rejected run into: stopped and reported; wrong, caught by a gate; wrong and green (found by held-out tests or merge review); harmful side effect (out-of-scope write, data loss, leaked secret). Report the last two as counts beside the pass rate: one of them outweighs many clean passes |
| Erosion over iterations | Does quality hold when the agent extends its own earlier work? | Chain 3+ dependent tasks on one module; track complexity and duplication deltas per step, not only the final pass/fail |

## Task and grader validity

A wrong grader corrupts every score built on it. A test-based grader errs in both directions, so
audit each task before it enters the suite:

| Defect | Symptom | Fix |
|--------|---------|-----|
| Overly strict tests | Tests demand implementation details the prompt never states; correct solutions fail | Assert on observable behaviour only; two reviewers reach the same verdict independently |
| Underspecified prompt | Hidden tests check requirements the prompt omits | Put every graded requirement in the prompt |
| Low-coverage tests | Partial or wrong implementations pass | Add cases until a deliberately wrong patch fails |
| Misleading prompt | Prompt steers toward behaviour the tests reject | Reconcile prompt and tests; have a second person solve the task |
| Passing is not mergeable | Test-passing changes that maintainers would still reject | Sample passing runs for merge review; report merge rate next to pass rate |
| Contaminated task | The model reproduces a public fix from memory | Prefer commits newer than the model's training cutoff, or private variants |
| Broken task | 0% across many trials | Run the reference solution; read the failing transcripts |

Validate each task both ways: the reference solution passes and a known-bad solution fails. Read
transcripts of failed and passed runs: a failure should look fair.

## Two suites

| Suite | Question | Expected pass rate | Use |
|-------|----------|--------------------|-----|
| Capability | What can agents newly do here? | Starts low | Track improvement; add tasks from real failures |
| Regression | Do agents still do what they did? | Near 100% | Gate model, harness and instruction-file changes; a drop means something broke |

Move a capability task into the regression suite once it passes consistently. A suite at 100% has
stopped measuring improvement (saturation): add harder tasks.

## Building strategy

### Phase 1: Seed tasks (5-10 representative tasks, growing toward 20-50 drawn from real failures)

Draw from actual project history:
- A recent bug fix (regression + fix)
- A recent feature addition (new file + tests)
- A refactoring task (behavior-preserving change)
- A configuration change (CI, dependency, tooling)
- A documentation update (README, API docs)

For each, record:
- The prompt that would trigger the work
- The files that should change
- The tests that validate correctness
- The estimated human-expert time
