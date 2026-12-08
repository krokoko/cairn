# Spec-First Artifacts

Spec-first means **intent is captured in machine-checkable files before or alongside code**, not
only in chat or PR descriptions. Agents default to code-first; these artifacts raise the autonomy
ceiling by giving oracles something to enforce.

Workflow order (not test-first TDD): **requirement → executable acceptance criterion → code → simulation/proof**.

## Artifact checklist

| Artifact | Where to look | Strong signal | Weak / absent |
|----------|---------------|---------------|---------------|
| **Stable requirement IDs** | `docs/requirements/`, `spec/requirements/`, `REQ-*.md`; spec-driven layouts `.kiro/specs/`, `specs/*/spec.md`, `openspec/specs/` (see `requirement-quality.md`); beside the code, in module or package documentation or a README, when declared (see below) | EARS-style criteria with `id:` frontmatter, or numbered/named requirements in a spec-driven or declared layout | Requirements only in issues/chat, or beside the code with no declaration |
| **Executable acceptance criteria** | Gherkin `.feature`, tagged scenarios (`@REQ-123`); a test whose name or tag carries the requirement ID; property tests tagged with a requirement or criterion ID | Scenario, test that carries the ID or linked property test per active requirement | Prose criteria with no executable test |
| **Pure verified core** | IO-free domain crate/module separated from adapters | Core with no network/DB in same module as rules | Business logic mixed with HTTP/SQL |
| **Determinism ports** | Clock/Rng/Id injection; bans on direct `now()` / thread RNG | Testable simulation hooks | Ambient time/random in domain code |
| **Traceability links** | Requirement-to-code keys in frontmatter (for example `implements_in:`), test tags, traceability lock/report | Bidirectional REQ ↔ test ↔ code | PR-only linking |
| **Architecture decisions** | `spec/adr/`, `docs/adr/` tied to enforcement | ADR cites lint/fitness function | ADRs with no mechanical check |
| **Formal spec (when concurrent)** | `*.tla`, `*.qnt`, or a state-machine definition the spec is generated from | Model check runs in CI before merge | Hand-wavy "thread-safe" comments |

Requirements kept beside the code (in module or package documentation, or in a README beside the
code) count as requirement files on one condition: the root README or an instruction file says
where they are kept and what their IDs look like. Do not count a layout that is not declared there:
never infer one from ID-shaped strings in code, comments or test names.

## Scoring rubric (for category 2.8)

Use these bands as the Machine-readable intent score (they replace the generic tiers for 2.8):

| Score band | Spec-first profile |
|------------|-------------------|
| **0–25** | No requirement files; no executable criteria; logic entangled with IO |
| **26–50** | Issues/README describe intent; some schemas; tests exist but untagged |
| **51–75** | Requirement IDs + some Gherkin/BDD scenarios or tests whose name or tag carries a requirement ID; partial traceability; core partly separable |
| **76–100** | REQ files + scenario or test that carries its ID per requirement + traceability gate + pure core pattern (or justified exception documented in ADR) + specs kept current with the code (see "Spec lifecycle" in `requirement-quality.md`) |

**Cap rule:** If category 2.8 raw signals look strong (schemas, property tests) but **no
requirement files and no executable acceptance criteria**, cap 2.8 at **60** until spec-first
artifacts exist — schemas alone do not prevent intent drift. The cap is an upper bound for the case
where no band fits; it never raises a score. Requirement files in a spec-driven toolkit layout count
as requirement files, and so do requirements kept beside the code in a declared layout.

## Discovery commands

```bash
# Run the block as one command. allfiles lists every file of the codebase, one path per line, without
# node_modules and vendor. It takes the list from git: the tracked files, and the untracked files that are
# not ignored. So it leaves out what a walk of the tree would count with the rest: ignored files (build
# output, a virtualenv) and nested checkouts (a submodule, or an agent worktree, which is a full copy of
# the repository). Where git lists no file (the codebase is not a git work tree), it walks the tree.
# Where git refuses a repository (another owner, a broken index), the line after ids prints its error:
# the lists then come from the walk and count ignored files and nested checkouts, so say so in the report.
# testfiles lists the files that match the test patterns of Step 1 of the skill and the Gherkin scenarios,
# without Markdown, so never a requirement file.
allfiles() { git ls-files -z -co --exclude-standard 2>/dev/null | LC_ALL=C tr '\0' '\n' | LC_ALL=C sed 's|^|./|' | grep -vE '/(node_modules|vendor|\.claude/worktrees)/|/$' ||
  find . \( -name node_modules -o -name vendor -o -name .git \) -prune -o -type f -print 2>/dev/null; }
reqfiles() { allfiles | grep -E '/REQ-[^/]*\.md$|/requirements/.*\.md$|/\.kiro/specs/.*/(requirements|bugfix)\.md$|/specs/.*/spec\.md$'; }
testfiles() { allfiles | grep -E '/(tests?|__tests__)/|[._](test|spec)\.[^/]*$|/test_[^/]*\.py$|\.feature$' | grep -v '\.md$'; }
ids='REQ-[0-9]+'
{ git ls-files >/dev/null; } 2>&1 | grep -v 'not a git repository' >&2

# Spec-driven toolkit layouts (Kiro, Spec Kit, OpenSpec): their files, then the lines that hold an ID
specfiles() { allfiles | grep -E '/(\.kiro|openspec)/specs/.*\.md$|/specs/.*/spec\.md$'; }
specfiles | awk 'NR<=20; END {print NR " toolkit files in total"}'
specfiles | tr '\n' '\0' | xargs -0 -r grep -HnE 'FR-[0-9]{3}|_Requirements: [0-9]|^### Requirement:' 2>/dev/null |
  awk 'NR<=15; END {print NR " ID lines in total"}'

# Requirement files with stable IDs
reqfiles | awk 'NR<=20; END {print NR " requirement files in total"}'

# Requirement quality (requirement-quality.md), read from those files.
# EARS-shaped criteria vs all "shall"/"must" statements (ubiquitous requirements have no keyword)
reqfiles | tr '\n' '\0' | xargs -0 -r grep -iE '\b(when|while|where|if)\b.*\b(shall|must)\b' 2>/dev/null | awk 'END {print NR " EARS-shaped statements"}'
reqfiles | tr '\n' '\0' | xargs -0 -r grep -iE '\b(shall|must)\b' 2>/dev/null | awk 'END {print NR " shall or must statements"}'
# Open questions in requirement files
reqfiles | tr '\n' '\0' | xargs -0 -r grep -HniE 'NEEDS CLARIFICATION|\bTBD\b|\?\?\?' 2>/dev/null |
  awk 'NR<=20; END {print NR " open questions in total"}'
# Unmeasurable terms in requirement files
reqfiles | tr '\n' '\0' | xargs -0 -r grep -HniE '\b(fast|quickly|user-friendly|easy to use|robust|as appropriate)\b|\betc\.' 2>/dev/null |
  awk 'NR<=20; END {print NR " unmeasurable terms in total"}'

# Executable acceptance (Gherkin)
allfiles | grep '\.feature$' | awk 'NR<=20; END {print NR " feature files in total"}'

# Requirement tags in tests and scenarios
testfiles | tr '\n' '\0' | xargs -0 -r grep -IHnE "@REQ-|$ids|traceability:" 2>/dev/null |
  awk 'NR<=15; END {print NR " tagged lines in total"}'

# Each requirement ID with the number of test and scenario files that cite it. Whole IDs only: R1.1 is
# not R1.10. The braces print the IDs of the requirement files, an empty line, then one line per
# test file and ID.
{ reqfiles | tr '\n' '\0' | xargs -0 -r grep -IhoE "\b($ids)\b" 2>/dev/null | sort -u; echo
  testfiles | tr '\n' '\0' | xargs -0 -r grep -IHoE "\b($ids)\b" 2>/dev/null | sort -u | sed 's/^[^:]*://'; } |
  awk '!NF { tests = 1; next } tests { files[$0]++; next } { id[++n] = $0 }
       END { for (i = 1; i <= n; i++) { cited += (id[i] in files); if (i <= 20) print id[i], files[id[i]] + 0 }
             print n + 0 " requirement IDs in total, " cited + 0 " cited by a test or scenario" }'

# IO-free core heuristic (language-dependent)
# Rust: crates/core or domain/ without tokio/sqlx in same crate
# TS/Python: domain/ or core/ without fetch/axios/requests imports
```

`ids` holds the ID form of the default layout. Where the requirement files use another form, set
it to that form (for example `FR-[0-9]+`); a form begins and ends with a letter or a digit. For
requirements kept beside the code, run the block again with `ids` set to the declared form and, in
the command that counts the test files per ID, `allfiles | grep -E '<declared>'` in place of
`reqfiles`, `<declared>` being a pattern that matches the paths of the declared documentation
files and nothing else (for example `/package-info\.java$|^\./services/billing/README\.md$`): a
whole directory would bring in the IDs its code and its tests carry. The quality checks read
`reqfiles` only: check the quality of requirements kept beside the code by reading them.

A test name that is an identifier takes no dot or dash, so it writes the ID another way
(`TestR2_2_…`, `test_req_001_…`) and the count per ID does not see it: read the tests of each ID
that shows 0 before reporting it as uncited, and write beside M of N how many IDs were matched by
reading. Where the requirements have no ID that a test can carry as a whole word (Kiro requirement
numbers, OpenSpec requirement headings), the command counts none: write "not checked" for the
cited IDs, never 0 of 0, and judge the links by reading.

## Readiness impact

| Spec-first level | Autonomy implication |
|------------------|---------------------|
| Absent | Cap recommended level at **L3** regardless of test volume (assess-readiness skill applies this cap) |
| Partial (IDs, some scenarios or tests that carry one) | **L3** bounded iteration feasible on documented surfaces (Partial does not cap by itself) |
| Systematic (REQ + scenario or test per requirement + traceability) | No spec-first cap; **L4** and above also need the oracle rules in `autonomy-levels.md` to pass |

Report spec-first findings under **Machine-readable intent** and in **Blockers** when capping autonomy.
