# Category Definitions (Agent Surfaces)

Continues `category-definitions.md`. Agent workflow and failure-legibility categories, and the signals shared between categories.

### Failure mode legibility
| Signal | Where to check |
|--------|----------------|
| No swallowed exceptions | Grep for empty `catch`, `except: pass`, `|| true` |
| Structured errors | Error classes or codes, not just string messages |
| Fail-fast patterns | Validation at boundaries, early returns on bad input |
| Agent-targeted remediation | Lint/CI errors include fix instructions, not just failure names |
| Structured logging | Structured (JSON or key-value) logger config, log levels, correlation IDs — not bare `print` |
| Machine-readable check output | JUnit XML reporter flags (`--junitxml`, `jest-junit`), a SARIF upload step, `lcov.info` or `coverage.xml` artifacts stored per run |
| Alerting and runbooks | For a deployed service (a workflow or IaC deploys this code to an environment; say in Notes that the codebase was read as a deployed service): alert rules versioned in the repository (Prometheus rule files, alarm or monitor resources in IaC), and runbooks in `docs/runbooks/` or linked from the README or the instruction file. N/A for libraries and CLIs. Alert rules often live in a hosted tool: with none in the working tree record "not inspectable", never absent; the runbooks are judged on their own, absent when none is in the repository or linked from it |

### Feedforward surfaces

| Signal | Where to check |
|--------|----------------|
| Instruction files with project rules | All formats in `agent-surfaces.md` — verified commands, non-inferable rules, smells found; score with `instruction-file-quality.md`, never by rule count |
| Strict type checking | Strict mode as defined under "Typing strength" in `category-definitions.md` — escape hatch count |
| Module boundary enforcement | `eslint-plugin-boundaries` or `@nx/enforce-module-boundaries` in ESLint config, dependency-cruiser (`.dependency-cruiser.*`), Import Linter (`.importlinter`), Tach (`tach.toml`), ArchUnit, ArchUnitNET, go-arch-lint (`.go-arch-lint.yml`), structural tests (madge finds cycles, deptry unused packages; neither enforces layers) |
| Pre-commit hooks per-file | `.pre-commit-config.yaml`, `.husky/`, `lefthook.yml` — what they run |
| Non-bypassable hooks | Agent config denies `git commit --no-verify` etc. (the server-side required checks are scored under CI reliability) |
| Agent containment policy | Sandbox, deny rules or deny-capable pre-tool hooks; isolated runner (`.devcontainer/` + egress firewall) — level 0-3 per `agent-containment.md` |
| Enforced prohibitions | Each never / do-not rule in an instruction file (security rules first) maps to a deny rule, sandbox setting, hook, linter rule or CI check — list the rules that map to nothing |
| Test-integrity norm and stop-and-report rule | Instruction file forbids modifying, skipping or special-casing tests and says how to flag a task that looks impossible; CI config and acceptance suites are protected from agent edits |
| Templates and generators | `plop`, `hygen`, cookiecutter, file templates for common patterns |
| Security scanners pre-commit | Semgrep, bandit, gitleaks, detect-secrets in pre-commit config |

### Compound engineering readiness

| Signal | Where to check |
|--------|----------------|
| Instruction file maintained | File history (`git log --follow`) — rules added after corrections, obsolete rules removed, named paths and commands still resolve |
| Custom skills or workflows | Skill directories in `agent-surfaces.md`, workflow configs — note skills that bundle scripts and where third-party skills came from |
| Subagent definitions | `.claude/agents/` or the harness equivalent: specialized reviewer or test-writer configs |
| Eval suites | `evals/` directories, Harbor task dirs (`task.toml`, `instruction.md`, `tests/test.sh`), `inspect-ai` or `inspect_ai` in dependencies, `promptfooconfig.yaml` |
| Workflow artifacts (feature context) | `docs/requirements/`, `docs/specs/`, `docs/design/`, `docs/plans/`, `docs/exec-plans/`, `docs/reviews/`, `docs/learnings/` — file count and recency |
| Hooks enforce past corrections | Pre-commit/post-tool hooks beyond basic formatting |
| Regression tests from past bugs | Test commit messages referencing issues; bug-driven test patterns; postmortems (`docs/postmortems/`, `docs/incidents/`) whose action items link to a merged test or alert rule |
| Evidence of maintenance | Instruction files reviewed when tooling or structure changes; hook configs matching current tooling |
| Collaboration measurement enablers | PR templates (agent/task metadata, evidence block, accountable owner), issue forms, agent labels, PR size bound, documented review rubric — see `collaboration-metrics.md` |

### Context engineering friendliness

| Signal | Where to check |
|--------|----------------|
| File size distribution | Share of source files under 300 lines; count over 500 lines; largest file |
| Layered documentation | Root README -> ARCHITECTURE -> module READMEs -> inline docs |
| Clear entry points | `main.*`, `index.*`, `app.*`; explicit module exports |
| Retrieval-friendly naming | No generic names (utils, helpers, misc); consistent term usage |
| Structured headings | Markdown docs with clear hierarchy; searchable patterns; enforced when markdownlint (`.markdownlint*`) runs in CI or pre-commit |

## Shared signals (score once)

Some evidence appears in several categories. One category owns its existence; the others score only
the aspect named here, so one missing artifact does not move several scores for the same reason.

| Evidence | Existence is scored under | Other categories score |
|----------|---------------------------|------------------------|
| Agent instruction file | Progressive context disclosure | Feedforward surfaces: content quality and enforcement. Compound engineering readiness: maintenance history. Context engineering friendliness: progressive-disclosure design |
| Strict typing | Typing strength | Feedforward surfaces: escape-hatch count only |
| Module boundaries | Structure and modularity | Feedforward surfaces: whether a rule fails the build on a forbidden import |
| ADRs | Architecture decisions | Documentation: not scored again |
| Pre-commit hooks | CI reliability (shift-left checks) | Feedforward surfaces: what they run and whether they can be bypassed. Compound engineering readiness: hooks added after corrections |
| Required checks / branch rules | CI reliability | Not scored again elsewhere, except code-owner review, which Architecture decisions reads from the same branch rules |

Apply the table before the band lists:

1. Missing evidence lowers only the category that owns its existence. In the other categories skip that signal, decide the band from the signals that remain, and write "scored under <owner>" in Notes.
2. Present evidence is scored in the other categories only on the aspect in the third column.
3. Band lines in `feedforward-surfaces.md`, `compound-engineering.md` and `context-engineering.md` that restate existence ("No instruction file", "No pre-commit hooks", "no strict mode") describe a typical profile; they never override rules 1 and 2.
