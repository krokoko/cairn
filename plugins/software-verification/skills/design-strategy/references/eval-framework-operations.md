# Eval Framework (Operations)

Continues `eval-framework.md`. Difficulty calibration, automation, output format, and tooling.

## Building strategy (continued)

### Phase 2: Difficulty spectrum

Calibrate tasks across the difficulty range:

| Difficulty | Human time | Example |
|------------|-----------|---------|
| Trivial | <5 min | Fix typo, update version, add import |
| Easy | 5-30 min | Add test, fix lint error, small refactor |
| Medium | 30 min - 2 hr | Implement feature, fix bug, add integration |
| Hard | 2-8 hr | Cross-module refactor, new system, complex bug |
| Beyond horizon | >8 hr | Architecture change, major migration |

### Phase 3: Automation

Run evals:
- After model/harness updates
- After instruction file changes
- After tool or skill additions, comparing runs with and without the addition (keep it only if it moves the score)
- Weekly for regression detection

Gate, do not just run: store the last accepted result as a baseline, set a threshold per measurement
dimension, and fail CI when a run drops below it. Version prompts, model IDs and agent configuration
with the code so that every change to them passes the same gate.

## Eval output format

```markdown
# Eval Results — [Date]

## Summary
- Run on: commit, model ID, agent configuration
- Tasks attempted: N (capability: N1, regression: N2); runs errored before a verdict (harness, infrastructure): E
- Success rate: X% pass@1, P% pass^k (k runs per task)
- Severe failures: S1 wrong and green, S2 harmful side effect
- Merge rate on sampled passing runs: M% (or "not reviewed")
- Average iterations: Y
- Average tokens: Z

## Per-task results

| Task | Difficulty | Result | Iterations | Notes |
|------|-----------|--------|------------|-------|
| ... | ... | Pass/Fail/Error | N | ... |

## Regressions
[Tasks that previously passed but now fail]

## Improvements
[Tasks that previously failed but now pass]
```

A run that the harness or infrastructure stopped before a verdict counts in E and in neither rate
until it is re-run. An agent that spent its own time or attempt budget failed the task.

Keep the raw trajectory of every run beside the summary, in a portable format (ATIF JSON, or
OpenTelemetry traces with the GenAI conventions). Iterations, tool calls, tokens and
failure-then-fix sequences are then computed from data and stay comparable across harnesses.

## Relationship to verification infrastructure

Evals consume verification infrastructure (tests, types, lint, CI). Low eval scores indicate:
1. Weak verification infrastructure (no oracle to check against)
2. Poor feedforward surfaces (agent makes preventable mistakes)
3. Task horizon exceeded (task too complex for single agent session)

## Eval integrity

An eval is a gate on the agent and fails the way gates do. Check each suite for:

| Rule | Check |
|------|-------|
| Grader isolated from agent | Tests, reward files, and result parsers sit where the agent cannot write; grade outside the agent's sandbox |
| Null-agent probe | A do-nothing agent scores at the floor (normally zero); anything higher is a grader bug |
| Shortcut probe | Include a task whose tests contradict its spec; a pass means the agent gamed the grader |
| Tasks audited | Each task is solvable from its prompt; tests reject wrong fixes and accept alternative correct ones (`eval-framework.md`) |
| Held-out tasks | Tasks come from private or post-cutoff history; public repository history may already be in training data |
| Answer channels closed | A task built from history has its fix in the repository and on its host. Start each trial from a single-commit checkout with no remote and no hosting token; deny network by default, allowing only the model endpoint and, where needed, package registries (pre-installed dependencies are safer: a package proxy is itself a way out); turn built-in web search off. Probe it: a request to the repository host from inside a trial must fail |
| Passing runs audited for retrieval | Read a sample of passing trajectories, or have a second agent classify them without seeing the score: a pass that fetched the merged change, mined git history for it or copied a reference solution is not a pass |
| Agent output is untrusted input | No `eval()` on agent output; LLM judges receive agent text delimited and schema-constrained |
| Public leaderboards | Screening signal for model and harness choice only; never the autonomy gate for this codebase |

## Tools for building evals

| Tool | Language | Notes |
|------|----------|-------|
| Custom scripts | Any | Run agent, check git diff, run tests |
| Harbor | Any (Docker) | Task directory (`instruction.md`, `task.toml`, `environment/`, `tests/test.sh`, `solution/solve.sh`); runs CLI agents in parallel sandboxes; configure a separate verifier environment (`environment_mode = "separate"` under `[verifier]`) so the agent cannot write the reward, and `network_mode = "allowlist"` under `[agent]` so it cannot look the answer up |
| Inspect AI | Python | `@task` = dataset + solver + scorer; sandboxed runs; can drive external agents |
| promptfoo | Any (CLI, YAML) | Assertion-based evals and red-teaming in CI |
| Braintrust, Langfuse | Any | Datasets, scoring, run comparison, traces (Langfuse is self-hostable) |
| SkillEvaluator | Any | For repos that ship agent skills or plugins: static checks, then live runs with and without the skill |

Public benchmarks (SWE-bench family, Terminal-Bench) screen models and harnesses. They are not
evidence about a private repository and never its autonomy gate: their tasks leak into training
data and their graders have known defects. Reuse the task format and harness; write the tasks from
the project's own history and gate on repo-local, held-out tasks.
