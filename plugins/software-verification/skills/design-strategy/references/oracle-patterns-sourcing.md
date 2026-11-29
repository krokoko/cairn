# Oracle Patterns (Sourcing)

Continues `oracle-patterns.md`: where a strong oracle comes from when none is in the repository,
and when a finding is strong enough to gate.

## When no oracle exists yet

Do not recommend autonomy, and do not invent a weak oracle to fill the cell. In order:

1. Bound the blast radius: sandbox, deny-by-default permissions, no production credentials, reversible changes only (load `../../assess-verification/references/agent-containment.md`).
2. Freeze current behavior with a characterization or differential test, the cheapest oracle available.
3. Route the output to a human who validates the running result, and log the component as verification debt.

## Reference oracles for rewrites and ports

When an agent rewrites or ports a component, the cheapest strong oracle usually exists already.

| Pattern | How |
|---------|-----|
| Inherited conformance suite | Port the original project's tests, or a standard's suite, and require the rewrite to pass them |
| Known-good bisection | Build most units with the reference implementation and the rest with the candidate; shrink the candidate set until the failing unit is isolated |
| Reference model | Compare the implementation with a small executable model on random operation sequences (`test-design-techniques.md`) |

Limits: an inherited suite carries the original's bugs and gaps, and passing it is not completion.
Record what the suite does not cover. The verifier must be close to perfect, or the agent solves the
wrong problem.

## Conformance suite (externally owned contract oracle)

When a component implements a published standard or protocol, the standard's own test suite is
the strongest contract oracle available: a third party wrote it and the agent does not own it.

| Signal | Action |
|--------|--------|
| Code implements a standard (language, wire protocol, file format, auth flow) | Run the standard's suite in verify-full; report pass rate with the suite revision |
| Suite vendored without a pin | Pin by commit (submodule or lockfile); a floating suite is implicit drift (AI008) |
| Expected-failure or skip list present | Additions are oracle changes: require human approval |

Examples: Test262 (ECMAScript), web-platform-tests, JSON-Schema-Test-Suite, the MCP conformance suite.

## Reproduction rule for findings

Applies to finders whose output varies between runs or needs triage: critic and review agents,
LLM security review, AI pentesters, DAST alerts, fuzzers, model checkers. A finding may block a
merge only when it ships a reproducer. Deterministic rule matches (lint, SAST rule, SCA advisory,
secret scan) are their own reproducer and gate as before.

| Finding source | Reproducer to require | Without it |
|----------------|----------------------|------------|
| Critic or review agent | Failing test that passes after the fix | Comment only; escalate to a human when risk is high |
| DAST / AI pentest | Request sequence or exploit replayed against the running app | Triage queue, not a gate |
| Fuzzer / property test | Minimized failing input checked in as a regression test | Flaky report |
| Model checker / bounded proof | Counterexample trace or generated test | Unexplained red |

A reproduced finding proves **presence**; a clean run never proves absence. Keep each reproducer
as a regression test.
