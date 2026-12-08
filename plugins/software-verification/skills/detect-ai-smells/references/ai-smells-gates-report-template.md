# AI Smell Detection Gates Report Template

Write `ai-smells-gates-report.md` with the following structure. Where a reference says to record a
check or a count as "not checked" (for example tests in a language or under file names that no command
selects, or a codebase that is not a git repository), write it in the Tool/mechanism cell of that
smell's row: the Coverage cell stays Full, Partial or None, decided on what was read.

```markdown
# AI Smell Detection Gates Report

## Gate Coverage Summary

**Overall coverage**: X/11 smell categories with at least partial automated detection
**Enforcement level**: [Blocking / Warning / Informational / None] for detected smells
**Gate maturity level**: X/3

## Coverage Matrix

| Smell | Coverage (Full/Partial/None) | Tool/mechanism | Stage | Enforcement | Feedback quality |
|-------|------------------------------|----------------|-------|-------------|------------------|
| AI001: Plausible Fabrication | ... | ... | ... | ... | ... |
| AI002: Cargo-Cult Patterns | ... | ... | ... | ... | ... |
| AI003: Architecture Astronaut | ... | ... | ... | ... | ... |
| AI004: Shallow Error Handling | ... | ... | ... | ... | ... |
| AI005: Tests Mirroring Implementation | ... | ... | ... | ... | ... |
| AI006: Symmetry Without Substance | ... | ... | ... | ... | ... |
| AI007: Local Reasoning Violations | ... | ... | ... | ... | ... |
| AI008: Implicit Drift | ... | ... | ... | ... | ... |
| AI009: Happy-Path-Only Coverage | ... | ... | ... | ... | ... |
| AI010: Vacuous Tests | ... | ... | ... | ... | ... |
| AI011: Vacuous Formal Specs | ... | ... | ... | ... | ... |

## Git History Hygiene

| Signal | Gate exists? | Mechanism | Enforcement |
|--------|-------------|-----------|-------------|
| Commit message quality | ... | ... | ... |
| PR descriptions | ... | ... | ... |
| PR-to-issue linking | ... | ... | ... |
| Test coverage with changes | ... | ... | ... |
| Doc co-change (API, CLI, config paths) | ... | ... | ... |
| PR size awareness | ... | ... | ... |
| Review scaled to diff size | ... | ... | ... |
| Test-gaming controls | ... | ... | ... |

**Vibe-coding risk**: Low / Medium / High (N points), or not inspectable

## Gap Analysis

### Unprotected smell categories
- [List smells with no coverage and their risk]

### Weak enforcement
- [List gates that run below the enforcement level their smell calls for (`ci-integration.md`), and threshold gates that cannot fail]

### Missing fitness functions
- [List where trend tracking or a ratchet would help]

### Security gates
- [SAST with security rules, secret and dependency scanning, negative authorization tests: present? blocking?]

### Unqualified gates
- [AI005, AI009, AI010 and AI011 gates that are enforced with no retained evidence that they work, or whose evidence is partial, stale or shows a failure: gate, qualification status (or "not inspectable"), "risk class not assessed" when no `verification-report.md` row covers the gate, evidence reference or "none", and the `VD-n` ID when `verification-report.md` lists the same liability; "none" when no such gate shows a failure and each has current evidence or is rated `not applicable` in that report]

## Recommendations

### Quick wins (add to existing CI)
1. ...

### New gates to introduce
1. ...

### Strengthen existing gates
1. ...

## Human Review Heuristics

### Proportionality
- Does this solution's complexity match the problem's complexity?

### Coherence
- Does this code feel like it belongs in this codebase?

### Clarity
- Do names communicate intent, not just structure?

### Appropriateness
- Is this the right solution for this team's maintenance capacity?
```
