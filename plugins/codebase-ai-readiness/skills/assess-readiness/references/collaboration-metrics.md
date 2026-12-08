# Collaboration Effectiveness Metrics

## Why these matter

A codebase can score well on structure and CI while agents still waste cycles in
generate-fix-regenerate loops. **Collaboration effectiveness** measures whether human–agent
work is improving over time—not only whether the repo is technically checkable.

## Core metrics

| Metric | Definition | How to assess without tooling |
|--------|------------|-------------------------------|
| **First-pass acceptance** | Share of agent-produced changes accepted as submitted: no reviewer commits, no change-request round | Identify the cohort (below), then sample its PRs; report per agent and per task type |
| **Iteration cycles per task** | Average agent↔human correction rounds before merge | Count review comments or regenerate rounds on recent agent tasks |
| **Post-merge rework** | Corrective changes (reverts, fixes that cite the PR) within 7 days of agent-assisted merges, beside the same rate for human merges | Match revert and fix commits to cohort merges; a later edit that extends the code is not rework |

## Infrastructure signals (enable measurement and review)

| Signal | Where to check |
|--------|----------------|
| PR templates requiring agent/task metadata | `.github/pull_request_template.md`, similar |
| PR evidence block | PR template sections for what was verified and how: commands run, test output or links, and which claims a human checked versus what the agent reports |
| Accountable human owner | PR template or policy names the person answerable for an agent-authored change |
| Bounded change size | Documented PR size limit, or a size check or warning in CI; PR size distribution (`gh pr list --json additions,deletions,changedFiles`) |
| Issue forms for delegated tasks | `.github/ISSUE_TEMPLATE/` YAML forms with required fields for the problem, the acceptance criteria and how to validate (commands or tests to run) |
| Triage before delegation | Priority or readiness labels on issues handed to agents, and a type, area or priority label on most open issues (`gh issue list --state open --limit 30 --json number,labels`; "not inspectable" without access, N/A with no open issue); duplicates and low-priority issues are not delegated |
| Labels for agent-assisted work | Issue/PR label configs |
| AI contribution policy | `CONTRIBUTING.md` or the instruction file states which tools are permitted, how agent work is disclosed, and that the committer is accountable for every line |
| Documented review rubric for agents | Instruction file, `CONTRIBUTING.md`, review skill or checklist |
| Retrospective or learning docs updated after reviews | `docs/learnings/`, workflow artifact dirs |
| Instruction file revised after corrections | Instruction-file git history: rules added after corrections, stale rules removed |

Reviewers hold agent-authored changes to a higher bar: they ask for more evidence, block more often
under residual uncertainty, and pause when nobody owns the change. The evidence, owner and size
signals above are what make such a PR reviewable.

## Identifying the agent cohort

Every metric needs a denominator. Agent-authored work is identifiable only through explicit
markers — never infer authorship from style. Check which markers this repository's agents leave:

| Marker | Where it appears | Left by |
|--------|------------------|---------|
| Agent account as author | PR or commit author login naming an agent (`app/copilot-swe-agent`, `app/devin-ai-integration`); the bot flag alone is not a marker, dependency and CI bots are bots too | Agents that work under their own account |
| Branch prefix | PR head ref such as `copilot/`, `codex/`, `cursor/` | Cloud agents that create their own branch |
| Co-author trailer | `Co-authored-by:` line naming an agent | CLI agents that commit as the developer |
| Disclosure | PR label, template checkbox or attribution line in the PR body | Any agent, when the project requires it |

```bash
# identities on author and co-author lines that match: drop people (a Claude or a Devin), keep agents
git log --since='180 days ago' --format='%an <%ae>%n%(trailers:key=Co-authored-by,valueonly)' \
  | grep -iE 'copilot|cursor|claude|codex|devin' | sort | uniq -c
# commits whose author or co-author trailer names an agent (narrow the patterns to the identities kept)
{ git log --since='180 days ago' -i -E --author='copilot|cursor|claude|codex|devin' --format=%H
  git log --since='180 days ago' -i -E --grep='^co-authored-by:.*(copilot|cursor|claude|codex|devin)' --format=%H
} | sort -u | wc -l
# PRs by agent branch prefix or agent account, with outcome, size and timing
# (.author.is_bot alone also matches Dependabot, Renovate and CI bots: require an agent login)
gh pr list --state all --limit 300 \
  --json number,author,headRefName,state,createdAt,mergedAt,closedAt,additions,deletions \
  | jq '[.[] | select((.headRefName | test("^(copilot|codex|cursor)/"))
      or (.author.is_bot and (.author.login | test("copilot|codex|cursor|claude|devin|jules"; "i"))))]'
```

Markers under-count: attribution can be switched off in agent settings, and some projects forbid
it in commit messages. They also over-count: a contributor named Claude or Devin matches. Drop
people from the identity list, add the agent accounts this repository uses, and narrow the
patterns before counting. If no marker is reliable, report every metric as "not measured" and
recommend a PR-level disclosure field; do not estimate.

## Reading the numbers

| Rule | Why |
|------|-----|
| Split by agent and by task type; never pool | Pooled comparisons can reverse once split; docs and build changes merge more often than bug fixes |
| Compare with human changes in the same repository | How often code changes depends on the repository and the files touched |
| Classify closed-unmerged PRs before counting failures | Many closures are workflow outcomes: inactive, superseded, duplicate, low priority |
| Separate merged-as-submitted from merged-after-rework | A merge can hide reviewer commits and feedback rounds |
| Report PR size beside acceptance | Larger agent changes merge less often |

## Recommendations by autonomy level

| Level | Minimum collaboration practice |
|-------|--------------------------------|
| L0-L1 | Optional; focus on README and basic docs |
| L2 | Track iteration cycles informally on agent PRs |
| L3 | Estimate first-pass acceptance monthly; add rules after repeated corrections |
| L4 | Track first-pass acceptance per agent and task type against the repository's human baseline; gate merges on CI not re-prompting |
| L5 | Track all three metrics; feed learnings into specs, tests, and instruction files |

## Report output

Always include a **Collaboration effectiveness** section with:

1. **Current state**: measured, estimated or "not measured" for each metric
2. **Infrastructure**: which measurement and review enablers exist or are missing
3. **Agent cohort**: the markers found and the sample size used, or "not identifiable"
4. **Recommendations**: 2-4 concrete steps to start or improve tracking
5. **Alignment note**: only when collaboration signals and score diverge (see below)

## Alignment with autonomy level

After scoring collaboration infrastructure, apply the **Alignment note** in `autonomy-levels.md`:
its two triggers (**practices ahead of codebase**, **codebase ahead of practices**) are defined
there and nowhere else.
