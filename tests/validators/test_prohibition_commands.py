#!/usr/bin/env python3
"""The prohibition search of the readiness skill, run as written on fixture trees.

Step 1 of "Enforced prohibitions" in agent-containment.md ships two commands with one pattern: one reads the
instruction files, the other the project skills. Each test reads its command from the reference. The last
tests pin what the report and the score do with the two results.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from shipped import READINESS, after, line, main, run, span, tree

REFS = READINESS / "assess-readiness" / "references"
CONTAINMENT = REFS / "agent-containment.md"
QUALITY = REFS / "instruction-file-quality.md"
SURFACES = REFS / "agent-surfaces.md"
BANDS = REFS / "feedforward-surfaces.md"
TEMPLATE = REFS / "report-template.md"

# A three-line instruction file whose one rule has emphasis on "not", and a project skill that holds five rules
# and one line that forbids nothing.
RULES = [
    "- Never return a database row from a handler.",
    "- Do not log request bodies.",
    "- Don't add an endpoint without an OpenAPI entry.",
    "- Handlers must not call the payment provider directly.",
    "- Disabling the authentication middleware in a test is forbidden.",
]
FRONT = ["---", "name: api-style", "description: |", "  How to write an API handler in this project.", "---", "", "# API style", ""]
SKILL = "\n".join([*FRONT, *RULES, "- Validate every request body against its schema.", ""])
SKILL_PATH = ".claude/skills/api-style/SKILL.md"
FIXTURE = {"AGENTS.md": "# Agents\n\nDo **not** commit secrets.\n", SKILL_PATH: SKILL}

# Other ways to write "do not", "must not" and "don't" that Markdown renders as the same words.
# ponytail: the search reads one line at a time, so a rule whose line breaks between "do" and "not" is still
# not printed; that needs a search over pairs of lines, not a wider pattern.
SPELLINGS = [
    "**Do** not commit secrets.",  # emphasis on the first word
    "**Do** **not** force-push.",  # on each word
    "Do ***not*** edit the lock file by hand.",  # bold and italic: three marks
    "Handlers **must** not call the payment provider.",
    "Handlers must _not_ read the session store.",
    "Don’t push to main.",  # typographic apostrophe
    "Do  not rebase a shared branch.",  # two spaces
]
PLAIN = [
    "Run the tests before every commit.",
    "The label do_not_merge blocks the merge queue.",
    "A donut is not a rule.",
]


def instruction_file_search() -> str:
    return span(CONTAINMENT, "git ls-files -co --exclude-standard -z -- AGENTS.md")


def skill_search() -> str:
    return span(CONTAINMENT, "git ls-files -co --exclude-standard -z -- '.claude/skills/")


def hits(path: str, content: str, wanted: list[str]) -> list[str]:
    """What grep -Hn prints for the wanted lines of a file: path, line number and text, sorted."""
    lines = content.splitlines()
    return sorted(f"{path}:{lines.index(text) + 1}:{text}" for text in wanted)


def fold(path: Path) -> str:
    """The text of a file on one line, so that a sentence can be found wherever it wraps."""
    return " ".join(path.read_text(encoding="utf-8").split())


def test_rule_with_emphasis_on_not_is_printed() -> None:
    with tree(FIXTURE, commit=True) as root:
        printed = run(instruction_file_search(), root)
    assert printed == ["AGENTS.md:3:Do **not** commit secrets."], f"the one rule of AGENTS.md and nothing from the skill, got {printed}"


def test_emphasis_and_typographic_apostrophe_do_not_hide_a_rule() -> None:
    content = "\n".join([*SPELLINGS, *PLAIN, ""])
    with tree({"AGENTS.md": content}, commit=True) as root:
        # In a C locale a bracket expression matches one byte, and the typographic apostrophe is three.
        for locale in ("en_US.UTF-8", "C"):
            printed = sorted(run(instruction_file_search(), root, {"LC_ALL": locale}))
            assert printed == hits("AGENTS.md", content, SPELLINGS), f"LC_ALL={locale}: every spelling and no plain line, got {printed}"


def test_rules_of_a_project_skill_are_printed() -> None:
    with tree(FIXTURE, commit=True) as root:
        printed = sorted(run(skill_search(), root))
    assert printed == hits(SKILL_PATH, SKILL, RULES), f"the five rules of the skill, not its sixth line, nothing from AGENTS.md, got {printed}"


def test_every_skill_directory_is_searched() -> None:
    directories = re.findall(r"`([^`]+)`", line(SURFACES, "| Skills and packaged workflows |"))
    assert len(directories) >= 5, f"agent-surfaces.md lists at least five skill directories, read {directories}"
    files = {f"{directory}deploy/SKILL.md": "# Deploy\n\nNever deploy on a Friday.\n" for directory in directories}
    with tree(files, commit=True) as root:
        printed = sorted(run(skill_search(), root))
    assert printed == sorted(f"{name}:3:Never deploy on a Friday." for name in files), f"one rule in each of {directories}, got {printed}"


def test_markdown_of_a_skill_is_searched_and_its_scripts_are_not() -> None:
    # ponytail: Markdown only. A rule that a skill keeps in a script comment or in a file of another type is not
    # read; widen the pathspecs of the command if projects keep rules there.
    files = {
        ".claude/skills/release/SKILL.md": "# Release\n\nLoad `references/rollback.md` before a rollback.\n",
        ".claude/skills/release/references/rollback.md": "# Rollback\n\nNever roll back a migration by hand.\n",
        ".claude/skills/release/scripts/publish.sh": "#!/bin/sh\n# never run this from a laptop\necho 'the tag must not be empty'\n",
    }
    with tree(files, commit=True) as root:
        printed = run(skill_search(), root)
    expected = [".claude/skills/release/references/rollback.md:3:Never roll back a migration by hand."]
    assert printed == expected, f"the rule of the bundled reference and no line of the script, got {printed}"


def test_both_searches_use_one_pattern() -> None:
    searches = [command.partition(" | ")[2] for command in (instruction_file_search(), skill_search())]
    assert searches[0].startswith("xargs -0 grep -HnEi ") and searches[0] == searches[1], f"one search for both file lists, got {searches}"


def test_third_party_skills_are_left_out() -> None:
    """No command can tell where a skill came from: step 1 says which skills to drop and where they are reviewed."""
    assert "Leave out a skill installed or copied from a third party" in fold(CONTAINMENT), "step 1 leaves third-party skills out"
    assert "reviewed like dependencies under `compound-engineering.md`" in fold(CONTAINMENT), "step 1 names where they are reviewed"
    reviewed = "Third-party skills and plugins have a recorded source and version and are reviewed like dependencies"
    assert reviewed in fold(REFS / "compound-engineering.md"), "compound-engineering.md reviews third-party skills like dependencies"


def test_size_of_instruction_files_leaves_skills_out() -> None:
    """Skills are not loaded in every session: they stay out of the size that context bloat is judged on."""
    assert "and skills do not count" in line(QUALITY, "| Context bloat |"), "the context-bloat check leaves skills out"
    size = "\n".join([after(QUALITY, "every instruction file in the tree"), after(QUALITY, "size and revision count per file")])
    with tree(FIXTURE, commit=True) as root:
        printed = run(size, root)
    assert printed == ["AGENTS.md lines=3 commits=1"], f"the instruction file and not the skill, got {printed}"
    # Control: the same command lists a rule file, so a skill would show here if the list read skills.
    with tree({**FIXTURE, ".claude/rules/api.md": "Never log a token.\n"}, commit=True) as root:
        printed = sorted(run(size, root))
    assert printed == [".claude/rules/api.md lines=1 commits=1", "AGENTS.md lines=3 commits=1"], f"the rule file is listed, got {printed}"


def test_report_has_a_count_for_project_skills() -> None:
    assert "once for the instruction files and once for the project skills" in fold(CONTAINMENT), "step 3 asks for both sets of counts"
    row, counts = line(TEMPLATE, "| Feedforward surfaces |"), "enforced N, unenforced N, advisory N"
    for label in ("prohibitions", "prohibitions in project skills"):
        assert f"; {label}: {counts}" in row, f"the Feedforward surfaces row of the template has a place for: {label}"


def test_bands_are_decided_on_the_instruction_files() -> None:
    """Step 3 says that the skill counts are reported and not scored: the band lines must not say otherwise."""
    decided = "Decide the band lines of `feedforward-surfaces.md` on the instruction files; report the skill counts without scoring them."
    assert decided in fold(CONTAINMENT), "step 3 says what the bands are decided on"
    bands = [text for text in BANDS.read_text(encoding="utf-8").splitlines() if "rohibition" in text]
    assert len(bands) == 2, f"two band lines of feedforward-surfaces.md are about prohibitions, found {bands}"
    for text in bands:
        assert "in the instruction files" in text and "skill" not in text, f"a band line reads the instruction files only: {text}"


if __name__ == "__main__":
    sys.exit(main(globals(), "Prohibition command tests"))
