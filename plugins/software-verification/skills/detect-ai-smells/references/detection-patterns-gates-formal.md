# Detection Patterns (Gates III — Formal Vacuity)

Continues `detection-patterns-gates.md`. AI011 and formal-spec gate patterns.

## AI011: Vacuous Formal Specs

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Anti-vacuity mutation table | Custom runner that applies each `mutations.toml` edit to the spec and re-runs the checker (TLC has no mutation flag), invariant probes | Invariants that pass when guard is flipped |
| Spec↔code sync gate | Generated TLA+ from FSM, diff check on regen | Model checks stale or incomplete transition table |
| Verified-marker enforcement | Script parsing `(verified=…)` + `implements_in` | Markers claiming proof with no linked artifact |
| Non-empty scanner rules | gitleaks/detect-secrets config lint | Secret scan that always passes |
| Coverage scope validation | Coverage scoped to verified core crate/module | Green coverage on adapter code while core untested |
| Presence ⇒ mandatory meta-gate | Custom CI step | Formal artifact on disk but gate skipped silently |
| Proof-hole audit and statement pinning | `dafny audit`, Lean `#print axioms` / `lake check`, Rocq `Print Assumptions`, Verus `--no-cheating`; spec files in a protected path (`detection-patterns-gates-proofs.md`) | Proof that passes because an obligation was assumed, or because the theorem or contract was weakened |
| Runtime-contract enablement | CI config lint: no `python -O` / `PYTHONOPTIMIZE`, JVM assertions on (`-ea`), test builds without `NDEBUG` | Contracts and assertions compiled out of the run meant to check them |
| Reachability assertions | Antithesis SDK `sometimes` / `reachable`; end-of-run coverage counters | Simulation, fuzz or chaos runs that pass without exercising the scenario they claim to cover |
| Empty-match architecture rule | ArchUnit `failOnEmptyShould`, ArchUnitTS empty-test check | Boundary rule that checks zero classes or files |
| Report-only scanner or budget step | grep CI for scanners and budget jobs run without a failing flag | Scan that exits 0 whatever it finds |

**Vacuous-spec principle:** a formal spec or gate config must fail when a **known-bad mutation** is
introduced. If the mutation passes, the gate manufactures confidence — worse than no gate.

**TLA+ anti-vacuity pattern** (conceptual — adapt per toolchain):

```toml
# mutations.toml — each invariant MUST fail when find is replaced with replace
[[mutations]]
find    = "(state = \"Archived\" => ~ ENABLED Next)"
replace = "(state = \"Archived\" => ENABLED Next)"
expect  = "ArchivedTerminal"
```

**Detection patterns:**
```bash
# Formal specs, models, proof projects and proof harnesses present
find . \( -name '*.tla' -o -name '*.cfg' -o -name 'mutations.toml' -o -name '*.qnt' -o -name '*.pproj' -o -name '*.spthy' \
  -o -name '*.dfy' -o -name '*.lean' -o -name '_CoqProject' -o -name '_RocqProject' -o -name '*.thy' -o -name '*.fst' \
  -o -name '*.mlw' -o -name '*_harness.c' \) -not -path '*/vendor/*' -not -path '*/.lake/*' 2>/dev/null
grep -rlF '#[kani::proof' --include='*.rs' . 2>/dev/null

# Verified markers in requirements (heuristic — verify implements_in manually)
grep -rn '(verified=' docs/requirements spec/requirements 2>/dev/null

# Secret scanner config with neither rules nor inherited defaults (the real probe is a known-secret canary)
test -f .gitleaks.toml && ! grep -qF '[[rules]]' .gitleaks.toml && ! grep -Eq 'useDefault[[:space:]]*=[[:space:]]*true' .gitleaks.toml && echo "vacuous: .gitleaks.toml"

# Scanner steps that cannot fail the job (inspect each hit)
grep -rnE 'continue-on-error: *true|--soft-fail|\|\| *true|allow_failure: *true' .github/workflows .gitlab-ci.yml 2>/dev/null
grep -rnE 'trivy (fs|image|config|repo)|semgrep scan|govulncheck -format' .github/workflows 2>/dev/null | grep -vE 'exit-code|--error'

# Architecture rules allowed to match nothing
grep -rnE 'allowEmptyShould\(true\)|failOnEmptyShould *= *false|allowEmptyTests: *true' . 2>/dev/null
```

Load `detection-patterns-gates-proofs.md` when proof artifacts, bounded-proof harnesses or model runs
exist (proof escape hatches, vacuous bounded proofs, claim statement). Load
`../../design-strategy/references/gate-design-patterns.md` and its continuation
`../../design-strategy/references/gate-design-patterns-integrity.md` for presence⇒mandatory and
vacuous-gate anti-patterns. Add to minimum viable gate set (priority 10): anti-vacuity probes +
presence⇒mandatory meta-gates when formal specs or `(verified=…)` markers exist, and the proof-hole
audit when proof artifacts exist.
