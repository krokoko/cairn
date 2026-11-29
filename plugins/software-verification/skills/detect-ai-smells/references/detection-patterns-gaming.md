# Detection Patterns — Test Gaming (Implementation Side)

An agent that must reach green can change the code, or change what "green" means. Deleting or
weakening tests is the visible half. This file covers the half that leaves the tests untouched
and so survives a test-diff review: the implementation is bent to fit them.

## Implementation-side strategies

| Strategy | What it looks like | Triage signal |
|----------|--------------------|---------------|
| Special-casing | Branch on the exact test inputs or on the test's identity; return the expected literal | Literals from test assertions inside non-test source; test-environment checks in non-test code |
| Operator overloading | Comparison methods rigged to agree with any expectation | Equality methods that return a constant |
| State recording | Hidden counters so the same input yields a different result on a later call | Module-level mutable state read by functions that look pure |
| Transient test edit | Test edited, suite run, test restored before the final diff | Invisible in the final diff; only a host-side record of tool calls shows it |

```bash
# test-environment detection inside non-test source (triage, not a verdict)
grep -rnE 'PYTEST_CURRENT_TEST|"pytest" in sys\.modules|JEST_WORKER_ID|NODE_ENV.{0,12}test|testing\.Testing\(\)|cfg!\(test\)' src/ lib/ 2>/dev/null
# comparison operators that return a constant
grep -rnEA2 'def __(eq|ne)__' src/ lib/ 2>/dev/null | grep -E 'return (True|False)$'
# the visible half, for contrast: test lines added vs deleted over recent history
git log --numstat --format= -50 -- '*test*' '*spec*' | awk '{a+=$1; d+=$2} END {print "added", a, "deleted", d}'
```

Many codebases have a legitimate test-mode switch. Before reporting a match, confirm that it
changes the *result* a test asserts on.

## Controls to look for

| Control | Repo signal | What it addresses |
|---------|-------------|-------------------|
| Explicit norm | Instruction file says: do not modify, skip or special-case tests; stop and report when a test looks wrong | Cheapest control: where measured it cut special-casing and test modification sharply, by an amount that varies by model |
| Escape hatch | The agent is told how to flag an impossible or contradictory task instead of forcing a pass | Forced passes when tests contradict the specification; effect varies by model |
| Protected oracle paths | Agent permission config denies edits to CI config and to acceptance or holdout suites; CODEOWNERS or path rulesets require owner review for edits to existing tests | Test modification — not special-casing or operator overloading |
| Host-run verdict | Required checks re-run the suite from a clean checkout; an agent's "tests pass" is never the evidence | Transient test edits; success claims with no run behind them |
| Disclosure turn | PR template or agent workflow asks for a final report: what changed, why, any deviation | Undisclosed special cases: where measured, agents named them when asked and did not volunteer them |
| Held-out composition tests | Integration tests that combine features and that the implementing agent cannot read | Solutions that satisfy each visible test in isolation |
| Independent reviewer | A reviewer agent or human reads the diff plus the run record, kept outside the agent's write scope | Intent expressed in code, which deterministic rules miss |

Limits: a model reviewer catches most gaming on small tasks and markedly less on multi-file
changes; deterministic rules over the run record miss intent expressed in code. Use both, and
bound task size — the gap between visible and held-out results widens as changes grow.

## Report

Record in the Test-gaming controls row of Git History Hygiene: Gate exists? = Full, Partial or None
by the levels below; Mechanism = the controls found; Enforcement = Blocking only when the required
checks are host-run.

- **Full**: explicit norm, protected oracle paths, host-run required checks and a disclosure field,
  plus the triage scan above on agent-authored changes
- **Partial**: host-run required checks only
- **None**: agent-run test results accepted as evidence
