# Detection Patterns (Gates II)

Continues `detection-patterns.md`. Smell categories AI005–AI010, minimum viable gate set; load
`detection-patterns-gates-formal.md` for AI011, `detection-patterns-agent-tests.md` for tests agents
write, and `detection-patterns-gates-supply-chain.md` for cooldown, action and agent-tool pinning.

## AI005: Tests Mirroring Implementation

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Mutation testing | `stryker`, `mutmut`, `cargo-mutants` | Tests whose assertions do not depend on observable output |
| Coverage quality metrics | Mutation score vs line coverage | High coverage but low mutation kill rate |
| Test naming conventions | Custom lint rules | Tests describing "how" instead of "what" |
| Expectation provenance, fail-to-pass proof | Requirement-tagged tests; CI run of a new-behavior or bug-fix test on the base commit, where it must fail | Fault-enforcing tests, which can still kill mutants (see `detection-patterns-agent-tests.md`) |
| Mock density per change | Per-PR delta on mock additions (a trend to watch, not a blocking gate) | Tests that verify stubs instead of real interactions |

## AI006: Symmetry Without Substance

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Duplication detection | `jscpd`, PMD `cpd`, SonarQube | Copy-paste code blocks |
| DRY metric enforcement | SonarQube duplication on new code, custom thresholds | Repeated structures that should be abstracted |

## AI007: Local Reasoning Violations

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Import boundary enforcement | `eslint-plugin-boundaries`, `dependency-cruiser` | Cross-module coupling |
| Complexity and size budgets | Linter rules (ESLint `complexity`, Ruff `C901`, golangci-lint `gocognit`), SonarQube | Functions doing too much |
| Global state linting | `no-restricted-globals`, custom rules | Singleton/global access patterns |
| Module fan-in/fan-out | `dependency-cruiser` metrics | Excessive coupling |
| Magic number linting | eslint `no-magic-numbers`, ruff `PLR2004` | Hard-coded numeric literals without named constants |
| Magic string detection | Custom semgrep, SonarQube string duplication | Repeated string literals across files |
| Config scatter detection | Custom grep/semgrep | Same value hard-coded in multiple locations |

Load `maintainability-gate-signals.md` for per-ecosystem boundary, budget, dead-code and suppression signals.

**Hard-coding principle:** Inline values are common in AI output. If a value appears in 3+ files, it should live in one config source. Check: domain knowledge (named constant), environment variance (config/env), existing config home (use consistently).

**Detection patterns:**
```bash
# Size the exposure when no gate exists (this skill assesses gates, not files): cite the counts per file (ten files with most, each list under its `--` line), never paste matches; `src/` stands for the source root. The first and third commands read `*.ts` and `*.py` files only: for another language record those two counts as "not checked", never as zero
echo '-- numbers of two digits or more (*.ts and *.py files)'; grep -rnE '[^a-zA-Z_][0-9]{2,}' src/ --include='*.ts' --include='*.py' --exclude-dir=test --exclude-dir=tests --exclude-dir=__tests__ | cut -d: -f1 | grep -vE '(^|/)test_[^/]*$|[._](test|spec)\.[^/]*$' | sort | uniq -c | sort -rn | head -10
echo '-- well-known ports'; grep -rnE ':(3000|5432|6379|8080|8443|27017)' src/ | cut -d: -f1 | sort | uniq -c | sort -rn | head -10
echo '-- URLs (*.ts and *.py files)'; grep -rnE 'https?://[a-z]' src/ --include='*.ts' --include='*.py' --exclude-dir=test --exclude-dir=tests --exclude-dir=__tests__ | cut -d: -f1 | grep -vE '(^|/)test_[^/]*$|[._](test|spec)\.[^/]*$' | sort | uniq -c | sort -rn | head -10
echo '-- timeouts and retries'; grep -rnE 'timeout.*[0-9]{4,}|retry.*[0-9]' src/ | cut -d: -f1 | sort | uniq -c | sort -rn | head -10
```

## AI008: Implicit Drift

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Version range linting | Custom semgrep/grep, `npm-package-json-lint` | Floating semver ranges beyond patch |
| Docker tag linting | `hadolint`, custom Dockerfile lint | `FROM image:latest` or untagged bases |
| Lockfile enforcement | `npm ci`, `pip install --require-hashes` | Missing or outdated lockfiles |
| Model ID pinning | Custom grep/semgrep | Moving model aliases (`-latest`, or an undated ID where the vendor publishes dated snapshots) |
| Infrastructure pin checks | `tflint`, custom Terraform rules | Unpinned provider/module versions |
| GitHub Action pinning | `zizmor` (`unpinned-uses`), `pinact`, `pin-github-action` (`actionlint` checks syntax, not pins); a committed workflow lockfile (`.github/workflows/actions.lock`) locks tag references in the workflows it lists | Actions referenced by tag with neither a SHA nor a workflow lockfile entry |
| Renovate/Dependabot presence | Config file check | No automated update mechanism for pinned versions |
| Release-age cooldown, agent tool pinning | Updater cooldown settings; exact versions in `.mcp.json` (`detection-patterns-gates-supply-chain.md`) | Hours-old releases adopted unreviewed; MCP servers fetched unpinned at session start |

**Pinning principle:** A real pin resolves to the same bytes over time. Check the pin, an update mechanism (Dependabot, Renovate, scheduled CI) AND a release-age cooldown on that update path.

**Detection patterns:** the two `git ls-files` commands read the Dockerfiles and requirements files git lists (tracked files, and untracked ones that are not ignored). Where git prints `fatal: not a git repository`, they read no file: record both checks as "not checked", never as "none found".
```bash
git ls-files -z -co --exclude-standard | LC_ALL=C tr '\0' '\n' | grep -E '(^|/)Dockerfile[^/]*$' | grep -vE '(^|/)(node_modules|vendor|\.claude/worktrees)/' | tr '\n' '\0' | xargs -0 -r grep -Hn 'FROM.*:latest\|FROM [^:]*$' --
grep -n '"\^[0-9]\|"~[0-9]\|"\*"\|">=\|">[0-9]' package.json
git ls-files -z -co --exclude-standard | LC_ALL=C tr '\0' '\n' | grep -E '(^|/)requirements[^/]*\.txt$' | grep -vE '(^|/)(node_modules|vendor|\.claude/worktrees)/' | tr '\n' '\0' | xargs -0 -r grep -HnvE '==|@|^[[:space:]]*#|^[[:space:]]*-|^[[:space:]]*$' --
grep -rn 'uses:.*@v[0-9]\|uses:.*@main\|uses:.*@master' .github/; ls .github/workflows/actions.lock 2>/dev/null
# model ids to triage by vendor: OpenAI undated ids alias dated snapshots; Claude ids before the 4.6
# generation need a date (-YYYYMMDD, @YYYYMMDD on Vertex, -YYYYMMDD-v1:0 on Bedrock), later dateless ids
# are pinned snapshots; Gemini stable names have no dated form (a retired name can be rerouted); -latest moves
grep -rnoiE '(gpt-|claude-|gemini-)[a-z0-9.@-]+' src/ | grep -vE -- '[-@][0-9]{8}(-v[0-9]+)?$|-[0-9]{4}-[0-9]{2}-[0-9]{2}$|-[0-9]{3,4}$'
```

## AI009: Happy-Path-Only Coverage

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Branch coverage (not just line) | `coverage.py --branch`, `c8`, JaCoCo branch | Error branches with no covering test |
| Patch (changed-line) coverage | `diff-cover --fail-under`, Codecov `patch` status | Added lines no test executes (typically the new error branches) while the project total stays green |
| Mutation testing | `stryker`, `mutmut`, `cargo-mutants` | Error/edge logic that no test pins down |
| Error-path test presence | Custom lint / review heuristic; diff-coverage report filtered to added `raise`/`throw`/`except`/`catch` lines | Test files with no error-path assertion (`assertRaises`/`expect().toThrow`/`pytest.raises`, JUnit `assertThrows`, a Go test that fails when `err == nil`); new error handling that no test reaches |
| Boundary/property tests | `hypothesis`, `fast-check` | Untested empty/null/boundary inputs |
| Case-design evidence | Parametrized or table-driven tests (`pytest.mark.parametrize`, `test.each`, `@ParameterizedTest`, `rstest`) | Modules with one example per function and no boundary, rule or invalid-transition rows |
| Fault injection in tests | Toxiproxy, fail points (`failpoint`, `gofail`, `fail-rs`), Polly chaos strategies, Chaos Monkey for Spring Boot | Timeout, connection-reset and dependency-failure paths that no test makes happen |

**Happy-path principle:** Agents reliably handle the success case and under-handle failure. Branch
coverage and mutation testing surface the gap; treat an error branch with no test as a real finding,
not a style nit. The fix is to enumerate departures from the happy path (invalid input, timeout,
unavailable dependency, empty/boundary, unauthorized) and cover each.

**Case-selection checklist** — give it to the test-writing agent and review its tests against it:
one case per equivalence partition (valid and invalid); each partition boundary; every combination
in a business-rule decision table; each legal state transition plus one illegal one per state; all
pairs of parameter values when the full product is too large (techniques and tools:
`../../design-strategy/references/test-design-techniques.md`).

**Detection patterns:**
```bash
# test files with no error-path assertion (Python, JS/TS, Ruby; Java, Kotlin, Go and other languages: `detection-patterns-agent-tests.md`; wherever the tests live; first 20, then the total)
git ls-files -z -co --exclude-standard | LC_ALL=C tr '\0' '\n' | grep -E '(^|/)(test_[^/]*\.py|[^/]*_test\.py|[^/]*_spec\.rb|[^/]*\.(test|spec)\.[cm]?[jt]sx?)$|(^|/)__tests__/.*\.[cm]?[jt]sx?$' | grep -vE '(^|/)(node_modules|vendor|\.claude/worktrees)/' | tr '\n' '\0' | xargs -0 -r grep -HcE 'assertRaises|pytest\.raises|toThrow|rejects|expect.*[Ee]rror|should.*raise' -- 2>/dev/null | awk '/:0$/ && ++n <= 20 { sub(/:0$/, ""); print } END {print n + 0 " files in total, of " NR " read"}'
# source error branches per file, test files left out, to cross-check against the coverage report (ten files with most; `src/` stands for the source root; the pattern holds the forms of Python, JS/TS, Java, Kotlin and C#: for Go, Rust and other languages the count is "not checked")
grep -rnE 'raise |throw |return null|return \[\]|except|catch' src/ --exclude-dir=test --exclude-dir=tests --exclude-dir=__tests__ | cut -d: -f1 | grep -vE '(^|/)test_[^/]*$|[._](test|spec)\.[^/]*$|((^|/)(Test|IT)[^/]*|Tests?|TestCase|IT|ITCase)\.(java|kt)$' | sort | uniq -c | sort -rn | head -10
# added error-handling lines on a feature branch, to cross-check against the diff-coverage report (first 40, then the total; the total is 0 on the default branch, when the base branch is not known, and in a shallow clone that lacks the merge base: there it is "not checked")
git diff "$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || echo origin/main)"... -U0 2>/dev/null | grep -E '^\+.*\b(raise|throw|except|catch)\b' | grep -v '^+++ ' | awk 'NR<=40; END {print NR " lines in total"}'
```

## AI010: Vacuous Tests

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Assertion-presence lint | `eslint-plugin-jest` or `@vitest/eslint-plugin` (`expect-expect`); custom AST or Semgrep rule for other runners (no stock Python lint rule covers this) | Test bodies with no assertion call |
| Mutation testing | `stryker`, `mutmut`, `cargo-mutants` | Tests that kill no mutants — pass regardless of behavior |
| Mock-return assertion detection | Custom AST/semgrep | Assertions made only against stubbed/mock return values |
| Snapshot hygiene | Review gate, `--ci` snapshot mode | Auto-updated snapshots committed without review |
| Agent-test checks | Property-test budget, red-before-green evidence, healed-test review, skip/focus accounting, assertion-to-print ratio (`detection-patterns-agent-tests.md`) | Tests that pass because they were never seen failing, were healed or skipped, or run on almost no inputs |

**Vacuity principle:** the diagnostic is "can this test go red if the code is wrong?" Line coverage is
the trap — vacuous tests inflate coverage while detecting no defects. Mutation testing is the
authoritative gate; assertion-presence lint is the cheap pre-commit approximation. Distinct from AI005
(asserts on the wrong thing — implementation mechanics) and AI009 (asserts correctly but only on the
success path).

**Detection patterns:**
```bash
# JS/TS test files with no assertion call (first 20, then the total; Java, Kotlin, Go and other languages: `detection-patterns-agent-tests.md`)
git ls-files -z -co --exclude-standard | LC_ALL=C tr '\0' '\n' | grep -E '\.(test|spec)\.[cm]?[jt]sx?$|(^|/)__tests__/.*\.[cm]?[jt]sx?$' | grep -vE '(^|/)(node_modules|vendor|\.claude/worktrees)/' | tr '\n' '\0' | xargs -0 -r grep -HcE 'expect\(|assert|should\b' -- 2>/dev/null | awk '/:0$/ && ++n <= 20 { sub(/:0$/, ""); print } END {print n + 0 " files in total, of " NR " read"}'
# Python test files with no assert statement (first 20, then the total)
git ls-files -z -co --exclude-standard | LC_ALL=C tr '\0' '\n' | grep -E '(^|/)(test_[^/]*|[^/]*_test)\.py$' | grep -vE '(^|/)(node_modules|vendor|\.claude/worktrees)/' | tr '\n' '\0' | xargs -0 -r grep -HcE 'assert |assertRaises|assertEqual|pytest\.raises' -- 2>/dev/null | awk '/:0$/ && ++n <= 20 { sub(/:0$/, ""); print } END {print n + 0 " files in total, of " NR " read"}'
```

Load `detection-patterns-gates-formal.md` for AI011 (vacuous formal specs).

## Minimum Viable Gate Set

For teams starting from zero, recommend in priority order:
1. Type checking (catches AI001)
2. Empty catch lint rules + silent success masking (catches AI004)
3. Mutation testing with a break threshold (catches AI005, AI009, AI010)
4. Duplication detection (catches AI006)
5. Import boundary enforcement + magic value linting (catches AI007)
6. Dead code detection (catches AI002, AI003)
7. Lockfile enforcement + Docker tag linting + release-age cooldown (catches AI008)
8. Branch coverage + changed-line coverage floor + error-path test requirement (catches AI009)
9. Assertion-presence lint (cheap pre-commit approximation for AI010)
10. Anti-vacuity probes + presence⇒mandatory meta-gates (catches AI011 — see `detection-patterns-gates-formal.md`)
11. SAST with security rules + secret scanning, blocking (security gates — see `detection-patterns-gates-supply-chain.md`)
