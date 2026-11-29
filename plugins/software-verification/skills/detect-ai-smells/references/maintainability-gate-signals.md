# Maintainability Gate Signals

What to look for in a repository to decide that a maintainability gate exists and binds. Supports
AI001–AI003, AI006 and AI007. Load `ci-integration.md` for the ratchet pattern that adopts these
gates on existing code.

## Module boundary rules (AI003, AI007)

| Ecosystem | Tool | Signal in repo |
|-----------|------|----------------|
| JS/TS | dependency-cruiser | `.dependency-cruiser.js` (or `.cjs`, `.mjs`, `.json`) with `forbidden` rules |
| JS/TS | eslint-plugin-boundaries | `boundaries/elements` in ESLint settings |
| JS/TS (Nx) | Nx module boundaries | `@nx/enforce-module-boundaries` with `depConstraints`; project `tags` |
| Python | Import Linter | `.importlinter` or `[tool.importlinter]` in `pyproject.toml`; `lint-imports` in CI |
| Python | Tach | `tach.toml`; `tach check` in CI |
| Java/Kotlin | ArchUnit | `com.tngtech.archunit` dependency |
| Kotlin | Konsist | `com.lemonappdev:konsist` test dependency |
| .NET | ArchUnitNET | `TngTech.ArchUnitNET` package reference |
| Go | go-arch-lint | `.go-arch-lint.yml`; `go-arch-lint check` in CI |

madge, pydeps, deptry and cargo-deny report cycles, graphs, unused packages or licences. Count them
as boundary enforcement only when a rule fails the build on a forbidden edge. A rule that matches no
files passes vacuously: require a known-violating fixture or fail-on-empty-match.

## Complexity and size budgets (AI002, AI007)

Budgets are rules in linters most repositories already run. Check that the rule is enabled at error
level with an explicit threshold.

| Ecosystem | Rules to look for |
|-----------|-------------------|
| JS/TS (ESLint) | `complexity`, `max-depth`, `max-lines-per-function`, `max-params` |
| JS/TS (Biome) | `noExcessiveCognitiveComplexity` (not in the recommended set) |
| Python (Ruff) | `C901` with `lint.mccabe.max-complexity`; `PLR0912`, `PLR0913`, `PLR0915` |
| Go (golangci-lint) | `gocyclo`, `gocognit`, `cyclop`, `funlen`, `nestif` |
| Rust (clippy) | `too_many_lines`, `too_many_arguments`; `cognitive_complexity` is opt-in and not a measurement |
| Any | `lizard -C <limit>` in CI (non-zero exit on warnings) |

## Dead code, duplication and unused dependencies (AI001–AI003, AI006)

| Ecosystem | Unused code | Unused or undeclared dependencies |
|-----------|-------------|-----------------------------------|
| JS/TS | Knip | Knip |
| Python | vulture | deptry |
| Go | `deadcode`; `unused` in golangci-lint | `go mod tidy -diff` (Go 1.23+) |
| Rust | `dead_code` lint with warnings denied | cargo-machete |

Duplication: `.jscpd.json` with a `threshold`, or `--baseline` with `--fail-on-new-clones` in CI; PMD `cpd`.

## Suppression hygiene (all smells)

A gate an agent can silence inline is advisory. Look for the rules that police suppressions.

| Ecosystem | Unused suppression fails | Reason or rule ID required |
|-----------|--------------------------|----------------------------|
| JS/TS | ESLint `reportUnusedDisableDirectives` set to `error` (default is `warn`) | `@typescript-eslint/ban-ts-comment` |
| Python | Ruff `RUF100`; mypy `warn_unused_ignores`; pyright `reportUnnecessaryTypeIgnoreComment` | Ruff `PGH003` |
| Go | `nolintlint` with `allow-unused: false` | `nolintlint` `require-explanation`, `require-specific` |
| Rust | `#[expect(...)]` in place of `#[allow(...)]` | clippy `allow_attributes_without_reason` |

**Detection pattern** (count at HEAD and at its merge base with the default branch without checking anything out; the count should not rise, and on the default branch the two are equal):

```bash
p='eslint-disable|biome-ignore|@ts-ignore|@ts-expect-error|# *noqa|# type: ignore|# pylint: disable|//nolint|#!?\[allow\(|@(file:)?Suppress(Warnings)?\(|# *nosec|nosemgrep'
git grep -hIE "$p" HEAD -- . ':!*.md' | wc -l   # this branch: every tracked file except Markdown
base=$(git merge-base HEAD "$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || echo origin/main)" 2>/dev/null) \
  && git grep -hIE "$p" "$base" -- . ':!*.md' | wc -l   # its merge base, read from the object store (no output: default branch unknown)
```
