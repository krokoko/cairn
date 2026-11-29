# Operational Validation Signals

Continues Step 1 of the assessment: what to search for to detect verification that runs at release
time or in production. A file on disk proves configuration, not gating: record each method as
**present** (configured on disk), **gating** (wired to an automated promote/abort, alert or CI step)
or **absent**.
Deployment manifests and IaC often live in another repository, and dashboards or alert rules in a
hosted tool: if none are in the working tree, record "not inspectable", never absent.

## Progressive delivery

| Signal | Search for | Gating when |
|--------|-----------|-------------|
| Argo Rollouts | `kind: Rollout`, `kind: AnalysisTemplate` (`argoproj.io/v1alpha1`) | Canary steps reference `analysis.templates`; a failed analysis aborts and rolls back |
| Flagger | `kind: Canary` (`flagger.app/v1beta1`) | `spec.analysis` sets `metrics` or `webhooks` and a `threshold` |
| Gateway API / Istio | `HTTPRoute` `backendRefs[].weight`; `VirtualService` weighted routes | Weights are shifted by a controller or pipeline step on metrics, not by hand |
| AWS Lambda (SAM / CodeDeploy) | `DeploymentPreference` with `Type: Canary…` or `Linear…` | `Alarms` or `Hooks` (`PreTraffic`, `PostTraffic`) are set |
| Edge / serverless | `wrangler versions deploy` in release scripts | Percentage steps are scripted with an error check between them |
| Mobile | fastlane `upload_to_play_store` `rollout:`; `upload_to_app_store` `phased_release:` | Halt or pause criteria tied to crash/error metrics are written down |
| Feature flags | OpenFeature, LaunchDarkly or Unleash SDK in dependencies | Risky paths sit behind a flag with a kill switch |

## Shadow traffic and replay

| Signal | Search for | Gating when |
|--------|-----------|-------------|
| Mirroring | Istio `mirror` / `mirrorPercentage`; Gateway API `RequestMirror` filter | Responses or metrics of the mirror are compared (the mesh discards mirrored responses) |
| Capture and replay | GoReplay (`gor --input-raw … --output-http …`), Keploy (`keploy record`, `keploy test`) in scripts or CI | A response diff fails the job |
| In-process experiment | Scientist or a port in dependencies: `scientist` (Ruby gem, NuGet), `laboratory` (PyPI), `Scientist4JCore` (Maven), `tzientist` (npm) | Mismatches are published and reviewed before the old path is removed |

## SLOs, alerts, smoke and synthetic checks

| Signal | Search for | Gating when |
|--------|-----------|-------------|
| SLOs as code | OpenSLO (`apiVersion: openslo/v1`); Sloth spec (`version: "prometheus/v1"`, `kind: PrometheusServiceLevel`); Pyrra `kind: ServiceLevelObjective` (`pyrra.dev/v1alpha1`); Terraform `datadog_service_level_objective`, `google_monitoring_slo`, `grafana_slo` | Burn-rate alerts are generated from it and a written policy says what a spent error budget blocks |
| Alert rules | Prometheus rule files (`groups:` with `alert:` entries), Alertmanager config | Rules route to a receiver and are unit-tested in CI (`promtool test rules`) |
| Post-deploy smoke | A job after the deploy step that calls the live service; `helm test` hooks | A failed smoke run stops promotion or rolls back |
| Synthetic checks | `checkly.config.*`, `*.check.ts`; `AWS::Synthetics::Canary` / `aws_synthetics_canary`; `datadog_synthetics_test`; `blackbox.yml`; a scheduled Playwright or k6 job against production | Checks run on a schedule against production and alert on failure |
| Incident-to-check loop | Incident reviews or postmortems (`docs/postmortems/`, `docs/incidents/`, issues labelled `postmortem` or `incident`) that link a new test, monitor or SLO change; with none in the repository, record "not inspectable" (they often live in a wiki or incident tool) | Every review ends in a new check or a tighter objective |

| SLO state | Meaning for autonomy |
|-----------|----------------------|
| No SLO; alerts on infrastructure metrics only | No production verdict; automated promotion and rollback have nothing to act on |
| SLOs defined; alerts page humans | Regressions are detected, but the pipeline has no gate |
| Budget state feeds promotion (freeze, canary abort, rollback) | Production is an oracle the pipeline enforces |
| Incident reviews add checks upstream | The oracle set grows with every failure |

## Fault injection, chaos and recovery

| Signal | Search for | Gating when |
|--------|-----------|-------------|
| Fail points | `failpoint.Inject` (Go), `// gofail:` comments (Go), `fail_point!` (Rust) | Tests arm them (`GO_FAILPOINTS`, `GOFAIL_FAILPOINTS`, `FAILPOINTS`) and assert on the degraded behaviour |
| Network faults in tests | Toxiproxy client or Testcontainers Toxiproxy module in test dependencies | Timeout, reset and latency cases have assertions |
| In-process chaos | Polly `AddChaosFault` / `AddChaosLatency` (.NET); `chaos-monkey-spring-boot` dependency (JVM) | Enabled in a test or staging profile with assertions, never by default |
| Platform experiments | Chaos Mesh (`chaos-mesh.org/v1alpha1`, e.g. `kind: PodChaos`), Litmus `kind: ChaosEngine` (`probe:` entries), `AWS::FIS::ExperimentTemplate` (`StopConditions`), Chaos Toolkit `steady-state-hypothesis` | Experiment states a steady-state hypothesis and a stop condition, and runs on a schedule or in CI |
| Recovery | Scheduled restore jobs (`AWS::Backup::RestoreTestingPlan`, `velero restore`, `pg_restore` into a scratch database), migration down/up round-trip tests, rollback drills, runbooks stating RTO/RPO | The restore or rollback has actually run and its recovery time and point are asserted |

Fault injection counts as a check only with a specified expected outcome. Faults that fire with
nothing asserted (no `steady-state-hypothesis`, no probes, FIS `StopConditions` with only
`Source: none`) are a vacuous gate.

## Runtime conformance

| Signal | Search for | Gating when |
|--------|-----------|-------------|
| History checking | `github.com/anishathalye/porcupine` in `go.mod`; Elle or Jepsen test harness | Recorded histories are checked in CI |
| Spec-tied monitors | P specs used with PObserve; a trace-validation spec beside `*.tla` | Logs or traces from tests or production are checked against the spec on a schedule |
