# Formal Proof Routes

How to recommend deductive proof once a component is routed to it (Safety/security kernel archetype,
or Class B/D at Critical risk). Load `toolchain-catalog-ecosystems.md` for the other formal tools.
Tool maturity moves fast: check the dated list linked from `toolchain-catalog.md` before adopting.

## When to escalate from bounded to deductive proof

Bounded tools (Kani, a model checker on a small scope) prove a property up to a size limit.
Recommend deductive proof only when all three hold; otherwise stay bounded.

| Condition | Signals |
|-----------|---------|
| The bound cannot cover the input domain | Unbounded loops, arbitrary-length input, big-number arithmetic |
| A missed case is a security or integrity breach | Cryptography, authorization evaluator, isolation boundary, compiler or translator |
| The component is small and stable | Pure core, few dependencies, low churn — proofs break when code changes |

## Proof depth ladder

State the target proof-depth rung per component. These three rungs subdivide rung 4 (Proof) of
the formality ladder in `../../assess-verification/references/formal-evidence.md`; write
"proof depth 1-3" in the strategy so the two scales are not confused. Each rung includes the
lower-numbered ones.

| Rung | What is proved for all inputs | Specification effort | Typical instrument |
|------|-------------------------------|----------------------|--------------------|
| 1. No runtime errors | No panic, overflow, out-of-bounds access, or uninitialized read | Low: preconditions and loop invariants, no functional specification | SPARK (silver), Frama-C/EVA; Kani within a bound |
| 2. Key properties | Selected invariants: conservation, no privilege escalation, legal state transitions | Contracts on critical functions | Dafny, Verus, SPARK (gold) |
| 3. Functional correctness | The implementation meets its full specification | Full specification | Dafny, Verus, F*, Lean 4, Rocq, SPARK (platinum) |

Default to rung 1 for Class D parsers and decoders, rung 2 for Class B ledgers and for authorization
logic, and rung 3 only for cryptography, compilers, and isolation kernels.

## How the proof attaches to shipped code

A proof is evidence only for the artifact it is about. Record the link type in the strategy.

| Link type | What is proved | Added to the trusted base | Examples |
|-----------|----------------|---------------------------|----------|
| In-language | The shipped source, annotated | Verifier and solver | Verus, Kani, SPARK, Frama-C/WP, OpenJML |
| Compiled or extracted | A verifier-language program; shipped code is generated from it | Compiler or extractor | Dafny → C#/Java/Go/JavaScript/Python, F* → C |
| Translated (bridge) | A model generated from the shipped source | Translator | Aeneas, hax (Rust); LemmaScript (TypeScript, tech preview) |
| Model + conformance test | A hand-written model; code is compared with it by differential tests on random inputs or by trace validation | No translator — the link is sampled, not proved | Cedar: Lean model vs Rust implementation |
| None | A model with no check against the code | — | Not evidence for the code; report as AI011 |

For translated routes require a published soundness argument for the translator, or differential
tests of the generated model against the running code. List the trusted base explicitly: verifier,
solver version, translator or extractor, axioms, and any code marked external or trusted.

## Routes by ecosystem

| Ecosystem | Prove the code you ship | Verified core compiled in | Notes |
|-----------|-------------------------|---------------------------|-------|
| Rust | Verus; Aeneas or hax → Lean / F* | — | Maturing; a translator joins the trusted base |
| TypeScript / JavaScript | Tech preview only (LemmaScript → Dafny or Lean) | Dafny → JavaScript | Prefer the compiled core for production |
| Python | No production-ready route | Dafny → Python | Otherwise stay on contracts + property tests |
| Go | No production-ready route | Dafny → Go | Otherwise stay on property tests + fuzzing |
| Java / Kotlin | OpenJML (`--esc`) on JML-annotated Java | Dafny → Java | OpenJML maturing; no Kotlin route |
| C / C++ | Frama-C/WP on ACSL-annotated C | F* → C | Production-ready for C; none listed for C++ |
| .NET | — | Dafny → C# | Production-ready |
| Ada | SPARK (GNATprove) | — | Production-ready |

Where no in-place route is production-ready, recommend a verified core compiled in, or stay on the
bounded and property-test rungs and say so in the strategy.

## Gradual path: one specification, two enforcement modes

Proof is not all-or-nothing. Write contracts once in a notation that can be both executed and
proved; run them as runtime checks now and move obligations to static proof where the bug surface
pays for it. Unproved obligations stay runtime-checked, never demoted to comments.

| Ecosystem | Specification | Checked at runtime by | Checked statically by |
|-----------|---------------|-----------------------|-----------------------|
| Java | JML annotations | OpenJML `--rac` | OpenJML `--esc` |
| C | ACSL annotations | Frama-C E-ACSL (`e-acsl-gcc.sh`) | Frama-C/WP, Frama-C/EVA |
| Ada | SPARK contracts | Compiler assertion checks (`-gnata`) | GNATprove |
| Python | `icontract` / `deal` decorators | The decorators | CrossHair (bounded symbolic search, not proof) |
| Dafny | `requires` / `ensures`; `expect` for the unproved rest | `expect` statements | `dafny verify` |

Gate both halves: the runtime half must be enabled in the CI test run (contracts compiled out are a
vacuous gate, AI011), and the strategy must list which obligations are still only runtime-checked.

## When agents write the proofs

- Prefer auto-active, solver-backed tools (Dafny, Verus) where either kind would do: agents complete
  far more proofs with them than with interactive provers.
- Keep the statement (specification, theorem, contracts) outside the agent's write scope. The agent
  edits proofs; a human owner approves what is proved. Spend human review on definitions, theorem
  statements and assumptions rather than proof text.
- Treat unreviewed agent proofs as untrusted: run the proof-hole audit and, where the toolchain has
  one, an independent re-check (Lean 4.35+, Linux runner: `lake check`, or `lake comparator` against a trusted
  statement; Rocq: `rocqchk`). Audit patterns: `../../detect-ai-smells/references/detection-patterns-gates-proofs.md`.
- Route prover feedback to the agent (goal states and diagnostics through the prover's language
  server or an MCP server); a gate that reports only pass or fail gives the agent nothing to act on.

## Strategy deliverables

For each component routed to proof, specify:

1. **Rung and properties** — *property X of artifact Y under assumptions Z*, never *formally verified*
2. **Link type and trusted base** — from the tables above
3. **Verify-quick** — re-verify changed modules; **Verify-full** — clean rebuild, proof-hole audit,
   independent re-check, proof-stability run
4. **Unproved remainder** — which obligations stay runtime-checked or tested, and where
