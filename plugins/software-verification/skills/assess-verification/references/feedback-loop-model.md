# Feedback Loop Completeness Model

## What makes a verification output agent-consumable

For agents to self-correct based on verification results, outputs must be:
- **Structured**: Machine-parseable format (JSON, SARIF, JUnit XML), not just prose logs
- **Attributable**: Each failure linked to a specific file, line, component, or commit
- **Actionable**: Contains enough context for an agent to determine what to fix
- **Routable**: Results flow back into agent execution, not only to human dashboards
- **Reproducible**: Randomized, concurrent and timing-dependent failures carry a seed, schedule or recording

Load `evidence-formats.md` for the producer and consumer signals of each standard format, the
counterexample persistence formats and the formal-lane outputs.

## Feedback loop maturity levels

| Level | Name | Description |
|-------|------|-------------|
| 0 | Terminal | Results exist only in logs or dashboards; no programmatic access |
| 1 | Readable | Structured output exists (JUnit XML, JSON) but not consumed by agents |
| 2 | Routable | CI results are programmatically accessible and can trigger agent re-runs |
| 3 | Closed-loop | Agent receives structured failure, diagnoses, fixes, and re-validates autonomously |

## Assessment indicators by level

### Level 0 indicators
- CI output is plain text logs only
- Test results visible only in web UI (GitHub Actions summary, Jenkins Pipeline Graph View)
- No structured report artifacts (no JUnit XML, no SARIF, no JSON summaries)

### Level 1 indicators
- JUnit XML or JSON test reports generated
- SARIF or structured lint output produced
- Coverage reports in machine-readable format (lcov, cobertura)
- Reports stored as CI artifacts but not consumed downstream

### Level 2 indicators
- CI status checks accessible via API (GitHub Checks API, GitLab pipelines API)
- Structured failure data retrievable programmatically per commit/PR
- Webhook or event system can trigger re-execution on failure
- Error messages include file paths and line numbers
- Scanner findings uploaded as SARIF to a code-scanning API and retrievable per PR (`gh api repos/{owner}/{repo}/code-scanning/alerts`; needs security-events read access)

### Level 3 indicators
- Agent receives structured failure context automatically after CI run
- Failure attribution maps errors to specific changes in the PR
- Agent can iterate (fix + re-push) without human intervention
- Feedback latency is under 10 minutes from push to agent re-execution
- Agent can read pipeline status and failing-job logs through its own tools (for example `gh pr checks`, `gh run view --log-failed`, or a CI MCP server) and is instructed not to push on a red build
- Scanner queryable by the agent before push (scanner MCP server or post-write hook), not only after CI

## Key dimensions to assess

| Dimension | Question |
|-----------|----------|
| Output format | Are verification results in structured, parseable formats? |
| Attribution | Can failures be traced to specific files/lines/changes? |
| Accessibility | Can agents retrieve results programmatically (API, artifacts)? |
| Routing | Do failures trigger agent re-execution or only notify humans? |
| Latency | How fast does the feedback reach the agent after a push? |
| Context sufficiency | Does the failure output contain enough info to diagnose and fix? |
| Reproducibility | Can the agent re-run a randomized, concurrent or end-to-end failure and get the same failure? |
| Output budget | Is passing output terse and failing output short, greppable and summarized, with detail in log files? |
| Build state in agent context | Can the agent see pipeline status and failing logs before it pushes again? |
| Observability access | Can agents query logs, metrics, traces directly (LogQL, PromQL, TraceQL)? |
| Ephemeral environments | Can agents run isolated app instances with their own observability stack? |
| UI observability | Can the agent launch the app, drive the UI and read console and network output for its own change? |
| Production routing | Do production failures (error-tracker issues, burn-rate alerts, aborted rollouts) reach the agent as attributable work items with stack trace, release version and trace link? |

## Failure reproducibility

A failure an agent cannot reproduce is not actionable.

| Failure class | Make it reproducible with | Evidence to store |
|---------------|---------------------------|-------------------|
| Property, fuzz or simulation failure | Explicit seed or minimized input, re-run as a regression | Seed or input file |
| Thread-interleaving flake | Schedule explorer replay (Shuttle `replay` schedule string, Lincheck or Coyote trace) | Failing schedule |
| Timing flake (sleeps, timeouts) | Fake clock (`testing/synctest`, `tokio::time::pause`, `jest.useFakeTimers`) | None needed |
| Intermittent native crash (Linux) | `rr record --chaos` until it fails, then `rr replay` | rr trace |
| End-to-end flake | Playwright trace on first retry; `failOnFlakyTests` so a retry pass is reported, not hidden | `trace.zip` |

Automatic test retries are not reproduction: a test that passes on retry is flaky, not fixed.

## Output budget indicators

Verification output is read by an agent with a finite context window, so volume is a defect.

| Signal | Good | Problematic |
|--------|------|-------------|
| Passing run | A few summary lines | Thousands of lines of per-test output |
| Failing run | One line per failure with a fixed prefix (`ERROR: <reason>`); detail written to a log file | Stack traces and full logs dumped to the console |
| Summary | Counts precomputed by the harness | Agent must derive totals from raw logs |
| Fast mode | Seeded, deterministic sample of the suite for the inner loop | Only the full suite, minutes per run |

## Agent-accessible observability indicators

| Signal | Where to check |
|--------|----------------|
| Local observability stack | Docker Compose with Loki/Prometheus/Tempo, Vector, or similar per-worktree |
| Queryable logs | LogQL, structured JSON logs with API access |
| Queryable metrics | PromQL/metrics API accessible to CI or agent runtime |
| Queryable traces | TraceQL or span search API available to agents |
| Per-worktree isolation | App bootable per git worktree with isolated telemetry |
| Release attribution | Telemetry and error reports carry the build version (OpenTelemetry `service.version`, error-tracker release) so a regression maps to a commit |
| Verification tools exposed as agent tools | Project MCP config (`.mcp.json`, `.cursor/mcp.json`, `.kiro/settings/mcp.json`, `.vscode/mcp.json`, `.codex/config.toml`, `.gemini/settings.json`) listing a browser, scanner, CI or observability server |
| Agent-drivable UI | `@playwright/mcp` or `chrome-devtools-mcp` (web) or `maestro mcp` (mobile) in the agent MCP config, or the Playwright CLI skill |
| UI evidence artifacts | Playwright `trace`, `video`, `screenshot` options; CI uploads the HTML report and traces for the commit under test |
