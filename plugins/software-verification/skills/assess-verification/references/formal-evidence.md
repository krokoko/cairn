# Formal Evidence

How to place a component on the formality spectrum, what to recommend next, and when a formal
artifact counts as evidence. Load with `bug-surface-routing.md`, which decides whether formal
methods are worth routing at all.

## Formal-method trade-off (pick two)

No verification method is fully scalable, automatic and precise at once (the formal verification
triangle, a conjecture). Route by the property the component can give up:

| Keep | Give up | Method family | Canonical tools | Route when |
|------|---------|---------------|-----------------|------------|
| Automatic + scalable | Precision | Types, linters, abstract interpretation | Strict type checker, Semgrep, Astrée | Every component, every edit |
| Automatic + precise | Scale | Model checking, bounded model checking, symbolic execution | TLC (design models), Kani (Rust), CBMC (C/C++), KLEE | Small kernels and bounded models: protocols, parsers, arithmetic, `unsafe` code (class B, C, D) |
| Scalable + precise | Automation | Auto-active verifiers, proof assistants | Dafny, SPARK; Lean, Rocq, Isabelle | Critical cores whose specification a human can review; agents can draft lemmas, the checker decides |

Testing makes the same trade with a weaker guarantee: it finds bugs and never proves their absence.
Recommend a portfolio (one automatic, scalable check on every edit; a precise method only where the
bug surface pays for it) and never a single method as sufficient.

## Formality ladder (one rung at a time)

Formal versus informal is a spectrum. Find the highest rung with evidence on the component, then
recommend one rung up at a time; go further only to reach the mandatory floor of its class in
`bug-surface-routing.md`.

| Rung | Counts when the repository has |
|------|--------------------------------|
| 1. Review and unchecked prose | PR review, prose requirements, example-based tests |
| 2. Typed obligations and machine-readable interfaces | Strict types; wrapper or typestate types for values and call orders that must not be confused (`typing.NewType`, Rust newtype structs, TypeScript `__brand` types); OpenAPI, protobuf or JSON Schema; contracts |
| 3. Partial specifications checked by tools | Property or reference-model tests with stated invariants; fuzz target with an oracle beyond "no crash"; simulation with invariants; a model-checked TLA+ or Alloy model of one design slice |
| 4. Proof | Bounded or deductive proofs that run in CI |

A higher rung adds to the rungs below; it never replaces them. Rung 4 with no rung 2-3 evidence
beneath it is a rung skip: flag it with ceremony risk. Class A usually stops at rung 2.

Bounded proofs cover inputs up to a size limit. Escalate to deductive proof only under the three
conditions in `../../design-strategy/references/formal-proof-routes.md` (the bound cannot cover the
domain, a missed case is a security or integrity breach, the component is small and stable).

## Spec reuse (amortize before adding)

A formal spec used in one position is under-used. Before recommending a second specification or a
new tool, check the four positions of the existing one:

| Position | Signal |
|----------|--------|
| Design checker | Model checker runs on the spec in CI |
| Test oracle | Property, fuzz or simulation tests assert the spec's invariants or compare against its model |
| Runtime monitor | Logs or traces are checked against the spec (PObserve, trace validation) |
| Proof target | Bounded or deductive proof of the same invariants |

Class C with a spec in one position: recommend the next position first.

## Qualifying formal evidence

Count a formal artifact toward Tier 4 only when every row holds. Otherwise it does not count, and
the failed row is recorded as verification debt (type "Unqualified formal evidence"; an artifact that no job runs keeps its "Present but not live" row).

| Check | Passes when | Typical failure |
|-------|-------------|-----------------|
| Runs | The checker or verifier runs in CI on the verified module (required check or scheduled job) and re-runs when the component or its specification changes | Proof or spec files on disk, no pipeline step |
| Not vacuous | Proof escape hatches are absent or in a reviewed allowlist; model invariants have anti-vacuity probes | `sorry`, `Admitted`, `assume`, `{:verify false}`; an invariant that is always true |
| Linked to shipped code | Link type is declared: in-language, compiled/extracted, translated, or model + conformance test | Proved or model-checked design, hand-written implementation, no conformance test |
| Statement reviewed | A human owner approved what is proved, worded as property X of artifact Y under assumptions Z | Agent wrote specification and proof together |
| Checker pinned | Prover, model checker and solver versions pinned; trusted base (translator, axioms, external code) listed | Floating solver version; unlisted trusted code |

Only when the repository holds formal artifacts (signals in `static-and-formal-signals.md`), load
`../../design-strategy/references/formal-proof-routes.md` for link types and proof depth, and
`../../detect-ai-smells/references/detection-patterns-gates-proofs.md` for the proof-hole patterns.
With none, load neither.
