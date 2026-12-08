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
- **Verification effectiveness and assurance**: for each critical check, its enforcement status (live, gating, enforcing) beside a qualification status (unqualified, partially qualified, qualified, stale, not inspectable, not applicable), with the qualified scope and the evidence it rests on
- **Gate, feedback-loop, shift-left, documentation, telemetry and traceability assessments**, rolled up into a ticketable **verification debt** backlog with stable IDs
- **Verification strategy** per component: oracles, evidence pipeline, cost tiers, fitness functions, eval framework, safe evolution
- **AI smell gate coverage** across 11 categories
- **Implementation roadmap** with prioritized verification improvements

## Skills

### `/assess-verification`

Performs a full assessment of existing verification infrastructure. Inventories tests, linters, type checkers, contracts, schemas, formal specs, security and supply-chain checks, CI, test impact analysis, and operational validation, and records whether each is live and able to fail a build. Classifies components by bug-surface (A–E), scores maturity, rates oracle strength and gate integrity, and assesses requirement traceability (does intent trace to tests and code?). It then asks what retained evidence shows that the critical checks work: did they examine their declared scope, do they fail on a known-bad input for the intended reason, can the agent they judge rewrite them, is an enforcing reviewer qualified, is the evidence traceable to a revision and still current for the verifier, and do verification loops stop and escalate. An unqualified or stale gating check on a Critical or High risk component limits the autonomy the maturity tier enables. The assessment is read-only: it reads versioned configuration, history, job logs and committed reports (CI artifacts are listed, never downloaded, except a JUnit XML, CTRF or mutation report within a size limit, which is streamed through a filter that prints counts only and is neither unpacked nor kept: a result kept only in any other artifact is recorded as not inspectable) and never runs the project's tests, mutation tools or probes. Outputs `verification-report.md`.

### `/design-strategy`

Takes an existing verification report (or performs lightweight discovery) and designs per-component verification strategies. Recommends tools, oracle patterns, evidence pipeline design, **verification cost tiers** (check / verify-quick / verify-full), gate and review design, fitness functions, an eval framework, a pipeline-enforced requirement traceability check, a safe-evolution plan for breaking changes, qualification experiments for the team to run as isolated jobs (with protected evidence paths, requalification triggers, loop budgets and escalation), and an implementation roadmap that keeps the report's debt IDs. Outputs `verification-strategy.md`.

Commit `verification-report.md` by itself, as soon as it is written. `/design-strategy` and the readiness plugin's `/assess-readiness` date the report from git before they rely on it: the strategy names what changed since, the readiness report the commit and day of a report it sets aside. For `/assess-readiness`, a report older than a material change to a check it rates, its rules, its environment or the scope it must cover, or than a change to a requirement file, still caps, and establishes nothing new until `/assess-verification` is re-run. A report that was never committed can only be compared by file time, and one committed later together with other changes, or through a squash merge, is dated at that commit: where those changes include such a change, and on a shallow clone, `/assess-readiness` sets the report aside too.

### `/detect-ai-smells`

Assesses whether the codebase has automated gates to catch AI-generated code smells across **11 categories** (plausible fabrication, shallow error handling, vacuous tests, vacuous formal specs, implicit drift, and more), plus the security and test-gaming controls that sit beside them. For the test and formal-spec categories it also lists gates that are enforced with no retained evidence that they work. Outputs `ai-smells-gates-report.md`.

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

The AI Readiness plugin answers "where are we?" while this plugin answers "what verification do we need?" They work well together but can be used independently. The readiness plugin reads `verification-report.md` by file name, heading and column: its Component Breakdown (Criticality), its Missing Oracles table, the rows of its Verification Effectiveness and Assurance table (Check / property, Component, Risk class, Enforcement, Qualification) and the `VD-n` debt IDs with the Remediation of their Verification Debt rows. Renaming any of them breaks that reading.

## Report format changes

`verification-report.md` now requires a `## Verification Effectiveness and Assurance` section. Its Verification Debt section has one new type, `Qualification gap`, and a **Highest ID issued** line that keeps a closed ID from being issued again (a report without the line is numbered from its table).

- A report written by an earlier plugin version stays readable. The validator hook reports the missing section the next time that file is written or edited: re-run `/assess-verification` instead of adding the heading by hand. The skill reads the previous report first and keeps its debt IDs (`VD-n`).
- Until then, `/design-strategy` and the readiness plugin's `/assess-readiness` treat qualification as not assessed: neither a pass nor a gap, no autonomy cap up to L4 (L5 is not recommended), and a blocker to confirm at L4 and above.
- `verification-strategy.md`, `ai-smells-gates-report.md`, `readiness-report.md` and `readiness-roadmap.md` need no migration: their required headings and lines are unchanged, and the additions (Qualification experiments, Unqualified gates, debt ID citations) sit inside existing sections.
- Expect a lower readiness level after the first run where it applies: a gating check on a Critical or High risk component with no retained evidence that it works now limits the autonomy level to L3 until it is qualified. L5 is recommended only when the report also rates the check that carries each critical component's strong oracle gating, and qualified or partially qualified.

Version 0.8.0 changes no required heading or line; `verification-strategy.md` gains an optional **Source report** line. Two rules change what a report can say:

- A check whose expectation no longer matches the requirement it cites is rated `unqualified`, and its oracle weak, even when its mutation run is green. On a gating check of a Critical or High risk component this limits the autonomy level to L3 until the expectation is reviewed and the check requalified. A requirement that changed and still matches changes nothing.
- A component whose only bug-surface class is A (a local invariant), that has what its class routes to and a strong oracle, is no longer asked for property tests or contracts: it can be rated Ready, and its tier enables up to L4 under the same qualification limits as any other component (a deployed component reaches L4 only with the operational indicators of Tier 4, and L3 without them). The readiness plugin's level does not move: `/assess-readiness` reads neither the tier nor the class.

Version 0.9.0 changes no required heading or line. These changes can alter what a report says:

- The skills no longer pre-approve shell commands (`allowed-tools: Read Glob Grep`). In Claude Code and GitHub Copilot, expect a permission prompt for a shell command your own settings do not allow, and for the write of the report. To run an assessment unattended, allow the commands in your settings or run it in a sandbox.
- `/detect-ai-smells` checks Java, Kotlin and Go test files for assertions and for error-path assertions, and each list of test files says how many files it read. Where no command selects the tests (another language, a suite kept under plain file names) or the codebase is not a git repository, the check is written "not checked" in the Tool/mechanism cell of its smell's row, never as zero, and the row is graded on what was read. Test files are no longer counted as source in the error-branch and hard-coding counts.
- A CI step that ignores test failures, or a build flag that skips the tests (`-Dmaven.test.failure.ignore`, `-DskipTests`, `-DskipITs`, `-Dmaven.test.skip`, Gradle `-x test`), is a masked gate: the check is not binding.
- A containment level is the level left after weakening signals: a sandbox with unsandboxed retry left on, shells or package managers excluded from it, or wildcard egress is reported one level lower, with the signal named beside the level, as in the readiness plugin. A component with a weak or missing oracle is a candidate for agent iteration only inside a level 2+ boundary, so it can leave the candidates.
- A test whose name or tag carries a requirement ID counts as an executable acceptance criterion beside a Gherkin/BDD scenario, as in the readiness plugin: expect traceability level 2 for a project that works this way, and no advice to add a BDD tool where such tests exist.
- An installer run straight from a download is reported for any interpreter (`curl … | python3 -`, `… | sudo -E bash -`, `bash -c "$(curl …)"`), and Dockerfiles and requirements files are read below the repository root.
- Files are listed from git: ignored files and nested checkouts, such as agent worktrees under `.claude/worktrees/`, are no longer read. A list that a command cuts ends with its total.

## Installation

Install via the Cairn plugin marketplace in your AI agent (Claude Code, Codex, Cursor, Kiro, or any other Agent Plugins client). Per-client steps are in the [root README](../../README.md#getting-started). In Claude Code:

```bash
/plugin marketplace add krokoko/cairn
/plugin install software-verification@cairn
```

The report validators are Claude Code hooks: a PostToolUse hook checks the structure of each report as it is written. Codex, Cursor and Kiro do not load hooks from an Agent Plugins package, so the validators do not run there; every skill therefore ends with its own self-check.
