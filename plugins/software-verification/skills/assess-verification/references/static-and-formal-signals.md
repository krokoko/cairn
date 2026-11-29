# Static Analysis and Formal Artifact Signals

Continues Step 1 of the assessment: signals for linters, type checkers, code scanning, sanitizers,
schemas with their compatibility gates, and formal artifacts. Record each as **present** (config or
artifact on disk), **live** (a CI job or hook runs it and can fail) or **gating** (that job is a
required check). Present but not live is a gap; live but not gating is advisory.

## Linters and type checkers

| Check | Signals |
|-------|---------|
| Linters | `eslint.config.{js,mjs,cjs,ts,mts,cts}` (flat config; ESLint 10 no longer reads `.eslintrc*`, so a lone `.eslintrc*` is legacy: check the installed major), `biome.json` / `biome.jsonc` (also dot-prefixed), `.oxlintrc.json` / `.oxlintrc.jsonc` / `oxlint.config.{ts,mts}`, `ruff.toml` / `.ruff.toml` / `[tool.ruff]` in `pyproject.toml`, `.golangci.{yml,yaml,toml,json}`, `clippy.toml` / `[lints.clippy]` in `Cargo.toml`, `.clang-tidy`, `dotnet_diagnostic.*` in `.editorconfig` or `AnalysisLevel` / `AnalysisMode` in `*.csproj`, `config/detekt/detekt.yml` |
| Security rules in a linter (count as SAST) | Ruff `S` rules in `select` / `extend-select`, `gosec` enabled in `.golangci.*`, `eslint-plugin-security` |
| Type checkers | `tsconfig.json`; `mypy.ini` or `[tool.mypy]`; `pyrightconfig.json` or `[tool.pyright]`; `pyrefly.toml` or `[tool.pyrefly]`; `ty.toml` or `[tool.ty]`; NullAway with JSpecify `@NullMarked` (Java); `<Nullable>enable</Nullable>` (C#) |
| Strict mode | TypeScript `strict` (on by default from 6.0; earlier versions need `"strict": true`; `"strict": false` fails), mypy `strict = true`, pyright `typeCheckingMode = "strict"`, NullAway at error level, C# nullable warnings as errors |
| Glue-file linters (expected when the file type exists) | `shellcheck` for `*.sh` (`.shellcheckrc`), `hadolint` for `Dockerfile*` (`.hadolint.yaml`), `actionlint` for `.github/workflows/`, `sqlfluff` for `*.sql` (`.sqlfluff`), `yamllint` (`.yamllint`). Agents write this glue (CI steps, hooks, migrations) and the application linter never sees it |

## Code scanning (SAST)

| Signal | Reading |
|--------|---------|
| `.semgrep/` or `.semgrep.yml` rule files; `semgrep ci` or `semgrep scan` in CI | Rule files count only when a step passes them with `--config` or the `SEMGREP_RULES` variable |
| `github/codeql-action/init` and `github/codeql-action/analyze` in a workflow | CodeQL advanced setup. `github/codeql-action/upload-sarif` alone is not CodeQL: it publishes another scanner's SARIF, so name that scanner |
| `gh api repos/{owner}/{repo}/code-scanning/default-setup` | CodeQL default setup has no workflow file; a 403 means not inspectable, not absent |
| `sonar-project.properties` | SonarQube analysis |
| A `code_scanning` rule (it gates the tools named in `code_scanning_tools`), or the code-scanning results check (named after the tool, e.g. `CodeQL`) among the required status checks; read both with the branch-rule probes in `gate-integrity.md` | That tool's uploaded findings block merge. With neither, uploaded findings are advisory; a scanner step that fails a required job still gates |

## Sanitizers and dynamic analysis

| Signal | Can fail the job when |
|--------|-----------------------|
| `-fsanitize=address`, `undefined`, `thread`, `memory` (MSVC `/fsanitize=address`) in CMake, Bazel, Make or meson flags and CI env | ASan, MSan and TSan exit non-zero by default; UBSan needs `-fno-sanitize-recover` |
| `-Zsanitizer=` in `RUSTFLAGS`; `cargo miri test` | The step is not under `continue-on-error` |
| `go test -race` | The race job is a required check |
| `valgrind` steps | `--error-exitcode` is set |
| C++ library hardening macros (`_LIBCPP_HARDENING_MODE`, `_GLIBCXX_ASSERTIONS`) | Set in the test or release build |
| Profiling: `pprof`, `perf`, `py-spy` configurations or scripts | Diagnostic only; never a gate |

Record suppression files (`*.supp`, `suppressions=`). A sanitizer step that cannot fail the job is
report-only, not a gate.

## Schemas, interfaces and compatibility gates

| Artifact | Present | Gate to look for |
|----------|---------|------------------|
| Schemas | `*.schema.json`, `*.proto`, `openapi.*`, `asyncapi.*` (event interfaces), `*.graphql`, `*.avsc` | `oasdiff breaking --fail-on`, `buf breaking`, `graphql-inspector diff` or `rover subgraph check`, Schema Registry `test-compatibility` |
| Interface sources of truth | TypeSpec (`*.tsp`, `tspconfig.yaml`), Smithy (`*.smithy`, `smithy-build.json`) | OpenAPI / JSON Schema are generated outputs: CI regenerates them and fails on a diff |
| Library public API | A published package | `cargo semver-checks`, `japicmp`, `griffe check`, `api-extractor run` |
| API description lint | `.spectral.yaml`, `redocly.yaml` | A lint step that fails the job |
| MCP servers | `@modelcontextprotocol/*` or Python `mcp` dependency | MCP Inspector `--cli` smoke test or the conformance suite in CI |
| Consumer-driven contracts | `pact/`, `pacts/`, Pact broker config, Spring Cloud Contract or Stubborn Contract stubs (`sh.stubborn` dependencies) | Both halves wired: a provider verification job and `pact-broker can-i-deploy` before deploy. Consumer pacts alone are partial |
| Code contracts | Assertions, `icontract`, `deal`, `invariant` | Checked in the test run, not stripped |
| Schema migrations | `db/migrate/`, `migrations/`, `alembic/versions/` | A migration lint gate: `.squawk.toml`, `strong_migrations`, `atlas migrate lint` |

A published schema or library API with no compatibility gate, and migrations with no lint gate, are gaps.

## Formal artifacts

| Kind | Signals |
|------|---------|
| Specs and models | `*.tla` (a `*.cfg` counts only beside a `*.tla`), `*.als` (Alloy), `*.qnt` (Quint), `*.pproj` (P), `*.pml` (SPIN), `*.spthy` / `*.pv` (Tamarin / ProVerif), `stateright` in `Cargo.toml` |
| Bounded proofs | `#[kani::proof]` harnesses, CBMC harnesses (`cbmc/proofs/`, `*_harness.c`), Foundry `prove_*` tests run by `hevm test` |
| Proof projects | Lean (`lakefile.toml` / `lakefile.lean`, `lean-toolchain`), Rocq (`_CoqProject` / `_RocqProject`; `*.v` is also Verilog), Isabelle (`*.thy`), F* (`*.fst`), Why3 (`*.mlw`) |
| Verifier annotations in source | Dafny `*.dfy` (+ `dfyconfig.toml`), Rust `verus!` or `hax-lib`, Ada `SPARK_Mode`, C ACSL `/*@ requires` (`frama-c -wp`), Java JML `//@ requires` (`openjml`), TypeScript `//@ requires` + `lemmascript.json` |

For each formal artifact, record the CI step that runs it (`dafny verify`, `lake build`,
`cargo kani` or `model-checking/kani-github-action`, `run-cbmc-proofs.py`, `gnatprove`). An artifact
no pipeline checks is a claim, not evidence. Whether it counts toward Tier 4 is decided by the five
checks in `formal-evidence.md`.
