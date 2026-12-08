# Review Gate Design

Review, human or agent, is the pre-merge check that judges intent, and the one that scales worst
with agent volume. Spend it by risk, and qualify an agent reviewer before its verdict gates
anything. Load `gate-design-patterns.md` for the three-checkpoint model and risk-class gates.

## Tier review by change risk

The component's risk class sets the default gate (see `gate-design-patterns.md`). Assign it by
**zone first**: paths that always need elevated review (CODEOWNERS, protected directories). Facts
about the change then move it up or down one risk class. Compute them with a script, not reviewer
judgment; LLM change classification is a second signal at most.

| Change fact | Deterministic source | Effect on the default gate |
|-------------|----------------------|----------------------------|
| Touches a sensitive path (auth, payments, migrations, CI config, reviewer rules, CODEOWNERS) | CODEOWNERS, per-path required reviewers in a ruleset, sensitive-path list | Never below High: code-owner approval required |
| Large or cross-module diff | Lines and files changed; module boundaries crossed | Raise one risk class |
| Author is an agent or bot | Commit and PR author identity | Review by the same agent is not an independent approval; require the PR↔requirement link |
| Small, behavior-preserving, with an equivalence oracle | Change label plus a passing differential or characterization test | May drop one risk class, never on a sensitive path |
| Required evidence missing (verify-full not run where bug-surface class C/D or High risk demands it) | Required status checks | Not eligible for auto-merge |

Merging with no human approval applies to Low (required checks alone) and to Medium only after its
agent reviewer has passed the qualification below (required checks plus that reviewer's enforcing
verdict); until then Medium keeps one human approval, and High and Critical always keep theirs.
Existing approval and compliance policy stays the floor. Version the rules as policy (ruleset
required reviewers per path, CODEOWNERS, or a review policy file), start in evaluate or observe
mode, and keep CI as its own required check, not a condition of the review policy. Track revert and
incident rate per risk class; widen the lowest one only while they stay at or below the
human-reviewed baseline. Reserve the hardest-to-reverse changes for a human to apply.

## Qualify an agent reviewer before it gates

| Criterion | Evidence to require |
|-----------|---------------------|
| Advisory first | Comment-only or observe mode until measured |
| Seeded-defect probe | Known-bad changes (auth bypass, swallowed error, weakened test) are flagged; a miss fails qualification |
| Evidence-bearing findings | Each finding states premises, the traced path and the conclusion; unsupported opinions are dropped |
| Resolution rate | Share of findings fixed before merge is tracked; a falling rate means noise |
| Repeatability | Re-review of an unchanged diff reproduces the blocking findings; unstable ones stay advisory |
| Instruction integrity | Reviewer rules are read from the base branch, or owned through CODEOWNERS, so a PR cannot rewrite its own review |
| Independence | Different instructions from the generator; reads the requirement, not the generator's rationale |
| Audit | Agent approvals are logged with reasons; humans sample them weighted by risk |
| Clean control | Known-good changes in the probe set are not flagged: a reviewer that flags everything passes the seeded-defect probe too |
| Review scope | Each review records the files and context it read against the files changed; an unread file on a High or Critical risk path fails the review. Scope shows what was read, never that it was understood |
| Configuration and requalification | Probe results name the model, instruction revision and tools; a change to any of them returns the reviewer to advisory until the probe set passes again |

Agent review is advisory unless a finding is reproduced or recurs across runs; it never replaces
the deterministic checks of the same risk class (limits in `oracle-patterns.md`, reproduction rule
in `oracle-patterns-sourcing.md`).

## Reviewed-obligation tags (semi-formal)

For High-risk code where proof is not justified, keep the reasoning beside the code: write each
obligation as a comment that carries a review status, and use a type instead wherever one can
enforce it. The practice costs roughly two to three times the effort, so scope it to boundary components.

| Rule | Check |
|------|-------|
| Obligation written where it applies | Lint requires the comment (Rust: clippy `undocumented_unsafe_blocks` requires `// SAFETY:` on each `unsafe` block) |
| A change resets the status | The author sets the tag on touched code to unreviewed; files that carry tags are listed in CODEOWNERS, so the owner sees every change |
| Unreviewed tags block promotion | CI fails while unreviewed tags remain on High/Critical paths (a `grep` count); the owner sets them back after review |

The tag syntax is a project convention (for example `// OBLIGATION[reviewed]: …`); no off-the-shelf
tool enforces it. An agent may draft an obligation; only a human reviewer marks it reviewed.
Detect existing conventions with `grep -rnE '(SAFETY|INVARIANT|ASSUMPTION|OBLIGATION)(\[[^]]*\])?:' --exclude-dir=.git --exclude-dir=worktrees --exclude-dir=node_modules --exclude-dir=vendor --exclude-dir=target . 2>/dev/null | awk 'NR<=20; END {print NR " matches in total"}'`.

## Anti-patterns

| Anti-pattern | Fix |
|--------------|-----|
| Agent approval satisfies the only required approval | Require a non-author human approval on sensitive paths |
| Reviewer comments, nothing blocks | Record it as advisory; it gates only when a required check fails on unresolved findings or policy counts its verdict |
| Review spent on mechanical findings | Move them to lint, types and tests; reserve review for intent, architecture, exceptions |
| Deterministic scanners removed because an agent reviews | Keep them underneath; agent findings vary between runs |

## Strategy deliverables

1. Tier rules for this repository: change facts, thresholds, approvals per risk class.
2. Where the policy lives and which required checks enforce it.
3. Qualification plan for each agent reviewer: probe set with clean controls, metrics, exit criteria from advisory, the scope it qualifies for (risk class, defect classes) and what triggers requalification.
