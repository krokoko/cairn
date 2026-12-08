#!/usr/bin/env python3
"""The overall readiness score is the weighted sum of the fifteen category scores.

The report hook recomputes that sum from the rows of a report; run.sh tests what it then prints. This module
checks what the hook and the skill take from the scoring rubric: the weights, and the rule itself, which the
skill states for the clients that run no hook.
"""

from __future__ import annotations

import re
import sys
from decimal import Decimal

from shipped import READINESS, REPO_ROOT, main

HOOK = REPO_ROOT / "plugins" / "codebase-ai-readiness" / "scripts" / "validate-report.sh"
SKILL = READINESS / "assess-readiness" / "SKILL.md"
RUBRIC = SKILL.parent / "references" / "scoring-rubric.md"


def rubric_weights() -> list[tuple[str, Decimal]]:
    """Category and weight of each row of the rubric's Category weights table, in order."""
    table = RUBRIC.read_text(encoding="utf-8").partition("## Category weights")[2].partition("\n## ")[0]
    return [(name.strip(), Decimal(weight)) for name, weight in re.findall(r"^\|([^|\n]+)\|\s*([0-9]+\.[0-9]+)\s*\|", table, re.M)]


def hook_weights() -> list[tuple[str, int]]:
    """Category and weight in hundredths of each entry of the list the hook loops over, in order."""
    # ponytail: read from the text of the hook, so the list has to keep the form `for entry in "Name=N" ...; do`.
    listed = re.search(r"\bfor entry in (.*?); do\n", HOOK.read_text(encoding="utf-8"), re.S)
    assert listed, 'validate-report.sh no longer loops over `for entry in "Name=weight" ...; do`'
    return [(name, int(weight)) for name, weight in re.findall(r'"([^"=]+)=([0-9]+)"', listed.group(1))]


def differences(hook: list[tuple[str, int]], rubric: list[tuple[str, Decimal]]) -> list[str]:
    """Where the weights of the hook are not those of the rubric, name by name (empty when they agree)."""
    ours, theirs = dict(hook), dict(rubric)
    found = [f"{name}: in the hook, not in the rubric" for name in ours if name not in theirs]
    for name, weight in theirs.items():
        if name not in ours:
            found.append(f"{name}: in the rubric, not in the hook")
        elif ours[name] != weight * 100:
            found.append(f"{name}: {ours[name]} hundredths in the hook, {weight} in the rubric")
    return found


def test_hook_weights_are_the_rubric_weights() -> None:
    hook, rubric = hook_weights(), rubric_weights()
    for where, pairs in (("validate-report.sh", hook), ("scoring-rubric.md", rubric)):
        names = [name for name, _ in pairs]
        assert len(names) == 15 and len(set(names)) == 15, f"{where} gives {len(names)} weights for {len(set(names))} categories, not fifteen"
    assert differences(hook, rubric) == [], f"the hook adds up the rows with other weights than the rubric: {differences(hook, rubric)}"
    assert sum(weight for _, weight in rubric) == Decimal("1.00"), "the weights of scoring-rubric.md add up to exactly 1.00"
    assert sum(weight for _, weight in hook) == 100, "the weights of validate-report.sh add up to exactly 100 hundredths"
    # Controls: a weight that is one hundredth off, a category one side lacks and a name spelled another way are each reported.
    moved = [(name, weight + 1 if name == "Documentation" else weight) for name, weight in hook]
    assert differences(moved, rubric) == ["Documentation: 7 hundredths in the hook, 0.06 in the rubric"], "a weight one hundredth off is reported"
    assert differences(hook[1:], rubric) == [f"{rubric[0][0]}: in the rubric, not in the hook"], "a category the hook lacks is reported"
    renamed = [(name.replace("Typing strength", "Types"), weight) for name, weight in hook]
    reported = ["Types: in the hook, not in the rubric", "Typing strength: in the rubric, not in the hook"]
    assert differences(renamed, rubric) == reported, "a renamed category is reported"


def test_skill_and_rubric_state_the_rule_the_hook_checks() -> None:
    # Whitespace is folded: a re-wrap is no change.
    skill = " ".join(SKILL.read_text(encoding="utf-8").split())
    rubric = " ".join(RUBRIC.read_text(encoding="utf-8").split())
    # The rule the hook recomputes: the formula and the rounding, as the rubric gives them.
    calculation = rubric.partition("## Score calculation")[2]
    for phrase in ("overall_score = sum(category_score[i] * weight[i]) for i in categories", "Round to the nearest integer; a half rounds up (55.5 gives 56)."):
        assert phrase in calculation, f"scoring-rubric.md, Score calculation: {phrase!r}"
    # Step 4 computes the score that way, and the self-check that ends Step 9 recomputes it from the rows as
    # written: the hook runs in Claude Code only, so in every other client that sentence is the whole check.
    assert "Assign each category a score from 0-100, a whole number:" in skill, "Step 3 asks for whole numbers: the hook adds up nothing else"
    step4 = skill.partition("### Step 4: Calculate overall score")[2].partition("### Step 5:")[0]
    computes = (
        "The overall score is the weighted sum of the 15 category scores, rounded to the nearest integer, a half up (0-100): "
        "multiply each score by its weight in `references/scoring-rubric.md` and add the products. "
        "The Category Breakdown rows of the report carry the same 15 scores."
    )
    assert computes in step4, f"assess-readiness/SKILL.md, Step 4: {computes!r}"
    selfcheck = skill.partition("### Step 9: Write the report")[2].partition("Then re-read the file and confirm:")[2]
    recomputes = (
        "a score that is the weighted sum of those 15 row scores, rounded to the nearest integer, a half up "
        "(add them up again from the rows as written, with the weights of `references/scoring-rubric.md`)"
    )
    assert recomputes in selfcheck, f"assess-readiness/SKILL.md, the self-check that ends Step 9: {recomputes!r}"
    # The score is confirmed before the level, which is read from it.
    level = "level that is above neither the level the score maps to"
    assert selfcheck.index(recomputes) < selfcheck.index(level), "the self-check confirms the score before the level"


if __name__ == "__main__":
    sys.exit(main(globals(), "Readiness score tests"))
