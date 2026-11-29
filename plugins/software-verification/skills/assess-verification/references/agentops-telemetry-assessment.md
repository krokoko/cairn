# AgentOps Telemetry (Assessment)

Continues `agentops-telemetry.md`. Maturity scoring, indicators, and recommendations.

## Assessment criteria

### Per-stream levels

Score each of the five streams (trajectory, cost, quality, autonomy compliance, domain) on its own:

| Level | State of the stream |
|-------|---------------------|
| 0 | Not captured |
| 1 | Captured ad hoc or by hand |
| 2 | Captured automatically and queryable |
| 3 | Trended over time, with alerting |

### Overall observability levels

**Level 0 — No observability**
- CI results visible only to the actor who triggered them
- No tracking of agent behavior or verification consumption
- No cost visibility
- No quality measurement

**Level 1 — Minimal observability**
- CI pass/fail visible per run
- No trajectory or cost tracking
- No quality trend analysis
- Verification effectiveness unknown

**Level 2 — Partial observability**
- CI timing and pass/fail rates visible
- Some agent trace logging
- Manual cost tracking (checking bills)
- No automated alerting on verification performance

**Level 3 — Full observability**
- All five telemetry streams captured (including domain-outcome telemetry)
- Dashboards or reports available for verification performance
- Alerting on verification regressions (declining pass rates, increasing iterations)
- Cost tracking per task type
- Trend analysis over time

## Observability is not evaluation

Telemetry answers "can we see what the agent or model did?". An evaluation gate answers "can we
decide whether it was correct?". Record them separately: an observability level is never an oracle.

| Have | Missing | Verdict |
|------|---------|---------|
| Traces, dashboards, cost tracking | Offline eval suite with a pass threshold | Visible, not decidable: report a missing oracle for the agent workflow or class E component |
| Offline evals run by hand | CI gate with threshold and stored baseline | A regression cannot be blocked: recommend wiring the gate |
| Eval gate in CI | Versioned prompts, pinned model IDs | A prompt or model change bypasses the gate: treat each as a deployment |

## Key indicators to search for

| Indicator | Where to find it |
|-----------|------------------|
| Agent trace/logging config | OTLP collector config, `gen_ai.*` attributes in instrumentation, ATIF `trajectory.json` artifacts, a tracing backend SDK (e.g. Langfuse, Arize Phoenix). Agent CLI telemetry (Claude Code `CLAUDE_CODE_ENABLE_TELEMETRY`, Codex `[otel]`) is ignored in project settings and read from user or managed config or from the launch itself (Claude Code: shell or CI job `env:`; Codex: `-c` / `--config` overrides): check CI workflows, and when it is not set there, record "not inspectable", not Level 0 |
| CI timing visibility | CI platform dashboards, timing artifacts |
| Cost tracking | Billing alerts, usage dashboards, budget configs |
| Quality metrics | Coverage trends, defect tracking, flake dashboards; deployment and rollback records (change fail rate, deployment rework rate) |
| Domain-outcome metrics | Business-event instrumentation, funnel/conversion analytics, anomaly thresholds on domain KPIs |
| Alerting on verification | Alert configs, monitoring rules, SLO definitions |
| Structured verification output | JUnit XML, SARIF, JSON reports with timing data |
| Offline eval gate | `promptfooconfig.yaml`, `inspect_ai` tasks, `deepeval test run`, `evals/` plus a CI job with a threshold or baseline |

## Capture formats and signals

| Stream | Standard format | Where to look | If not found |
|--------|-----------------|---------------|--------------|
| Trajectory and cost (coding-agent harness) | OpenTelemetry metrics and log events over OTLP (traces where the harness supports them) | Harness telemetry variables in CI workflow env or managed settings (Claude Code: `CLAUDE_CODE_ENABLE_TELEMETRY`, `OTEL_METRICS_EXPORTER`, `OTEL_LOGS_EXPORTER`, `OTEL_EXPORTER_OTLP_ENDPOINT`) | Mark **not inspectable**, not absent: the working tree cannot show user or managed settings |
| Trajectory (agent or LLM code in this repository) | OpenTelemetry GenAI semantic conventions (`gen_ai.*` spans for model calls, tool executions, agent steps) | OpenTelemetry GenAI or OpenInference instrumentation packages in manifests; Collector config | No trajectory data for that component |
| Trajectory (eval runs) | ATIF JSON: steps, tool calls, observations, per-step tokens and cost | Eval harness output directories | Efficiency and self-correction scores rest on self-report |

The GenAI conventions are in **Development** status: attribute names can still change. Pin the
instrumentation version and treat dashboards built on them as provisional.

## Recommendations by gap

| Current state | Recommended action |
|---------------|-------------------|
| No timing data | Add CI step timing; log verification tool execution time |
| No iteration tracking | Enable agent trace logging; count tool calls per session |
| No quality trends | Track coverage/pass-rate over time; add flake detection |
| No delivery-outcome metrics | Record every deployment and whether it needed a rollback, hotfix or incident-driven redeploy; report change fail rate and deployment rework rate, split agent-assisted vs other changes |
| No cost visibility | Tag CI costs per workflow; track token usage per task type |
| No alerting | Add alerts for declining pass rates, increasing CI time, cost spikes |
| No domain telemetry | Instrument key business outcomes (completion/redemption/conversion); alert on post-deploy domain-metric drift to catch silent failures |
