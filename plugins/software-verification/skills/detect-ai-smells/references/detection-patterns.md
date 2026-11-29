# Detection Patterns

What tools and gate configurations catch each AI smell. Load `detection-patterns-gates.md` for AI005–AI010 and the minimum viable gate set, `detection-patterns-gates-formal.md` for AI011, and `detection-patterns-gates-supply-chain.md` for new-dependency, pinning and security gates.

## AI001: Plausible Fabrication

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Unused and undeclared dependency detection | `knip`, `deptry`, `go mod tidy -diff`, `cargo-machete` | Imported packages that don't exist, aren't declared or aren't used |
| Type checking | `tsc --noEmit`, `mypy`, `pyright` | Calls to non-existent functions/methods |
| Schema validation | OpenAPI linting (Spectral, Redocly CLI), protobuf compilation (`buf build`) | API calls to undefined endpoints |
| Lockfile integrity | `npm ci`, `pip install --require-hashes` | References to non-existent package versions |
| Dependency twin testing | Vendor emulators and sandboxes, recorded stubs (WireMock), agent-built clones with fidelity tests | Fabricated API behavior that mocks wouldn't catch |
| Contract tests | Pact, Stubborn Contract (formerly Spring Cloud Contract) | Schema drift between services |
| Real dependencies in tests | Testcontainers (database, broker or cache in a container) | Fabricated SQL, queue or cache behaviour that a mock or in-memory fake accepts |
| New-dependency review and malicious-package check | `actions/dependency-review-action`, Socket Firewall or Safe Chain at install (`detection-patterns-gates-supply-chain.md`) | Hallucinated package names an attacker has registered |

**Note:** Interface mocks do NOT catch fabrication — the agent writes both code and mocks. Only external verification (twins, contracts against real schemas, real dependencies in containers) breaks this loop.

## AI002: Cargo-Cult Patterns

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Dead code detection | `knip`, `ts-prune`, `vulture`, `deadcode` (Go) | Unused interfaces, factories, abstractions |
| Architecture enforcement | `dependency-cruiser`, `import-linter` | Unnecessary indirection layers |
| Complexity metrics | Linter complexity rules, SonarQube | Over-engineered modules relative to function |
| Outdated-idiom lint | `go fix -diff` or golangci-lint `modernize` (Go), Ruff `UP` rules, `@typescript-eslint/no-deprecated`, `javac -Xlint:deprecation -Werror` | Deprecated APIs and pre-modern idioms reproduced from training data |

## AI003: Architecture Astronaut

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| File/module size limits | Custom CI script, `tokei` thresholds | Feature spanning too many files |
| Import depth limits | `eslint-plugin-boundaries`, `import-linter` | Excessive layering |
| Dead code detection | `knip`, `ts-prune` | Abstraction layers with no consumers |
| Vocabulary linting | Custom semgrep/grep rules | "Platform"/"engine" in small-scope repos |

## AI004: Shallow Error Handling

| Gate type | Tools | What it catches |
|-----------|-------|-----------------|
| Empty catch lint rules | eslint `no-empty`, ruff `E722`/`S110`/`S112`, `errcheck` (Go) | Empty or trivial catch blocks |
| Custom semgrep rules | semgrep `try {...} catch ($E) {}` | Log-and-swallow, context stripping |
| Error propagation enforcement | `@typescript-eslint/switch-exhaustiveness-check` (TS), `exhaustive` (Go), rustc `unused_must_use` with clippy `wildcard_enum_match_arm` (Rust) | Unhandled error variants |
| Silent success masking | Custom semgrep on catch returning `[]`, `null`, `{}` | Plausible defaults instead of surfacing failure |
| Startup validation enforcement | Custom CI script on `main`/`index` | Config validated lazily instead of at startup |
| Default substitution on failure | Custom semgrep on catch assigning defaults | Parse/fetch failures masked without logging |
| Boundary validation absence | Architecture rules, custom semgrep | Missing input validation at public API entry points |
| Blind exception handling | ruff `BLE001`; SAST rules tagged CWE-396 | Catch-all handlers that hide distinct failures |
| Fail-open on error | Custom semgrep on handlers in authn/authz, payment and validation paths that return success or continue | Access granted or a transaction continued after an error (CWE-636) |

**Fail-fast principle:** The most dangerous pattern is a catch that returns something plausible — empty array, null, default timeout. These create hidden corruption.

**Coverage by CWE tag:** exception handling is a named category in the OWASP Top 10:2025 (A10,
Mishandling of Exceptional Conditions). Judge a SAST ruleset's AI004 coverage from the CWE tags of
the rules it enables, not from its name: CWE-390/391 (error detected or unchecked, no action),
CWE-396 (generic catch), CWE-252 (unchecked return value), CWE-636 (failing open), CWE-754/755
(exceptional conditions not checked or handled). A SAST ruleset with none of these enabled adds
no AI004 coverage, however many rules it runs.

**Detection priority for semgrep rules:**
```yaml
- pattern: |
    try { ... }
    catch (...) { return []; }
- pattern: |
    try { ... }
    catch (...) { return null; }
- pattern: |
    try { ... }
    catch (...) { return {}; }
- pattern: |
    try { ... }
    catch (...) { return true; }
- pattern: |
    try { $RESULT = $EXPR; }
    catch (...) { $RESULT = $DEFAULT; }
```
