# Detection Patterns (Agent-Written Tests)

Extends AI005, AI009 and AI010 from `detection-patterns-gates.md`. A test written after the code, and
kept because it passed, shows that behavior is pinned. It does not show that the behavior is right.

## Evidence classes

| Class | Passes on the code it was written against? | Counts as |
|-------|--------------------------------------------|-----------|
| Catching test | No, written to fail on the change under review | A defect or a wrong test; triage before merge |
| Hardening test, expectation taken from the requirement | Yes | Regression and correctness evidence |
| Hardening test, expectation copied from the code's output | Yes | Regression evidence only |
| Fault-enforcing test | Yes, and fails once the defect is fixed | Negative evidence: it locks the defect in |
| Weak test | Yes, on correct and faulty code alike | Coverage only |

A fault-enforcing test is sensitive to change, so it can kill mutants while pinning the wrong
behavior. Mutation score, coverage and a green run cannot tell it from a sound hardening test. Only
the source of the expected value can.

## Gates

| Gate | Mechanism | Catches |
|------|-----------|---------|
| Expectation provenance | Tests cite a requirement ID or documented behavior; review compares expected values with the requirement, not with the code's output | Expectations copied from the implementation |
| Fail-to-pass proof (red before green) | CI runs a test of new or changed behavior, or a bug reproduction, against the base commit and requires it to fail on an assertion about that behavior (a collection, import, build or timeout error is not that failure), then to pass on the change; or an agent hook that blocks production edits until a failing test was observed. Hardening tests (characterization, preservation, equivalence) are exempt | Tests never seen failing: they pass with or without the change |
| Report, do not repair | Agent rule: a generated test that fails is a possible defect; stop and report instead of editing it until it passes | Fault-revealing tests discarded during refinement |
| Independent test author | Test-writer sees the spec, not the implementation | A misreading shared by code and tests |
| Read-only tests while implementing | Agent permission rules deny edits under test paths | Test modification (not special-casing: see `detection-patterns-gaming.md`) |
| Healed-test review | Review gate on agent-repaired test diffs (Playwright healer) and on run-time self-healing left enabled in CI (Cypress `cy.prompt`, hosted AI-maintained suites) | A failing end-to-end test rewritten or silently re-targeted into a passing or skipped test instead of surfacing a regression |
| Skip / focus accounting | Playwright `forbidOnly` and `failOnFlakyTests` in CI; `eslint-plugin-jest` `no-focused-tests`, `no-disabled-tests`; count of new `skip` / `fixme` markers per PR; executed tests compared with collected tests in the retained report, each skip carrying a reason | A suite that is green because the failing test no longer runs, or passed on retry |
| Property-test budget check | Grep on test config (below) | Properties that run on almost no inputs: budgets far below the library default, suppressed health checks, disabled failure persistence |
| Assertion-to-print ratio | Count assertions against `print`/`console.log` in test files | Tests that display values instead of checking them |
| Mock density per change | Per-PR delta on mock additions (a trend to watch, not a blocking gate) | Tests that verify stubs instead of real interactions |

Treat self-healing output like auto-updated snapshots: a healed or newly skipped test is an oracle
change that needs human review. An LLM reviewer alone is not a sufficient gate for test gaming.

## Detection patterns

```bash
# Python test files where value prints outnumber assertions
git ls-files | grep -E '(^|/)(test_[^/]*|[^/]*_test)\.py$' | while read -r f; do
  a=$(grep -cE '^[[:space:]]*assert |self\.assert|pytest\.raises' "$f")
  p=$(grep -cE '^[[:space:]]*print\(' "$f")
  [ "$p" -gt "$a" ] && echo "$f prints=$p asserts=$a"
done
# Scratch reproduction scripts committed outside the test tree
git ls-files | grep -E '(^|/)(repro|reproduce|debug|scratch)[_-][^/]*\.(py|js|ts)$'
# Property tests starved of inputs (defaults: Hypothesis 100, fast-check 100, proptest 256)
grep -rnE 'max_examples *= *[0-9]{1,2}\b|numRuns: *[0-9]{1,2}\b|cases: *[0-9]{1,2}\b|with_cases\([0-9]{1,2}\)|PROPTEST_CASES[=:] *[0-9]{1,2}\b' test/ tests/ __tests__/ src/ .github/ 2>/dev/null
# Generator health checks, failure persistence or shrinking switched off
grep -rnE 'suppress_health_check|database *= *None|PROPTEST_DISABLE_FAILURE_PERSISTENCE|max_shrink_iters: *0' test/ tests/ src/ .github/ 2>/dev/null
# Mock additions in test changes over the last 50 commits that touch tests (a trend, not a verdict; prints nothing on a shallow clone: not inspectable)
[ "$(git rev-parse --is-shallow-repository)" = false ] && git log -50 -p --format= -- '*test*' '*spec*' | grep -cE '^\+.*(jest\.mock\(|vi\.mock\(|sinon\.(stub|mock)|unittest\.mock|MagicMock|@patch|monkeypatch|Mockito\.)'
```

Hits are review prompts, not verdicts.

## Coverage levels

AI005, AI009 and AI010 are graded by their rules in Step 3 of the skill. The gates above define the
expectation-provenance check and the fail-to-pass proof that the AI005 rule names; what counts as retained
evidence that such a gate works is in `../../assess-verification/references/verification-effectiveness-signals.md`.
