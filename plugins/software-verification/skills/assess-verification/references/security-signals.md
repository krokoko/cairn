# Security and Supply-Chain Signals

Continues Step 1 of the assessment. Security is a property, not a method: the layers that check
correctness also check it. Record one row per position that applies to the component, then the
supply-chain controls around the code. Record platform settings you cannot read as "not
inspectable", never as absent. Carry each gap into the verification-debt backlog.

## Positions

| Position | Method | Signals | Evidence a finding carries |
|----------|--------|---------|----------------------------|
| Design | Threat model; protocol or policy analysis where the component defines one | `*.tc.json` (Threat Composer), `ThreatDragonModels/` (Threat Dragon), pytm scripts (`from pytm import`); compare the model's last change with the code it describes | Reviewable assumptions |
| Every change (code) | SAST plus secret, dependency and license scanning | Code scanning signals in `static-and-formal-signals.md`; the tables below; license policy (`cargo-deny` `[licenses]`, ScanCode or ORT step) | Pattern or database match |
| Every change (infrastructure) | Scanners, policy-as-code and tests on plans and manifests | Scanners (`checkov`, `kics`, `trivy config`, `tflint`, `cfn-lint`), policy (`conftest` with `*.rego`, `*.guard`, `cdk-nag`), tests (`*.tftest.hcl`, CDK assertions), manifest validation (`kubeconform`). `tfsec` and `terrascan` steps count as present but are debt: tfsec moved into Trivy, Terrascan is archived | Rule match |
| Access and network policy | Solver-backed policy analysis | `aws accessanalyzer check-no-new-access` / `check-access-not-granted` / `check-no-public-access`, `cfn-policy-validator`, `tf-policy-validator`; Cedar `*.cedar` with `cedar validate` or `cedar symcc`; `pybatfish` on network configs | Proof or counterexample request |
| Verify | Fuzzing with sanitizers on native, `unsafe` and parsing code | Fuzz targets and sanitizer flags (`dynamic-testing-signals.md`, `static-and-formal-signals.md`) | Reproducer: crashing input |
| Running system | Dynamic scan (DAST), LLM red teaming, human or AI pentest, bug bounty | ZAP (`zaproxy/action-baseline`, `action-full-scan`, `action-api-scan`, `zap-*.py`, a rules file such as `.zap/rules.tsv`), Nuclei steps or templates; for LLM features `garak`, `pyrit` or `promptfoo redteam`; pentest report; `SECURITY.md` disclosure policy | Reproducer: request or working exploit |
| Live infrastructure | Admission control, drift and posture scans | Kyverno policies, Gatekeeper `ConstraintTemplate`, `ValidatingAdmissionPolicy`; Argo CD `selfHeal` or Flux; scheduled Prowler or Kubescape scans | Rejected resource; drift report |
| Production | Runtime rules; agent containment | Falco rules; sandbox and permission policy for agents (`agent-containment.md`) | Detection; bound on blast radius |

For a dynamic scan record the target (preview, staging, production), whether it is authenticated
and whether an alert can fail the build. A passive, unauthenticated baseline is the weakest form.

## Secrets and dependencies

| Control | Signal | Gap when absent |
|---------|--------|-----------------|
| Pre-commit or CI secret scan | `.gitleaks.toml`, a `betterleaks` hook or CI step, `.secrets.baseline` (detect-secrets), TruffleHog step | Secrets reach history |
| Server-side push protection | `gh api repos/{owner}/{repo} --jq .security_and_analysis` shows `secret_scanning_push_protection` enabled (visible to admins only) | A local hook is skipped with `--no-verify` |
| Known-vulnerability scan | `osv-scanner`, `pip-audit`, `npm audit`, `govulncheck`, `cargo audit`, `cargo deny check`, Trivy or Grype step in CI | Known CVEs merge unnoticed |
| Update automation | `.github/dependabot.yml`, `renovate.json` | Pins go stale |
| Release-age cooldown | Dependabot (3-day default; `cooldown` overrides), pnpm 11+ (1-day default); set explicitly elsewhere: `minimumReleaseAge` (Renovate, Bun), `min-release-age` in `.npmrc`, `exclude-newer` as a duration under `[tool.uv]`, `npmMinimalAgeGate` (Yarn). A value of 0 is a gap | Hours-old releases install unreviewed |
| New-dependency review | `actions/dependency-review-action` (vulnerabilities, `allow-licenses`); Socket Firewall or Safe Chain wrapper; CODEOWNERS on manifests and lockfiles | A hallucinated, malicious or wrongly licensed package installs |
| Audited exceptions | `[[IgnoredVulns]]` with `reason` and `effectiveUntil` (OSV-Scanner); `statement` and `expired_at` in `.trivyignore.yaml`; VEX files | Findings silenced with no reason or expiry |

## CI pipeline and release evidence

| Control | Signal | Gap when absent |
|---------|--------|-----------------|
| Workflow lint | `zizmor` step or `zizmor.yml`; `actionlint` (syntax and expressions only) | Injection, `pull_request_target` misuse, broad `permissions` |
| Actions pinned by SHA | `uses:` with a 40-character SHA; `pinact run --check`; repository policy requiring SHA pins | A moved tag runs new code with CI secrets |
| Least-privilege token | Top-level `permissions:` block in each workflow | Default token can write to the repository |
| Workflow ownership | CODEOWNERS entry for `.github/workflows/` | An agent can edit the gate that judges it |
| Scanner steps can fail | No `continue-on-error: true` or `--soft-fail`; Trivy run with `--exit-code 1`; `semgrep scan --error` | Scan runs, never blocks |
| Posture summary | `ossf/scorecard-action`; read its Branch-Protection, Pinned-Dependencies, Token-Permissions and Dangerous-Workflow results | Platform settings stay uninspected |
| Trusted publishing | `id-token: write` on the publish job; no `NPM_TOKEN`, `PYPI_API_TOKEN` or `TWINE_PASSWORD` secret | Long-lived registry token sits in CI |
| SBOM and provenance | `syft` or `anchore/sbom-action` (CycloneDX or SPDX output); `actions/attest-build-provenance`, `cosign` step. Formats and consumers are in `evidence-formats.md` | No inventory of what shipped; artifact cannot be tied to a commit and workflow |

## Rules

- **Coverage, not count.** Report each applicable position with no method as verification debt
  (type "Unchecked security position"). Skip Running system, Live infrastructure and Production for
  libraries and build-time tools, and the infrastructure rows where there is no IaC. Design and
  Running system are the usual gaps: scanners on every change do not see a missing authorization
  check or a chain of small weaknesses.
- **Reproducer outranks pattern.** A finding with a reproducer (crashing input, failing test,
  working exploit) is confirmed: rank it first. Keep blocking on deterministic matches (leaked
  secret, known-vulnerable dependency); require a reproducer before blocking on a finding reported
  only by an LLM or agent review.
- **No single finder.** A deterministic SAST engine and an LLM security review find different
  vulnerabilities. Where an LLM review is added, keep the deterministic scanner, deduplicate the
  findings and budget for the larger queue.
