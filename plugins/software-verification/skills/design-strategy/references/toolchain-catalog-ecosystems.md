# Toolchain Catalog (JVM and Cross-Language)

Continues `toolchain-catalog.md`. Java/Kotlin ecosystems and cross-language verification tools. Load `toolchain-catalog-operate.md` for security, infrastructure, release and agent-loop tools.

## Java / Kotlin

| Category | Tools |
|----------|-------|
| Type checking | Built-in + NullAway with JSpecify annotations, Checker Framework |
| Linting | SpotBugs, Error Prone; Kotlin: detekt, ktlint |
| Testing | JUnit, TestNG, Kotest |
| Property testing | Kotest property testing (`io.kotest:kotest-property`, usable without the Kotest runner), ScalaCheck (Scala). jqwik is in maintenance mode and since 1.10 prints a line telling AI agents to ignore its results: flag it where agents run the suite |
| Approval / snapshot testing | ApprovalTests (Java) |
| BDD / executable specs | Cucumber-JVM, JBehave, Serenity BDD |
| Mutation testing | PIT (pitest; incremental analysis from history files kept on a cached path) |
| Test impact analysis | Drill4J, JUnit5 + affected-test plugins, Parasoft Jtest |
| Fuzzing | Jazzer (`@FuzzTest` on JUnit 5; saved inputs replay as regression tests) |
| Schedule exploration | Lincheck (stress and bounded model checking; linearizability check for concurrent data structures) |
| Fault injection | Chaos Monkey for Spring Boot (in-process), Testcontainers Toxiproxy module |
| Sanitizers | JVM built-in (bounds checking); native via JNI: ASan |
| Profiling | JFR (Flight Recorder), async-profiler, VisualVM |
| Benchmarking | JMH |
| Contracts | JML + OpenJML (`--rac` runtime, `--esc` static) |
| Formal | JBMC (bounded model checking), Java Pathfinder (explicit-state model checking) |
| Coverage | JaCoCo |

## Cross-language / Infrastructure

| Category | Tools |
|----------|-------|
| Consumer-driven contracts | Pact (any language), Stubborn Contract (JVM; formerly Spring Cloud Contract), Specmatic |
| Schema-derived API tests | Schemathesis (OpenAPI, GraphQL; stateful workflows across operations) |
| Integration (real dependencies) | Testcontainers (Java, Go, .NET, Python, Node.js, Rust) |
| Dependency twins / emulators | WireMock (HTTP record/replay), Microcks (spec-generated mocks); Moto (AWS, Python); vendor emulators and sandboxes — kinds and scoring in `../../assess-verification/references/dependency-twins.md` |
| Data quality and data contracts | dbt data tests, Great Expectations or Soda Core; Open Data Contract Standard YAML + Data Contract CLI (`datacontract test`) |
| BDD / executable specs | Gherkin (Cucumber, Behave, godog, Reqnroll for .NET); Robot Framework (keyword-driven) |
| End-to-end / UI | Playwright (JS/TS, Python, Java, .NET), Cypress (JS/TS), Selenium WebDriver; mobile: Appium, Maestro (YAML flows) |
| Glue-file linting | ShellCheck (shell), hadolint (Dockerfile; runs ShellCheck on `RUN`), actionlint (workflows), yamllint, SQLFluff |
| Test impact analysis | Coverage map: Datadog Test Impact Analysis (in Test Optimization), Parasoft. Predictive: Develocity Predictive Test Selection, CloudBees Smart Tests (formerly Launchable). Build graph: Bazel, Buck2, Pants |
| Patch (diff) coverage | diff-cover (Cobertura, LCOV, JaCoCo or Clover report against `git diff`), Codecov patch status |
| Continuous fuzzing | ClusterFuzzLite (any repository, in CI: PR and scheduled batch modes), OSS-Fuzz with CIFuzz (open-source projects) |
| Formal specification | TLA+ (TLC, Apalache), Alloy, Stateright (Rust) |
| Deterministic simulation | Antithesis (commercial; deterministic hypervisor for unmodified containers; `always` / `sometimes` SDK assertions); in-house single-threaded simulator on the FoundationDB or TigerBeetle VOPR pattern when I/O is injectable |
| SMT solving | Z3, cvc5 |
| Bounded model checking | CBMC (C/C++), Kani (Rust) |
| Deductive verification | Dafny (own language; compiles to C#, Java, Go, JavaScript, Python), Frama-C/WP (C), SPARK (Ada), Why3 (platform under both) — per-ecosystem routes in `formal-proof-routes.md` |
| Abstract interpretation | Astrée, Frama-C/EVA, Infer (Meta) |
| Theorem proving | Lean 4, Rocq (formerly Coq), Isabelle/HOL |
| Security protocol verification | Tamarin, ProVerif |
| Policy analysis (solver-backed) | IAM Access Analyzer custom policy checks (`cfn-policy-validator`, `tf-policy-validator`), Cedar `cedar-policy-symcc` (experimental), Batfish (network configs) |
| Symbolic execution | KLEE (C/C++ via LLVM), angr (binaries), hevm / Kontrol (EVM; run existing Foundry tests symbolically) |
| Agentic QA | Playwright MCP or CLI, Chrome DevTools MCP, Maestro MCP (mobile); agent QA charters |
| LLM-as-Judge | OpenAI Evals, Braintrust, custom rubric evaluators |
| Statistical model checking | PRISM, UPPAAL, Monte Carlo methods |

## Architecture Fitness Functions

| Category | Tools |
|----------|-------|
| Dependency constraints (JS/TS) | eslint-plugin-boundaries, dependency-cruiser, Nx module boundaries (madge finds cycles only) |
| Dependency constraints (Python) | Import Linter, Tach |
| Dependency constraints (Java/Kotlin) | ArchUnit, Konsist |
| Dependency constraints (.NET) | ArchUnitNET |
| Dependency constraints (Go) | go-arch-lint, depguard |
| API surface stability | oasdiff (OpenAPI), `buf breaking` (protobuf), GraphQL Inspector, Schema Registry compatibility (events), cargo-semver-checks / japicmp / `griffe check` / API Extractor (library APIs) |
| Performance budgets | size-limit, bundlewatch, Lighthouse CI, k6 (load thresholds), github-action-benchmark / CodSpeed (benchmark regression on PRs) |
| Accessibility budgets | axe-core, pa11y-ci, Lighthouse CI (accessibility category) |
| Cost budgets | Infracost (Terraform, Terragrunt, CloudFormation, AWS CDK) |
| Structural rules | Custom scripts, ast-grep rules, Semgrep structural patterns |
| Security invariants | gitleaks or its successor Betterleaks, detect-secrets, govulncheck/Snyk, Semgrep |

## Eval Frameworks

| Category | Tools |
|----------|-------|
| Agent eval harnesses (repo-local tasks) | Harbor (task format, parallel sandboxes, CLI agents), Inspect AI (Python tasks, sandboxed) |
| Agent eval platforms | Braintrust, Langfuse (self-hostable) |
| Public coding benchmarks (screening only, not a gate) | Terminal-Bench, SWE-bench family |
| Custom eval runners | Custom scripts (run agent → check git diff → run tests) |
| LLM evaluation | OpenAI Evals framework, promptfoo, Ragas |
| LLM red teaming | garak, PyRIT, promptfoo `redteam` |
| Trace and observability | Langfuse, LangSmith, Braintrust traces, OpenTelemetry |
