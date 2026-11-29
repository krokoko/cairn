# Evidence Interchange Formats

Evidence that only its own dashboard can read is a dead end. For each evidence type check three
things: a **standard format** is written, a **consumer** step reads it, and the result is
**routable** to the agent. Load `feedback-loop-model.md` for the 0-3 levels these signals feed.

## Formats, producers, consumers

| Evidence | Standard format | Producer signals (flags, config, files) | Consumer signals |
|----------|-----------------|------------------------------------------|------------------|
| Static findings | SARIF 2.1.0 (JSON) | `semgrep --sarif`, `trivy --format sarif`, `gitleaks --report-format sarif`, `ruff check --output-format sarif`, `govulncheck -format sarif`, CodeQL | `github/codeql-action/upload-sarif` with `security-events: write`; GitLab `artifacts:reports:sarif` |
| Test results | JUnit XML (de facto, no official spec, dialects differ per runner); CTRF (specified JSON); TAP | `pytest --junit-xml`, `jest-junit`, `vitest --reporter=junit`, Playwright `reporter: 'junit'`, `go test -json` or `gotestsum --junitfile`, nextest `[profile.ci.junit]`, Surefire `TEST-*.xml` and Gradle `build/test-results/` (written by default), GoogleTest `--gtest_output=xml`, xUnit v3 `-ctrf` (`--report-ctrf` under Microsoft Testing Platform) | GitLab `artifacts:reports:junit`, PR test-report annotations, flaky-test trackers |
| Coverage | LCOV tracefile, Cobertura XML | `coverage xml`, `coverage lcov`, Jest `coverageReporters`, `cargo llvm-cov --lcov`, Coverlet `coverage.cobertura.xml`, `gcovr --cobertura` | `diff-cover <report> --fail-under=N`, `codecov.yml`, GitLab `artifacts:reports:coverage_report` |
| Dependency inventory | CycloneDX, SPDX | `syft -o cyclonedx-json`, `anchore/sbom-action`, `npm sbom`, `trivy --format cyclonedx`; files `bom.json`, `*.cdx.json`, `*.spdx.json` | `grype sbom:<file>`, `trivy sbom`, Dependency-Track upload, GitLab `artifacts:reports:cyclonedx` |
| Vulnerability applicability | OpenVEX, CSAF VEX, CycloneDX VEX | `*.openvex.json`, `vexctl`, `govulncheck -format openvex` | `trivy --vex`, `grype --vex` |
| Provenance and verdicts | in-toto attestation in a Sigstore bundle | `actions/attest` (wrappers: `actions/attest-build-provenance`, `actions/attest-sbom`), `cosign attest`, `npm publish --provenance`; workflow permissions `id-token: write` + `attestations: write` | `gh attestation verify`, `cosign verify-attestation`, admission policy |
| Telemetry | OTLP (OpenTelemetry) | OpenTelemetry SDK or Collector config, `OTEL_EXPORTER_OTLP_ENDPOINT` | An OTLP backend the agent can query |

Go (`-coverprofile`) and JaCoCo write native coverage formats. `diff-cover` reads JaCoCo XML; a Go
profile needs a converter before a cross-language patch gate can read it. Confirm a test report
carries skipped and flaky outcomes, not only failures: in most runners a run whose tests were all
skipped still exits 0.

## Scoring rules

| Observation | Verdict |
|-------------|---------|
| Tool runs, console output only | Level 0. Recommend the reporter flag before any new tool |
| Standard format written, no consumer step | Level 1 and a **write-only evidence** gap: name the missing consumer |
| Format consumed by a gate or PR annotation | Level 2 candidate: confirm an agent can fetch it (API, artifact) |
| Report flag makes the tool exit 0 whatever it finds (`govulncheck -format sarif`) and no step reads the report | Vacuous gate: the scan can no longer fail the build |
| Vendor-only format where a standard exists | Note lock-in (the evidence dies with the tool); it still counts as structured |
| Attestation or SBOM produced, no verifier or scan in this repository's pipeline | Produced-only: name who verifies it (release gate, admission policy, downstream consumer) or mark it not inspectable; do not count it as a gate |
| Release or publish workflow (package, image or binary shipped to users) with no SBOM step | Flag the missing SBOM. Whether the product is placed on the EU market cannot be read from the repository, so state it as a condition: if it is, the Cyber Resilience Act requires a machine-readable SBOM (obligation applies from 11 December 2027) |

## Attestation predicates

| Question the consumer asks | Predicate that answers it |
|----------------------------|---------------------------|
| How was this artifact built? | SLSA build provenance |
| Which tests ran, with what result? | in-toto test-result v0.1 (`PASSED` / `WARNED` / `FAILED`) |
| Did it pass our policy? | SLSA Verification Summary Attestation (VSA) |
| What is inside it? | CycloneDX or SPDX SBOM predicate |
| Which findings do not apply? | VEX (OpenVEX, CSAF, CycloneDX) |

Build provenance alone carries no verdict. On GitHub, `actions/attest` emits the other rows through
`sbom-path` or a custom `predicate-type`.

## Counterexamples are evidence

A failing input found by a generative or formal lane is the most reusable evidence the harness
produces. It must land where the fast loop replays it, not in a CI log.

| Lane | Native persistence | Replayed by |
|------|--------------------|-------------|
| Go fuzzing | `testdata/fuzz/<FuzzName>/` (written on failure; commit it) | Plain `go test`, as a regression seed |
| proptest | `proptest-regressions/` seed files (commit them) | Next `cargo test`, before novel cases |
| Hypothesis | Example database under `.hypothesis/` (local cache) | `@example(...)` for a permanent case |
| cargo-fuzz, libFuzzer | `fuzz/artifacts/<target>/`, `fuzz/corpus/<target>/` (git-ignored by the default template) | Upload from CI; re-run the target on the artifact and promote it to a unit test |
| Kani | `--concrete-playback=inplace` writes a `kani_concrete_playback_*` unit test (experimental) | `cargo kani playback` |
| Apalache, Quint | ITF trace (`*.itf.json`, JSON with `vars` and `states`) | Model-based test driver |
| TLC | Counterexample from `-dumpTrace json <file>` (built into TLC; the `tla`, `dot` and `cbor` formats need CommunityModules) | Trace uploaded as a CI artifact and replayed against the implementation |

Signals of loss: `proptest-regressions/` or `testdata/fuzz/` git-ignored; fuzz jobs with no artifact
upload; model-checker traces printed and discarded. For the formal lane, Level 0 is a red proof with
only a log; Level 3 is the agent receiving the trace, fixing the code, re-running the proof, and the
counterexample kept as a regression test.

## Agent-facing output

A report for a gate and output for an agent's context are different products. In the agent loop
prefer failure-only reporters (Vitest's `minimal` reporter, alias `agent`, turns on when it
detects a coding agent); keep the full machine-readable report as a CI artifact.
