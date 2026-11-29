# Toolchain Catalog

Tools organized by language ecosystem and verification category: one or two canonical choices per cell, not a directory. Load `toolchain-catalog-ecosystems.md` for JVM and cross-language tools and `toolchain-catalog-operate.md` for security, infrastructure, release and agent-loop tools.
For alternatives, maturity ratings and current status see The Software Verification Landscape, the dated tool directory behind this router: <https://krokoko.github.io/verification-landscape/#tools>. Check the tool's own page before adopting.

## Python

| Category | Tools |
|----------|-------|
| Type checking | mypy (strict), pyright; newer, Rust-based: Pyrefly (stable since 1.0), ty (beta) |
| Linting | ruff, pylint, flake8 |
| Testing | pytest, unittest |
| Property testing | Hypothesis (stateful: `RuleBasedStateMachine`) |
| Approval / snapshot testing | approvaltests, syrupy |
| BDD / executable specs | behave, pytest-bdd, radish |
| Mutation testing | mutmut, cosmic-ray |
| Test impact analysis | pytest-testmon (coverage map) |
| Fuzzing | Atheris (libFuzzer wrapper) |
| Sanitizers | ASan/UBSan via C extensions, valgrind |
| Profiling | py-spy, cProfile, scalene, memray |
| Benchmarking | pytest-benchmark |
| Contracts | icontract, deal |
| LLM output validation | Pydantic AI, Instructor |
| Coverage | coverage.py, pytest-cov |
| Security | bandit, semgrep |
| Dependency vulnerabilities | pip-audit |

## TypeScript / JavaScript

| Category | Tools |
|----------|-------|
| Type checking | TypeScript strict mode, tsc |
| Linting | ESLint, biome |
| Testing | Jest, Vitest, Mocha |
| Property testing | fast-check (model-based: `fc.commands`, `fc.modelRun`) |
| Approval / snapshot testing | Jest snapshots, jest-image-snapshot; visual: Playwright `toHaveScreenshot`, Storybook + Chromatic |
| BDD / executable specs | Cucumber.js, Jest-Cucumber, CodeceptJS |
| Mutation testing | Stryker (`--incremental` for changed code) |
| Test impact analysis | Changed-file selection (static import graph, weaker than a coverage map): Jest `--onlyChanged` / `--changedSince`, Vitest `--changed` |
| Fuzzing | Jazzer.js (libFuzzer-based; Jest runner) |
| Contracts | zod (runtime schema validation at trust boundaries; `.brand()` for nominal types) |
| Profiling | Node.js --prof / --cpu-prof, 0x |
| Benchmarking | Vitest bench, tinybench |
| Coverage | c8, istanbul |
| Security | eslint-plugin-security, semgrep |
| Dependency vulnerabilities | npm audit, OSV-Scanner |

## Go

| Category | Tools |
|----------|-------|
| Type checking | Built-in (static types) |
| Linting | golangci-lint, staticcheck, go vet |
| Testing | go test, testify |
| Property testing | rapid (state machines: `StateMachineActions`), gopter |
| Approval / snapshot testing | golden files (`-update` convention), goldie, go-snaps |
| BDD / executable specs | godog, ginkgo |
| Mutation testing | gremlins |
| Test impact analysis | go test (package-level via `go list` + dependency graph) |
| Fuzzing | go test -fuzz (native since Go 1.18) |
| Fault injection | pingcap/failpoint, gofail (fail points); Toxiproxy client for network faults |
| Deterministic time | `testing/synctest` (Go 1.25+): fake clock for concurrent tests; controls time, not faults |
| Sanitizers | `-race` (race detector), `-asan` (Go 1.18+, cgo interop; leak check at exit since Go 1.25), `-msan` |
| Profiling | pprof (CPU, memory, goroutine), trace |
| Benchmarking | go test -bench |
| Coverage | go test -cover |
| Security | gosec |
| Dependency vulnerabilities | govulncheck (narrows reports to code the program can call) |

## Rust

| Category | Tools |
|----------|-------|
| Type checking | Built-in (ownership + types) |
| Linting | clippy |
| Dependency policy | cargo-audit (advisories), cargo-deny (advisories, licences, bans, sources) |
| Testing | cargo test, #[test] |
| Property testing | proptest (stateful: proptest-state-machine), quickcheck |
| Approval / snapshot testing | insta |
| BDD / executable specs | cucumber-rs |
| Mutation testing | cargo-mutants (`--in-diff` for PR-scoped runs) |
| Test impact analysis | cargo-nextest filtersets (`-E 'rdeps(<changed crate>)'` runs a crate and everything that depends on it; `--partition` is sharding, not selection) |
| Fuzzing | cargo-fuzz (libFuzzer), afl.rs |
| Fault injection | fail-rs (fail points) |
| Schedule exploration | Loom (exhaustive interleavings), Shuttle (randomized PCT) |
| Deterministic simulation | turmoil (simulated network and filesystem, seeded faults; set `Builder::rng_seed`, random by default), madsim (`--cfg madsim`, `MADSIM_TEST_SEED`, `MADSIM_TEST_CHECK_DETERMINISM`) |
| Formal verification | Kani (bounded model checking), Verus (deductive); translation routes in `formal-proof-routes.md` |
| Sanitizers | Miri (`cargo +nightly miri test`: undefined behaviour, aliasing and data races in `unsafe` code; no FFI or most platform APIs); ASan, TSan, MSan, LSan via `-Zsanitizer=` (nightly; rustc has no UBSan) |
| Profiling | flamegraph, perf, cargo-flamegraph |
| Benchmarking | Criterion |
| Coverage | cargo-tarpaulin, llvm-cov |

## .NET (C# / F#)

| Category | Tools |
|----------|-------|
| Type checking | Nullable reference types (`<Nullable>enable</Nullable>`), `TreatWarningsAsErrors` |
| Linting / static analysis | Roslyn analyzers (ship in the .NET SDK; raise with `AnalysisLevel` / `AnalysisMode`), `dotnet format` |
| Testing | xUnit.net, NUnit, MSTest |
| Property testing | FsCheck, CsCheck |
| Approval / snapshot testing | Verify, ApprovalTests.Net |
| BDD / executable specs | Reqnroll |
| Mutation testing | Stryker.NET |
| Schedule exploration | Coyote (`coyote rewrite` + `coyote test`; systematic exploration, replayable `.trace` files) |
| Coverage | Coverlet |
| Benchmarking | BenchmarkDotNet |
| Architecture rules | ArchUnitNET |
| Security | CodeQL; Roslyn `CAxxxx` security rules |

## C / C++

| Category | Tools |
|----------|-------|
| Type checking | Compiler warnings as errors (`-Wall -Wextra -Werror`) |
| Linting / static analysis | clang-tidy (also runs Clang Static Analyzer checks, `clang-analyzer-*`), cppcheck |
| Testing | GoogleTest, Catch2 |
| Property testing | FuzzTest (`FUZZ_TEST` properties over typed domains, coverage-guided) |
| Mutation testing | Mull |
| Fuzzing | libFuzzer (maintenance-only), AFL++ |
| Sanitizers | ASan + UBSan (`-fsanitize=address,undefined -fno-sanitize-recover=undefined`), TSan, MSan (Clang only); Valgrind Memcheck when recompiling is not possible (`--error-exitcode=1`) |
| Library hardening | libc++ `_LIBCPP_HARDENING_MODE` (fast mode in production, debug mode in tests and CI); libstdc++ `_GLIBCXX_ASSERTIONS` |
| Bounded verification / symbolic execution | CBMC, KLEE |
| Deductive / abstract interpretation | Frama-C (WP, EVA), Astrée |
| Coverage | llvm-cov, gcovr; MC/DC for safety kernels (Clang `-fcoverage-mcdc`, GCC 14+ `-fcondition-coverage`) |
| Security / deep analysis | CodeQL, Infer |
