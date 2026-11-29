# Method Failure Modes

What can go wrong with each verification method. Use this to warn about risks when
recommending methods and to identify false confidence in existing verification.
Method names match `verification-taxonomy.md`; agent containment is detailed in `agent-containment.md`.

## Testing methods

| Method | Failure modes | Prerequisites |
|--------|--------------|---------------|
| Unit testing | Misses interface, config, timing, and distributed-state bugs | Seams, deterministic fixtures, stable inputs |
| BDD / executable specs | Step definitions coupled to one feature or to UI mechanics become duplicated and brittle; imperative click-by-click scenarios break on every UI change; scenarios with no requirement tag drift from intent | Declarative scenarios, reusable domain-level steps, requirement IDs as tags |
| Integration testing | Flaky if environments are poorly controlled; still misses production-only issues | Realistic fixtures, schemas, side-effect management |
| System testing | Expensive, slow, prone to flakiness; weak at isolating causes; automatic retries and AI self-healing convert real failures into passes or skips | Deployment-like environments, stable acceptance criteria, reviewed test changes |
| Property-based testing | Weak generators or weak properties create false confidence; poor shrinking hurts debugging; stateless properties miss bugs that need a sequence of calls; input budgets cut below the library default | Invariants easier to state than enumerate; a small model for stateful targets |
| Reference-model (stateful) property testing | The model is the oracle and can be wrong; an agent that edits model and implementation together has no oracle; generators that never reach deep states | A small reviewed model owned by a human; failure injection between operations |
| Fuzzing | Strong for crashes but weak for semantic correctness unless the harness asserts a property (round-trip, differential, invariant); a harness no job runs finds nothing | Seed corpus, harness quality, sanitizers, a PR or scheduled fuzz job |
| Fault injection in tests | Covers only the faults someone thought to inject; fail points drift from real failure behaviour or are left armed | Seams or fail points at dependency calls; assertions on the degraded behaviour |
| Dynamic security testing (DAST) | A clean run says nothing about what was not tried; unauthenticated scans miss everything behind login; a passive baseline scan does not attack; findings without a reproducing request are noise | Running non-production target (ephemeral or staging), authenticated scan context, API definition (OpenAPI/GraphQL) for API scans, rules that map alerts to WARN or FAIL |
| Consumer-driven contracts | Pacts published but never verified by the provider, or deploys not gated on the result, are contract theater; verifies request/response shape, not provider side effects or business behaviour; poor fit for public APIs with unknown consumers | Identifiable consumers, provider states, provider verification in the provider's CI, `can-i-deploy` (or equivalent) before deploy |
| Behavioral twin testing | Twin drifts from the live service; behavior no fidelity test covers is assumed, not verified; a stateless stub hides sequence bugs; a twin written by the same agent as the integration closes the plausibility loop | Fidelity tests proven on the live service, seeded and resettable state, holdout scenarios, pinned twin version |
| Regression replay | Only protects what is already covered; accretes brittle tests | Historical failing cases, captured workflows |
| Approval / characterization testing | Snapshot churn; approving a bad baseline locks in the current (possibly wrong) behavior; screenshot baselines rendered on a different OS or browser produce noise | Stable I/O edges, diff-friendly serialization, disciplined re-approval; pinned rendering environment for screenshots |
| Mutation testing | Slow on large codebases unless change-scoped (incremental or diff modes); equivalent mutants create noise; a report-only run gates nothing; measures sensitivity to code changes, not whether expectations match the requirement (a test that pins a defect can still kill mutants) | Existing test suite to evaluate; a break threshold |
| Performance / load testing | Wall-clock results on shared CI runners are noisy; absolute thresholds rot; unrealistic workload or data volume | Baseline to compare against, statistical harness (warm-up, repetitions) or simulated-CPU measurement, production-like workload, a threshold that fails the build |

## Static, instrumented and formal methods

| Method | Failure modes | Prerequisites |
|--------|--------------|---------------|
| Linters/SAST | High false-positive/negative variance depending on rule quality | Rule hygiene, project conventions |
| Requirements / spec checks | Checks the spec, not the code; a vague or contradictory spec yields confident, wrong code; a spec nothing tests is documentation | Stable IDs, constrained syntax, tests traced to criteria |
| Documentation checks | A pass means well-formed docs and runnable examples, not complete or true ones; external link checks depend on the network | Docs in the repo; examples written to be executed |
| Type systems | Only proves what the type system can express; `any`-like escapes weaken value | Disciplined annotations, boundary hygiene |
| Typed obligations | Only as strong as the constructors: a public raw constructor or a cast re-opens the hole | Validation at the boundary (parse once into the type), private constructors |
| Architecture fitness / maintainability gates | Measures a proxy for changeability, not behaviour; a rule that matches no files can pass silently; budgets met by splitting code arbitrarily | Decisions written down (ADR); rules that fail on a planted violation |
| Secret and dependency scanning | Pattern and database lookups say nothing about your code; unreachable findings cause alert fatigue; the scanner and its CI action are supply-chain targets themselves | Lockfile, scanner pinned by SHA, triaged exceptions |
| IaC policy-as-code | Catches only the misconfigurations someone encoded; source scans miss plan-time values; console changes bypass CI | Plan output, rule packs, drift detection after apply |
| Profiling | Finds bottlenecks, not semantic correctness; misleads if workloads are unrealistic | Representative workloads |
| Sanitizers | Only sees executed paths; non-fatal defaults (UBSan recover, Valgrind exit code) leave the job green; suppression files hide findings; about 2x (ASan) to 5x-15x (TSan) slowdown | Compatible toolchains, test/fuzz workloads, fail-on-report flags |
| Contracts (DbC) | Weak or inaccurate contracts create correctness theater; runtime-only misses unexecuted paths; checks compiled out of the test run (`python -O`, no `-ea`, `NDEBUG`) | Explicit invariants, ownership of semantics, assertions enabled in CI |
| Abstract interpretation | Precision loss creates too many alarms; domain tuning is hard | Sound semantics, language/tool support |
| Schedule exploration | State explosion; harness not representative of production integration; only exhaustive (Loom) up to a bound, randomized (Shuttle) gives no completeness guarantee; Loom does not model every C11 weak-memory behaviour, so a pass is not a proof even within its bound | Instrumented concurrency primitives, bounded scope |
| Deterministic simulation testing (DST) | Finds only the faults the simulated world models and the invariants the code asserts; a real clock, thread RNG or unsimulated I/O leaking in breaks replay; a green run that never reached failover or partition proves nothing; fake-clock tests are not DST | Time, randomness, network and disk behind simulated interfaces (or a deterministic hypervisor for unmodified binaries); explicit logged seed; in-code invariants; determinism check (same seed run twice) |
| Formal spec + model checking | State explosion is the classic limit; finite abstractions miss bugs outside scope; the model is not the code — spec and implementation drift unless tied; a spec drafted from the code records what the code does, not what it should do | Explicit state models, checkable properties, a model↔code tie (model-based tests, trace validation, or generated spec + sync gate), recorded bounds (nodes, values, depth) |
| SMT / bounded verification | Fragile encodings, solver timeouts, quantifier pain, assumption mistakes; a proof holds only up to its bound | Good specs, loop bounds or invariants |
| Proof translation (verification bridges) | Proof is about the translated model: translator bugs or unsupported language features (unsafe code, concurrency) drop behavior silently; the translator joins the trusted base | Supported language subset, pinned translator, soundness argument or differential test against the running code |
| Deductive verification | Annotation burden is high; proof breakage under code change; specs may be weaker than intent; escape hatches (`assume`, `{:axiom}`, `{:verify false}`, `external_body`) silently void the proof; solver-dependent proofs flake | Contracts, loop invariants, framing, hole audit in CI, pinned solver |
| Theorem proving | Highest labor; strong dependence on prover skill and library maturity; `sorry`, `Admitted` and added axioms close goals without proof; an agent can make a goal provable by rewriting the program; the statement proved may not be the intended one | Formalized semantics, reviewable statement, axiom audit, independent recheck |
| Symbolic execution | Path explosion for large programs; environment modeling is hard | Bounded scope, concrete entry points |
| Statistical model checking | Confidence bounds, not proof; the probabilistic model may not match the system | Probabilistic model, stated error and confidence bounds |

## Operational methods

| Method | Failure modes | Prerequisites |
|--------|--------------|---------------|
| Agentic manual testing | Not repeatable; the agent may report success on a journey it did not complete; checks the journey, not the invariants | QA charter, captured evidence (screenshots, traces), a deployable preview environment |
| Human validation (exploratory, beta, usability) | Slow; varies by tester; cannot be repeated exactly; arrives after release unless a pre-release channel exists | Pre-release distribution channel, time-boxed charters, a path from each finding to a regression test |
| Runtime verification | Monitor overhead, spec quality, observability gaps, signal noise | Event instrumentation, executable properties |
| History checking | Checks only the histories recorded; checking long histories is expensive; needs a faithful sequential model | Captured invocation and completion events, a model of the data type |
| Shadow testing | Candidate and baseline can diverge for benign reasons; write paths need isolation; mesh mirroring discards the mirrored response, so without a comparison step it is a load test, not an oracle | Traffic mirroring, comparable observability, a response or metric diff |
| Canary / progressive delivery | Weak metrics or wrong thresholds let bad versions through; too-small samples; catches only failures that show up during the bake window; config, flag and policy-data pushes that bypass the rollout are not covered | Observability, rollback paths, release policy, one staged rollout path for code and configuration |
| SLO / error-budget monitoring | Sees symptoms, not causes; only as good as the indicator (a wrong SLI stays green while users fail); single-threshold alerts page late or flap | An SLI tied to user-visible success, burn-rate alerts over several windows, an error-budget policy with a release freeze |
| Post-deploy smoke + synthetic checks | Covers only the scripted journeys; brittle selectors; says nothing about the real traffic mix; a health check that only proves the process is up | Stable critical-journey scripts, production-safe test accounts and data |
| Recovery testing | A restore or rollback that was never run is an assumption; drills on toy data miss scale effects | Scheduled restore into a scratch environment, asserted recovery time and recovery point |
| Chaos engineering | Can cause real incidents if blast radius is unmanaged; with no machine-checked steady-state hypothesis the result is judged by eye | Steady-state hypothesis or probes with tolerances, stop conditions, rollback |
| LLM-as-Judge evaluation | Position, verbosity and self-preference bias; verdicts shift with the judge model version; leaked or flawed rubrics; agreement among judges that share lineage, prompts or a model family is weaker evidence than the vote count suggests | Human-labeled calibration set, pinned judge model from a different family than the generator |
| Provenance / attestation | Shows which process ran, not that its output is right; an attestation nobody verifies is decoration | Verification at deploy or admission, pinned builder identity |
| Agent containment (sandboxing) | Limits damage, not wrongness; over-broad allowlists; silent unsandboxed fallback when the sandbox cannot start; policy the agent itself can edit | Deny-by-default file and network policy enforced outside the model; scoped credentials; a known-bad action tested against the boundary |
| AI code review | Findings vary between runs; shares the author's blind spots when given the same context; usually reads the diff without building or running it; comment noise; an agent approval can satisfy the only required approval | Deterministic scanners underneath; independent instructions; seeded-defect probe; tracked resolution rate |
| Human review | Slow, inconsistent, hard to scale; becomes superficial if not targeted | Clear escalation criteria, evidence summaries |

## The false-confidence trap

Incomplete invariants can produce automated confidence in incorrect behavior. A proof
that the code satisfies the wrong property is still the wrong system. Always pair
formal evidence with operational validation. Assurance is relative to a property, a
model, a specification, and a trusted toolchain. Report formal evidence as "proved [property]
of [artifact] under [assumptions]", never as "formally verified".

Where proofs exist, add a round-trip check: informalise the proved statement without showing the
requirement, then compare the two. It is an LLM comparison, so treat a mismatch as a review
trigger, not a verdict.

Stage-by-stage method recommendations are in `shift-left-model.md` (lifecycle-stage coverage).
