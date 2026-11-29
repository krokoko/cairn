# Gate Integrity

A green check is evidence only when the gate is **binding** (cannot be skipped), **current** (tests
what will merge) and **repeatable** (same code, same verdict). Two more properties decide how far it
reaches: **runnable** (the change has somewhere to run) and **recorded** (which checks ran is kept).
This layer adds no oracle of its own; it bounds how far every other layer's verdict can be trusted.
Hosting settings live outside the working tree: read them with `gh api`, and report "not inspectable"
rather than "absent" when access is missing.

## Reading branch rules

Run the probes in this order and record which call answered:

| Probe | Returns | Reading |
|-------|---------|---------|
| `gh api repos/{owner}/{repo}/rules/branches/{branch}` | Active rules from repository and organization rulesets (read access is enough): `pull_request` (`required_approving_review_count`, `require_code_owner_review`), `required_status_checks`, `code_scanning`, `merge_queue`, `copilot_code_review`, `file_path_restriction` | `[]` means no active ruleset applies (rulesets in evaluate mode are not returned) |
| `gh api repos/{owner}/{repo}/branches/{branch}` | `.protected`, `.protection.enabled`, `.protection.required_status_checks.contexts` (no admin needed) | Classic branch protection is on or off |
| `gh api repos/{owner}/{repo}/branches/{branch}/protection` | Full classic settings (approval count, `require_code_owner_reviews`); needs admin | A 404 `Not Found` means the token cannot see them, never "no enforcement"; only a 404 `Branch not protected` means there is no classic rule |
| `gh api repos/{owner}/{repo}/codeowners/errors` | Invalid CODEOWNERS lines, which GitHub skips (404 = no CODEOWNERS file) | Unless code-owner review is required by a rule above, owners are requested, not required |

## Signals

| Property | Present when | Where to look |
|----------|--------------|---------------|
| Binding | Required status checks protect the default branch | Rule `required_status_checks` from the probes above |
| Binding: unmasked | No required step can pass whatever happened | No `continue-on-error: true`, `allow_failure: true`, `\|\| true` or `--passWithNoTests` on test, lint or scan steps; no job-level `if:` on those jobs, and no `needs:` on a job that can fail without `always()` (a skipped job reports success) |
| Current: strict base | A PR must be tested against the latest base | `strict_required_status_checks_policy: true` in the ruleset rule (classic protection: `required_status_checks.strict`) |
| Current: merge queue | Each queued change is re-tested on top of those ahead of it | Ruleset rule `merge_queue` plus `on: merge_group` in required workflows; GitLab merge trains (project setting); Mergify merge queue (`queue_rules` in `.mergify.yml`); Zuul dependent pipeline |
| Repeatable: flakes surfaced | A pass-after-retry is reported as flaky, never as a plain pass | Flaky-test signals below |
| Repeatable: hermetic build | Same inputs give the same outputs on laptop, CI and agent sandbox | `MODULE.bazel`, `.buckconfig`, `pants.toml`, `flake.nix` with `flake.lock` |
| Runnable: environment per change | Each PR gets a running copy with isolated data | Preview deployments (`gh api repos/{owner}/{repo}/deployments`); Argo CD `ApplicationSet` with a `pullRequest` generator; a database branch created in the PR workflow |
| Recorded | Reports or attestations name the commit and the checks that ran | JUnit/SARIF artifacts uploaded per run; attestation steps (`evidence-formats.md`) |

## Flaky-test signals

| Runner | Retry configuration to grep | Flake surfaced as | Can fail the run on a flake |
|--------|-----------------------------|-------------------|-----------------------------|
| pytest | `pytest-rerunfailures`: `--reruns`, `@pytest.mark.flaky(reruns=N)` | `RERUN` lines and a rerun count in the summary | None documented |
| Jest / Vitest | `jest.retryTimes(N)`; Vitest `retry` | Final status is a plain pass | None documented |
| Playwright | `retries` in `playwright.config.*` | Outcome `flaky` | `--fail-on-flaky-tests` |
| cargo-nextest | `retries` in `.config/nextest.toml` | `FLAKY` status; `<flakyFailure>` in JUnit XML | `flaky-result = "fail"` |
| Maven Surefire | `rerunFailingTestsCount` | `Flakes:` count; `<flakyFailure>` in XML | `failOnFlakeCount` |
| Gradle | Plugin `org.gradle.test-retry` (`maxRetries`) | Each execution listed separately in the reports; the build passes | `failOnPassedAfterRetry = true` |
| CI job | GitLab `retry:`; GitHub Actions retry wrappers (`nick-fields/retry`) and re-runs of failed jobs | GitHub: run with `attempt` above 1 and `conclusion: success`; GitLab: retried jobs in the pipeline | Never |

## Reading the signals

| Observation | Record as |
|-------------|-----------|
| Checks run only as local hooks | Bypassable gate (`git commit --no-verify`); not binding |
| A required step carries a failure mask, or a required job is skipped by `if:` or a failed `needs:` | Masked gate: the check is not a gate |
| Required checks, no strict base, no merge queue, several merges per day | Stale-base gate: two green PRs can combine into a red default branch |
| Merge queue enabled but a required workflow lacks `on: merge_group` | The required check never reports for queued changes, so queue merges fail |
| Retries configured and flakes pass silently | Retry-masked gate: the flake rate is unknowable and real nondeterminism (races, ordering) ships |
| Flaky tests quarantined one by one with an owner and an expiry, list shrinking | Flakes contained; supports the Tier 2 flake-rate criterion. A suite-wide retry is not quarantine |
| Intermittent red on the default branch, no quarantine | Agents cannot tell failure from noise; expect re-runs and weakened tests |
| No environment per change, and the strategy relies on system, behavioural or agentic-QA oracles | Those oracles cannot run before merge |
| No retained record of which checks ran, on a High or Critical risk component | Evidence rail missing |

## Estimating flake rate

Use run history, not configuration. Over the last 100 default-branch runs of the test workflow
(`gh run list --branch <default> --workflow <name> --limit 100 --json headSha,attempt,conclusion`),
the re-run rate is runs with `attempt` above 1 and `conclusion: success` divided by all runs. Treat it
as a lower bound: retries inside the test runner never reach the run record, so count the tests
reported flaky in retained JUnit XML separately. Without run history, report "not inspectable"; never
assume the Tier 2 threshold is met.
