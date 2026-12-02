# CI Integration

What a well-configured pipeline looks like for AI smell detection, and how to assess gate placement and fitness function maturity.

## Pipeline Positioning

AI smell gates should be positioned after basic quality and before deployment:

```
pre-commit → CI fast (types, lint, pins, scanners) → tests → CI slow (mutation, duplication, anti-vacuity) → PR review → deploy
```

Smell-specific gates by pipeline stage:

| Stage | Gates | Smells caught |
|-------|-------|---------------|
| Agent loop | Post-write hooks (type check and lint on the changed file); completion hook running verify-quick | AI001, AI004 before the change leaves the session |
| Pre-commit | Empty catch lint, commit message lint, magic number lint, assertion-presence lint | AI004, AI007, AI010, git hygiene |
| CI - fast | Type check, dead code, import boundaries, version pin check, non-empty scanner rules, SAST with security rules, secret and dependency scanning | AI001, AI002, AI003, AI007, AI008, AI011 (scanner vacuity), security gates |
| CI - slow | Mutation testing (diff-scoped on PRs, full run on a schedule), branch coverage, changed-line coverage, duplication detection, silent success scan, anti-vacuity probes, spec↔code sync, traceability meta-gates | AI004, AI005, AI006, AI009, AI010, AI011 |
| PR review | PR template check, test-with-source requirement, Docker tag lint | Git hygiene, AI008 |

When formal specs (`*.tla`, invariants) or `(verified=…)` markers exist, run AI011 meta-gates in
CI - slow (or verify-quick) — not optional. Load `detection-patterns-gates-formal.md`.

## Enforcement Levels

| Level | Meaning | When appropriate |
|-------|---------|-----------------|
| **Blocking** | Fails build, prevents merge | High-severity smells (AI001, AI004, AI011 when formal specs or verified markers exist) |
| **Warning** | PR annotation, does not block | Medium-severity (AI002, AI003, AI005, AI007, AI008, AI009, AI010); AI011 when no formal artifacts on disk |
| **Informational** | Report only, trend tracked | Low-severity (AI006), new gates in trial period |

These are the minimum levels for a smell's gates: list a gate under Weak enforcement only when it
runs below its level. Threshold gates (mutation break threshold, patch-coverage floor, ratchets) block
by construction whatever the smell's severity: without a failing threshold they are report-only.

## Mutation Gate Enforcement

Mutation testing audits agent-written tests only when it can fail the build and fits a PR.

| Failure | Signal | Fix |
|---------|--------|-----|
| Report-only | No break threshold is set, or it is left at a default that never fails | Set a break threshold; ratchet per PR (score must not decrease) |
| Too slow for a PR | Full run only nightly; survivors surface after merge | Change-scoped run before merge; full run nightly on the verified core |
| Exit code masked | `cargo mutants` followed by `\|\| true`, or `continue-on-error: true` | Remove the mask; list accepted survivors explicitly |

A break threshold makes the gate able to fail; it is not a target score. Read a retained result by
its survivors: one on a stated invariant is a finding, one recorded as equivalent or irrelevant
with a reason is not.

Per-tool threshold keys, their defaults and the change-scoped flags are in the Mutation testing table of
`../../assess-verification/references/dynamic-testing-signals.md`: load it to check a mutation tool
that is present, or to name the keys when recommending one.

## Feedback Quality Criteria

A gate produces good feedback for agents when it provides:
- File path and line number
- Which rule was violated (rule ID)
- Why it matters (one-line explanation)
- How to fix (suggestion or link)
- Machine-readable format (SARIF, JUnit XML, JSON)

Assess each gate: does its output include all five? Missing elements reduce agent self-correction ability.

## Fitness Function Patterns

### Per-PR delta (recommended)

Compare smell-related metric on branch vs main. Fail if regression exceeds threshold.

Applicable metrics:
- Mutation score (should not decrease)
- Patch coverage: share of added or changed lines that tests execute (must meet a floor; `diff-cover --fail-under`, Codecov `patch` status); a global percentage hides untested additions
- Duplication percentage (should not increase)
- Dead code count (should not increase)
- Import depth maximum (should not increase)
- Unpinned reference count (should not increase)
- Silent success patterns (should not increase)
- Functions above the complexity limit (should not increase)
- Suppression directive count (should not increase)

### Ratchet (baseline, fail on new only)

Use when a rule is worth enforcing but the codebase already violates it. Record existing violations
in a committed baseline, fail only on new ones, and let the baseline shrink. Prefer this to a
threshold loosened until the build passes.

| Tool | Baseline signal | New-only switch |
|------|-----------------|-----------------|
| ESLint | `eslint-suppressions.json` | `--suppress-all` records, `--prune-suppressions` shrinks |
| golangci-lint | none (git diff) | `issues.new-from-merge-base`, `issues.new-from-rev` |
| Semgrep | none (git diff) | `--baseline-commit` |
| ArchUnit | violation store (`freeze.store.default.path`) | `FreezingArchRule` |
| dependency-cruiser | `.dependency-cruiser-known-violations.json` | `--ignore-known` |
| OSV-Scanner | none (base vs head) | `osv-scanner-reusable-pr.yml` |
| SonarQube | new-code definition (server-side) | Quality gate conditions on new code |
| detect-secrets | `.secrets.baseline` | Audit of the baseline file |

Assess: the baseline is committed; stale entries fail the run (ESLint reports unused suppressions);
the baseline cannot grow unreviewed. A diff that enlarges a baseline (`--suppress-all` re-run,
`freeze.refreeze=true`) weakens the gate: require human review. Track baseline size as a trend.

### Trend tracking (recommended for maturity)

Store metrics over time. Watch for:
- Gradual drift (small per-PR increases that compound)
- Sudden spikes (bulk AI-generated code merged)
- Plateau after gate introduction (gate is working)

### Gate effectiveness measurement

Track per gate:
- Whether it can fire at all: a planted violation must turn it red for the rule it breaks, and a clean case must stay green (anti-vacuity probe); keep the result with its commit
- How often it fires (too rare = misconfigured, too often = too strict)
- False positive rate (developers overriding/ignoring)
- Time-to-fix after gate fires (indicates feedback quality)

## Maturity Levels

| Level | Description | Indicators |
|-------|-------------|------------|
| 0 | No AI smell gates | No mutation testing, no import limits, basic lint only |
| 1 | Partial coverage | Gates for 1-6 of the 11 categories (e.g., empty catch rules only) |
| 2 | Broad coverage | Gates for 7 or more categories, mix of blocking and warning, pinning + fail-fast covered |
| 3 | Fitness function maturity | Level 2 plus trend tracking, per-PR deltas, ratchets on legacy violations, gate effectiveness measurement, automated update mechanisms for pins with a release-age cooldown |

Report the level on the Gate Coverage Summary line of the report.
