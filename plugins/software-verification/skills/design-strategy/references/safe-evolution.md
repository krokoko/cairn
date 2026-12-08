# Safe Evolution Strategy

How agents should make breaking or large-scale changes **safely** — incrementally and reversibly —
instead of the risky one-shot diff an agent reaches for by default. Three patterns:
**Parallel Change** for interface/shape changes, **Sweep** for applying one rule across many files,
and **Config as release** for configuration and generated data (`config-change-safety.md`).

## Parallel Change (expand → migrate → contract)

Agents asked to rename or reshape something tend to edit the definition and every caller in a single
diff — exactly the big-bang change that creates a breaking window and is hard to review or revert.
Parallel change separates the *shape change* from the *caller changes* into three independently
shippable, reversible phases:

| Phase | Action | Property |
|-------|--------|----------|
| Expand | Add the new form alongside the old; both coexist and produce identical results | Nothing breaks yet; old callers untouched |
| Migrate | Move callers from old to new, incrementally, at their own pace | Each migration is small and independently verifiable |
| Contract | Remove the old form once nothing depends on it | Drift eliminated; surface is clean again |

Use it for: public API/interface changes, renames touching many callers, schema/data migrations,
config-shape changes, and any change crossing teams, services, or versions you do not control.
The old form stays operational through the migration window, so callers see no breaking window.
A rollback does not undo data written in the new form or effects outside the system: while both
forms exist, check that the old form still reads what the new one wrote.

### Verifying each phase

"Both forms produce identical results" is a differential-oracle claim — check it, do not assume it:

| Phase | Check | Mechanism |
|-------|-------|-----------|
| Expand | New form agrees with old on real inputs | In-process experiment: run old (control) and new (candidate) side by side, return the old result, record mismatches — Scientist and its ports (Python, Java, .NET, TypeScript) |
| Migrate | Each migrated caller behaves the same | Differential or approval test per batch; for services, shadow traffic or replay (mesh mirroring, GoReplay, Keploy) with a response diff |
| Contract | Nothing still depends on the old form | Mismatch rate at zero over an agreed window; usage telemetry or a dead-code check on the old path |

Experiments are safe on read paths only: a candidate that writes runs its side effects twice.

## Sweep (one rule, many files, disciplined batches)

Apply a single rule uniformly across many files in disciplined batches, so the codebase moves from
old convention to new without drift or dangling exceptions. Three execution modes by precision:

| Mode | When | Caveat |
|------|------|--------|
| Regex search-and-replace | Trivial textual changes (headers, URLs) | Syntactically blind — never for structural edits |
| Codemod (AST-based) | Structural transforms: renames, API migrations | Precise and repeatable; preferred default |
| Agentic sweep | Edits needing judgment: legitimate exceptions, related docs, local context | Reasoning per file; must still be gated |

### Codemod tools by ecosystem

| Ecosystem | Tool | Signal in repo |
|-----------|------|----------------|
| Java/Kotlin | OpenRewrite | `rewrite.yml`; `activeRecipe` in the build file |
| JS/TS | jscodeshift, ast-grep | Transform scripts; `sgconfig.yml` |
| Python | LibCST, Ruff `--fix` | Codemod modules; Ruff fix rules in `pyproject.toml` |
| Go | `go fix` (Go 1.26 modernizers), `gofmt -r` | Built in |
| Rust | `cargo fix`, `cargo clippy --fix` | Built in |

Prefer a codemod to an agentic sweep whenever the rule is mechanical: the diff is reproducible and
the reviewer reads the rule once, not every file.

### Sweep safeguards (required)

1. Write the rule down explicitly before executing.
2. Sample 3-4 candidate sites manually first to validate the rule.
3. Execute in small, reviewable batches with checkpoints — not one giant diff.
4. Gate each batch on passing tests **and** a diff review.
5. Verify test coverage actually exercises the changed behavior (a green suite that never runs the
   swept paths proves nothing — see AI009 in `../../detect-ai-smells/references/ai-smells-taxonomy.md`
   and "Oracle strength" in `../../assess-verification/references/verification-taxonomy.md`).

## Migration lint gate (schema changes)

Parallel Change is a convention until a gate enforces it. Lint every migration in CI so a one-shot
rename, a blocking index build or a destructive drop fails before review.

| Stack | Gate | Repo signal | Catches |
|-------|------|-------------|---------|
| Postgres SQL migrations | Squawk | `.squawk.toml`, `squawk` CI step or `squawk-action` | Non-concurrent index builds, `NOT NULL` adds, column renames and type changes that lock or break readers |
| Rails (PostgreSQL, MySQL, MariaDB) | strong_migrations | `strong_migrations` gem, `config/initializers/strong_migrations.rb` | Unsafe operations blocked at migrate time, with the safe expand/contract recipe |
| Multi-database versioned migrations | Atlas `migrate lint` (Atlas Pro only since v0.38) | `atlas.hcl`, `atlas migrate lint` step | Destructive changes, breaking schema changes, table locks and rewrites |

Count `safety_assured` blocks, `atlas:nolint` directives, `squawk-ignore` and `squawk-ignore-file`
comments, and excluded rules as overrides: report them like bypassed gates.

## Configuration and generated data (treat as a release)

Configuration, feature flags, policy or rule data and machine-generated files reach every instance
at once and often skip the pull-request pipeline. Route them through the same staged gates as code:
schema validation before publish, staged waves with bake time, a pre-wave rollback snapshot and a
kill switch. Load `config-change-safety.md` for the checks and detection signals.

## Why this matters for autonomy

Big-bang agent edits are the dangerous failure mode: a single huge diff is hard to review, hard to
revert, and turns one wrong assumption into a repo-wide regression. Staged evolution keeps every step
small, independently verifiable, and reversible — which is what lets the verification pipeline (not a
human reading a massive diff) remain the authoritative gate.
