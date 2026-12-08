# Scoring Rubric

## Category weights

| Category | Weight | Rationale |
|----------|--------|-----------|
| Structure and modularity | 0.10 | Agents need clear boundaries to scope changes |
| Documentation | 0.06 | Context for understanding intent |
| Testable boundaries | 0.13 | Tests are the primary verification mechanism |
| CI reliability | 0.10 | Unreliable CI blocks autonomous iteration |
| Typing strength | 0.07 | Types prevent entire bug classes cheaply |
| Deterministic environment and deployment | 0.07 | Agents need reproducible environments and codified deployment |
| Architecture decisions | 0.04 | Helps agents understand constraints |
| Machine-readable intent | 0.10 | Enables automated verification of correctness |
| Progressive context disclosure | 0.04 | Agents discover context through layered docs |
| Hidden state and magic | 0.04 | Implicit state causes agent failures |
| Repository-scale reasoning | 0.04 | Consistent naming enables retrieval and reasoning |
| Failure mode legibility | 0.04 | Legible errors enable agent self-correction |
| Feedforward surfaces | 0.09 | Prevents errors proactively; reduces agent iteration count |
| Compound engineering readiness | 0.04 | Enables knowledge accumulation across sessions |
| Context engineering friendliness | 0.04 | Codebase structure supports effective context management |

## Scoring tiers

### 0-25: Absent or minimal

- No evidence of the category, or only trivial/accidental presence
- Example (testing): No test files, or only a single placeholder test

### 26-50: Basic, inconsistent

- Some evidence exists but coverage is patchy or inconsistent
- Example (testing): Some test files exist but cover <30% of modules, no CI integration

### 51-75: Good, mostly consistent

- Systematic effort is visible with minor gaps
- Example (testing): Most modules have tests, CI runs them, but coverage is uneven

### 76-100: Excellent, systematic

- Comprehensive, consistent, enforced by tooling or policy
- Example (testing): High coverage backed by mutation testing on critical modules, property tests for key invariants, required CI checks

## Signals that cannot be scored

A signal marked "not inspectable" (its evidence lives outside the repository) or "N/A" (it does not
apply to this codebase) is left out of the band decision: decide the band from the signals that
could be inspected and list the others in the Notes cell. Never count such a signal as present or
as absent.

## Monorepos

A repository that holds two or more units is a monorepo. A unit is a directory with its own
manifest that holds source code of the product: a workspace member, an entry of `apps/*`,
`services/*` or `packages/*`, the root itself when it holds such code. Libraries count, with or
without a build step. Leave out examples, documentation sites, generated or vendored packages,
test-only packages and packages that hold only shared configuration. Name the units counted and
what was left out, or the globs that list them, in the Structure and modularity Notes cell.

Check per unit the signals that live in a unit: Tests exist, Type checker configured, Strict
mode, Env template, Dependencies pinned, Setup script (`category-definitions.md`). A root
configuration that covers a unit counts for it, and so do tests kept outside it (a sibling test
project, a root `tests/` tree). A unit a signal does not apply to is left out of its count (Env
template in a library that reads no environment variable, Type checker configured in a compiled
language such as Go, Rust, Java or C#, Strict mode in Go or Rust); for a Java or C# unit read
Null safety in place of Strict mode. Check every other signal once. Write the count and the units
that fail in the Notes cell ("Tests exist: 11/12 units, not `apps/legacy-admin`"); the signal
counts in proportion to that share. A unit that fails Tests exist or one of the two typing
signals does not set the repo-wide level: name it under Blockers as a surface that sits below it
(`autonomy-levels.md`). The Missing basics rule there fires only when no unit's tests run in CI
before merge. When only some units' tests run there, name the others under Blockers in the same
way.

When the codebase assessed is itself a unit of a larger repository (its root is below the
repository root), configuration above that root which covers it counts in the same way: read it
there (for example CI workflows, the workspace lockfile, a base type configuration, pre-commit
hooks, `CODEOWNERS`, pull request and issue templates, instruction files). So do its tests kept
outside that root (a sibling test project, a root `tests/` tree). Name in the Notes cells each
path read outside that root, written relative to it (it begins with `../`).

## Score calculation

```
overall_score = sum(category_score[i] * weight[i]) for i in categories
```

Round to the nearest integer; a half rounds up (55.5 gives 56). Range: 0-100.
