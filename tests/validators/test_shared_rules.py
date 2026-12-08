#!/usr/bin/env python3
"""Rules that both plugins state, each in its own copy: the copies must decide the same thing in the same words.

The plugins are self-contained, so a rule both need is written twice and no file links into the other plugin.
These tests pin what must stay equal between the copies: what lowers a containment level, the sandbox settings
to read for it, the four containment levels, when an oracle is strong, and the autonomy level left to a
repository whose tests no CI job runs. Each test also changes one copy in memory and checks that the comparison
reports that copy. No model runs.
"""

from __future__ import annotations

import re
import sys

from shipped import READINESS, VERIFICATION, main

# ponytail: tables is borrowed from the fixture tests, so this module breaks when that one renames it.
from test_effectiveness_fixtures import tables

READINESS_REFS = READINESS / "assess-readiness" / "references"
VERIFICATION_REFS = VERIFICATION / "assess-verification" / "references"
CONTAINMENT = {
    "codebase-ai-readiness": READINESS_REFS / "agent-containment.md",
    "software-verification": VERIFICATION_REFS / "agent-containment.md",
}
AUTONOMY = READINESS_REFS / "autonomy-levels.md"
TAXONOMY = VERIFICATION_REFS / "verification-taxonomy.md"
MATURITY = VERIFICATION_REFS / "maturity-model.md"
STRENGTH_ROW = "verification-taxonomy.md, the {} row of Oracle strength"
STRENGTH_PARAGRAPH = "autonomy-levels.md, the Oracle strength paragraph"

# ponytail: the words that decide are pinned as written, not their meaning. Two copies that say the same thing in
# other words fail here: reword both copies and the constant together.
WEAKENED = (
    "Report the level the evidence supports after weakening signals: one that defeats the layer a level rests on "
    "(unsandboxed retry left on, shells or package managers excluded from the sandbox, wildcard egress) drops the level by one."
)
SETTINGS = ("`sandbox.excludedCommands`", "`sandbox.failIfUnavailable`")
EXACT = "exact I/O only while its expectation is traced to a current requirement"
WRITABLE = "the code-writing agent can also edit it: no CODEOWNERS or agent deny rule on test, spec and verifier-config paths, and no holdout"
RECORDED = "`weak (agent-writable)`"
COUNTS = "it counts as weak wherever a rule reads the rating"


def lacking(scopes: dict[str, str], phrase: str) -> list[str]:
    """The scopes (a file, a table row or a paragraph) that do not hold the phrase, however it is wrapped."""
    return [name for name, text in scopes.items() if phrase not in " ".join(text.split())]


def swap(text: str, phrase: str, put: str = "") -> str:
    """The text with the phrase replaced, however it is wrapped: a copy that drifted, for the controls."""
    changed = re.sub(r"\s+".join(map(re.escape, phrase.split())), lambda _: put, text)
    assert changed != text, f"control: {phrase!r} is not in the text it should change"
    return changed


def containment() -> dict[str, str]:
    return {name: path.read_text(encoding="utf-8") for name, path in CONTAINMENT.items()}


def levels(text: str) -> dict[str, str]:
    """Level -> State, from the one table of a containment reference whose columns start with Level and State."""
    found = [rows for _, header, rows in tables(text) if header[:2] == ["Level", "State"]]
    assert len(found) == 1, f"{len(found)} tables have a Level and a State column"
    return {row[0]: " ".join(row[1].split()) for row in found[0]}


def differing(states: dict[str, dict[str, str]]) -> list[str]:
    """The levels whose State is not the same in every copy."""
    first, *others = states.values()
    return [level for level in first if any(other.get(level) != first[level] for other in others)]


def strength(taxonomy: str, autonomy: str, rating: str) -> dict[str, str]:
    """What each plugin says of an oracle rating: its row in the taxonomy's Oracle strength table, the paragraph of autonomy-levels.md."""
    found = [rows for heading, header, rows in tables(taxonomy) if heading == "Oracle strength" and header[:1] == ["Strength"]]
    assert len(found) == 1, f"verification-taxonomy.md: {len(found)} Strength tables under Oracle strength"
    row = [" | ".join(cells[1:]) for cells in found[0] if cells[0] == rating]
    paragraphs = [text for text in autonomy.split("\n\n") if text.startswith("Oracle strength:")]
    assert len(row) == 1 and len(paragraphs) == 1, f"{len(row)} {rating} rows in the taxonomy, {len(paragraphs)} Oracle strength paragraphs in autonomy-levels.md"
    return {STRENGTH_ROW.format(rating): row[0], STRENGTH_PARAGRAPH: paragraphs[0]}


def basics_limit(autonomy: str) -> str:
    """The level the Missing basics rule of autonomy-levels.md allows at most (no CI job runs the test suite before merge)."""
    effects = [row[2] for _, header, rows in tables(autonomy) if header[:1] == ["Rule"] for row in rows if row[0] == "Missing basics"]
    assert len(effects) == 1, f"autonomy-levels.md: {len(effects)} Missing basics rules"
    limit = re.fullmatch(r"At most (L[0-5])", effects[0])
    assert limit, f"autonomy-levels.md: the effect of Missing basics is not 'At most LN': {effects[0]!r}"
    return limit.group(1)


def unrun_tier(maturity: str) -> tuple[str, str]:
    """The tier of maturity-model.md whose tests may not run in CI, and the autonomy level that tier enables."""
    by_heading = {heading: rows for heading, _, rows in tables(maturity)}
    tiers = [row[0] for row in by_heading.get("Maturity tiers", []) if "may not run in CI" in row[-1]]
    assert len(tiers) == 1, f"maturity-model.md: {len(tiers)} tiers whose tests may not run in CI"
    enabled = [row[1] for row in by_heading.get("Mapping to autonomy levels", []) if row[0] == tiers[0]]
    assert len(enabled) == 1, f"maturity-model.md: {len(enabled)} rows map tier {tiers[0]} to an autonomy level"
    return tiers[0], enabled[0]


def test_a_weakening_signal_lowers_the_containment_level_in_both_copies() -> None:
    copies = containment()
    assert not lacking(copies, WEAKENED), f"agent-containment.md of {lacking(copies, WEAKENED)}: the sentence that decides the level after weakening signals"
    for name, text in copies.items():  # control: a copy that lowers the level by another amount is reported
        drifted = {**copies, name: swap(text, "drops the level by one", "drops the level to 0")}
        assert lacking(drifted, WEAKENED) == [name], f"control: a changed rule in {name} goes unreported"


def test_both_copies_name_the_sandbox_settings_that_weaken_a_boundary() -> None:
    copies = containment()
    for setting in SETTINGS:
        assert not lacking(copies, setting), f"agent-containment.md of {lacking(copies, setting)} does not name {setting}"
        for name, text in copies.items():  # control: a copy that no longer names the setting is reported
            assert lacking({**copies, name: swap(text, setting)}, setting) == [name], f"control: {setting} dropped from {name} goes unreported"


def test_both_copies_define_the_containment_levels_in_the_same_words() -> None:
    copies = containment()
    states = {name: levels(text) for name, text in copies.items()}
    for name, state in states.items():
        assert list(state) == ["0", "1", "2", "3"], f"agent-containment.md of {name} defines levels {list(state)}, not 0 to 3"
    found = differing(states)
    assert not found, f"State differs between the plugins at level {found}: {[[state[level] for state in states.values()] for level in found]}"
    for name, text in copies.items():  # control: one reworded State in one copy is reported for its level
        for level in states[name]:
            # ponytail: rewords the cell after a first cell that holds only the level digit; fine while the level table is the one such table.
            reworded = re.sub(rf"(?m)^(\|\s*{level}\s*\|\s*)", r"\1Not ", text)
            assert differing({**states, name: levels(reworded)}) == [level], f"control: level {level} reworded in {name} goes unreported"


def test_an_exact_oracle_is_strong_on_the_same_condition_in_both_plugins() -> None:
    taxonomy, autonomy = TAXONOMY.read_text(encoding="utf-8"), AUTONOMY.read_text(encoding="utf-8")
    found = lacking(strength(taxonomy, autonomy, "Strong"), EXACT)
    assert not found, f"{found}: an exact oracle is strong only while its expectation is traced to a current requirement"
    # controls: a copy that calls every exact oracle strong is reported
    drifted = strength(swap(taxonomy, EXACT, "exact I/O"), autonomy, "Strong")
    assert lacking(drifted, EXACT) == [STRENGTH_ROW.format("Strong")], "control: the condition dropped from the taxonomy goes unreported"
    drifted = strength(taxonomy, swap(autonomy, EXACT, "exact I/O"), "Strong")
    assert lacking(drifted, EXACT) == [STRENGTH_PARAGRAPH], "control: the condition dropped from autonomy-levels.md goes unreported"


def test_an_oracle_the_agent_can_edit_is_rated_the_same_in_both_plugins() -> None:
    taxonomy, autonomy = TAXONOMY.read_text(encoding="utf-8"), AUTONOMY.read_text(encoding="utf-8")
    for phrase in (WRITABLE, RECORDED):
        found = lacking(strength(taxonomy, autonomy, "Agent-writable"), phrase)
        assert not found, f"{found}: an oracle the code-writing agent can edit: {phrase!r}"
        # controls: a copy that words the rating otherwise is reported
        drifted = strength(swap(taxonomy, phrase), autonomy, "Agent-writable")
        assert lacking(drifted, phrase) == [STRENGTH_ROW.format("Agent-writable")], f"control: {phrase!r} dropped from the taxonomy goes unreported"
        drifted = strength(taxonomy, swap(autonomy, phrase), "Agent-writable")
        assert lacking(drifted, phrase) == [STRENGTH_PARAGRAPH], f"control: {phrase!r} dropped from autonomy-levels.md goes unreported"
    # The readiness rules read the rating in a verification report, where it is written `weak (agent-writable)`:
    # there it must count as weak, or the Weak oracles rule does not cap on it.
    assert not lacking({STRENGTH_PARAGRAPH: strength(taxonomy, autonomy, "Agent-writable")[STRENGTH_PARAGRAPH]}, COUNTS), (
        "autonomy-levels.md: a `weak (agent-writable)` oracle counts as weak for the rules that read the rating"
    )
    drifted = strength(taxonomy, swap(autonomy, COUNTS, "it is listed under Blockers"), "Agent-writable")
    assert lacking({STRENGTH_PARAGRAPH: drifted[STRENGTH_PARAGRAPH]}, COUNTS) == [STRENGTH_PARAGRAPH], "control: a rating that no longer counts as weak goes unreported"


def test_tests_that_no_ci_job_runs_allow_the_same_level_in_both_plugins() -> None:
    # The readiness level is capped where no CI job runs the test suite; the verification tier table gives a level
    # to the tier whose tests may not run in CI. One repository, two reports: the two levels must be the same.
    # ponytail: pins this one case. The readiness level reads no verification tier, so the plugins can still
    # differ on a repository whose tier is low for another reason (a check that is not required, no contracts).
    autonomy, maturity = AUTONOMY.read_text(encoding="utf-8"), MATURITY.read_text(encoding="utf-8")
    limit, (tier, enabled) = basics_limit(autonomy), unrun_tier(maturity)
    assert limit == enabled, f"no CI job runs the tests: Missing basics in autonomy-levels.md allows {limit} at most, tier {tier} of maturity-model.md enables {enabled}"
    # controls: the level moved in one plugin alone is no longer the level of the other
    assert basics_limit(swap(autonomy, f"| At most {limit} |", "| At most L5 |")) != enabled, "control: a Missing basics limit that moved alone goes unreported"
    moved = re.sub(rf"(?m)^(\|\s*{tier}\s*\|\s*){enabled}(\s*\|)", r"\1L5\2", maturity)
    assert unrun_tier(moved)[1] != limit, f"control: the level tier {tier} enables, moved alone, goes unreported"


if __name__ == "__main__":
    sys.exit(main(globals(), "Shared rule tests"))
