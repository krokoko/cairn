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
# Spec-driven toolkit layouts (Kiro, Spec Kit, OpenSpec)
find . \( -path '*/.kiro/specs/*' -o -path '*/specs/*/spec.md' -o -path '*/openspec/specs/*' \) \
  -name '*.md' -not -path '*/node_modules/*' 2>/dev/null | head -20
grep -rnE 'FR-[0-9]{3}|_Requirements: [0-9]|^### Requirement:' .kiro/specs specs openspec 2>/dev/null | head -15
# EARS-shaped criteria vs all "shall"/"must" statements (ubiquitous requirements have no keyword)
grep -rniE '\b(when|while|where|if)\b.*\b(shall|must)\b' docs/requirements .kiro/specs specs openspec 2>/dev/null | wc -l
grep -rniE '\b(shall|must)\b' docs/requirements .kiro/specs specs openspec 2>/dev/null | wc -l
# Unmeasurable terms and open questions in requirement files
grep -rniE '\b(fast|quickly|user-friendly|easy to use|robust|as appropriate)\b|\betc\.|NEEDS CLARIFICATION|\bTBD\b|\?\?\?' \
  docs/requirements .kiro/specs specs openspec 2>/dev/null | head -20
```
