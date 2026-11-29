# Hybrid Verification Strategies

## Archetype-to-stack mapping

| Archetype | Recommended stack | Why this mix works |
|-----------|-------------------|-------------------|
| Deterministic library | Types + unit tests + property tests + fuzzing + sanitizers + selective SMT/deductive | Semantics are local, input-heavy; generative methods dominate |
| CRUD/API service | Contracts/schemas + types + linters + unit/integration/regression + authorization tests + DAST on exposed endpoints + canaries + runtime SLOs | Most failures are interface, config, regression; proofs rarely justify ROI |
| User interface (web/mobile) | Types + component tests + end-to-end tests on critical journeys + visual regression + automated accessibility rules + performance budgets + human validation | Correctness is what a user perceives: most oracles are budgets or a person, so make each one explicit |
| Distributed/stateful | Formal spec + model checking + schedule exploration + deterministic simulation + integration/system tests + runtime verification + canaries + chaos | Interleavings and partial failures are the hard part |
| Safety/security kernel | Contracts + deductive verification + SMT proofs + abstract interpretation + theorem proving + operational checks | Failure cost justifies proof investment; runtime catches spec mismatches |
| ML-backed | Metamorphic + differential evaluation + statistical thresholds + shadow testing + canaries + human escalation | Exact outputs unavailable; alternative oracles and operational validation dominate |
| Data pipeline | Schema/contract checks + golden datasets + data-quality assertions + metamorphic relations + replay + lineage tracking | Failures are silent data corruption, not crashes; correctness lives in the data, not the code path |
| Infrastructure/IaC | Policy-as-code + plan validation + IaC scanning + drift detection + progressive rollout + post-apply checks | Blast radius is large and reversibility low; verify before apply and detect drift after |
| Legacy monolith | Approval/characterization tests + golden-trace replay + integration smoke + baseline telemetry, then strangler-edge contracts | Freeze observable behavior before refactoring; the risk is silent regression, not greenfield design |
| Agent-written | Agent containment (sandbox, scoped credentials) + equivalence oracle + held-out validation + progressive delivery + telemetry + risk-based human approval | Mirrors strongest pattern for autonomous iteration |

## Detailed recommendations per archetype

### Deterministic library

1. **Start with**: Strong types, comprehensive unit tests
2. **Add next**: Property-based tests for core invariants (round-trips, associativity, ordering)
3. **Add for native code**: Fuzzing (libFuzzer or AFL++; FuzzTest for new C++ property-style fuzz tests) + sanitizers (ASan, UBSan)
4. **For highest assurance**: bounded proofs (Kani for Rust, CBMC for C/C++) or deductive verification (Dafny) on critical functions

### CRUD/API service

1. **Start with**: Request/response type schemas, integration tests
2. **Add next**: Schema-derived property tests where an OpenAPI or GraphQL schema exists (Schemathesis: no test authoring, the schema is the oracle), contract tests at API boundaries, regression replay from production traces
3. **Add for deployment safety**: Post-deploy smoke on critical journeys (the script reused as a scheduled synthetic check), canary analysis, runtime SLO monitoring; route configuration, feature-flag and reference-data changes through the same staged rollout (`config-change-safety.md`)
4. **Add for exposed endpoints**: authorization tests per role; DAST on an ephemeral or staging deployment (ZAP, Nuclei) — passive baseline per PR, active API scan from the OpenAPI definition nightly
5. **For compliance**: Audit logging, required approval gates

### User interface (web/mobile)

1. **Start with**: Typed props and state, component tests, end-to-end tests on the critical journeys (web: Playwright; mobile: the platform's UI test runner)
2. **Add next**: Visual regression against reviewed baselines (Playwright `toHaveScreenshot`); automated accessibility rules that fail on any violation (axe-core)
3. **Add for release**: Performance and accessibility budgets in CI (Lighthouse CI), a browser/device matrix, staged rollout behind a flag
4. **Always include**: Human validation (exploratory session, beta channel, usability check). Automated rules find about 57% of WCAG issues by axe-core's own figure
5. **Agent rule**: a baseline update is an oracle change; require human approval for screenshot or snapshot baseline diffs

### Distributed/stateful

1. **Start with**: Write a formal spec (TLA+ or Alloy) of the protocol
2. **Add next**: Model check the spec (TLC or Apalache for TLA+; Alloy Analyzer for Alloy), or model in code (Stateright)
3. **Tie the model to the code**: replay model-generated traces against the implementation (Quint `--mbt` traces, Quint Connect for Rust) or validate recorded production traces against the spec (PObserve for P); review any spec an agent drafted from the code before trusting it
4. **Add for implementation**: Stateful property tests against a reference model for per-node logic, schedule exploration of the real code (Loom/Shuttle), deterministic simulation testing (turmoil for Rust, Antithesis for polyglot systems), history checking of recorded operations (Porcupine, Elle)
5. **Add for production**: Runtime monitors for temporal properties, chaos experiments with a stated steady-state hypothesis

### Safety/security kernel

1. **Start with**: A threat model naming trust boundaries, and explicit contracts (pre/postconditions, invariants)
2. **Check at runtime first**: Execute the contracts in tests and CI, then move obligations to static proof module by module (gradual path in `formal-proof-routes.md`)
3. **Add next**: Deductive verification or SMT-backed proof — load `formal-proof-routes.md` for rung, link type and ecosystem route. Prove the code you ship: for existing Rust use an in-language verifier (Kani, Verus) or a bridge (Aeneas, hax) rather than a rewrite, and list the translator in the trusted base. When agents write the proofs, keep the kernel small and require the AI011 proof gates (detect-ai-smells skill)
4. **Add for crypto/compilers**: Interactive theorem proving (Lean 4, Rocq)
5. **Add for custom security protocols** (own handshake, key exchange or token flow, not a standard library): symbolic protocol verification at design time (Tamarin, ProVerif) — automated search for attacks, with a trace when a property fails
6. **Always include**: Operational monitoring as spec-reality check

### ML-backed

1. **Start with**: Schema-validated model output where the component calls an LLM (Pydantic AI, Instructor, Zod), then metamorphic tests (known input transformations -> expected output relations)
2. **Add next**: Offline eval suite gated in CI (threshold and stored baseline); shadow testing against production traffic
3. **Add for deployment**: Statistical monitoring, drift detection, canary analysis
4. **Add when an LLM feature reads untrusted text or can call tools**: adversarial scan of the running application in verify-full or nightly (garak, PyRIT or promptfoo red teaming for prompt injection, jailbreaks and data leakage); turn each hit into a regression case. A clean run shows only what was tried
5. **Always include**: Human-in-the-loop for edge cases and low-confidence outputs

### Data pipeline

1. **Start with**: Schema/contract validation on inputs and outputs (a data contract tested in CI where producers and consumers are different teams), data-quality assertions (nullability, ranges, uniqueness) with dbt data tests, Great Expectations or Soda Core
2. **Add next**: Golden datasets (known input → known output) and metamorphic relations (e.g. row count preserved, aggregates consistent)
3. **Add for evolution**: Replay against historical data; diff new vs old pipeline output
4. **Always include**: Lineage tracking and freshness/volume anomaly alerts — failures are silent corruption, not crashes
5. **Before autonomous schema or backfill changes**: a restore test that has actually run, and a down/up round-trip for every migration

### Infrastructure/IaC

1. **Start with**: Plan validation (`terraform plan`, `cdk diff`) and policy-as-code on the plan or template (Conftest/OPA, cfn-guard, cdk-nag, Sentinel)
2. **Add next**: IaC scanning (Checkov or `trivy config`; tflint, cfn-lint) in pre-commit and CI; module tests (`terraform test` with `command = plan`, CDK assertions)
3. **Add for access and network policy**: Solver-backed policy analysis — fail a change that grants new access (`cfn-policy-validator` or `tf-policy-validator` `check-no-new-access`, which exit non-zero on a finding; the raw `aws accessanalyzer check-no-new-access` call exits 0 and reports `"result": "FAIL"`, so gate on that field), compare Cedar policy sets, check reachability on network configs (Batfish)
4. **Add for deployment**: Admission control where the platform has it (Kyverno, Gatekeeper), progressive rollout, post-apply health checks, automated rollback
5. **Always include**: Drift detection (`terraform plan -detailed-exitcode` on a schedule, `cdk drift --fail`, Argo CD or Flux) and posture scans of the live account or cluster (Prowler, Kubescape)

| Position | Checks | What still gets past |
|----------|--------|----------------------|
| Source (pre-commit, CI) | Scanners, linters, module tests | Values known only at plan time |
| Plan or synthesized template | Policy on the plan JSON or template | An apply from a laptop or the console |
| Admission / apply | Platform rejects the resource | Resources created outside the controlled path |
| Live state | Drift and posture scans | Nothing, but it reports after the fact |

### Legacy monolith

1. **Start with**: Approval/characterization tests that freeze current observable behavior of the code you intend to change
2. **Add next**: Golden-trace replay — capture sanitized production traffic, normalize nondeterministic fields, replay against the candidate
3. **Add for refactor safety**: Integration smoke tests and baseline telemetry to detect drift
4. **Always include**: Strangler-edge contract tests as behavior moves out of the monolith
5. **Sequencing note**: freeze behavior *first*; do not begin deep refactors until a characterization net and golden traces are green

### Agent-written

1. **Start with**: An enforced boundary for the agent itself (OS sandbox or isolated runner, deny-by-default network, scoped credentials) that is tested (denied read and egress attempts fail), and an equivalence oracle (compare output to reference)
2. **Add next**: Held-out validation against known-good examples
3. **Add for deployment**: Progressive delivery with automated rollback
4. **Always include**: Risk-based human approval for high-blast-radius changes; where no oracle exists yet, containment plus human review — containment bounds damage, it does not make output correct
