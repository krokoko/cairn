# Software Verification Plugin

Design verification strategies that unlock higher levels of autonomous software development.

## What it does

This plugin analyzes a codebase's current verification posture and designs a tailored strategy to close gaps. It produces:

- **Verification maturity tier** (0-5)
- **Bug-surface classification** (A–E) with ceremony-risk and routing guidance
- **Component breakdown** with archetype classification and per-component maturity
- **Missing oracles** and recommended oracle types
- **Exactness analysis** (where exact correctness is possible vs. statistical/empirical)
- **Human review requirements** (which components need human oversight)
- **Autonomy candidates** (which components are ready for agent iteration, and the containment they would run in)
- **Gate, feedback-loop, shift-left, documentation, telemetry and traceability assessments**, rolled up into a ticketable **verification debt** backlog
- **Verification strategy** per component: oracles, evidence pipeline, cost tiers, fitness functions, eval framework, safe evolution
- **AI smell gate coverage** across 11 categories
- **Implementation roadmap** with prioritized verification improvements

## Skills

### `/assess-verification`

Performs a full assessment of existing verification infrastructure. Inventories tests, linters, type checkers, contracts, schemas, formal specs, security and supply-chain checks, CI, test impact analysis, and operational validation, and records whether each is live and able to fail a build. Classifies components by bug-surface (A–E), scores maturity, rates oracle strength and gate integrity, and assesses requirement traceability (does intent trace to tests and code?). Outputs `verification-report.md`.

### `/design-strategy`

Takes an existing verification report (or performs lightweight discovery) and designs per-component verification strategies. Recommends tools, oracle patterns, evidence pipeline design, **verification cost tiers** (check / verify-quick / verify-full), gate and review design, fitness functions, an eval framework, a pipeline-enforced requirement traceability check, a safe-evolution plan for breaking changes, and an implementation roadmap. Outputs `verification-strategy.md`.

### `/detect-ai-smells`

Assesses whether the codebase has automated gates to catch AI-generated code smells across **11 categories** (plausible fabrication, shallow error handling, vacuous tests, vacuous formal specs, implicit drift, and more), plus the security and test-gaming controls that sit beside them. Outputs `ai-smells-gates-report.md`.

## Verification methods covered

| Category | Methods |
|----------|---------|
| Testing | Unit, integration, property-based (including stateful, against a reference model), BDD/executable specs, fuzzing, dynamic security testing, deterministic simulation, mutation testing, regression replay |
| Traceability | Requirement → criterion → test → code mapping (RTM), intent-drift detection |
| Static analysis | Linters, type checkers, SAST, supply-chain and IaC policy checks, abstract interpretation |
| Contracts | Pre/postconditions, invariants, schemas, Design by Contract |
| Formal methods | Specifications, model checking, SMT, deductive verification, theorem proving |
| Operational | Runtime verification, history checking, shadow testing, canary deployment, SLO and synthetic monitoring, fault injection and chaos engineering |
| Agent loop | Evals, containment (sandbox, permission policy) |
| Human | Code review, approval gates, escalation, validation of the running product (exploratory, beta, usability) |

Tool names in the skill references are canonical picks, not a directory. For the full, dated map of methods and tools see [The Software Verification Landscape](https://krokoko.github.io/verification-landscape/).

## Relationship to AI Readiness plugin

The AI Readiness plugin answers "where are we?" while this plugin answers "what verification do we need?" They work well together but can be used independently.

## Installation

Install via the Cairn plugin marketplace in your AI agent (Claude Code, Codex, Cursor, Kiro, or any other Agent Plugins client). Per-client steps are in the [root README](../../README.md#getting-started). In Claude Code:

```bash
/plugin marketplace add krokoko/cairn
/plugin install software-verification@cairn
```

The report validators are Claude Code hooks: a PostToolUse hook checks the structure of each report as it is written. Codex, Cursor and Kiro do not load hooks from an Agent Plugins package, so the validators do not run there; every skill therefore ends with its own self-check.
