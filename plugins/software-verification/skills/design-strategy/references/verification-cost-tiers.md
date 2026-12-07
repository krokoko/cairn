# Verification Cost Tiers

Split verification by **wall-clock cost**, not only lifecycle stage (shift-left T1–T4). Agents need
cheap oracles on every edit and expensive oracles only where bug-surface warrants them. Load
`../../assess-verification/references/bug-surface-routing.md` for class A–E routing.

## Three cost tiers (check / verify-quick / verify-full)

Analogous to progressive hardening harnesses; map to your toolchain:

| Tier | When | Target latency | Purpose |
|------|------|----------------|---------|
| **Check** | Every save / post-tool-use hook | Seconds | Fail fast on style, types, meta-gates, traceability drift |
| **Verify-quick** | After logical unit / before commit or push | ~1–3 min | Behavior floor: unit + property tests, coverage, quick formal or simulation path |
| **Verify-full** | Before merge / release / large refactor | Minutes+ | Expensive instruments: mutation, fuzz campaigns, multi-seed simulation, TSan |

Component-scoped formal checks can fit Verify-quick: one streaming-engine harness measured
deterministic simulation at about 5 s per run, model checking at 30-60 s and bounded proofs at about
60 s. Run the lightest mechanism that can falsify the hypothesis first.

Tiers are **orthogonal** to shift-left T1–T4: a check can run at T1 (post-write) or T3 (CI only).
Prefer T1 for Check tier so agents self-correct before accumulating debt.

| Cost tier | Ideal execution tier | Common mistake |
|-----------|---------------------|----------------|
| Check | T1 (per-file, post-write hook) | Only in CI (T3): the agent writes many files before feedback |
| Verify-quick | T2-T3 (per-module, pre-commit or pre-push, CI) | Bundled into verify-full: too slow to run often |
| Verify-full | T3-T4 (required CI check or nightly) | Run on every save: blocks agent iteration |

## Default gate contents by tier

Adapt names to your stack; one tool per bug class within each tier.

### Check (~seconds)

- Formatter + linter (strict)
- Type checker
- Secret scan (non-empty ruleset)
- Meta-gates: traceability, spec↔code sync, requirement↔scenario coverage
- File-size / doc-count hygiene (if project enforces)

### Verify-quick (~minutes)

- Unit + integration tests (focused or affected-first; full suite at CI boundary)
- Property tests on pure core laws
- Line/branch coverage floor on verified core
- Patch coverage floor on the lines a change adds or modifies (`diff-cover`, Codecov `patch` status); a project-wide threshold lets untested new code hide behind old coverage
- Quick formal or simulation path where routed (bounded model check, single-seed deterministic simulation testing (DST), TLC on small state space, re-verification of changed proof modules)
- Dependency/supply-chain advisory scans that block on advisories

### Verify-full (pre-merge / nightly)

- Mutation testing on verified core: diff-scoped at PR time, full run on a schedule
- Fuzzing with a persisted corpus; crash inputs committed as regression cases
- Multi-seed deterministic simulation / chaos replay
- Sanitizer runs: ASan + UBSan on native or `unsafe` code, Miri on `unsafe` Rust, TSan / Loom on concurrent modules
- Full integration + E2E where not run in verify-quick
- DAST against an ephemeral or staging deployment (passive baseline pre-merge; active full or API scan nightly)
- Clean proof rebuild + proof-hole audit + independent re-check where the toolchain has one

### Diff-scoped mutation testing

Mutating only the code a PR changes makes mutation testing a review-time check: surviving mutants on
changed lines become review findings. Per-tool flags for the change-scoped mode and for the break
threshold: Mutation testing table in `../../assess-verification/references/dynamic-testing-signals.md`.

Limits: a diff-scoped run misses code the change left less well tested elsewhere, and a test-only
change (such as deleted tests) produces no mutants at all. Keep the scheduled full run, and set a
break threshold: a mutation tool that cannot fail the build is a vacuous gate.

## Routing by bug-surface class

| Class | Check | Verify-quick | Verify-full |
|-------|-------|--------------|-------------|
| **A** (local invariant) | ✓ full | Unit + lint | Usually skip formal/sim |
| **B** (arithmetic) | ✓ full | Property tests + checked ops + BDD | Mutation; bounded proof if tractable; deductive proof when the bound cannot cover the domain |
| **C** (protocol) | ✓ full + spec sync | TLC/DST single seed, BDD | Multi-seed DST, Loom, TSan |
| **D** (untrusted input) | ✓ full | Unit + property on valid grammar; authorization tests (HTTP/API) | Fuzz + sanitizers; DAST for deployed HTTP/API surfaces; no-runtime-error proof at Critical risk |
| **E** (probabilistic) | ✓ full | Contract/schema gates + offline eval subset with threshold | Full eval suite against baseline; shadow/canary eval jobs (operational lane) |

## Routing by risk class

Cross-check bug-surface with product risk:

| Risk | Check | Verify-quick | Verify-full | Human gate |
|------|-------|--------------|-------------|------------|
| Low | CI Check | CI verify-quick | Nightly optional | None |
| Medium | Hook + CI Check | CI verify-quick | Pre-merge sample | Agent review |
| High | Hook + CI Check | CI verify-quick | Required verify-full + signed attestation | Ship review |
| Critical | Hook + CI Check | CI verify-quick | Required verify-full + signed attestation + formal evidence where the class routes to it (B, C, D; not A or E) | Domain expert |

Risk class decides review depth and whether verify-full is a required check; bug-surface class
decides what verify-full contains (Class A: mutation on the core and full integration, no formal or
simulation tools).

## Qualification experiments

A gate that was never shown to fail is unqualified, whatever it enforces. Plan one scoped experiment per `unqualified`, `partially qualified` or `stale` row of the report's Verification Effectiveness and Assurance table (statuses and rules: `../../assess-verification/references/verification-effectiveness.md`), in the cheapest tier that can falsify the claim. Three kinds of row take none. A `partially qualified` row whose Gap starts with `to confirm:` cites no debt ID and is treated like a `not inspectable` row (below). A judge-path, agent-loop or automated-promotion row gets a control (`gate-design-patterns-integrity.md`), written with its debt ID on the strategy's Protected evidence paths or Loop budgets and escalation line. A row whose Gap is Stale expectation gets a review: a person checks the expectation against the requirement as it reads now and corrects it, since a run on the old expectation passes and qualifies nothing; the experiment of its suite follows the correction.

| Experiment | Qualifies | Tier | Evidence to retain | Requalify when |
|------------|-----------|------|--------------------|----------------|
| Fail on empty, plus an execution manifest (expected against examined counts, skips with reasons) | Execution completeness | Check | The manifest of each run | The declared scope changes |
| Rule test or known-bad fixture with a paired clean control | Fault detection of a rule, policy or custom gate | Check | Rule that fired, clean result, commit | The rule, the tool version or its configuration changes |
| New or changed behavioral tests and bug reproductions run on the base revision, where they must fail on an assertion | Behavioral discrimination | Verify-quick | Test, base and candidate revision, failure reason | Each change; preservation tests are exempt |
| Targeted mutants on stated invariants, survivors triaged (equivalent or irrelevant ones recorded with a reason) | Fault detection of a test suite | Verify-full; diff-scoped at PR time | Survivor list with commit and configuration | Tests or assertions of the invariant are removed or weakened, or the mutation configuration or the tool changes |
| Reachability assertions on simulation, fuzz and chaos runs | Execution completeness of randomized checks | Verify-full | States reached per run | The model or the scenario set changes |
| Reviewer probe set: seeded defects, clean controls, review-scope record (`review-gate-design.md`) | Reviewer qualification | Verify-full, scheduled | Results per defect class with the reviewer configuration | Model, instructions or tools change: back to advisory until it passes |

Depth follows risk class: targeted faults on each critical invariant at Critical and High, one Check-tier experiment at Medium, none at Low or, for Class A, beyond what class and risk route to. Never set a universal mutation score or kill-rate target. A `not inspectable` row gets an action that makes the evidence readable (access, log retention, or the result printed in the job log), not an experiment.
Run each experiment as an **isolated qualification job**: its own job on fixtures or a scratch copy, a read-only token, no deploy credentials, the result printed in the job log (rule or invariant, verdict, commit, counts) and uploaded with its commit, its definition and fixtures on protected paths. Wire each requalification trigger as a CI path filter on the files a material change would touch. A filter that fires on a change that is not material (an added test) makes nothing stale: the last qualifying result stands. After a material change keep that result: until the re-run passes, the check is stale, not qualified.

## Anti-patterns

| Anti-pattern | Fix |
|--------------|-----|
| Full suite only at verify-full | Move fmt/lint/types to Check at T1 |
| verify-full on every save | Split tiers; route heavy tools per the bug-surface table above |
| Check tier skips meta-gates | Add traceability and vacuity probes (see `gate-design-patterns.md`) |
| Same tier for all components | Per-component verify-full only where class or risk demands |
| Mutation testing only as a nightly whole-repo run | Add a diff-scoped run at PR time; keep the full run on a schedule |
| Proof run once, never again | Make the verifier a required check; re-verify changed modules in verify-quick |
| Proof passes or times out between runs | Bound solver resources, not wall-clock time (Dafny `--resource-limit`); re-run with several solver seeds and fail on unstable outcomes |

## Strategy deliverables

For each target component, specify:

1. **Check commands** — exact scripts/hooks (pre-commit, post-write)
2. **Verify-quick commands** — CI job or local alias
3. **Verify-full commands** — required check vs nightly
4. **Skip justification** — explicit opt-out when class A and risk Low (auditable, not silent)
5. **Qualification experiments** — one row per experiment, with its debt ID: scope, experiment, tier, evidence to retain, requalification trigger
