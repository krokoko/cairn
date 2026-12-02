# Workflow Gate Design Patterns

## The three-checkpoint model

Consolidate human review to three high-value gates instead of many low-value interruptions:

| Gate | Purpose | Human role | Agent role |
|------|---------|------------|------------|
| Priority review | Confirm what to work on next | Correct agent-aggregated signals | Triage, rank, summarize context |
| Spec review | Validate plan before execution | Approve intent and scope | Draft spec, identify risks, propose approach |
| Ship review | Final validation before merge/deploy | Verify intent preserved, catch policy violations | High-recall automated inspection, regression checks |

## Gate anti-patterns

| Anti-pattern | Symptom | Fix |
|--------------|---------|-----|
| Rubber-stamp gate | Reviewer approves >95% without changes | Low or Medium risk: remove the gate or hand it to a qualified agent reviewer over deterministic checks. High or Critical: keep the human approval and fix what makes it unreadable (Approval theater in `gate-design-patterns-integrity.md`); never agent-only |
| Bottleneck gate | PR queue grows faster than review capacity: time to first review and the count of unreviewed open PRs rise with PR volume | Automate with agent pre-review, escalate only exceptions |
| Duplicate gate | Same check done by CI and human reviewer | Remove human check where CI is authoritative |
| Late-stage gate | Issues caught at deploy that could be caught at PR | Shift check earlier (fail fast) |
| Missing gate | High-risk changes ship with no human review | Add targeted approval for risk class |
| Bypassable gate | Agent routes around a hook (`git commit --no-verify`, skipping CI) | Deny bypass commands in agent config; make CI the non-negotiable server-side gate |
| Silent skip | Artifact exists (TLA+ module, scanner config, formal spec) but gate skips when unwired | Fail loudly — see **Presence ⇒ mandatory** below |
| Vacuous gate | Gate reports green while checking nothing (empty ruleset, unconstrained invariant) | Require non-empty config + anti-vacuity probe; see **Vacuous gates** below |

## Presence ⇒ mandatory

If the repo **looks** verifiable — a formal spec on disk, a `(verified=…)` marker, a scanner
config, an FSM source — the pipeline must either **run the corresponding gate** or **fail with an
explicit opt-out**. Never silently skip.

| Signal on disk | Mandatory gate behavior |
|----------------|-------------------------|
| Requirement with `(verified=kani\|proptest\|tla\|dst)` marker | Matching proof/test/spec must exist and run in verify-quick or CI |
| TLA+ / Alloy / Quint / P model with invariants | Model checker runs; each invariant has a known-violating mutation the checker must catch |
| FSM `next()` source declared in config | Spec sync check + regenerated formal artifact in gate path |
| Secret scanner config present | Non-empty ruleset; empty config = fail (not pass) |
| Coverage threshold configured | Mutation testing or equivalent on verified core (coverage alone is insufficient) |

**Auditable opt-out:** "Out of scope" must be declared in versioned config (e.g. exempt list with
reason), not implied by absence. Accidental absence must never read as passing.

## Vacuous gates

Worse than no gate: a gate that **manufactures confidence**. Common vacuous patterns:

| Vacuous pattern | Why it lies | Fix |
|-----------------|-------------|-----|
| Secret scanner with no rules | Always green | Fail if config empty; ship default ruleset |
| TLA+ invariant that constrains nothing | TLC passes vacuously | Anti-vacuity mutation table — flip guard, expect violation |
| Coverage gate on wrong package | Green while core untested | Scope coverage to verified core crate/module |
| Mutation testing never run | High line coverage, hollow tests | Run mutants on core; fail on survivors that are not recorded with a reason (equivalent or irrelevant), not on a universal score |
| BDD scenarios exist but no REQ linkage | Scenarios drift from intent | Meta-gate: every active REQ has tagged scenario |
| Traceability matrix maintained by hand | Agent/human drift undetected | Deterministic script parses IDs/tags; fail on gaps |

**Anti-vacuity probe:** for each formal invariant or gate, maintain a **known-bad mutation** the
tool must reject. If the mutation passes, the gate is toothless — fail the meta-gate, not the product.

Load `../../detect-ai-smells/references/detection-patterns-gates-formal.md` (AI011) for formal-spec vacuity
detection patterns. Load `gate-design-patterns-integrity.md` for further anti-patterns (report-only,
write-only evidence, stale-base, retry-masked, approval theater, agent-writable oracle), further
presence ⇒ mandatory signals and vacuous gates, and the probes that show a gate can fire.

## Enforcement integrity (agents route around blockers)

Agents are task-oriented: when a local hook blocks them too hard, they tend to bypass it
(e.g. `git commit --no-verify`, `--no-gpg-sign`, force-push). A guardrail an agent can skip is
not a guardrail. Harden enforcement in layers:

| Layer | Mechanism | Bypass risk |
|-------|-----------|-------------|
| Agent hooks (post-write) | Run tools after each edit; feed output back | High — agent controls its own loop |
| Pre-commit hooks | Block commit until tools pass | Medium — `--no-verify` skips them |
| Deny bypass commands | Agent tool config denies `git commit --no-verify` and its variants (`-n`, `SKIP=`, `HUSKY=0`, `LEFTHOOK=0`, `core.hooksPath`) | Medium — argument patterns are fragile: an equivalent flag, a config override, a variable or a wrapper script slips past |
| CI/CD + branch protection | Server-side checks; no merge unless all pass | Lowest — outside the agent's environment |

The non-negotiable gate lives server-side (ruleset or branch protection + required checks). Local
hooks are for fast feedback; deny-lists and hooks are advisory on their own. Further layers
(pre-tool hooks, completion gates, OS sandbox, ownership of gate definitions) and the controls that
keep the oracle out of the agent's reach are in `gate-design-patterns-integrity.md`.

## Gate positioning by risk class

| Risk class | Recommended gates | Rationale |
|------------|-------------------|-----------|
| Low (utilities, internal tools) | CI only | Automated checks sufficient; human review is waste |
| Medium (business logic, APIs) | CI + agent review | Agent catches intent drift; human escalation on ambiguity |
| High (payments, auth, data) | CI + agent review + human approval | Human judgment needed for blast radius |
| Critical (safety, security, compliance) | CI + agent review + domain expert approval | Regulatory or safety obligation |

Risk class comes from the component (criticality and blast radius) and is adjusted per change. Load
`review-gate-design.md` for change-level tiering, agent-reviewer qualification and reviewed-obligation tags.

## Assessing current gate placement

For each existing review/approval checkpoint, evaluate:

| Dimension | Question |
|-----------|----------|
| Value | Does this gate catch issues that no automated check can? |
| Position | Is this gate at the earliest point where the check is meaningful? |
| Throughput | Can this gate handle the volume of agent-generated changes? |
| Scope | Is the gate scoped to the right risk level (not too broad, not too narrow)? |
| Feedback | Does rejection at this gate produce actionable feedback for the agent? |

## Consolidation decision matrix

| Current state | Recommendation |
|---------------|----------------|
| Many low-value human gates, low rejection rate | Consolidate to three-checkpoint model |
| Single gate at merge, high rejection rate | Add earlier spec review gate to catch issues sooner |
| No human gates, high revert rate | Add ship review for high-risk components |
| Human reviews everything equally | Segment by risk class, automate low-risk |
