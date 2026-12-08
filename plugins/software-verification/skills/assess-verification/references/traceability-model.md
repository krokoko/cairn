# Requirement Traceability Model

The chain from intent to evidence: **requirement → acceptance criterion → test → code → result**.
When agents produce dozens of PRs per day, this trace is the only deterministic way to answer
"does this change do what the business asked?" and "why does this code exist?". Code can compile,
pass every test, and respect every lint rule, yet still be the *wrong* code — this is **intent drift**.

## Why it matters for autonomy

Technical checks (tests, types, lint, security) prove the code is *correct*. They cannot prove it
is the *right* code. Detecting intent drift requires comparing the implementation against the
original intent. An AI reviewer reading the same spec as the AI developer is no more reliable than
the developer — both interpret, neither enforces. A traceability matrix gives the reviewer a
structured checklist to verify against, turning a subjective review into a deterministic gap check.

## The Requirement Traceability Matrix (RTM)

Not a spreadsheet maintained by a project manager, but a living artifact enforced by the pipeline.

| Column | Source | Question answered |
|--------|--------|-------------------|
| Requirement / story | `docs/requirements/`, issues, EARS statements | What was asked |
| Acceptance criterion | EARS / Gherkin scenarios | How we know it is done |
| Test(s) | Test files, Gherkin step defs | What proves it |
| Code / module | Implementation files | Where it lives |
| Result | CI run with its commit, verifier configuration and run ID; coverage report | Whether it passes, and on which revision |

## Three properties the RTM enforces

| Property | Failure it catches | Signal of absence |
|----------|--------------------|--------------------|
| Scope verification | Agent silently adds unrequested logic, or misses a requirement | Code with no upstream requirement; requirement with no code |
| Impact analysis | Requirement changes but affected tests/files unknown | No mapping from requirement to tests and files |
| Test sufficiency | 90% coverage still misses an entire requirement | Requirement with no dedicated test |

## Assessment signals

Search for evidence that the trace exists and is maintained:

- **Requirement anchors**: `docs/requirements/`, `docs/specs/`, structured issues, EARS statements; spec-driven
  layouts `.kiro/specs/*/requirements.md`, `specs/*/spec.md` (`FR-###`), `openspec/specs/**/spec.md` (`### Requirement:`)
- **Criterion → test links**: Gherkin `.feature` files with step definitions, test names citing requirement IDs,
  property-based tests annotated with the acceptance criterion they check
- **PR → issue links**: PRs reference an issue/requirement (`Closes #`, `Refs`); flag PRs with none
- **Coverage-by-requirement**: any report mapping requirements to tests, not just lines to tests
- **Security requirements**: ASVS or CWE identifiers in requirement files or test tags (`v5.0.0-`, `ASVS`,
  `CWE-[0-9]+`); flag High/Critical web or API components whose requirements are functional only
- **Tooling**: SDD frameworks for requirements→design→tasks (Kiro `.kiro/specs/`, Spec Kit `.specify/` and
  `specs/<NNN-feature>/`, OpenSpec `openspec/specs/` and `openspec/changes/`) — read trace links in the toolkit's
  own form (requirement numbers cited on Kiro tasks, `FR-###` in Spec Kit, requirement headings and delta specs
  in OpenSpec); BMAD Test Architect `bmad-tea-trace` workflow (requirements-to-tests coverage gate); AI-DLC
  lifecycle artifacts; BDD linking criteria to scenarios; the docs-as-code tracers below

## Maturity levels (0-3)

| Level | State |
|-------|-------|
| 0 | No link from requirements to code or tests; intent lives only in chat/PR descriptions |
| 1 | PRs reference issues, but no criterion → test mapping; trace is manual and partial |
| 2 | Acceptance criteria exist as executable specs (Gherkin/BDD scenarios, tests whose name or tag carries the requirement ID, or property tests each linked to its criterion); tests link to criteria by convention |
| 3 | Living RTM the pipeline can check: every criterion maps to a test, every change to a requirement |

## Trace tooling (detect before recommending a custom script)

Docs-as-code tools answer "which requirement has no covering item" deterministically. What they
cannot judge is whether the linked test asserts the right thing, and they see tagged items only:
"which requirement justifies this code change" still needs the PR → issue gate.

| Tool | Signal in repo | CI check to look for |
|------|----------------|----------------------|
| OpenFastTrace | Items `req~login~1`; tags `[impl->dsn~login~1]` in code comments; `# Covers:` on Gherkin scenarios | `oft trace` return code; Maven/Gradle plugin |
| Sphinx-Needs | `needs_types` / `needs_warnings` in `conf.py`; `.. req::` / `.. test::` directives; `needs.json` | `sphinx-build -W` with `needs_warnings` |
| StrictDoc | `*.sdoc` files; `@relation(REQ-1, scope=function)` markers in source | `strictdoc export` in CI (source tracing is experimental) |
| TRLC | `*.rsl` (rules) and `*.trlc` (requirements) files | `trlc` in CI: requirement files parse and pass their checks |

Agents building the matrix by reading artifacts reintroduce indeterminism (an agent verifying
agents). Flag Level 0-1 as the highest-leverage gap for business-level autonomy: without it,
business validation stays fully human and cannot keep pace with agent throughput. At Level 2+ the
remaining gap is semantic: links resolve, yet nothing proves the test encodes the requirement.
