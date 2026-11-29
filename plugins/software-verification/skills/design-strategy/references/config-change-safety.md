# Configuration and Data Change Safety

A generated file, a policy row or a flag flip changes production behavior as surely as a new binary,
and usually faster. Treat every artifact that changes runtime behavior without a code deploy as a
release. Large cloud outages keep sharing one pattern: valid-looking data reached every node before
any health signal could object.

## What counts

| Artifact | Examples |
|----------|----------|
| Generated or replicated data read at runtime | Feature files, rule sets, routing tables, model files |
| Operator- or customer-pushed configuration | Policy tables, tenant config, quotas |
| Flags | Feature flags, kill switches, percentage rollouts |

## Checks

| Check | What to look for |
|-------|------------------|
| Validated at ingestion | Schema and bounds check (size, count, required fields) where the artifact is loaded; unknown, blank or malformed input is rejected, not unwrapped or defaulted |
| Loader tested as untrusted input | Property or fuzz test on the loader (bug-surface Class D), including oversized and empty inputs |
| Under version control | Config and flag definitions deploy through the pipeline; flags or rules edited only in an admin console are a missing gate |
| Staged propagation | Same canary and bake stages as code, with a bake time longer than the failure delay; no path that reaches every node at once |
| Kill switch | New code paths ship behind a flag, off by default; a global off switch exists and is exercised |
| Explicit failure mode | Fail-open or fail-closed decided per consumer, and tested |
| Rollback target protected | Last-known-good snapshot is taken before the wave and promoted only after the bake window |

## Detection signals

| Signal | Reading |
|--------|---------|
| Config, flag or data files deployed by a job with no validation step | Unvalidated release path |
| Loader code that unwraps, asserts or indexes without a length or presence check | Crash on malformed input |
| No test file exercising the loader with invalid input | Class D surface with no fuzz or property test |
| Code deploys are staged but config sync is a single global push | Config bypasses progressive delivery |

## Agent note

A config or data edit looks low-risk in a diff and often has no test. Route config-only changes
through the same gates as code for the components they steer.
