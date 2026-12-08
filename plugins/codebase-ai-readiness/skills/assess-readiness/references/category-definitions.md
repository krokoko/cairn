# Category Definitions

Load `category-definitions-agent.md` for failure mode legibility, feedforward surfaces, compound engineering readiness, context engineering friendliness, and the table of signals shared between categories.

## Categories

### Structure and modularity
| Signal | Where to check |
|--------|----------------|
| Clear directory hierarchy | Top-level `ls`, nesting depth |
| Module boundaries | Separate packages, `exports`, `__init__.py`, `mod.rs` |
| Naming consistency | File and directory naming patterns |
| Separation of concerns | Routes vs logic vs data in distinct directories |
| Architectural isolation | WASM, sandboxed containers, process separation, stable/experimental split |
| Mechanically-enforced boundaries | Custom linters, structural tests, or dependency-direction checks in CI |
| No circular dependencies | `madge --circular`, dependency-cruiser `no-circular` rule, import-cycle lint in CI |
| Maintainability budgets | Complexity or size limits in linter config, duplication threshold (`.jscpd.json`), dead-code check (Knip, vulture) wired into CI; baseline or suppressions file committed. Counts in full only when a complexity or dead-code check can fail the build; a size limit or a duplication threshold alone counts in part |

### Documentation
| Signal | Where to check |
|--------|----------------|
| README with setup instructions | Root README.md |
| API docs | `docs/api/`, docstrings |
| Changelog | `CHANGELOG.md`, conventional commits config |
| Documentation freshness | Commands and paths named in the README, CONTRIBUTING and the `docs/` pages the README links still exist. Paths: relative link targets and backticked paths (the path check of `instruction-file-quality.md` run on those files prints candidates only for backticked paths that contain a `/`; find link targets and file names without one, such as `Makefile` or `.env.example`, by reading the docs). Commands: the manifest, Makefile or task file. Count only what the doc presents as existing in this repository: not a placeholder, a build output, a path in the reader's own project or one the reader is told to create, nor a path relative to a subfolder the doc describes. A doc that names a missing command or path counts against the category; instruction files are checked under Feedforward surfaces |

### Testable boundaries
| Signal | Where to check |
|--------|----------------|
| Tests exist | `test/`, `tests/`, `__tests__/`, `src/test/`, `*_test.*`, `*.test.*`, `*_spec.*`, `*.spec.*`, `test_*.py` |
| Test-to-source ratio | Count test files vs source files (>0.5 is good) |
| Integration test separation | Separate directories or markers for integration tests |
| DI / interfaces | Constructor injection, interface types, trait objects |
| Test doubles at seams | Mocks, stubs and fakes confined to system boundaries; fixtures or factories for test data |
| Mutation testing on critical modules | `stryker.conf.*` or `stryker.config.*`, `mutmut`, `cargo-mutants`, PIT plugin config; a threshold or exit code fails the build |

### CI reliability
| Signal | Where to check |
|--------|----------------|
| CI config exists | `.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`, `.circleci/`, or the file of another CI system (`azure-pipelines.yml`, `bitbucket-pipelines.yml`, `.buildkite/`) |
| Multiple checks + coverage | Count jobs/steps; `codecov.yml`, coverage threshold in test config |
| Required checks block merge | `gh api repos/{owner}/{repo}/rules/branches/<default>` (rulesets), then `gh api repos/{owner}/{repo}/branches/<default>` (classic protection), with `<default>` from `gh api repos/{owner}/{repo} --jq .default_branch` (do not pass `{branch}`: `gh` expands it to the checked-out branch); "not inspectable" without access — never "absent" |
| Flakiness handling | Runner or job retries (`--reruns`, `jest.retryTimes`, `retries` in Playwright or nextest config, CI `retry:`), `flaky` markers, timeout overrides. Retries that hide flakes count against reliability; flake reporting plus a tracked quarantine list counts for it |
| Unmasked failures | No `continue-on-error: true`, `allow_failure: true` or `\|\| true` on test, lint or scan steps |
| Merge-result testing | Merge queue (`on: merge_group` in required workflows, ruleset rule `merge_queue`) or branches required up to date before merge; GitLab merge trains are a project setting — mark not inspectable |
| Shift-left checks | `.pre-commit-config.yaml`, `.husky/`, `lefthook.yml`, watch mode configs |
| Measured feedback time | Median wall-clock time of the last 5 successful runs of each workflow that runs tests before merge (the slowest decides): list them with `gh run list --workflow <name> --event pull_request --status success --limit 5 --json databaseId` (`--event push` where branch pushes trigger it; no such run: "not inspectable"), then read each with `gh run view <id> --json startedAt,jobs` and take the time from the run's `startedAt` to the latest `completedAt` among its jobs (not the run's `updatedAt`, which can move months later). Under 10 minutes counts for reliability; "not inspectable" without access — never "absent" |
| Test impact analysis | pytest-testmon, Jest `--changedSince` in CI, CloudBees Smart Tests (formerly Launchable) — run only affected tests (essential at agent test volume). Jest `--onlyChanged` sees only uncommitted files: credit it in a local script or pre-commit hook, not in a CI job, where it runs no tests on a clean checkout |

### Typing strength
| Signal | Where to check |
|--------|----------------|
| Type checker configured | TS: `tsconfig.json`. Python: `mypy.ini`, `.mypy.ini`, `setup.cfg` with `[mypy]`, `pyrightconfig.json`, or a `[tool.mypy]` / `[tool.pyright]` table in `pyproject.toml` |
| Strict mode | TS: `strict` (on by default from TypeScript 6.0 — check the `typescript` version; earlier versions need `"strict": true`; an explicit `"strict": false` fails). mypy: `strict = true`. pyright: `typeCheckingMode = "strict"` |
| Null safety (Java, C#) | Java: NullAway at error level with JSpecify `@NullMarked`. C#: `<Nullable>enable</Nullable>` in `*.csproj` or `Directory.Build.props`, with warnings as errors |
| Escape hatches | Count of `any`, `type: ignore`, `as unknown`, `@ts-ignore`, `unsafe` |
| Typed boundaries | Request/response types, API contracts typed |
| Domain invariants in types | IDs, money and units as distinct types, not bare `string`/`number` (Rust newtypes, TS branded types, Python `NewType`, Kotlin `value class`); untrusted input parsed once into validated types; states as typestate or discriminated unions. N/A when the code has no such domain values |

### Deterministic environment and deployment
| Signal | Where to check |
|--------|----------------|
| Container / reproducible env | `Dockerfile`, `compose.yaml` (legacy `docker-compose.yml`), `.devcontainer/`, `flake.nix`, `mise.toml` |
| Env template | `.env.example`, `.env.template` |
| Dependencies pinned | Committed lockfile (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `uv.lock`, `poetry.lock`, `Cargo.lock`, `go.sum`, `Gemfile.lock` or the ecosystem's equivalent; a `requirements.txt` only when compiled or frozen (pip-compile, `uv pip compile`, `pip freeze`), with `==` on every requirement) and a CI install from it that cannot change it (`npm ci`, `uv sync --locked`, `cargo build --locked`, Yarn 1 `--frozen-lockfile`; pnpm and current Yarn refuse in CI by default, Go always); N/A with no package dependencies, or where the tool has no lockfile (Maven) |
| Local data and dependency stand-ins | Seed scripts or fixtures; where the code calls external services: emulator or stub services in compose files or CI `services:` (LocalStack, DynamoDB local, Azurite, WireMock), `emulators` block in `firebase.json`, sandbox or test-mode keys named in `.env.example` — integration tests run without live credentials |
| Setup script | `Makefile`, `just`, `mise run setup`, documented one-liner |
| Agent environment setup | `.github/workflows/copilot-setup-steps.yml`, `.cursor/environment.json`, `.devcontainer/` — an unattended agent can install, build and run the tests |
| Infrastructure as Code | `cdk.json`, `*.tf`, `*.tofu`, `Pulumi.yaml`, `template.yaml` (SAM), `*.bicep`, `Chart.yaml` (Helm), `kustomization.yaml`, Kubernetes manifests (`apiVersion:` with `kind:`); `cdktf.json` still counts but the tool is archived — flag it |
| Deployment codified | IaC in version control, not manually provisioned (no click-ops) |
| IaC tested | Terraform/OpenTofu: `*.tftest.hcl`, `terraform test` or `tofu test` in CI. CDK: `aws-cdk-lib/assertions` in tests. CloudFormation: `cfn-lint`, `*.guard` rules. Kubernetes: `kubeconform`, `kyverno test`, `conftest test`. `cdk synth` or `terraform plan` alone counts as validated, not tested |

### Architecture decisions
| Signal | Where to check |
|--------|----------------|
| ADR directory | `docs/adr/`, `docs/decisions/`, `ADR/` |
| CODEOWNERS | `.github/CODEOWNERS`, `CODEOWNERS`, `docs/CODEOWNERS` (GitHub uses the first found, in that order). Presence documents ownership; it is enforced only when code-owner review is required: `require_code_owner_review` in a `pull_request` rule from the rules endpoint under CI reliability, or, where classic protection is on (`.protection.enabled` in the classic call there), `required_pull_request_reviews.require_code_owner_reviews` from `gh api repos/{owner}/{repo}/branches/<default>/protection` (needs admin). Mark enforcement "not inspectable" without access, including when classic protection is on and that call returns 404 `Not Found` — never unenforced |
| Design docs | `docs/design/`, `docs/rfcs/`, `DESIGN.md`; architecture or threat models as code (Structurizr `workspace.dsl`, `*.tc.json`, `ThreatDragonModels/`) |
| Enforced decisions | A documented decision is traceable to the mechanical check that enforces it — ADR references its fitness function/lint rule, or the check cites the ADR (the *decision→enforcement* link; the generic boundary check itself is scored under Structure and modularity) |
| Living decisions | ADRs carry Status (Accepted/Superseded) and dates; superseded decisions are linked, not deleted — guards against decision rot |

### Machine-readable intent

Load `spec-first-artifacts.md` for spec-first scoring bands and the cap rule.

| Signal | Where to check |
|--------|----------------|
| Stable requirement IDs | `docs/requirements/`, `spec/requirements/`, `REQ-*.md` with frontmatter; spec-driven layouts `.kiro/specs/`, `specs/*/spec.md` (`FR-###`), `openspec/specs/`; module or package documentation or a README beside the code, where the root README or an instruction file declares it |
| Requirement quality checked | Criteria use a constrained syntax (EARS keywords + `shall`); no open `[NEEDS CLARIFICATION]` or `TBD`; specs updated when behavior changes — see `requirement-quality.md` |
| API + data schemas | `openapi.*`, `asyncapi.*`, `*.graphql`, `*.proto`, `*.schema.json`, TypeSpec `*.tsp`, Smithy `*.smithy`, Zod/Pydantic |
| Contracts / property tests | Assertions, invariants, Hypothesis, fast-check |
| Formal specs and proofs | `*.tla`, `*.als` (Alloy), `*.qnt` (Quint), `*.dfy` (Dafny), Lean `lakefile.*`, Rocq `_CoqProject` / `_RocqProject`, Rust `#[kani::proof]` / `verus!`, Ada `SPARK_Mode` |
| Executable acceptance criteria | Gherkin `.feature` files; BDD step defs; scenario tagged per REQ; tests whose name or tag carries the requirement ID; property tests linked to the criterion they check |
| Pure verified core | Domain logic in IO-free module/crate; adapters in outer layer |
| Determinism ports | Injected Clock/Rng/Id; no ambient `now()`/thread RNG in domain |
| Requirement traceability | PRs link issues (`Closes #`); tests tag requirement IDs; requirement-coverage report |
| Regenerative readiness | Components definable by specs+tests alone; can be deleted and rebuilt |

### Progressive context disclosure
| Signal | Where to check |
|--------|----------------|
| Instruction file | Any instruction-file format in `agent-surfaces.md`; no shadowed copy (its size and contradictions between copies are scored under Feedforward surfaces) |
| Layered docs | Root README links to deeper docs; per-folder READMEs |
| Cross-linking + entry point | Docs reference each other; README states what/how/where next |
| Plans as versioned artifacts | `docs/plans/`, `docs/exec-plans/`, active/completed plans in-repo |
| Decisions linked from agent context | The instruction file references the decision corpus (ADRs, specs, `.feature` files) so an agent discovers constraints, not just file locations |

### Hidden state and magic
| Signal | Where to check |
|--------|----------------|
| Env vars documented | `.env.example`, `.env.template`, config reference doc |
| Config schemas | `config.schema.json`, Zod/Pydantic config validation |
| No implicit defaults | Grep for env lookups without fallback docs |
| Feature flags / magic visible | Flags in one place; middleware/decorators documented |

### Repository-scale reasoning
| Signal | Where to check |
|--------|----------------|
| Consistent naming | Same concept uses same term across all modules |
| No synonyms | Check for handler/processor/manager doing the same role; mechanical when a rejected-terms list is enforced (a Vale vocabulary for docs and comments, a naming lint rule for identifiers) |
| Predictable patterns | Each module follows same directory structure |
| One canonical way | Single build/test/deploy command, not multiple alternatives |
