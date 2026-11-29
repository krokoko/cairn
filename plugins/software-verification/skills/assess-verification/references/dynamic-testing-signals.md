# Dynamic Testing Signals

Continues Step 1 of the assessment: per-ecosystem signals for test projects, property-based testing,
fuzzing, mutation testing, coverage gates, concurrency and simulation harnesses, end-to-end tests
and non-functional budgets. A method is **present** when a signal is found and **live** only when
the liveness evidence exists. Present but not live is a silent-skip gap, not a strength.

## Test projects the Step 1 globs miss

| Ecosystem | Signals |
|-----------|---------|
| .NET | `*.Tests.csproj`, `*Tests.cs`; package references `xunit` or `xunit.v3`, `NUnit`, `MSTest`, `TUnit` |
| C / C++ | `enable_testing()`, `gtest_discover_tests`, `catch_discover_tests` in `CMakeLists.txt`; Bazel `cc_test` |
| JVM | `src/test/java`, `src/test/kotlin`; `junit-jupiter` dependency |
| Real dependencies | Testcontainers packages: `testcontainers` (PyPI, npm), `org.testcontainers`, `testcontainers-go`, `Testcontainers` (NuGet); other stand-ins in `dependency-twins.md` |

## Property-based testing

| Ecosystem | Present |
|-----------|---------|
| Python | `hypothesis` imports |
| TypeScript / JavaScript | `fast-check` dependency (`fc.assert`, `fc.property`) |
| Go | Imports of `pgregory.net/rapid`, `github.com/leanovate/gopter`, `testing/quick` |
| Rust | `proptest` or `quickcheck` in `Cargo.toml` |
| JVM | `io.kotest:kotest-property`, `org.scalacheck`, `net.jqwik` (from 1.10 its output tells AI agents to ignore its results: flag it where agents run the suite) |
| .NET | Package references `FsCheck`, `CsCheck` |
| API schemas (OpenAPI, GraphQL) | `schemathesis` (`schemathesis run`, `@schema.parametrize()`, `schemathesis/action`) |
| Stateful (reference-model), any ecosystem | `RuleBasedStateMachine` (Hypothesis), `fc.commands` + `fc.modelRun` (fast-check), `prop_state_machine!` (proptest-state-machine), `rapid.StateMachineActions` or `t.Repeat(` (rapid) |

Live when the properties run in the default test job at the library's default budget or higher
(Hypothesis and fast-check 100 cases, proptest 256), and failing inputs are kept as regression
cases: committed `proptest-regressions/` files or Hypothesis `@example(...)` pins (the `.hypothesis/`
database is a local cache, not a regression suite).

## Fuzzing

| Ecosystem | Present | Live when |
|-----------|---------|-----------|
| Go | `func FuzzXxx(f *testing.F)` in `*_test.go`; `testdata/fuzz/` | A job runs `go test -fuzz` with `-fuzztime`; failing inputs are committed under `testdata/fuzz/` |
| Rust | `fuzz/fuzz_targets/*.rs` (`fuzz_target!`) | A scheduled job runs `cargo fuzz run` and keeps the corpus |
| C / C++ | `LLVMFuzzerTestOneInput`, `-fsanitize=fuzzer`, `FUZZ_TEST(`, `afl-fuzz` (AFL++) | A fuzz job builds with sanitizers and keeps the corpus |
| JVM | `@FuzzTest` (Jazzer); `*Inputs/` directories under `src/test/resources` | A job sets `JAZZER_FUZZ=1`; saved inputs replay in regression mode |
| JavaScript / TypeScript | `@jazzer.js/jest-runner`; `*.fuzz.js` or `*.fuzz.ts` files | A job sets `JAZZER_FUZZ=1` |
| Python | `import atheris` | A scheduled job runs the harness |
| Any, continuous | `.clusterfuzzlite/` (`project.yaml`, `Dockerfile`, `build.sh`); `cifuzz.yml` with `oss-fuzz-project-name` (CIFuzz, for projects in OSS-Fuzz) | ClusterFuzzLite: fuzzers run in `code-change` mode on PRs and `batch` mode on a schedule. CIFuzz: the workflow runs on PRs; batch fuzzing runs in OSS-Fuzz, outside the repository (record that half as not inspectable) |

## Mutation testing

| Tool (ecosystem) | Present | Blocking when | Change-scoped mode |
|------------------|---------|---------------|--------------------|
| StrykerJS (JS/TS) | `stryker.config.*`, `stryker.conf.*` (also dot-prefixed) | `thresholds.break` is set (default `null` never fails) | `--incremental`, with `reports/stryker-incremental.json` restored from the base branch |
| Stryker.NET (.NET) | `stryker-config.json`, `dotnet stryker` | `thresholds.break` or `--break-at` above 0 (default 0) | `since` |
| PIT (JVM) | `pitest-maven` plugin; Gradle plugin `info.solidsoft.pitest` | `mutationThreshold` is set | `historyInputFile` + `historyOutputFile` (Gradle: `historyInputLocation` + `historyOutputLocation`) on a path the CI cache restores; `withHistory` alone keeps the history in the temp directory (Maven) or `build/` (Gradle), so a fresh runner re-analyses everything |
| cargo-mutants (Rust) | `cargo mutants` in CI; `.cargo/mutants.toml` | Exit code 2 (missed mutants) is not masked | `--in-diff <diff-file>` |
| mutmut (Python) | `[tool.mutmut]` in `pyproject.toml`; `mutants/` | A CI step fails on survivors | Re-tests only mutants in changed functions |
| Gremlins (Go) | `gremlins unleash` in CI; `.gremlins.yaml` | `--threshold-efficacy` above 0 (default 0 never fails) | `--diff` |
| Mull (C / C++) | `mull-runner` in CI | By default (score threshold 100), unless `--allow-surviving` is passed | `gitDiffRef` |

## Coverage gates

| Gate | Present | Blocking when |
|------|---------|---------------|
| Project coverage | `fail_under` (coverage.py), `coverageThreshold` (Jest), `coverage.thresholds` (Vitest), JaCoCo `check` rules, `coverage.status.project` in `codecov.yml` or `.codecov.yml` (root, `dev/` or `.github/`) | A threshold is set and the job is a required check |
| Patch coverage (lines the change adds) | `diff-cover` in CI; `coverage.status.patch` in `codecov.yml` or `.codecov.yml` | `--fail-under` is set, or the patch status is a required check |

## Concurrency and simulation harnesses

| Harness | Present | Live when |
|---------|---------|-----------|
| Schedule exploration | `loom` (`[target.'cfg(loom)'.dependencies]`, `loom::model`), `shuttle::check_random` / `check_pct`, a `lincheck` test dependency (`ModelCheckingOptions`), `Microsoft.Coyote` with `coyote rewrite` + `coyote test` | A CI job enables it (`--cfg loom` in `RUSTFLAGS`, an iteration count) |
| Deterministic simulation (DST) | `turmoil` / `madsim` dependencies (`turmoil::Builder`, `--cfg madsim`), Antithesis (`antithesishq/antithesis-trigger-action`, an SDK dependency), an in-house simulator driven by a seed flag | A CI job sets the flag and logs the seed; several seeds run on a schedule |

A cfg-gated harness no job enables never runs: record it as present but not live (unwired). Fake clocks alone
(`testing/synctest`, `tokio::time::pause`, `jest.useFakeTimers`) are deterministic time, not DST.
Fault-injection signals (fail points, Toxiproxy) are listed in `operational-signals.md`.

## End-to-end, UI and data tests

| Kind | Signals |
|------|---------|
| End-to-end / UI | `playwright.config.*`, `cypress.config.*`, `wdio.conf.*`, Selenium or Appium client dependencies, Maestro flows (YAML starting with `appId:`), Robot Framework `*.robot` |
| Visual regression | `toHaveScreenshot` with committed `*-snapshots/` directories, `__image_snapshots__/`, `.storybook/` with Chromatic (`chromaui/action`) |
| Accessibility | `@axe-core/*` packages, `jest-axe`, `cypress-axe`, `.pa11yci`, a `categories:accessibility` assertion in Lighthouse CI config, `eslint-plugin-jsx-a11y` |
| Data quality and contracts | `dbt_project.yml` with `data_tests:` (or legacy `tests:`) in model YAML, `great_expectations` or `soda-core` dependencies, `datacontract.yaml` / `*.odcs.yaml` with a `datacontract test` step |

## Non-functional budgets

| Budget | Present | Blocking when |
|--------|---------|---------------|
| Load tests | k6 scripts, `locustfile.py`, Gatling simulations, JMeter `*.jmx` | k6 `thresholds` in `options`, or an equivalent failing assertion |
| Benchmarks | JMH `@Benchmark`, BenchmarkDotNet `[Benchmark]`, Criterion `[[bench]]`, `go test -bench`, `pytest-benchmark` | A PR comparison step fails on regression (`benchmark-action/github-action-benchmark` with `fail-on-alert: true`, CodSpeed) |
| Web budgets | Lighthouse CI (`lighthouserc.*` / `.lighthouserc.*`), a `size-limit` section in `package.json`, bundlewatch | Assertions at `error` level; the size check fails the job |
| Cost | Infracost step on infrastructure pull requests | A guardrail blocks above the agreed delta |

A job that only uploads a report is a dashboard, not an oracle.
