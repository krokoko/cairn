#!/usr/bin/env python3
"""The prohibition search of the readiness skill, run as written on fixture trees.

Step 1 of "Enforced prohibitions" in agent-containment.md ships two commands with one pattern: one reads the
instruction files, the other the project skills. Each test reads its command from the reference. The last
tests pin what the report and the score do with the two results. The `ifiles` function of
instruction-file-quality.md lists the instruction files a second time: the tests of that list are here too.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from shipped import READINESS, after, block, git, line, main, run, shell, span, tree

REFS = READINESS / "assess-readiness" / "references"
CONTAINMENT = REFS / "agent-containment.md"
QUALITY = REFS / "instruction-file-quality.md"
SURFACES = REFS / "agent-surfaces.md"
BANDS = REFS / "feedforward-surfaces.md"
TEMPLATE = REFS / "report-template.md"

# A three-line instruction file whose one rule has emphasis on "not", and a project skill that holds six rules
# and one line that forbids nothing.
RULES = [
    "- Never return a database row from a handler.",
    "- Do not log request bodies.",
    "- Don't add an endpoint without an OpenAPI entry.",
    "- Handlers must not call the payment provider directly.",
    "- Disabling the authentication middleware in a test is forbidden.",
    "- Storing a card number is prohibited.",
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


def searched(command: str, root: Path, env: dict[str, str] | None = None) -> list[str]:
    """The lines a search prints, without the last one, which states how many there are."""
    *found, total = run(command, root, env)
    assert total == f"{len(found)} lines in total", f"the last line states the {len(found)} lines printed: {total!r}"
    return found


def loop(marker: str) -> str:
    """The `ifiles` function and the loop under the comment that holds the marker: two parts of one block."""
    return "\n".join([after(QUALITY, "every instruction file in the tree"), after(QUALITY, marker)])


def hits(path: str, content: str, wanted: list[str]) -> list[str]:
    """What grep -Hn prints for the wanted lines of a file: path, line number and text, sorted."""
    lines = content.splitlines()
    return sorted(f"{path}:{lines.index(text) + 1}:{text}" for text in wanted)


def fold(path: Path) -> str:
    """The text of a file on one line, so that a sentence can be found wherever it wraps."""
    return " ".join(path.read_text(encoding="utf-8").split())


def test_rule_with_emphasis_on_not_is_printed() -> None:
    with tree(FIXTURE, commit=True) as root:
        printed = searched(instruction_file_search(), root)
    assert printed == ["AGENTS.md:3:Do **not** commit secrets."], f"the one rule of AGENTS.md and nothing from the skill, got {printed}"


def test_emphasis_and_typographic_apostrophe_do_not_hide_a_rule() -> None:
    content = "\n".join([*SPELLINGS, *PLAIN, ""])
    with tree({"AGENTS.md": content}, commit=True) as root:
        # In a C locale a bracket expression matches one byte, and the typographic apostrophe is three.
        for locale in ("en_US.UTF-8", "C"):
            printed = sorted(searched(instruction_file_search(), root, {"LC_ALL": locale}))
            assert printed == hits("AGENTS.md", content, SPELLINGS), f"LC_ALL={locale}: every spelling and no plain line, got {printed}"


def test_rules_of_a_project_skill_are_printed() -> None:
    with tree(FIXTURE, commit=True) as root:
        printed = sorted(searched(skill_search(), root))
    assert printed == hits(SKILL_PATH, SKILL, RULES), f"the six rules of the skill, not its last line, nothing from AGENTS.md, got {printed}"


def test_every_instruction_file_format_is_searched() -> None:
    # One file for each path the command names, with a nested one where the path allows it.
    names = [
        "AGENTS.md",
        "services/api/AGENTS.md",
        "CLAUDE.md",
        ".claude/CLAUDE.md",
        "GEMINI.md",
        ".cursorrules",
        ".github/copilot-instructions.md",
        ".github/instructions/api.instructions.md",
        ".claude/rules/api.md",
        ".cursor/rules/api.mdc",
        ".kiro/steering/tech.md",
    ]
    with tree({name: "Never deploy on a Friday.\n" for name in names}, commit=True) as root:
        printed = sorted(searched(instruction_file_search(), root))
    assert printed == sorted(f"{name}:1:Never deploy on a Friday." for name in names), f"one rule in each instruction file, got {printed}"


def test_a_new_file_is_read_and_an_ignored_one_is_not() -> None:
    rule = "Never deploy on a Friday.\n"
    ignore = "build/\n.claude/skills/scratch/\n"
    with tree({"AGENTS.md": rule, ".gitignore": ignore, SKILL_PATH: rule}, commit=True) as root:
        for name in ("services/api/AGENTS.md", "build/AGENTS.md", ".claude/skills/new/SKILL.md", ".claude/skills/scratch/SKILL.md"):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(rule, encoding="utf-8")
        files = [sorted(text.split(":", 1)[0] for text in searched(search, root)) for search in (instruction_file_search(), skill_search())]
    expected = [["AGENTS.md", "services/api/AGENTS.md"], [SKILL_PATH, ".claude/skills/new/SKILL.md"]]
    assert files == expected, f"the committed and the new files, none of the ignored ones, got {files}"


def test_file_below_a_directory_named_with_a_leading_dash_is_read() -> None:
    """Without `--` grep reads such a path as options: it prints no rule of any file, and its message is discarded."""
    files = {"AGENTS.md": "Never commit secrets.\n", "-legacy/AGENTS.md": "Never edit the archive.\n"}
    with tree(files, commit=True) as root:
        printed = sorted(searched(instruction_file_search(), root))
    assert printed == ["-legacy/AGENTS.md:1:Never edit the archive.", "AGENTS.md:1:Never commit secrets."], f"the rule of each file, got {printed}"


def test_block_of_instruction_file_checks_reads_a_file_below_a_leading_dash() -> None:
    """dirname and grep take a path that starts with a dash for an option: the path check and the style search lost every file."""
    files = {"AGENTS.md": "Use camelCase. See `docs/missing.md`.\n", "-legacy/AGENTS.md": "Use snake_case. See `tools/gone.sh`.\n"}
    with tree(files, commit=True) as root:
        printed = run(block(QUALITY, "ifiles()"), root)
    for expected in (
        "-legacy/AGENTS.md lines=1 commits=1",
        "-legacy/AGENTS.md: missing tools/gone.sh",
        "AGENTS.md: missing docs/missing.md",
        "-legacy/AGENTS.md:1:Use snake_case. See `tools/gone.sh`.",
        "AGENTS.md:1:Use camelCase. See `docs/missing.md`.",
    ):
        assert expected in printed, f"{expected!r} is not printed: {printed}"


def test_worktree_whose_link_is_broken_is_not_listed() -> None:
    """git leaves a linked worktree out while the path in its .git file resolves. Once the repository is renamed, or
    mounted under another path, git lists the copy file by file: both lists of instruction files leave .claude/worktrees out."""
    with tree({"AGENTS.md": "Never deploy on a Friday.\n"}, commit=True) as root:
        git(root, "worktree", "add", "-q", ".claude/worktrees/agent", "-b", "agent")
        (root / ".claude/worktrees/agent/.git").write_text(f"gitdir: {root}/renamed/.git/worktrees/agent\n", encoding="utf-8")
        copies = git(root, "ls-files", "-o", "--exclude-standard").splitlines()
        printed = searched(instruction_file_search(), root)
        sizes = run(loop("size and revision count per file"), root)
    assert copies == [".claude/worktrees/agent/AGENTS.md"], f"control: git lists the file of the copy as a new file of the repository: {copies}"
    assert printed == ["AGENTS.md:1:Never deploy on a Friday."], f"the rule of the repository, once, got {printed}"
    assert sizes == ["AGENTS.md lines=1 commits=1"], f"the instruction file of the repository, once, got {sizes}"


def test_outside_a_git_repository_no_file_is_read_and_step_1_says_what_to_record() -> None:
    """A plain directory, such as an unpacked source archive: git lists no file, so each search ends with a total of 0."""
    with tree(FIXTURE) as root:
        outside = {"GIT_CEILING_DIRECTORIES": str(root.parent)}  # git looks no higher, were the temporary directory inside a repository
        for search in (instruction_file_search(), skill_search()):
            assert searched(search, root, outside) == [], "a search reads a file without git: step 1 must stop calling the counts not checked"
            assert "fatal: not a git repository" in shell("bash", search, root, outside).stderr, "git does not say why the list is empty"
    said = re.search(r'not a git repository.{0,120}"not checked"', fold(CONTAINMENT))
    assert said, "step 1 does not say how to record the counts where git lists no file"


def test_every_skill_directory_is_searched() -> None:
    directories = re.findall(r"`([^`]+)`", line(SURFACES, "| Skills and packaged workflows |"))
    assert len(directories) >= 5, f"agent-surfaces.md lists at least five skill directories, read {directories}"
    files = {f"{directory}deploy/SKILL.md": "# Deploy\n\nNever deploy on a Friday.\n" for directory in directories}
    with tree(files, commit=True) as root:
        printed = sorted(searched(skill_search(), root))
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
        printed = searched(skill_search(), root)
    expected = [".claude/skills/release/references/rollback.md:3:Never roll back a migration by hand."]
    assert printed == expected, f"the rule of the bundled reference and no line of the script, got {printed}"


def test_both_searches_use_one_pattern() -> None:
    searches = [command.partition(" | ")[2] for command in (instruction_file_search(), skill_search())]
    assert searches[0].startswith("xargs -0 grep -HnEi ") and searches[0] == searches[1], f"one search for both file lists, got {searches}"


def test_step_1_says_what_the_total_is_for() -> None:
    """A client cuts a long result and shows a part of it: the last line of a search tells how much is missing."""
    said = re.search(r"number of lines it printed.{0,120}read the rest", fold(CONTAINMENT))
    assert said, "step 1 does not say to read the rest where the client shows fewer lines than the total"


def test_third_party_skills_are_left_out() -> None:
    """No command can tell where a skill came from: step 1 says which skills to drop and where they are reviewed."""
    assert "Leave out a skill installed or copied from a third party" in fold(CONTAINMENT), "step 1 leaves third-party skills out"
    assert "reviewed like dependencies under `compound-engineering.md`" in fold(CONTAINMENT), "step 1 names where they are reviewed"
    reviewed = "Third-party skills and plugins have a recorded source and version and are reviewed like dependencies"
    assert reviewed in fold(REFS / "compound-engineering.md"), "compound-engineering.md reviews third-party skills like dependencies"


def test_size_of_instruction_files_leaves_skills_out() -> None:
    """Skills are not loaded in every session: they stay out of the size that context bloat is judged on."""
    assert "and skills do not count" in line(QUALITY, "| Context bloat |"), "the context-bloat check leaves skills out"
    size = loop("size and revision count per file")
    with tree(FIXTURE, commit=True) as root:
        printed = run(size, root)
    assert printed == ["AGENTS.md lines=3 commits=1"], f"the instruction file and not the skill, got {printed}"
    # Control: the same command lists a rule file, so a skill would show here if the list read skills.
    with tree({**FIXTURE, ".claude/rules/api.md": "Never log a token.\n"}, commit=True) as root:
        printed = sorted(run(size, root))
    assert printed == [".claude/rules/api.md lines=1 commits=1", "AGENTS.md lines=3 commits=1"], f"the rule file is listed, got {printed}"


def test_both_lists_of_instruction_files_name_the_same_paths() -> None:
    """agent-containment.md searches the files that instruction-file-quality.md measures."""
    function = after(QUALITY, "every instruction file in the tree").replace("\\\n", " ")
    lists = [text.partition(" -- ")[2].split() for text in (instruction_file_search().partition(" | ")[0], function.partition("; }")[0])]
    assert lists[0] and lists[0] == lists[1], f"one list of paths in both references, got {lists}"


def test_instruction_file_with_a_non_ascii_name_is_measured() -> None:
    """Without -z git prints such a path in quotes, its bytes escaped: the size and path loops then read a file that does not exist."""
    files = {"services/café/AGENTS.md": "# Café\n\nRun `tools/gone.sh` before a release.\n"}
    with tree(files, commit=True) as root:
        sizes = run(loop("size and revision count per file"), root)
        missing = run(loop("paths named in backticks"), root)
    assert sizes == ["services/café/AGENTS.md lines=3 commits=1"], f"the file under its own name, with its size and history, got {sizes}"
    assert missing == ["services/café/AGENTS.md: missing tools/gone.sh"], f"the one path the file names that does not exist, got {missing}"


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
