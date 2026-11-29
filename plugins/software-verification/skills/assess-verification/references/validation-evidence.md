# Validation Evidence

Verification asks "are we building the product right?": it checks an artifact against something
explicit (specification, property, type, contract, proof obligation). Validation asks "are we
building the right product?": it checks the running system against intent and real need. Record
both per user-facing component; each fails differently without the other.

## Two questions

| Question | Oracle | Typical methods | Alone, it allows |
|----------|--------|-----------------|------------------|
| Verification | Machine-checkable, explicit | Types, static analysis, property tests, model checking, proof | A correct implementation of the wrong thing |
| Validation | Empirical; implicit until made explicit | Acceptance tests, shadow traffic, canary, production telemetry, human judgment | Bugs found by users first; no account of why it works or whether an optimization is safe |

## Validation signals

| Evidence | Where to look | Oracle explicit? |
|----------|---------------|------------------|
| Acceptance criteria traced to a requirement | `.feature` scenarios tagged with requirement IDs | Yes |
| Reliability target (SLO + error budget) | SLO-as-code and burn-rate alert signals in `operational-signals.md` | Yes: budget burn is pass/fail |
| Domain-outcome telemetry | Business-event metrics with alert thresholds (see `agentops-telemetry.md`) | Yes, if thresholded |
| Shadow or canary analysis | `kind: AnalysisTemplate` (Argo Rollouts), Flagger `Canary` with `analysis:`, or another config that gates promotion automatically | Yes, if promotion is automated |
| Synthetic journeys | Scheduled browser or API checks against production (`AWS::Synthetics::Canary`, a scheduled Playwright job) | Yes |
| Human validation | Mobile beta distribution (`upload_to_testflight` / `pilot` or `firebase_app_distribution` in a `Fastfile`, `firebase appdistribution:distribute`, Gradle plugin `com.google.firebase.appdistribution`), preview or staging deployments people review, exploratory test charters or usability findings under `docs/` | No: a person is the oracle |
| Simulated users | Reports from LLM personas or agent-driven usability runs (persona prompts, simulated-session transcripts) | No, and no person either: record it as agentic testing. It can pilot a study or a test script; it does not stand in for participants |
| "No one complained" | Nothing in the repository | No: implicit |

Human validation often lives outside the repository: with no signal, report "not inspectable from
working tree" rather than absent.

## Scoring

| Component profile | Flag | Recommend |
|-------------------|------|-----------|
| Pre-merge oracles, no validation evidence, user-facing | Validation gap | One explicit validation oracle: traced acceptance criterion, SLO, or thresholded domain metric |
| Canary or monitoring only, no pre-merge oracle | Verification gap | The cheapest pre-merge oracle that rejects bad changes, so defects stop before users |
| Human validation is the only oracle | Human-bound | Keep it for intent, usability and the unexpected; turn each recurring finding into an automated check |
| Implicit oracle only | No oracle | Treat as a missing oracle (critical gap) |

Separate **review** (a person reads the change) from **validation** (a person uses the running
product). Human validation is the least scalable oracle. Never count it toward autonomy candidates,
and never recommend removing it where intent or usability is the open question.
Sessions run by simulated users are not human validation, whatever the report is called.
