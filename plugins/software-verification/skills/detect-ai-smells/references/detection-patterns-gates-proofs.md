# Detection Patterns (Gates IV — Proofs)

Continues `detection-patterns-gates-formal.md`. AI011 for machine-checked proofs, bounded proofs
and model runs: a proof that builds is not a proof that was checked, and a checked proof says
nothing about whether the statement is the intended one.

## Agent-written proofs: three audit surfaces

"The verifier accepted it" answers the first of three separate questions. Audit them in order.

| Surface | Question | Gate |
|---------|----------|------|
| A. Acceptance | Did the checker accept the artifact? | Prover exit code in a required CI check |
| B. Binding | Is the obligation really proved, and does it mention a predicate or function the spec defines? | Proof-hole audit (below); lint for trivial postconditions (`ensures true`) and unused spec definitions |
| C. Fidelity | Does the formal spec say what the requirement says? | Hidden or property tests against the verified code; human review of definitions and theorem statements; statement files in a protected path (Lean `lake comparator` against a trusted statement) |

An agent can also make a goal provable by changing the program instead of proving it, for example
rewriting code until it trivially never crashes. Log, bound and review program edits made during
proof work like any other change, and fail CI when a statement is weakened or an escape hatch is
added in the same change as its proof. Advisory round trip: translate each proved statement back to
prose without showing the requirement, then compare the two; a mismatch is a review trigger, not a verdict.

## Proof escape hatches

Each prover has constructs that close a goal without proving it, and an agent told to make a proof
pass reaches for them. Each must be absent or listed in a reviewed, versioned allowlist.

| Toolchain | Escape hatches to search for | Audit gate (fail CI on unlisted hits) |
|-----------|------------------------------|----------------------------------------|
| Lean 4 | `sorry`, `admit`, user-declared `axiom`, native evaluation (`native_decide`, `decide +native`) | `#print axioms` lists only `propext`, `Classical.choice`, `Quot.sound`, with a CI step that fails on any other name; `lake check` (Lean 4.35+, Linux sandbox) fails on any other axiom. `lake env leanchecker` (Lean 4.28+) only replays declarations through the kernel: it does not fail on `sorry` or an axiom |
| Rocq (Coq) | `Admitted.`, `admit`, `give_up`, `Axiom`, `Parameter` | `Print Assumptions` reports `Closed under the global context` or only reviewed axioms; `rocqchk` re-checks the compiled libraries |
| Dafny | `assume`, `{:axiom}`, `{:verify false}`, bodyless lemma / loop / `forall`, `{:extern}` with `ensures` | `dafny audit --report-file <file> --compare-report` against a committed report (plain `dafny audit` exits 0 on findings) |
| Verus | `assume(…)`, `admit()`, `#[verifier::external_body]`, `assume_specification` | `--no-cheating` rejects them outside items marked `#[verus::trusted]` |
| F* | `admit()`, `assume`, options `--lax` and `--admit_smt_queries true` | Options absent from CI commands and from `#set-options` / `#push-options`; source hits allowlisted |
| SPARK | `pragma Assume`, `pragma Annotate (GNATprove, …)`, `SPARK_Mode => Off` | Every justification reviewed; unanalyzed bodies recorded as assumptions |
| Kani | `kani::assume(…)` that excludes the failing inputs, `#[kani::stub]`, `--no-unwinding-checks` | `kani::cover!` placed after the assumptions is satisfied; unwinding checks left on; each assumption traced to a caller-side check |

```bash
# Proof holes (triage every hit; unlisted hits fail the audit)
grep -rnwE 'sorry|admit|native_decide' --include='*.lean' --exclude-dir=.lake . 2>/dev/null
grep -rnE '^[[:space:]]*(@\[[^]]*\][[:space:]]*)?((private|public|protected|meta|noncomputable|unsafe)[[:space:]]+)*axiom[[:space:]]|decide [+]native' --include='*.lean' --exclude-dir=.lake . 2>/dev/null
grep -rnwE 'Admitted|admit|Axiom|Parameter' --include='*.v' . 2>/dev/null
grep -rnwE 'assume|[{]:axiom[}]|[{]:verify false[}]' --include='*.dfy' . 2>/dev/null
grep -rnE 'assume[(]|admit[(][)]|external_body|assume_specification' --include='*.rs' . 2>/dev/null
grep -rnE 'admit_smt_queries|admit[[:space:]]*[(]|assume[[:space:](]|--lax' --include='*.fst' --include='*.fsti' . 2>/dev/null
grep -rnE 'pragma Assume|Annotate[^;]*GNATprove|SPARK_Mode *=> *Off' --include='*.ad[sb]' . 2>/dev/null

# Is an audit gate wired into CI? Is a proof-skipping or assertion-stripping flag present?
grep -rnE 'dafny audit|lake check([^-[:alnum:]]|$)|lake comparator|no-cheating|Print Assumptions|print axioms' .github/ 2>/dev/null
grep -rnE 'admit_smt_queries|--lax([[:space:]]|$)|python3? -O|PYTHONOPTIMIZE|NDEBUG' .github/ 2>/dev/null
```

## Vacuous bounded proofs and model runs

Applies when `#[kani::proof]` harnesses, CBMC harnesses, `*.qnt` models or `(verified=kani)` markers exist.

| Signature | Why it is vacuous | Gate |
|-----------|-------------------|------|
| Harness with no symbolic input (no `kani::any()`, no `nondet_*`) | A unit test dressed as a proof: one concrete path | Lint: every harness draws at least one nondeterministic value |
| Over-constrained harness (`kani::assume` / `__CPROVER_assume` excluding most inputs) | SUCCESS over an empty or tiny input space | Add `kani::cover!` (CBMC: `__CPROVER_cover`, checked in a separate `--cover cover` run) for a state that must be reachable; require every cover to be satisfied |
| User-written assertion reported `UNREACHABLE` | Kani reports an unreachable check as holding vacuously | Parse results; fail CI when a property assertion in a requirement-tied harness is `UNREACHABLE` |
| Unwinding checks disabled (Kani `--no-unwinding-checks` / `--no-default-checks`, CBMC `--no-unwinding-assertions` / `--no-standard-checks`), or the input bound shrunk together with `kani::unwind` | Behavior beyond the bound is never explored | Keep unwinding checks on; record bounds in the evidence record; review a bound reduction like a test deletion |
| Autoharness-only evidence (`cargo kani autoharness`, experimental) | Generated harnesses check panics and undefined behavior (plus contracts where present) for one generic instantiation | Count as panic-freedom evidence unless the function carries a contract; `(verified=kani)` needs a stated property |
| Model checked only by simulation (`quint run`, TLC `-simulate`) or on a degenerate configuration (1 node, 1 value) | Sampling can miss executions; trivial configurations have no interleavings | Run the model checker (`quint verify`, TLC without `-simulate`); declare the minimum configuration and step bound in versioned config |

Anti-vacuity probe (a gate to look for and recommend; never edit the code under proof yourself): a
CI job flips the asserted property or removes a guard, and the harness must report FAILURE.

```bash
# Kani harness files with no symbolic input (file-level heuristic — inspect manually)
grep -rlF '#[kani::proof' --include='*.rs' --exclude-dir=.git --exclude-dir=target --exclude-dir=vendor . 2>/dev/null | xargs -r grep -LE 'kani::([a-z_]+::)*any'
# Bounds, assumptions and disabled unwinding checks to review (first 40, then the total; agent worktrees kept under .claude/worktrees are copies of the repository: left out)
grep -rnE 'kani::(unwind|assume)\(|__CPROVER_assume\(|no-(unwinding-(checks|assertions)|default-checks|standard-checks)' --exclude-dir=.git --exclude-dir=worktrees --exclude-dir=target --exclude-dir=node_modules --exclude-dir=vendor . 2>/dev/null | awk 'NR<=40; END {print NR " matches in total"}'
```

## Claim statement

Report formal evidence as "property X of artifact Y under assumptions Z", never as "formally
verified". Record the properties proved, the artifact and revision, the bounds (unwind depth, input
size), and the trusted base: specification, machine or environment model, prover and version,
translator, allowlisted hatches. "Formally verified" with no property named is an AI011 finding.

## Coverage levels

- **Full**: verifier is a required check, proof-hole audit clean or allowlisted, proof-to-code link
  declared, statements human-reviewed and protected from the implementing agent
- **Partial**: verifier acceptance only; or unreviewed holes; or a proved model with no check against the shipped code
- **None**: proof artifacts on disk that no pipeline runs
