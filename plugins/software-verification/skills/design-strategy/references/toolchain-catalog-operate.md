# Toolchain Catalog (Security, Infrastructure and Operate)

Continues `toolchain-catalog-ecosystems.md`. Security and supply-chain, infrastructure, release
and operate, and agent-containment tools. Canonical picks only; the dated directory is linked from
`toolchain-catalog.md`.

## Security and supply chain

| Category | Tools |
|----------|-------|
| Dependency vulnerabilities | OSV-Scanner (most ecosystems); Trivy, Grype (containers and filesystems); per-language audits in `toolchain-catalog.md` |
| SBOM and vulnerability exchange | Syft (SPDX, CycloneDX); OpenVEX for "not affected" statements |
| CI workflow security | zizmor, pinact |
| Dynamic security testing | ZAP (baseline, full and API scans), Nuclei (YAML templates, SARIF export) |
| Evidence / provenance | in-toto (attestation format), SLSA (provenance spec/levels), Sigstore/Cosign + GitHub artifact attestations (signing) |

## Infrastructure as code

| Category | Tools |
|----------|-------|
| IaC scanning | Checkov, `trivy config`; tflint (Terraform), cfn-lint (CloudFormation) |
| IaC policy-as-code | Conftest/OPA, cfn-guard, cdk-nag; Kyverno or Gatekeeper at admission |
| IaC tests | `terraform test` / `tofu test`, CDK assertions |
| Drift and posture | `terraform plan -detailed-exitcode`, `cdk drift --fail`, Argo CD, Flux; Prowler, Kubescape |

## Integrate, release and operate

| Category | Tools |
|----------|-------|
| CI/CD | GitHub Actions, GitLab CI, CircleCI |
| Merge queue | GitHub merge queue, GitLab merge trains; Mergify, Zuul |
| Flaky-test handling | Runner-native flake reporting (cargo-nextest, Maven Surefire, Playwright, Gradle test-retry); hosted quarantine: Datadog Test Optimization, Trunk Flaky Tests |
| Progressive delivery | Kubernetes: Argo Rollouts or Flagger; AWS: CodeDeploy (alarm-triggered rollback); edge: Cloudflare Workers gradual deployments; mobile: Play staged rollouts, App Store phased release; in-app: feature flags (OpenFeature API; LaunchDarkly or Unleash) |
| Shadow / replay | Istio or Gateway API mirroring plus a response diff; GoReplay, Keploy (capture and replay); Scientist and its ports (in-process old-vs-new, read paths only) |
| Fault injection and chaos | In tests: Toxiproxy, fail points (see language tables); Kubernetes: Chaos Mesh or Litmus; AWS: Fault Injection Service; Gremlin (commercial). Chaos Monkey requires Spinnaker |
| Runtime monitoring and SLOs | OpenTelemetry (telemetry); Prometheus + Alertmanager (alert rules); SLOs as code: Sloth or Pyrra (generate multi-burn-rate rules; OpenSLO as the spec format) |
| Synthetic checks | Scheduled Playwright job; Checkly (Playwright suites as monitors), CloudWatch Synthetics |
| Runtime conformance | PObserve (P specs over service logs, early); history checking: Porcupine (linearizability), Elle (transaction isolation) |

## Agent containment

| Category | Tools |
|----------|-------|
| OS sandbox (local agent) | Agent-native sandbox (Claude Code `sandbox`, Codex `sandbox_mode`), sandbox-runtime (`srt`, research preview) |
| Isolated runner (microVM / container) | Docker Sandboxes (`sbx`), E2B, devcontainer + egress firewall |
| Tool-call policy outside the model | Pre-tool hooks that can deny, set to fail closed; permission deny rules as a second layer |
