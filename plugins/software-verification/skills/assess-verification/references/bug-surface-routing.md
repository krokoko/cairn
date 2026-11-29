# Bug-Surface Routing

Payoff from verification tracks the **hardest question a component must answer**, not how
many tools you run. Route expensive oracles to where the bug-surface is large; a deep stack on
a simple invariant is ceremony.

## Five bug-surface classes

| Class | Hardest question | Example domains | Typical latent bugs | Tool ROI |
|-------|------------------|-----------------|---------------------|----------|
| **A — Local invariant** | Does this single rule hold under concurrency? | Atomic counters, id generators, rate limiters | Rare if author uses correct primitives (Mutex, atomics) | Low for formal methods; lint + unit tests usually sufficient |
| **B — Arithmetic / conservation** | Do operations preserve totals, bounds, or invariants over integers? | Ledgers, inventory, quotas, billing | Overflow, silent wrap, plausible-but-wrong comments defending raw `+`/`-` | High for checked arithmetic, property tests, bounded proofs (Kani for Rust, CBMC for C/C++, Z3 encodings) |
| **C — Protocol / concurrency** | Does behavior hold across schedules, leader changes, partitions? | Consensus, distributed locks, workflow engines | Demo passes, cluster wedges after failover; commit rules such as Raft paper section 5.4.2 (committing entries from previous terms) missing | High for TLA+/TLC, deterministic simulation testing (DST), Loom, schedule exploration |
| **D — Untrusted input** | Does parsing/decoding stay total on arbitrary bytes? | Parsers, importers, API deserializers | Panics on edge bytes; underflow in hand-indexed parsers | High for fuzzing + sanitizers on native parsers; for deployed HTTP/API surfaces, authorization tests + DAST (memory sanitizers add little in memory-safe runtimes); property tests on round-trips |
| **E — Probabilistic / learned** | Is output quality within bounds over time? | ML models, ranking, LLM features | Semantic drift, no ground truth | Operational oracles: shadow, differential, statistical thresholds |

## Empirical anchor (harness ON vs OFF)

Same domain built twice — bare toolchain vs full verification harness (source: deterministic-harness experiments):

| Domain | Class | OFF latent bug | Harness role |
|--------|-------|----------------|--------------|
| Seat counter | A | None (Mutex + guard correct) | Overhead — proof/coverage insurance |
| Money ledger | B | Recipient `to + amount` u64 overflow; false "can't overflow" comment | Caught — `checked_add` + exhaustive proof |
| Raft KV | C | New leader never commits after failover | Indispensable — spec-first encoded the Raft section 5.4.2 rule |

**Rule:** Class A → resist formal-method sprawl. Class B → prioritize arithmetic oracles. Class C →
formal spec + simulation are load-bearing, not optional.

## Classification signals

Use repo evidence to assign each component a primary class (secondary allowed):

| Signal | Suggests class |
|--------|----------------|
| Single mutex/atomic guarding one counter or slot | A |
| Hand-rolled synchronization: CAS loops (`compare_exchange`, `compareAndSet`, `Interlocked.CompareExchange`), explicit atomic orderings, `unsafe impl Sync`, custom lock-free queue, cache or pool | C (schedule exploration of the real code; linearizability check for data structures) |
| Money, balances, quantities, conservation language in specs | B |
| Leader election, replication, partition, quorum, FSM with many events | C |
| Planner/enactor pairs, reconcilers, controllers, cleanup jobs acting on shared desired state | C |
| `parse_*`, decoders, bulk import, untrusted string/bytes input | D |
| Internet-facing HTTP/GraphQL/gRPC endpoints, auth middleware, multi-tenant data access | D (deployed HTTP/API surface) |
| Loader of generated, replicated or operator-pushed config, policy or feature data | D (internal data is untrusted input) |
| Model inference, embeddings, scoring, non-deterministic output | E |
| LLM output parsed by hand (`json.loads` on a completion, regex on model text) | E, with an unvalidated boundary |

Class A covers *using* a correct primitive. *Implementing* one is Class C even when the component is
small: its bugs depend on interleavings a unit test never varies. When signals conflict, classify by **worst plausible failure** (money loss → B even if also concurrent).

## Routing recommendations

| Class | Mandatory floor | Route expensive tools when |
|-------|-----------------|----------------------------|
| A | Types (domain newtypes for IDs and units), lint, focused unit tests | Never by default; add property tests only if law is easy to state |
| B | Checked arithmetic on a money/quantity newtype, property laws, BDD on acceptance criteria | Conservation or bounds are stated requirements |
| C | Single-process state machine: stateful property tests against a model. Distributed or concurrent protocol: executable spec, model check or DST, replay labels (recorded scenarios with their expected outcome), fault injection on retry/timeout paths | Any leader/partition/retry semantics |
| D | Fuzz target that a job runs (per PR or scheduled), panic-freedom, sanitizer on hot path | Parser or decoder on untrusted input |
| D (deployed HTTP/API surface) | Boundary schema validation, authorization tests per role (allowed and denied) | Internet-facing or multi-tenant: DAST baseline on an ephemeral environment per PR; active or API scan nightly or pre-release |
| E | Schema-validated output at the model boundary (LLM calls), metamorphic/differential + offline eval suite gated in CI + operational validation | Any learned or stochastic output; add an LLM red-team scan when untrusted input reaches a prompt or the model can trigger actions |

**Middle rung before formal specs:** for Class B and single-node Class C state (stores, caches,
state machines), write a small reference model in the implementation language and drive it and the
implementation with the same random operation sequences, including injected faults (stateful
property tests). Escalate to TLA+ or DST for cross-node interleavings or when the model itself
becomes hard to trust; add schedule exploration where interleavings matter. Class A rarely needs it.
Load `formal-evidence.md` for the formality ladder, spec reuse and the bounded-to-deductive rule.

## Policy surfaces (outside A–E)

Authorization policies and network rules pose a universally quantified question — *can any request
get more access than intended?* — that examples cannot answer and a solver can.

| Signal | Route to |
|--------|----------|
| IAM policy JSON in IaC templates | Semantic policy diff: the change grants no new access; forbidden actions are never granted |
| Cedar policies (`*.cedar`, `*.cedarschema`) | Schema validation + policy-set equivalence / subsumption analysis |
| Firewall, ACL, routing configs | Reachability and isolation queries on the configs before deployment |

## Report fields

For each component in the assessment, record:

- **Primary class** (A–E)
- **Evidence** (files, spec language, failure modes)
- **Recommended depth** (floor / standard / deep, table below)
- **Formality rung** — the highest rung with evidence and the next one to recommend (`formal-evidence.md`)
- **Ceremony risk** — flag when **maturity tier 4+** formal-method tools are present on Class A with no identified gap

| Depth | Contents |
|-------|----------|
| floor | The class's mandatory floor only (Mandatory floor column of the Routing recommendations table). Not the Check tier: every floor includes verify-quick instruments and some include verify-full ones (a fuzz job and sanitizer for D) |
| standard | Floor plus verify-quick contents (unit + property tests, coverage floor, quick model check or single-seed simulation) |
| deep | Standard plus verify-full contents (mutation, fuzz campaigns, multi-seed simulation, model checking or bounded proofs) |
