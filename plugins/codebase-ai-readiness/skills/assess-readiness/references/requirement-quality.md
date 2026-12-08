# Requirement Quality

Continues `spec-first-artifacts.md`. Where requirement files live when a spec-driven toolkit writes
them, how to check the requirements themselves, and whether specs stay alive after the task ships.

## Spec-driven toolkit layouts

Requirement files do not have to be named `REQ-*.md`. Count these layouts as requirement files for
the cap rule and read IDs in their native form:

| Signal in repo | Requirement anchor | ID / trace convention | Built-in spec check |
|----------------|--------------------|-----------------------|---------------------|
| `.kiro/specs/<feature>/` with `requirements.md` (or `bugfix.md`), `design.md`, `tasks.md` | Numbered requirements with EARS acceptance criteria (`WHEN … THE SYSTEM SHALL …`) | Requirement numbers; generated tasks usually cite them (`_Requirements: 1.2, 3.1_`) | Requirement analysis step (inconsistencies, ambiguities, gaps) |
| `.specify/` plus `specs/<NNN-feature>/` with `spec.md`, `plan.md`, `tasks.md` | `FR-001` requirements, `SC-001` success criteria, Given/When/Then scenarios | `FR-###`; an open `[NEEDS CLARIFICATION: …]` marker is unresolved | `/speckit-analyze`, `/speckit-checklist` |
| `openspec/specs/<capability>/spec.md`, `openspec/changes/<change>/` | `### Requirement:` (SHALL/MUST) with `#### Scenario:` | Requirement heading; delta specs per change | `openspec validate --all --strict` (structure only) |

These are structured intent, not executable criteria: score **Executable acceptance criteria** only
when a test, scenario or property traces back to an ID. A spec nothing tests is documentation: keep
Machine-readable intent in the 26–50 band, so the spec-first cap holds the level at L3.

## Requirement quality checks

A vague or contradictory requirement produces confident, wrong code. Check the requirements
themselves before crediting traceability:

| Check | Signal in repo | Catches |
|-------|----------------|---------|
| Constrained syntax | Criteria follow EARS: `When` / `While` / `Where` / `If … then` + `the <system> shall <response>` (ubiquitous form: `The <system> shall <response>`) | Actor-less or untestable statements |
| No open questions | No `[NEEDS CLARIFICATION`, `TBD` or `???` left in active specs | Work started on undecided behavior |
| Measurable terms | No unmeasurable wording in criteria (`fast`, `user-friendly`, `as appropriate`, `etc.`) | Criteria no test can falsify |
| Conflict and gap analysis | A recorded cross-requirement analysis before design (toolkit analysis step or review checklist) | Requirements that cannot hold together; missing failure, limit and concurrency cases |
| Structural validation | `openspec validate --all --strict` or an equivalent schema check in CI | Requirement with no scenario or criterion |

Take the numbers for the first three from the discovery block of `spec-first-artifacts.md`, which
reads every requirement file it lists: EARS-shaped criteria against all `shall`/`must` statements,
open questions and unmeasurable terms.

## Spec lifecycle

Spec-driven workflows often stop once the task ships. Score what happens to the spec after merge:

| Level | State after merge | Signal | Scoring |
|-------|-------------------|--------|---------|
| Task-scoped | Written for the task, then left behind | Later commits change the governed behavior but not the spec | 51–75 band at most |
| Living | Kept and updated as the feature evolves | Spec and code co-change; change specs are merged into a living spec (for example an archive step that updates `openspec/specs/`) | Required for 76–100 |
| Spec-as-source | Humans edit only the spec; code is generated | Generated-file headers; regeneration check in CI | Treat as living only with the regeneration check |

Compare last-commit dates of spec files and the code they govern: a gap is a prompt to sample, not
a verdict (a refactor changes code without changing behavior). Specs should state behavior and
constraints; file-level implementation detail belongs in plans or tasks, where it can decay safely.

## Discovery commands

```bash
# Spec-driven toolkit layouts (Kiro, Spec Kit, OpenSpec). Run the block as one command. allfiles is the
# function of the discovery block of spec-first-artifacts.md, which says what the list leaves out. It is
# defined again here because this block runs alone.
allfiles() { git ls-files -z -co --exclude-standard 2>/dev/null | tr '\0' '\n' | sed 's|^|./|' | grep -vE '/(node_modules|vendor)/|/$' ||
  find . \( -name node_modules -o -name vendor -o -name .git \) -prune -o -type f -print 2>/dev/null; }
allfiles | grep -E '/(\.kiro|openspec)/specs/.*\.md$|/specs/.*/spec\.md$' | awk 'NR<=20; END {print NR " files in total"}'
grep -rnE 'FR-[0-9]{3}|_Requirements: [0-9]|^### Requirement:' .kiro/specs specs openspec 2>/dev/null |
  awk 'NR<=15; END {print NR " ID lines in total"}'
```
