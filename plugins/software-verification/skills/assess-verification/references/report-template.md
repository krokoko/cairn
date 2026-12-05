# Verification Report Template

Write `verification-report.md` with the following structure:

```markdown
# Software Verification Report

## Verification Maturity

**Overall tier**: X/5 — [Tier Name]

## Component Breakdown

| Component | Archetype | Criticality | Current methods (present / live / gating) | Maturity tier |
|-----------|-----------|-------------|-------------------------------------------|---------------|
| ... | ... | ... | ... | ... |

## Bug-Surface Classification

| Component | Class (A–E) | Evidence | Recommended depth | Formality rung → next | Ceremony risk |
|-----------|-------------|----------|-------------------|-----------------------|---------------|
| ... | ... | ... | floor / standard / deep | 1-4 → next rung | Yes / No — ... |

**Over-instrumented** (Class A + deep formal stack): ...
**Under-instrumented** (Class B/C/D that is below its mandatory floor or at maturity tier < 3): ...

## Missing Oracles

| Component | Current oracle | Strength (strong/weak/none) | Gap (incl. oracle rot, validation gap, verification gap) | Recommended oracle type |
|-----------|---------------|-----------------------------|------------------------|------------------------|
| ... | ... | ... | ... | ... |

## Exactness Analysis

| Component | Feasibility | Rationale |
|-----------|-------------|-----------|
| ... | Exact / Statistical / Mixed | ... |

## Human Review Requirements

| Component | Reason | Review or validation (channel) | Containment |
|-----------|--------|--------------------------------|-------------|
| ... | ... | ... | Level 0-3 or not inspectable: write scope / runtime scope / reversibility |

## Autonomy Candidates

| Component | Readiness | Confidence | Containment (0-3) | Remaining gaps |
|-----------|-----------|------------|-------------------|----------------|
| ... | Ready / Near-ready / Not ready | H/M/L | ... | ... |

## Feedback Loop Completeness

**Overall level**: X/3 — [Level Name]

| Verification method | Output format | Routable to agents? | Level | Gap |
|---------------------|--------------|---------------------|-------|-----|
| ... | ... | ... | ... | ... |

## Workflow Gate Assessment

| Gate | Risk class | Enforced? | Throughput concern? | Actionable feedback? | Recommendation |
|------|-----------|-----------|---------------------|----------------------|----------------|
| ... | ... | Enforced / Advisory | ... | ... | Keep / Automate / Remove / Add |

**Bottleneck gates**: ...
**Missing gates** (incl. ungated configuration): ...
**Duplicate gates**: ...
**Bypassable, masked or theater gates**: ...
**Agent-only or LLM-only gates**: ...
**Gate integrity** (binding / current / repeatable / runnable / recorded; flake-rate estimate): ...

## Shift-Left Assessment

| Check | Current tier | Ideal tier | Gap | Recommendation |
|-------|-------------|-----------|-----|----------------|
| ... | ... | ... | ... | ... |

**Checks running too late / stages with no check**: ...

## Documentation Verification

**Overall level**: X/3

| Dimension | Present? | Mechanism | Gap |
|-----------|----------|-----------|-----|
| Auto-generated docs | ... | ... | ... |
| Doc build in CI | ... | ... | ... |
| Link validation | ... | ... | ... |
| Example and procedure testing | ... | ... | ... |
| Schema-doc sync | ... | ... | ... |
| Deterministic drift checks | ... | ... | ... |
| Doc freshness enforcement | ... | ... | ... |
| ADR/changelog enforcement | ... | ... | ... |
| Agent instruction files | ... | ... | ... |

**Stale doc risk areas**: ...

## AgentOps Telemetry

**Overall observability level**: X/3

| Stream | Level | Key gaps | Recommendation |
|--------|-------|----------|----------------|
| Trajectory | 0-3 | ... | ... |
| Cost | 0-3 | ... | ... |
| Quality | 0-3 | ... | ... |
| Autonomy compliance | 0-3 | ... | ... |
| Domain | 0-3 | ... | ... |

**Critical blind spots**: ...

## Requirement Traceability

**Overall level**: X/3

| Property | State | Failure it allows |
|----------|-------|-------------------|
| Scope verification | ... | Unrequested logic / missed requirement |
| Impact analysis | ... | Unknown affected tests/files on change |
| Test sufficiency | ... | Requirement with no dedicated test |

**Untraced changes** (code with no upstream requirement): ...
**Uncovered requirements** (requirement with no test): ...
**Intent-drift risk**: ...

## Verification Effectiveness and Assurance

**Qualified checks**: X/N (partially qualified N, unqualified N, stale N, not inspectable N; not applicable N, outside the denominator)

| Check / property | Component | Risk class | Enforcement | Qualification | Qualified scope (fault class; configuration) | Evidence (reference @ revision) | Last qualified | Observed scope (examined / expected; exclusions) | Gap | Remediation (debt ID) |
|------------------|-----------|------------|-------------|---------------|----------------------------------------------|---------------------------------|----------------|--------------------------------------------------|-----|-----------------------|
| ... | ... | Critical / High / Medium / Low | live / gating / enforcing | unqualified / partially qualified / qualified / stale / not inspectable / not applicable | ... | ... | YYYY-MM-DD or — | ... | absent: / failed: / to confirm: ... | ... (VD-n) |

## Verification Debt

Consolidated, ticketable backlog rolled up from the gaps found in every section above (missing/weak oracles, bug-surface and gate gaps, feedback-loop gaps, shift-left and stage gaps, doc-verification gaps, telemetry blind spots, traceability gaps, qualification gaps).
One row = one liability = one fileable issue, cited by its ID from every section that surfaced it. IDs are stable: a liability a previous report listed keeps its ID, and no ID is reused or renumbered.
**Highest ID issued** (the previous report's value, raised by each new ID; never lowered when a fixed liability leaves the table): VD-n

| ID | Component | Debt type | Severity | Current → Required | Remediation |
|----|-----------|-----------|----------|--------------------|-------------|
| VD-1 | ... | Uncontained, no oracle / Missing oracle / Weak oracle / Oracle rot / Validation gap / Under-instrumented bug-surface / Unqualified formal evidence / Qualification gap / No fuzz target / Unchecked security position / Present but not live / Missing or bypassable gate / Uncovered requirement / Unrouted feedback / Late shift-left / Unchecked stage / Stale docs / Telemetry blind spot | High / Medium / Low | e.g. "OpenAPI spec, no contract test" | ... |

**Severity rubric**: High = high-criticality component with no/weak oracle, a gap that lets silent regressions ship, or a material qualification gap; Medium = business logic with partial coverage; Low = utilities, cosmetic.

**Suggested labels** (for export to issues/Jira): `verification-debt`, plus debt type and severity.
```
