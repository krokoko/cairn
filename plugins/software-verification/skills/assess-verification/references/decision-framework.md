# Decision Framework

## Four decision variables

| Variable | Question | Impact on method choice |
|----------|----------|------------------------|
| **Criticality** | What happens if this fails? | High -> invest in stronger assurance |
| **Determinism** | Is behavior reproducible? | Deterministic -> static/formal; non-deterministic -> operational |
| **Resources** | What expertise and time are available, and who can review the specification? | Limited -> tests + types; strong -> add formal methods. Agents with a checker in the loop can draft harnesses, models and many proofs, so authoring cost is falling; specification review is not. "Strong" now means someone who can state and review the specification; with nobody able to, stop at types, tests and properties |
| **Stage** | Specify, design, implement, integrate, verify, release, operate, or agent loop? | Early -> specs; late -> operational validation; check each property at the earliest stage where it exists (stage map in `shift-left-model.md`) |

## Four strong heuristics

Heuristics set the ceiling; the bug-surface class (`bug-surface-routing.md`) decides whether to spend
it. For Class A, stop at the mandatory floor unless a specific gap is identified.

### 1. Critical + Deterministic

Move semantics into specifications and invest in proof-oriented methods.

**Recommended stack**: Contracts, deductive verification or SMT, property tests, theorem proving for smallest kernels.

**Typical targets**: Cryptography, parsers, codecs, allocators, arithmetic libraries.

### 2. Critical + Concurrent/Distributed

Prioritize protocol modeling, interleaving exploration, and replay.

**Recommended stack**: Formal spec (TLA+), model checking, deterministic schedule exploration of the implementation (Loom/Shuttle), deterministic replay/simulation, history checking of recorded operations (Porcupine, Elle), runtime verification, integration tests.

**Typical targets**: Consensus protocols, distributed state machines, queue processors, failover logic.

### 3. Input-rich but semantically local

Use generative testing and sanitizers for broad exploration.

**Recommended stack**: Property-based tests, fuzzing + sanitizers, unit tests, contracts.

**Typical targets**: Parsers, serializers, validators, file format handlers, API input processing.

### 4. Probabilistic/Learned/Environment-dependent

Rely on alternative oracles and operational validation.

**Recommended stack**: Metamorphic relations, differential evaluation, statistical thresholds, shadow testing, canaries, human escalation.

**Typical targets**: ML models, recommendation engines, search ranking, LLM-based features.

## System archetypes

| Archetype | Primary failure surface | Key methods |
|-----------|------------------------|-------------|
| Deterministic library | Logic bugs, edge cases | Property tests, fuzzing, deductive verification |
| CRUD/API service | Interface, config, regressions | Types, tests, contracts, canaries |
| User interface (web/mobile) | Rendering, interaction, accessibility and device regressions that unit tests pass over | Component and end-to-end tests, visual regression, accessibility rules, budgets, human validation |
| Distributed/stateful | Interleavings, partial failure | Formal spec, model checking, replay, chaos |
| Safety/security kernel | Correctness of invariants | Proofs, abstract interpretation, SMT |
| ML-backed | Output quality, drift | Metamorphic, shadow, statistical, human |
| Data pipeline | Data quality, silent corruption, lineage | Golden datasets, data-quality/schema checks, metamorphic, replay |
| Infrastructure/IaC | Drift, misconfiguration, blast radius | Policy-as-code, solver-backed policy analysis, plan validation, IaC scanning, drift detection |
| Legacy monolith | Regressions during refactor; stable-I/O drift | Approval/characterization tests, golden-trace replay, integration smoke |
| Agent-written | Trust, specification drift, unbounded side effects | Agent containment (sandbox, tool-call policy), equivalence oracles, progressive delivery |

## Non-functional attributes

Functional oracles are silent on these. Give each one an explicit budget or route it to the
method that checks it: an agent optimizes for the visible tests and regresses what has no check.

| Attribute | Machine-checked by | Left to people |
|-----------|--------------------|----------------|
| Performance | Load-test thresholds, benchmark regression gate, size budgets | Capacity planning |
| Accessibility | Automated rule engine in E2E or CI, accessibility lint | Manual audit: axe-core reports finding about 57% of WCAG issues on average |
| Security | SAST, dependency and secret scans, IaC policy, fuzzing + sanitizers, dynamic security testing | Threat-model review, penetration test |
| Reliability | Fault injection, deterministic simulation, SLOs + error budgets | Incident review |
| Maintainability | Architecture fitness functions, complexity and size budgets, dead-code and duplication gates | Design review |
| Usability | None | Exploratory sessions, beta or dogfood channel, usability tests with real users |
| Compatibility | E2E matrix across browsers, devices and versions; API breaking-change checks | Spot checks on real devices |

A budget counts only when a threshold can fail the build; a job that only uploads a report is a
dashboard, not an oracle (signals in `dynamic-testing-signals.md`).
