# AI Smells Taxonomy

AI smells are surface patterns in model-generated output suggesting content was produced for plausibility rather than understanding. They indicate **comprehension debt** — a gap between what code does and what anyone believes it does.

## The 11 AI Smells

| # | Smell | Definition | Severity | Key Indicator |
|---|-------|-----------|----------|---------------|
| 1 | **Plausible Fabrication** | Invented APIs, functions, or config options that follow real naming conventions but don't exist | High | Imports/calls referencing non-existent modules or endpoints |
| 2 | **Cargo-Cult Patterns** | Design patterns applied because they appear in similar codebases, not because the problem requires them | Medium | Single-implementation interfaces, unnecessary factories, deprecated APIs or pre-modern idioms where a current form exists |
| 3 | **Architecture Astronaut** | Excessive abstraction disconnected from problem complexity | Medium-High | More abstraction layers than implementations; vocabulary inflation |
| 4 | **Shallow Error Handling** | Error handling that suppresses, masks, or defers failures rather than surfacing them | High | Empty catch blocks, log-and-swallow, context stripping, silent success masking (return []/null on failure), failing open on an authorization or payment path, missing boundary validation |
| 5 | **Tests Mirroring Implementation** | Tests verifying what code does rather than what it should do | Medium | Mock-ordering assertions, tautological tests, implementation duplication, asserts on mock call counts but never on results, expected values copied from the code's own output (fault-enforcing tests), rising mock density in test changes |
| 6 | **Symmetry Without Substance** | Parallel structures that appear organized but don't illustrate meaningful differences | Low-Medium | Copy-paste handlers, boilerplate differing only in names |
| 7 | **Local Reasoning Violations** | Code requiring understanding of distant files or global state | Medium-High | Import sprawl (>5 modules), hidden singleton access, magic values |
| 8 | **Implicit Drift** | Unpinned references that silently resolve to different versions over time | Medium-High | `latest` tags, floating version ranges, model aliases, unpinned agent tool servers (MCP), mutable external references |
| 9 | **Happy-Path-Only Coverage** | Tests and code exercise only the success scenario; error paths, edge cases, and boundaries are untested or unhandled | Medium-High | Tests assert on valid input only; no error-branch/exception tests; no empty/boundary/timeout cases; error branches with no covering test |
| 10 | **Vacuous Tests** | Tests that execute code but verify nothing falsifiable — they pass regardless of behavior | Medium-High | No assertion at all; assertion only that code does `not throw`; assertions only on stubbed/mock return values; snapshot tests auto-updated without review; values printed where an assertion belongs; property tests starved of inputs |
| 11 | **Vacuous Formal Specs** | Formal specs, invariants, or verification configs that constrain nothing — green gate, zero assurance | High | TLA+ invariant always true; empty scanner ruleset; `(verified=…)` marker with no linked proof; hand-written spec diverged from code with no sync gate; proof closed by an escape hatch (`sorry`, `Admitted`, `assume`, `{:axiom}`) outside a reviewed allowlist; bounded proof over a concrete or over-constrained input |

## The Pinning Principle

AI008 (Implicit Drift) is grounded in the observation that AI-generated code almost never pins references. Models default to `latest`, omit version suffixes on model IDs, and use floating semver ranges because training data shows both patterns equally. The harm: code works on the day it's generated but silently breaks when the reference resolves differently — with no traceable change in the repository.

A real pin has three parts:
1. **Immutable identifier** — SHA hashes, exact versions, snapshot model IDs, content-addressed references
2. **Deliberate update process** — Scheduled reviews, automated PRs (Dependabot/Renovate), evaluation suites
3. **Release-age cooldown** — the update process waits days before adopting a new release; security fixes are exempt

Pinning to a moving alias (a bare family name, an alias the vendor resolves to a dated snapshot, or
anything ending in `-latest`) is not pinning. Whether an undated ID moves is vendor-specific.

## Severity and CI Actions

| Level | Meaning | CI Action |
|-------|---------|-----------|
| **High** | Runtime failure, masked bugs, or blocked comprehension | Fail build / block merge |
| **Medium** | Increased maintenance cost, compounds over time | Warn in PR, track trend |
| **Low** | Cosmetic or minor; acceptable if isolated | Informational only |

Compound labels (Medium-High, Low-Medium) take the lower level's CI action.

AI011 default enforcement is **conditional**: block merge when formal specs or `(verified=…)` markers
exist on disk; warn when no formal artifacts are present (see `ci-integration.md`).

## Compound Risk

Individual smells compound when combined:
- Cargo-cult + shallow error handling = invisible failures in unnecessary abstractions
- Architecture astronaut + local reasoning violations = code nobody can navigate
- Plausible fabrication + tests mirroring implementation = tests pass against non-existent APIs
- Implicit drift + shallow error handling = system silently degrades when pinned reference changes behavior
- Implicit drift + plausible fabrication = generated code references a version that never existed
- Happy-path-only coverage + shallow error handling = error paths are both unhandled and untested — guaranteed production failures
- Happy-path-only coverage + tests mirroring implementation = a green suite that proves nothing about real-world robustness
- Vacuous tests + happy-path-only coverage = high reported coverage with near-zero defect-detection power
- Vacuous formal specs + traceability markers = `(verified=kani)` theater with no proof obligation
- Vacuous gates + agent autonomy = accelerated false confidence — wrong code ships at machine speed

This skill assesses gates, not files: use these combinations to decide which missing gate to add first.

## The Fail-Fast Principle

AI004 (Shallow Error Handling) extends beyond empty catch blocks to encompass **silent success masking** — the pattern of returning plausible-looking defaults on failure instead of surfacing the error. This includes:
- Returning empty arrays/lists when a data source errors
- Returning `null`/`undefined` that mimics "no data found"
- Substituting default values on parse failure without logging
- Catching exceptions at depth instead of validating at boundaries

The fail-fast principle requires: detect problems at the earliest point (system boundaries, startup, function entry), and surface them in a way that demands attention from the appropriate actor. AI-generated code almost never validates at startup or boundaries — it handles errors deep in call stacks where root cause is obscured.

## The Happy-Path Principle

AI009 (Happy-Path-Only Coverage) reflects a consistent agent bias: agents are strong happy-path
performers but under-handle error conditions. They generate working code for the well-scoped success
case, while the code that runs when assumptions break — invalid input, timeouts, unavailable
dependencies, empty/boundary values, unauthorized access — is thin or absent, and the tests rarely
exercise it. The danger is delayed: a suite with only happy-path tests passes every day until the
first real failure in production.

Detection signals: assertions only on valid inputs; no tests that expect a raised error/exception or
exercise an error branch; missing empty/boundary/null cases; error branches in source with no
covering test. The remedy is to name the happy path, then ask "what are all the ways this breaks?" —
turning each departure into an error to handle, an edge case to cover, or a documented failure mode.

## The Vacuity Principle

AI010 (Vacuous Tests) is distinct from AI005 and AI009 along one axis: **what the test verifies**, not
which paths it covers.
- **AI005 (Tests Mirroring Implementation)** — the test asserts, but on the *implementation's mechanics*
  (mock call order, internal calls) rather than observable behavior. It can fail, but only when the
  implementation is restructured.
- **AI009 (Happy-Path-Only Coverage)** — the test asserts on real behavior, but only for the *success
  path*; error and boundary paths are unexercised.
- **AI010 (Vacuous Tests)** — the test exercises code but makes *no falsifiable assertion about its
  output* — no assertion, only `not throws`, or assertions solely against stubbed return values. It
  passes regardless of what the code does, so it can never fail.

The diagnostic question: *"Can this test ever go red if the code under test is wrong?"* If no, it is
vacuous. Mutation testing is the strongest signal — a vacuous test kills no mutants. Line coverage is
the trap: vacuous tests inflate coverage while contributing zero defect-detection power, which is why
AI010 is rated Medium-High rather than Low despite looking harmless.

## The Vacuous-Spec Principle

AI011 (Vacuous Formal Specs) is distinct from AI010: the **verification artifact** is present but
load-bearing properties are missing or unconstrained.
- **AI010** — tests run but assert nothing falsifiable.
- **AI011** — specs, invariants, or gate configs exist but a deliberate mutation or vacuity probe
  still passes (TLC green on flipped guard, secret scan with zero rules, coverage scoped away from core).

Diagnostic question: *"If I introduce a known violation of the stated property, does the gate fail?"*
If no, the spec or gate is vacuous. **Anti-vacuity mutations** (required violating edits per
invariant) are the authoritative fix — stronger than reviewing spec prose by hand.

## Rule ID Registry

| ID | Smell | SARIF Level |
|----|-------|-------------|
| AI001 | Plausible Fabrication | error |
| AI002 | Cargo-Cult Patterns | warning |
| AI003 | Architecture Astronaut | warning |
| AI004 | Shallow Error Handling | error |
| AI005 | Tests Mirroring Implementation | warning |
| AI006 | Symmetry Without Substance | note |
| AI007 | Local Reasoning Violations | warning |
| AI008 | Implicit Drift | warning |
| AI009 | Happy-Path-Only Coverage | warning |
| AI010 | Vacuous Tests | warning |
| AI011 | Vacuous Formal Specs | error if formal artifacts on disk; else warning |
