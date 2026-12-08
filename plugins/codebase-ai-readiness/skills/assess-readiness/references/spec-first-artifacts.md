# Spec-First Artifacts

Spec-first means **intent is captured in machine-checkable files before or alongside code**, not
only in chat or PR descriptions. Agents default to code-first; these artifacts raise the autonomy
ceiling by giving oracles something to enforce.

Workflow order (not test-first TDD): **requirement → executable acceptance criterion → code → simulation/proof**.

## Artifact checklist

| Artifact | Where to look | Strong signal | Weak / absent |
|----------|---------------|---------------|---------------|
| **Stable requirement IDs** | `docs/requirements/`, `spec/requirements/`, `REQ-*.md`; spec-driven layouts `.kiro/specs/`, `specs/*/spec.md`, `openspec/specs/` (see `requirement-quality.md`) | EARS-style criteria with `id:` frontmatter, or numbered/named requirements in a spec-driven layout | Requirements only in issues/chat |
| **Executable acceptance criteria** | Gherkin `.feature`, tagged scenarios (`@REQ-123`); property tests tagged with a requirement or criterion ID | Scenario or linked property test per active requirement | Prose criteria with no executable test |
| **Pure verified core** | IO-free domain crate/module separated from adapters | Core with no network/DB in same module as rules | Business logic mixed with HTTP/SQL |
| **Determinism ports** | Clock/Rng/Id injection; bans on direct `now()` / thread RNG | Testable simulation hooks | Ambient time/random in domain code |
| **Traceability links** | Requirement-to-code keys in frontmatter (for example `implements_in:`), test tags, traceability lock/report | Bidirectional REQ ↔ test ↔ code | PR-only linking |
| **Architecture decisions** | `spec/adr/`, `docs/adr/` tied to enforcement | ADR cites lint/fitness function | ADRs with no mechanical check |
| **Formal spec (when concurrent)** | `*.tla`, `*.qnt`, or a state-machine definition the spec is generated from | Model check runs in CI before merge | Hand-wavy "thread-safe" comments |

## Scoring rubric (for category 2.8)

Use these bands as the Machine-readable intent score (they replace the generic tiers for 2.8):

| Score band | Spec-first profile |
|------------|-------------------|
| **0–25** | No requirement files; no executable criteria; logic entangled with IO |
| **26–50** | Issues/README describe intent; some schemas; tests exist but untagged |
| **51–75** | Requirement IDs + some Gherkin/BDD; partial traceability; core partly separable |
| **76–100** | REQ files + scenario per requirement + traceability gate + pure core pattern (or justified exception documented in ADR) + specs kept current with the code (see "Spec lifecycle" in `requirement-quality.md`) |

**Cap rule:** If category 2.8 raw signals look strong (schemas, property tests) but **no
requirement files and no executable acceptance criteria**, cap 2.8 at **60** until spec-first
artifacts exist — schemas alone do not prevent intent drift. The cap is an upper bound for the case
where no band fits; it never raises a score. Requirement files in a spec-driven toolkit layout count
as requirement files.

## Discovery commands

```bash
# Run the block as one command. reqfiles lists the requirement files of the default and spec-driven
# layouts. testfiles lists the files that match the test patterns of Step 1 of the skill and the Gherkin
# scenarios, without Markdown, so never a requirement file. Each takes the find action to apply.
reqfiles() { find . \( -name node_modules -o -name vendor -o -name .git \) -prune -o -type f \
  \( -name 'REQ-*.md' -o -path '*/requirements/*.md' -o -path '*/.kiro/specs/*/requirements.md' \
     -o -path '*/.kiro/specs/*/bugfix.md' -o -path '*/specs/*/spec.md' \) "$@" 2>/dev/null; }
testfiles() { find . \( -name node_modules -o -name vendor -o -name .git \) -prune -o -type f \
  \( -path '*/test/*' -o -path '*/tests/*' -o -path '*/__tests__/*' -o -name '*_test.*' -o -name '*.test.*' \
     -o -name '*_spec.*' -o -name '*.spec.*' -o -name 'test_*.py' -o -name '*.feature' \) \
  ! -name '*.md' "$@" 2>/dev/null; }

# Requirement files with stable IDs
reqfiles -print | awk 'NR<=20; END {print NR " requirement files in total"}'

# Requirement quality (requirement-quality.md), read from those files.
# EARS-shaped criteria vs all "shall"/"must" statements (ubiquitous requirements have no keyword)
reqfiles -exec grep -iE '\b(when|while|where|if)\b.*\b(shall|must)\b' {} + | wc -l
reqfiles -exec grep -iE '\b(shall|must)\b' {} + | wc -l
# Open questions in requirement files
reqfiles -exec grep -HniE 'NEEDS CLARIFICATION|\bTBD\b|\?\?\?' {} + | awk 'NR<=20; END {print NR " open questions in total"}'
# Unmeasurable terms in requirement files
reqfiles -exec grep -HniE '\b(fast|quickly|user-friendly|easy to use|robust|as appropriate)\b|\betc\.' {} + |
  awk 'NR<=20; END {print NR " unmeasurable terms in total"}'

# Executable acceptance (Gherkin)
find . \( -name '*.feature' \) -not -path '*/node_modules/*' 2>/dev/null | awk 'NR<=20; END {print NR " feature files in total"}'

# Requirement tags in tests and scenarios
testfiles -exec grep -IHnE '@REQ-|REQ-[0-9]|traceability:' {} + | awk 'NR<=15; END {print NR " tagged lines in total"}'

# IO-free core heuristic (language-dependent)
# Rust: crates/core or domain/ without tokio/sqlx in same crate
# TS/Python: domain/ or core/ without fetch/axios/requests imports
```

## Readiness impact

| Spec-first level | Autonomy implication |
|------------------|---------------------|
| Absent | Cap recommended level at **L3** regardless of test volume (assess-readiness skill applies this cap) |
| Partial (IDs, some BDD) | **L3** bounded iteration feasible on documented surfaces (Partial does not cap by itself) |
| Systematic (REQ + scenario + traceability) | No spec-first cap; **L4** and above also need the oracle rules in `autonomy-levels.md` to pass |

Report spec-first findings under **Machine-readable intent** and in **Blockers** when capping autonomy.
