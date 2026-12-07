# Verification Taxonomy

## Method ratings

Ratings: VH=Very High, H=High, M=Medium, L=Low. Columns: Assurance / Cost / Automation / Scalability / Expertise. Cost and Expertise assume human authoring; see the Resources row in `decision-framework.md`.

### Testing and generative methods

| Method | Key tools | Ratings (A/C/Au/S/E) | When to use |
|--------|-----------|----------------------|-------------|
| Unit testing | pytest, Jest, go test | M / L / H / H / L | Per-PR baseline; deterministic, scoped logic |
| BDD / executable specs | Cucumber, Behave, godog, Reqnroll | M / M / H / M / M | Acceptance criteria as runnable Gherkin; links intent to tests |
| Integration testing | testcontainers, supertest | M / M / H / M / M | Cross-boundary interactions (DB, APIs, queues) |
| System testing | Playwright, Cypress (web); Appium, Maestro (mobile) | M-H / H / M / L-M / M | Release gates, customer-visible workflows |
| Property-based testing | Hypothesis, fast-check, proptest | H / M / H / H / M | Clear invariants: round-trips, ordering, idempotence |
| Reference-model (stateful) property testing | Hypothesis `RuleBasedStateMachine`, fast-check `fc.commands`, proptest-state-machine, rapid | H / M-H / H / H / M | Stores, caches, queues, state machines: random operation sequences checked against a small executable model; try before TLA+ |
| Fuzzing | libFuzzer, AFL++, cargo-fuzz, go test -fuzz | M-H / M / H / H / M | Parsers, codecs, security-sensitive inputs |
| Fault injection in tests | Toxiproxy, fail points (pingcap/failpoint, gofail, fail-rs) | M-H / L-M / H / H / M | Timeout, retry and partial-failure paths of code that calls dependencies; runs in CI with no production risk |
| Dynamic security testing (DAST) | ZAP, Nuclei; garak or PyRIT for LLM features | L-M / M / H / M / M | Deployed web apps and APIs, LLM features reachable by user input: injection through real request paths, misconfiguration, known-vulnerability probes; shows presence of flaws, never absence |
| Consumer-driven contracts | Pact, Stubborn Contract (formerly Spring Cloud Contract) | M-H / M / H / H / M | Multi-service APIs; prevents agent-caused breaking changes |
| Behavioral twin testing | Vendor emulators and sandboxes, WireMock, Microcks, agent-built service clones (kinds: `dependency-twins.md`) | M-H / M-H / H / M / M | Third-party integrations; verifies real behavior, not assumptions |
| Approval / characterization testing | ApprovalTests, insta, snapshots; visual: Playwright `toHaveScreenshot`, Storybook + Chromatic | M / L / H / M / L | Freezing existing behavior of untested/legacy code before refactor; text/render-heavy output; UI where layout is the behaviour |
| Regression replay | Captured inputs/outputs, production golden traces | M / L-M / H / H / L | Every bug becomes a permanent test case; replay sanitized production traffic against a candidate |
| Mutation testing | mutmut, Stryker, cargo-mutants | M / M / H / M / M | Assessing test suite quality and strength |
| Performance / load testing | k6 (load), JMH / Criterion / pytest-benchmark (benchmarks) | L(func), M(perf) / M / H / M / M | Latency, throughput and resource budgets as pass/fail thresholds in CI; silent on functional correctness |

### Static, instrumented and formal methods

| Method | Key tools | Ratings (A/C/Au/S/E) | When to use |
|--------|-----------|----------------------|-------------|
| Linters/SAST | ESLint, ruff, Semgrep, clippy | L-M / L / H / H / L | First static gate for every repo |
| Requirements / spec checks | `openspec validate`, Sphinx-Needs, OpenFastTrace, spec-toolkit analysis steps | L-M / L / M / M / L-M | Before code exists: consistency, ambiguity, requirement-to-test coverage. Checks the spec, not the code |
| Documentation checks | lychee, markdownlint, doctest, Twoslash | L / L / H / M-H / L | Docs, examples and instruction files that agents read as context. Verifies the docs, not the code |
| Type systems | TypeScript strict, mypy, Rust | M-H / L-M / H / H / M | Everywhere; cheapest bug-class elimination |
| Typed obligations | Newtypes, branded types, typestate (language-native) | M-H / L / H / H / L-M | IDs, units, money, protocol states: misuse fails to compile |
| Architecture fitness / maintainability gates | ArchUnit, dependency-cruiser, Import Linter, linter complexity rules | L-M / L / H / H / L-M | Every repo agents edit; holds a structural decision already made |
| Secret and dependency scanning | gitleaks, OSV-Scanner, govulncheck, Dependabot alerts | L / L / H / H / L | Every repo; checks what surrounds the code, not the code |
| IaC policy-as-code | Checkov, Conftest/OPA, cfn-guard, cdk-nag | M / L / H / H / L-M | Any Terraform, CloudFormation or Kubernetes change, before apply |
| Profiling | pprof, perf, py-spy | L(func), M(perf) / L-M / H / H / M | Diagnosis after a budget fails; not a gate on its own |
| Sanitizers | ASan, TSan, UBSan, MSan; Miri (Rust) | H / L-M / H / H / L-M | Default CI gate for native or `unsafe` code: ASan + UBSan per PR (about 2x), TSan on concurrent modules (5x-15x) |
| Contracts (DbC) | icontract, JML, assertions | M-H / M / H / H / M | Interface semantics; first step to formal — the same contracts can later be proved |
| Abstract interpretation | Astrée, Frama-C/EVA | H / H / H / M / H | Safety-critical embedded, numeric code |
| Schedule exploration | Loom (exhaustive), Shuttle (randomized), Coyote | H / M-H / H / M / M-H | Concurrent implementation code: explores interleavings of the real code, not a model |
| Deterministic simulation testing (DST) | turmoil, madsim (Rust); Antithesis (any containerized stack) | H / M-H / H / M / M-H | Distributed or stateful implementation under crashes, partitions, reordering and clock skew; failures replay from a logged seed |
| Formal spec + model checking | TLA+/TLC, Alloy, Stateright | H-VH / M-H / H / M-L / H | Protocols, distributed state, concurrency |
| SMT / bounded verification | Kani (Rust), CBMC (C/C++), Z3 encodings | H / M / H / L-M / H | Bit-precise kernels, arithmetic invariants; holds only up to the stated bound |
| Proof translation (verification bridges) | Aeneas (Rust to Lean), hax (Rust to F*, Rocq or Lean) | H / H / M / L-M / H | Proving properties of Rust code already shipped, without rewriting it in a verifier language |
| Deductive verification | Dafny, SPARK, Frama-C/WP | H-VH / H / M-H / L-M / H | Critical algorithms, codecs, memory safety |
| Theorem proving | Lean 4, Rocq (formerly Coq) | VH / VH / L-M / L / VH | Crypto, verified compilers, protocol cores |
| Symbolic execution | KLEE, angr, hevm (EVM) | M-H / M-H / H / L-M / H | Security analysis, smart contracts, path coverage |
| Statistical model checking | PRISM, Monte Carlo methods | M-H / M / H / H / H | Randomized protocols, reliability, queuing |

### Operational and human methods

| Method | Key tools | Ratings (A/C/Au/S/E) | When to use |
|--------|-----------|----------------------|-------------|
| Agentic manual testing | Playwright, CDP, shell + QA charters | M / M / H / M / L-M | Integration flows, UI validation; automates the mechanics of exploratory testing, not the judgment. Screenshots, video and traces validate a change, they do not replace a deterministic check |
| Human validation (exploratory, beta, usability) | Session charters, beta channels (TestFlight, Firebase App Distribution), usability sessions | Variable / H / L / L / M | User-facing products: intent, usability and the unexpected. The oracle is a person using the running build — slow and not repeatable, so never the only gate |
| Runtime verification | Spec-derived monitors; PObserve (P specs over service logs, early) | M-H / M / H / M / H | Temporal protocols, API usage rules; the design-time spec doubles as the monitor |
| History checking | Porcupine (linearizability), Elle (transaction isolation) | M-H / M / H / M / M-H | Concurrent or replicated stores: check operation histories recorded in tests or production against a model |
| Shadow testing | Mesh mirroring + response diff, GoReplay, Scientist | H / M / H / H / M | Rewrites, replacements, before promotion |
| Canary / progressive delivery | Argo Rollouts, feature flags | M-H / M / H / H / M | All production-facing releases |
| SLO / error-budget monitoring | Prometheus alert rules; Sloth or Pyrra (SLOs as code) | M / L-M / H / H / M | Every deployed service: makes "is production healthy?" a pass/fail signal and a release gate |
| Post-deploy smoke + synthetic checks | Scheduled Playwright checks; Checkly, CloudWatch Synthetics; Prometheus blackbox_exporter for endpoint probes | M / L-M / H / H / L-M | Every deployed service: scripted critical journeys after each deploy and on a schedule, even with no traffic |
| Recovery testing | AWS Backup restore testing, Velero restore; migration down/up in CI | M-H / M / H / M / M | Stateful components: show that restore and rollback meet their recovery objectives before relying on them |
| Chaos engineering | Chaos Mesh or Litmus (Kubernetes), AWS Fault Injection Service | M / M / M / M / M | Distributed systems, failover paths; counts as a check only when each experiment states a steady-state hypothesis and a stop condition |
| LLM-as-Judge evaluation | Model scoring against rubrics | M / L-M / H / H / M | Non-deterministic outputs, style, generated content |
| Provenance / attestation | in-toto, SLSA, Sigstore/Cosign | M / M / H / H / M | Packaging signed evidence of what ran on which commit; cross-team/regulated delivery (evidence, not an oracle) |
| AI code review | PR review agents (hosted or CI action) | L-M / L-M / H / H / L | Pre-merge second reader for logic, security and convention findings; advisory unless a required check or policy counts its verdict |
| Human review | Code review, approvals | Variable / M-H / L / L / M-H | Intent, architecture and exceptions on high-risk or ambiguous changes; does not scale with agent volume |

## Oracle types

| Oracle | Applicable when | Example |
|--------|-----------------|---------|
| Exact | Deterministic function, known I/O pairs | `sort([3,1,2]) == [1,2,3]` |
| Metamorphic | Transformations have known effects | `search(q) ⊆ search(broader_q)` |
| Differential | Multiple implementations to compare | Old vs new version; implementation vs executable reference model |
| Contract | API/interface must obey a schema or protocol | Response matches OpenAPI spec; pre/postconditions hold |
| Temporal | State transitions must follow ordering/protocol rules | `open → close` legal, `close → close` rejected |
| Statistical | Bounded stochastic output | Accuracy > 0.95 on a held-out set, p99 < 200ms |
| Performance envelope | Measurable load/latency/resource bounds | p99 < 100ms under 10k req/s, memory < 512MB |
| Replay | Historical inputs with validated outputs | Production traces as regression |
| LLM-as-Judge | Non-deterministic output, human review too slow | Generated docs, UI copy, refactoring quality |
| Human | Requires domain judgment | UX quality, ambiguous correctness |
| Behavioral twin | Third-party integrations needing real-behavior verification | Clone of external service exercised via scenarios |

Attestation/provenance (in-toto, SLSA) is deliberately **not** in this table: it records *what
ran on which commit with what verdict* and signs it — it packages evidence, it does not adjudicate
output correctness. Treat it as an evidence rail, not an oracle.

## Oracle strength

Oracle *type* (above) is only half the picture; rate each oracle's *strength*, because autonomy is
capped by it. Without an oracle a test only proves the code ran without crashing — not that it did
the right thing.

| Strength | Characteristics | Examples |
|----------|-----------------|----------|
| Strong | Machine-checkable, deterministic, generalizes across inputs | Property checks, contracts, differential/reference comparison; exact I/O only while its expectation is traced to a current requirement |
| Weak | Brittle, narrow, or unverified | Hardcoded expected values that rot as requirements change; satisfaction thresholds with no ground truth; an oracle copied without confirming it is itself correct |
| Agent-writable | Meets the Strong row, but the code-writing agent can also edit it: no CODEOWNERS or agent deny rule on test, spec and verifier-config paths, and no holdout | Property tests in a directory the agent may rewrite. Record `weak (agent-writable)`; the remedy is to protect the paths, not to add an oracle |

**Oracle rot**: tests keep passing although they no longer check anything meaningful. It is *more*
dangerous than a missing oracle because it gives false confidence. Two forms: **asserts too little**
(mutants survive: mutation testing is the defense) and **stale or wrong expectation** (a hard-coded
value has outlived its requirement, or was copied from faulty code; mutants are still killed, so only
a requirement-to-test trace or a re-review of the expectation finds it). Treat both as gaps distinct
from "no oracle".

A read-only prompt for that re-review: where tests cite a requirement (an ID, a tag or a link), date
the requirement (`git log -1 --format='%h %cs' -- <requirement file>`) and the lines that hold each
expectation (`git log -1 --format='%h %cs' -s -L<first>,<last>:<test file>`; a later change
elsewhere in the test file proves no review, and neither does one to those lines that kept the
asserted value, which the same command shows without `-s`). A requirement that changed after
those lines is a reason to re-read the expectation against it as it reads now (what changed:
`git diff <expectation commit> -- <requirement file>`), never a finding by itself. Flag oracle rot
only where an expectation no longer matches, and rate that oracle weak. The prompt finds nothing
where no test cites a requirement, where the requirement is kept outside the repository, and on a
shallow clone, which dates every older change at its first commit: a quiet prompt is never evidence
that no expectation is stale.

When exact verification is impossible, prefer defining **properties** (validity, invariants,
performance bounds) over brittle hardcoded values — they catch real bugs without rotting.

## Key insight

Property-based testing is the most important bridge method for autonomous construction:
cheaper than proof, far more scalable than hand-written examples when invariants are crisp.
