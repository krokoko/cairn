# Architecture Fitness Functions

Load `fitness-functions-implementation.md` for structural/security rules, maintainability budgets, principles, and maturity levels.

## Definition

An architecture fitness function is an automated check that verifies a system continues
to honor specific architectural decisions. It detects structural drift before it becomes
costly — particularly critical in agentic systems where agents may not understand
implicit architectural constraints.

## Why fitness functions matter for autonomous agents

Architectural decisions erode silently under deadline pressure. When agents write code,
they respond reliably to *automated signals* rather than documentation alone. Fitness
functions provide those signals: when an agent violates an architectural constraint,
the function fails, and the agent self-corrects within its steering loop.

## Types of fitness functions

### 1. Dependency constraints

Prevent unauthorized module dependencies (e.g., UI layer cannot import database layer).

| Tool | Language | How it works |
|------|----------|-------------|
| eslint-plugin-boundaries | TypeScript/JS | Define element types and allowed dependency rules |
| Import Linter | Python | Forbidden, layers and independence contracts on imports |
| dependency-cruiser | TypeScript/JS | Forbidden-dependency rules on the import graph (madge finds cycles only) |
| ArchUnit | Java/Kotlin | Test architectural rules as unit tests |
| go-arch-lint | Go | Layer and dependency rules for Go packages |
| ArchUnitNET | .NET | Architecture rules as xUnit, NUnit or MSTest tests |

Example rule: "No file in `src/domain/` may import from `src/infrastructure/`"

deptry (unused or undeclared packages) and cargo-deny (advisories, licences, bans) are dependency
hygiene, not module boundaries; route them to the security invariants.

### 2. API surface checks

Ensure public interfaces remain backward-compatible or change deliberately.

| Approach | Tools | What it catches |
|----------|-------|-----------------|
| REST schema diff | oasdiff (`oasdiff breaking --fail-on ERR`), openapi-diff | Breaking OpenAPI changes between base and PR |
| Protobuf / gRPC schema diff | `buf breaking` | Changes that break clients, servers or generated code |
| GraphQL schema diff | GraphQL Inspector (`graphql-inspector diff`); Apollo GraphOS `rover subgraph check` (also checks recorded client operations) | Breaking and dangerous schema changes |
| Event schema compatibility | Confluent Schema Registry or Apicurio Registry compatibility rule (`schema-registry:test-compatibility` in CI) | Avro / Protobuf / JSON Schema versions that violate the subject's compatibility mode: `BACKWARD` (Confluent's default) protects upgraded consumers reading old data; set `FORWARD` or `FULL` to catch versions existing consumers cannot read |
| Contract tests | Pact, Stubborn Contract (JVM; formerly Spring Cloud Contract), Specmatic | Consumer expectation violations |
| Library API / semver checks | cargo-semver-checks or cargo-public-api (Rust), japicmp (JVM), `griffe check` (Python), API Extractor (TypeScript) | Unintended or unversioned public API breaks |
| MCP server interface | MCP Inspector `--cli` smoke test, MCP conformance suite | Tool or protocol regressions seen by agent clients |
| Export validation | Custom barrel file checks | Module surface drift |

Example rule: "No breaking change to openapi.yaml without ADR reference in commit"

### 3. Performance, accessibility and cost budgets

Measurable thresholds that prevent quality erosion.

| Budget type | Tool | Threshold example |
|-------------|------|-------------------|
| Bundle size | size-limit, bundlewatch | < 250kb gzipped |
| Page load | Lighthouse CI | LCP < 2.5s |
| Accessibility | axe-core in E2E (`@axe-core/playwright`, `jest-axe`), pa11y-ci, Lighthouse CI `categories:accessibility` | 0 serious or critical axe violations; Lighthouse accessibility score >= 0.9 |
| Response latency | k6, autocannon thresholds in CI | p99 < 200ms |
| Memory usage | Benchmark harness with assertions | < 512MB peak |
| Benchmark regression | Ecosystem harness (JMH, Criterion, pytest-benchmark, `go test -bench`) + PR comparison (github-action-benchmark, CodSpeed) | No benchmark more than 10% slower than the base branch |
| Cloud cost | Infracost diff on infrastructure pull requests (needs an Infracost account token) | Monthly cost delta within an agreed guardrail; block above it |
| Build time | CI timing assertions | < 5 minutes |
| Test execution | CI timing assertions | < 3 minutes for unit suite |

Example rule: "Bundle size must not increase by more than 5% without reviewer approval"

A budget is a gate only when its threshold can fail the build; a job that uploads a report is a
dashboard. Automated accessibility rules find about 57% of WCAG issues on average (axe-core's own
figure): a green run is a floor, so keep a manual keyboard and screen-reader pass for user-facing flows.
