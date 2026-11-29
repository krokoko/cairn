# Dependency Twins

A twin is a working stand-in for a dependency the tests cannot hit directly (cloud API, SaaS,
payment provider). Grade it by **fidelity evidence**, not by presence. For infrastructure the team
can run itself (database, broker, cache), expect the real dependency in a container instead.

## Stand-in kinds (roughly weakest to strongest fidelity evidence)

| Kind | Canonical tools | Repo signals | Fidelity basis |
|------|-----------------|--------------|----------------|
| Interface mock | Framework mocks (`unittest.mock`, `jest.mock`, Mockito) | SDK or HTTP client stubbed inside the test tree | None: returns what the author assumed |
| Recorded or spec-generated stub | WireMock, Microcks, Prism | `mappings/` + `__files/` dirs, WireMock dependency or image, VCR cassettes; Microcks or Prism fed from OpenAPI/AsyncAPI files | Recorded or spec-derived responses; stateless unless scripted; recordings rot silently |
| Mock library | Moto (AWS, Python) | `moto` dependency; `@mock_aws` (Moto 5+) or per-service decorators such as `@mock_s3` (Moto 4 and earlier) | Community-maintained reimplementation; stateful, in-process |
| Stateful emulator | LocalStack, DynamoDB local / ExtendDB (AWS), Azurite (Azure), Firebase Emulator Suite | Images in compose files or CI `services:` (`localstack/localstack`, `amazon/dynamodb-local`, `extenddb/extenddb-dev`, `mcr.microsoft.com/azure-storage/azurite`); `emulators` block in `firebase.json`; `firebase emulators:exec` | Maintained emulator; a write changes the next read |
| Behavioral twin | Agent-built clone | Twin source or image, fidelity suite, scenarios stored outside the repo | Measured: fidelity tests against the live service, holdout scenarios |
| Vendor-hosted sandbox | Stripe Sandboxes + test clocks | Sandbox or test-mode keys named in the env template; a separate sandbox for CI | The vendor's own implementation; needs network and credentials |
| Real dependency in a container | Testcontainers | `testcontainers` packages (`dynamic-testing-signals.md`) | The real database, broker or cache, for dependencies you can run |

Operational digital twins (AWS IoT TwinMaker, Azure Digital Twins) monitor physical assets; they
are not test doubles. Do not count them.

## Scoring rules

- Interface mocks only on a third-party integration → oracle weakness; AI001 coverage `Partial` at best.
- Count a stand-in only when tests use it in CI. An unused emulator image in a compose file is not evidence.
- No fidelity evidence (in the repo, or published upstream for a vendor or community emulator) → record **fidelity unverified**; do not rate the oracle Strong.
- Stateless stub on a stateful workflow (create → read → update) → flag: sequence bugs are invisible.
- Emulator image on `latest` → implicit drift (AI008). Pin the tag and name the update mechanism.
- LocalStack: the unified image (March 2026 onward) needs an auth token and the open-source repository is archived; a pinned older tag runs without a token but gets no updates. Record which case applies.

## Fidelity evidence

| Evidence | Where to look |
|----------|---------------|
| Fidelity tests proven on the live service, then run unchanged against the stand-in | Suite parameterized by endpoint; scheduled job against the real service |
| Snapshots of live responses with a refresh job | Snapshot files plus the job that re-records them |
| Pass rate published per twin or emulator release | Release notes, CI summary |
| Seeded state and reset per scenario | Fixture that seeds and tears down stand-in state |
| Holdout scenarios | Scenario store outside the agent's write scope |

## Detection patterns

```bash
# Emulators, stubs and mock servers in compose, CI and build files
grep -rnEi 'localstack|dynamodb-local|extenddb|azurite|fake-gcs|wiremock|mockoon|hoverfly|microcks' --exclude-dir=node_modules \
  --include='*.yml' --include='*.yaml' --include='pom.xml' --include='*.gradle*' --include='package.json' . 2>/dev/null

# Moto and Firebase emulator usage
grep -rnE 'mock_aws|(from|import) moto([ .,]|$)|emulators:(start|exec)' --exclude-dir=node_modules \
  --include='*.py' --include='*.yml' --include='*.yaml' --include='package.json' . 2>/dev/null
grep -n '"emulators"' firebase.json 2>/dev/null

# WireMock stub directories
find . -type d \( -name mappings -o -name __files \) -not -path '*/node_modules/*' 2>/dev/null
```

## Recommendation order (cheapest sufficient kind)

1. Infrastructure you can run (database, broker, cache) → the real dependency in a container.
2. Vendor ships an emulator or sandbox → use it and pin the version.
3. No vendor option and only request/response shape matters → record/replay or spec-generated stub.
4. No vendor option and stateful behavior matters → behavioral twin with fidelity tests; check the
   cost criteria in `../../design-strategy/references/oracle-patterns.md` first.
