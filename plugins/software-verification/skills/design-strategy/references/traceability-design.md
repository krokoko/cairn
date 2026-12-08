# Traceability Strategy Design

How to make the requirement → criterion → test → code → result trace a living artifact the
pipeline enforces, rather than a spreadsheet maintained by hand. Load
`../../assess-verification/references/traceability-model.md` for the RTM model and maturity levels.

## Design progression by current level

| Current level | Recommended next step | Tools / mechanism |
|---------------|----------------------|-------------------|
| 0 (intent in chat only) | Capture requirements as files with stable IDs | `docs/requirements/`, EARS statements, issue templates; check them (EARS syntax, no open questions) before linking tests |
| 1 (PR↔issue only) | Make acceptance criteria executable | Gherkin + Cucumber/Behave/Reqnroll with scenarios tagged by requirement ID; or one property-based test per EARS criterion, tagged with the criterion ID (not every criterion maps to a property); where tests already carry requirement IDs, extend them to the criteria no test cites instead of adding a BDD tool |
| 2 (executable criteria) | Generate a requirement-coverage report in CI | Map criterion IDs → tests; fail build on uncovered criterion. Use the trace tool already in the repo, or adopt one (OpenFastTrace for tags in code comments, in the file types its tag importer recognizes: most mainstream languages, not Ruby; Sphinx-Needs where docs are built with Sphinx), before writing a custom script |
| 3 (living RTM) | Enforce bidirectional check at the gate | Block merge on untraced code or uncovered requirement |

## Linking conventions

- **Requirement IDs**: stable, referenceable (`REQ-123`, story key). Put them in spec files and issues.
- **Criterion → test**: tag tests or Gherkin scenarios with the requirement ID (`@REQ-123`,
  test name prefix, or a `traceability:` annotation). A convention a script can parse beats prose.
- **Code → requirement**: PR body references the issue; commit trailer (`Refs: REQ-123`) for durability.
- **Result**: CI publishes which criteria passed, surfacing the full chain per run.

## Security requirements are requirements

Functional specs rarely state abuse cases, so a change can satisfy every criterion and still ship an
injection or authorization flaw. For web and API components rated High or Critical:

| Gap | Recommendation |
|-----|----------------|
| No security criteria in the spec | Adopt the applicable OWASP ASVS 5.0 requirements as requirement IDs (`v5.0.0-<chapter>.<section>.<requirement>`, e.g. `v5.0.0-1.2.5`); pick the ASVS level (1-3) by criticality |
| Security criteria exist but are untested | Tag tests with the ASVS ID so the requirement-coverage gate reports uncovered security requirements |
| Scanner or review finding with no requirement | Map the finding class (OWASP Top 10 category, CWE) to a requirement, so the rule is specified and tested, not only patched |

## Pipeline enforcement (the gate)

The RTM becomes deterministic only when the pipeline checks it. Recommend a CI step that:

1. Parses requirement IDs from spec/issue sources.
2. Parses requirement tags from tests and Gherkin scenarios.
3. Reports two gap lists: **uncovered requirements** (no test) and **untraced changes** (code/PR
   with no requirement). Fail or warn per risk class.

| Risk class | Traceability gate |
|------------|-------------------|
| Low | Warn on missing PR↔issue link |
| Medium | Require PR↔issue link; warn on uncovered criterion |
| High / Critical | Block merge on uncovered criterion or untraced change; human ship-review confirms intent |

## Avoiding the agent-verifying-agents trap

An agent building the matrix by reading artifacts reintroduces indeterminism. Keep the *check*
deterministic (a script parsing IDs/tags), and reserve the agent for the *judgment* step: comparing
implementation to intent where the trace is ambiguous, escalating to a human on low confidence.
This preserves the human's role at the final ship-review after all automated analysis.
