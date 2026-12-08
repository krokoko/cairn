# Oracle Patterns

## Oracle taxonomy

| Type | Definition | Strengths | Weaknesses |
|------|-----------|-----------|------------|
| Exact | Known input/output pairs | Precise verdict on the cases it lists | Doesn't scale to large input spaces; an expected value can outlive its requirement |
| Metamorphic | Relations between executions | No need for exact answers | Weak relations give weak assurance |
| Differential | Compare multiple implementations | Catches divergence | Requires a reference impl, or a purpose-built reference model |
| Contract | Conformance to a schema or protocol | Machine-checkable; guards API boundaries | Verifies shape/protocol, not business correctness |
| Temporal | Legal state transitions and event ordering | Catches illegal sequences and protocol violations | Requires an explicit state/protocol model |
| Statistical | Bounded distributions/thresholds | Handles stochastic behavior | Not proof of correctness |
| Replay | Historical inputs with validated outputs | Reality-grounded | Stale if system evolves |
| Performance envelope | Measurable load/latency/resource bounds | Machine-checkable; prevents perf regressions | Doesn't verify functional correctness |
| LLM-as-Judge | Separate model scores output against rubric | Cheaper than human, handles ambiguity | Biases (position, verbosity, self-preference); run-to-run variance; needs calibration |
| Human | Domain expert judgment | Handles ambiguity | Slow, expensive, inconsistent |
| Behavioral twin | High-fidelity clone of external service | Tests real behavior, not assumptions; holdout scenarios limit agent gaming | Requires building/maintaining clone; fidelity drift unless fidelity tests re-run against the live service |

## When to use each oracle

**Selection rule**: pick the cheapest oracle that is still strong enough to reject bad changes
automatically. If an exact or differential oracle exists, do not reach for an expensive end-to-end
or human check; escalate to a stronger (costlier) oracle only when no cheaper one is strong enough.
Among oracles of equal strength prefer the one a human can audit fastest (a handful of properties
over a thousand examples): the oracle, not the diff, is what humans now review. Load
`oracle-patterns-sourcing.md` when no oracle exists yet, for rewrites and ports, for conformance
suites and for the rule on which findings may gate.

| Oracle | Use when | Pattern | Examples |
|--------|----------|---------|----------|
| Exact | Deterministic, enumerable inputs | `assert f(input) == expected` | Sorting, parsing, encoding |
| Metamorphic | Known relations between I/O | `assert f(shuffle(x)) == f(x)` | Search, compilers, ML |
| Differential | Reference impl or executable model exists | `assert impl(x) == ref(x)` | Rewrites, migrations, ports, stateful components (reference-model pattern in `test-design-techniques.md`) |
| Contract | API obeys schema/protocol | `assert conforms(response, schema)` | REST/gRPC APIs, library interfaces |
| Temporal | State transitions must follow rules | `assert legal(prev_state, event, next_state)` | State machines, workflows, protocols |
| Statistical | Stochastic but bounded | `assert mean(results) in CI` | ML inference, load balancers |
| Replay | Historical data with known-good outputs | `assert new(trace.input) ≈ trace.output` | API migrations, model upgrades |
| Performance envelope | Performance constraints must hold | `assert p99 < 100ms, mem < 512MB` | APIs, pipelines, real-time |
| LLM-as-Judge | Non-deterministic, human review too slow | `assert judge(output, rubric) >= threshold` | Docs quality, style, UX copy |
| Human | Domain judgment required | Route to review queue with criteria | Content moderation, design |
| Behavioral twin | Third-party integrations, agent-written code | `assert twin(request) ≈ production(request)` | API integrations, SaaS connectors |

### Metamorphic relations catalog

- Permutation: `sort(shuffle(x)) == sort(x)`
- Monotonicity: `if input grows, output grows (or shrinks)`
- Inclusion: `search(specific) ⊆ search(general)`
- Idempotence: `f(f(x)) == f(x)`
- Inverse: `decode(encode(x)) == x`

### LLM judge and LLM review limits

| Limit | Design rule |
|-------|-------------|
| Bias (position, verbosity, self-preference, authority) | Use a different model family than the generator; calibrate against 50-100 human-labeled gold examples |
| Run-to-run variance: the same review of unchanged code returns different findings | Run k times; findings that recur are signal, one-off findings are leads to triage, not blockers |
| A clean run is not absence of defects | Never the only gate for a risk class; keep a deterministic check (tests, SAST, SCA) underneath |
| Correlated agreement: judges that share a prompt, training lineage or model family err together | Count distinct model families and information sources, not votes; calibrate the panel, not only each judge; never let a panel outvote a deterministic oracle that exists |
| Unreproduced finding | A finding with a reproduction (failing test, proof-of-concept, counterexample) blocks; route the rest to triage (`oracle-patterns-sourcing.md`) |

### Human oracle

Route low-confidence outputs to human review queue with structured evaluation criteria. Use only when no automated or LLM-based method can assess correctness.
Two forms: review of the change, and validation of the running product (chartered exploratory
session, beta channel, usability test). Spend validation on intent, usability and the unexpected.

### Behavioral twin pattern

A behavioral twin is a high-fidelity clone of an external service (SaaS API, third-party system) built specifically for testing. Unlike interface mocks (which verify assumptions) or contract tests (which verify schemas), twins verify **actual behavioral compatibility**.

Twins are for services you cannot run. For infrastructure you can run yourself (database, broker,
cache), use the real dependency in a container (Testcontainers) instead.

**When to recommend:**
- Codebase integrates with 3+ external services
- Integration code is agent-written (high plausible fabrication risk)
- Interface mocks exist but integration bugs still reach production
- Rate limits or costs prevent testing against real services at scale

**Architecture:**
- Reuse before building: vendor emulator or sandbox first, record/replay stub second, custom twin last (load `../../assess-verification/references/dependency-twins.md` for stand-in kinds and fidelity evidence)
- Twin built from public API docs + SDK compatibility targets, then compared with the live service until no behavioral difference is found
- Fidelity tests: prove each test on the live service first, then run it unchanged against the twin; publish the pass rate with every twin release; behavior no fidelity test covers is unverified
- Stateful and resettable: a write changes the next read; seed every scenario from a known state
- Self-contained binary (no network dependencies)
- Scenarios stored externally as holdout sets the agent cannot read (repeated pass/fail feedback still leaks them: limit and log it)
- Verification measured as satisfaction (probabilistic) not boolean pass/fail

**Key distinction from mocking:**

| Approach | Verifies | Agent can game? | Catches fabrication? |
|----------|----------|-----------------|---------------------|
| Interface mocks | Code structure | Yes | No |
| Contract tests | Schema compliance | Partially | Partially |
| Real dependency in a container | Behaviour of infrastructure you can run (database, broker, cache) | No | Yes, for that dependency |
| Behavioral twins | End-to-end scenario satisfaction | Hard (holdout, while feedback on it is limited) | Yes |

## Converting implicit oracles to explicit ones

| Implicit pattern | Explicit conversion |
|-----------------|---------------------|
| "It looks right" | Define specific properties to check |
| "No one complained" | Define an SLO on a user-visible indicator; alert on error-budget burn rate and gate rollout on it |
| "Manual QA passed" | Capture QA criteria as automated checks |
| "Same as before" | Add snapshot/differential testing |
| "Meets requirements" | Encode requirements as contracts or schemas |
| "Implements the standard" | Run the standard's conformance suite (Test262, web-platform-tests, MCP conformance) as an externally owned oracle |
