#!/usr/bin/env python3
"""The requirement commands of the readiness skill, run as the references give them on fixture trees.

Category 2.8 and the spec-first cap are decided on what these commands print, so each test builds a small
repository, runs the command read from the reference and compares what it prints with what the files hold.
"""

from __future__ import annotations

import functools
import re
import shutil
import sys
from pathlib import Path
from typing import Iterable

from shipped import READINESS, after, block, blocks, git, line, main, run, shell, span, tree

SKILL = READINESS / "assess-readiness" / "SKILL.md"
SPEC = READINESS / "assess-readiness" / "references" / "spec-first-artifacts.md"
QUALITY = READINESS / "assess-readiness" / "references" / "requirement-quality.md"
CATEGORIES = READINESS / "assess-readiness" / "references" / "category-definitions.md"
ACTIONS = READINESS / "generate-roadmap" / "references" / "improvement-actions.md"

# One requirement file in each place the checkout example keeps them, five tagged tests in the places Step 1 of
# the skill looks for tests, one tagged scenario, and files that no requirement command may read.
REQUIREMENT_FILES = {
    "spec/requirements/REQ-001.md": (
        "---\nid: REQ-001\n---\nWhen a shopper submits an empty cart, the system shall reject the order.\nThe page must be fast.\nRetry policy: TBD\n"
    ),
    "requirements/REQ-002.md": "---\nid: REQ-002\n---\nThe system shall keep an audit log.\n",
    ".kiro/specs/x/bugfix.md": "WHEN the cart is empty THE SYSTEM SHALL show a message\n",
    "tests/requirements/REQ-003.md": "---\nid: REQ-003\n---\nThe system shall log every refund.\n",
}
TAGGED = {
    "tests/test_checkout.py": "# @REQ-001, also REQ-001\n",
    "src/test/java/com/acme/checkout/CheckoutTest.java": "// REQ-001\n",
    "__tests__/checkout.test.ts": "// REQ-001\n",
    "src/checkout/checkout.test.ts": "// REQ-001\n",
    "internal/checkout/checkout_test.go": "// REQ-002\n",
    "features/checkout.feature": "@REQ-001\nFeature: Checkout\n",
}
# ponytail: the binary files here and in BESIDE only bite where grep reports a binary match on standard output
# (BSD grep, GNU grep before 3.5); a newer GNU grep reports it on standard error, where no test looks.
NOT_READ = {
    "README.md": "When in doubt, the reader must ask. Answers are fast, etc. TBD. See REQ-001.\n",
    "src/checkout/checkout.ts": "// REQ-001\n",
    "tests/fixtures/blob.bin": "REQ-001\x00\x01\n",
    "node_modules/pkg/requirements/REQ-900.md": "When installed, the package shall be ignored. TBD\n",
    "node_modules/pkg/tests/pkg.test.js": "// REQ-900\n",
    "vendor/lib/REQ-901.md": "The library must be ignored.\n",
    "vendor/lib/lib_test.go": "// REQ-901\n",
    ".git/info/requirements/REQ-902.md": "The system shall be ignored.\n",
}
CHECKOUT = {**REQUIREMENT_FILES, **TAGGED, **NOT_READ}

# Requirements kept beside the code, in a layout the root README declares: two in package documentation, two in a
# README beside the code, one test for the first of each pair, and IDs elsewhere that only look like those four.
BESIDE = {
    "README.md": (
        "Requirements are kept in the package documentation under src/main/java (R<n>.<n>) and in services/billing/README.md (BILL-<n>).\n"
        "R9.9 and BILL-99 show the form: they are not requirements.\n"
    ),
    "src/main/java/com/acme/checkout/package-info.java": (
        "/**\n * R1.1 When a shopper submits an empty cart, the checkout shall reject the order.\n"
        " * R1.10 When a shopper pays, the checkout shall send a receipt.\n */\npackage com.acme.checkout;\n"
    ),
    "src/test/java/com/acme/checkout/CheckoutTest.java": '@DisplayName("R1.1 rejects an empty cart")\nclass CheckoutTest {}\n',
    "services/billing/README.md": (
        "BILL-1: When an invoice is paid, the service shall mark it settled.\nBILL-2: When an invoice is void, the service shall refuse payment.\n"
    ),
    "services/billing/billing.test.ts": "test('BILL-1 marks a paid invoice settled', () => {});\n",
    "src/test/java/com/acme/checkout/ReceiptTest.java": '@DisplayName("R1.100 prints a receipt")\nclass ReceiptTest {}\n',
    "services/billing/refunds.test.ts": "test('BILL-10 refunds a settled invoice', () => {});\n// XR1.1 and ERROR1.10 are log codes\n",
    "src/main/java/com/acme/checkout/logo.bin": "R5.5\x00\x01\n",
    "docs/notes.md": "R7.7 is an idea, not a requirement.\n",
}
BESIDE_IDS, BESIDE_LOCATION = r"R[0-9]+\.[0-9]+|BILL-[0-9]+", "src/main/java services/billing/README.md"


def command(marker: str, ids: str | None = None, location: str | None = None) -> str:
    """The command under the comment that holds the marker, after the lines that define the two file lists and ids.

    With ids and a location the command is filled in for a layout declared beside the code, the way the reference
    tells its reader to: ids set to the declared form, and the form it gives written in place of reqfiles.
    """
    setup, body = after(SPEC, "Run the block as one command"), after(SPEC, marker)
    if ids is not None:
        setup, changed = re.subn(r"(?m)^ids='[^']*'$", lambda _: f"ids='{ids}'", setup)
        assert changed == 1, f"one line of the block sets ids: {changed}"
    if location is not None:
        form = span(SPEC, "find <location>")
        assert body.count("reqfiles") == 1, "the command reads the requirement files in one place"
        body = body.replace("reqfiles", form.replace("<location>", location))
    return setup + "\n" + body


def paths(lines: Iterable[str]) -> list[str]:
    """Sorted paths without the ./ that each one starts with."""
    return sorted(text[2:] if text.startswith("./") else text for text in lines)


def listing(lines: list[str]) -> tuple[list[str], str]:
    """A list as the commands print it: the sample, and the last line, which gives the total and says what it counts."""
    assert lines and re.fullmatch(r"\d+ .+ in total", lines[-1]), f"the last line gives the total: {lines[-1:]}"
    return lines[:-1], lines[-1]


def links(lines: list[str]) -> tuple[dict[str, int], str]:
    """What the link command prints: the number of test files for each requirement ID, then its last line."""
    assert lines, "the link command prints its totals even where it finds no ID"
    return {text.rsplit(" ", 1)[0]: int(text.rsplit(" ", 1)[1]) for text in lines[:-1]}, lines[-1]


def copies(directory: str) -> dict[str, str]:
    """The requirement files, the tagged tests and the scenario of the checkout example once more, below a directory."""
    return {f"{directory}/{name}": text for name, text in {**REQUIREMENT_FILES, **TAGGED}.items()}


def everything(root: Path) -> tuple[str, ...]:
    """Every line the commands of the two references print on a tree, sorted: the discovery block, then the toolkit layout search."""
    # ponytail: sorted, because git and find list the same files in another order. Two trees compare equal that way only
    # while every list is shorter than the sample its command prints, as in the checkout example: a longer list is cut
    # at other files.
    return tuple(sorted(run(block(SPEC, "reqfiles()"), root) + run(after(QUALITY, "Spec-driven toolkit layouts"), root)))


@functools.lru_cache(maxsize=None)
def checkout_alone() -> tuple[str, ...]:
    """What the commands print on the checkout example where it is not a git repository; the tests of each command pin these lines."""
    with tree(CHECKOUT) as root:
        printed = everything(root)
    totals = {"4 requirement files in total", "1 feature files in total", "6 tagged lines in total", "1 files in total"}
    assert totals <= set(printed), f"the commands read the checkout example: {printed}"
    return printed


def test_one_list_holds_every_requirement_file() -> None:
    # The places the artifact table names beside the checkout example, and files of those layouts that hold no requirement.
    named = {
        "docs/requirements/checkout.md": "The system shall take card payments.\n",
        ".kiro/specs/x/requirements.md": "WHEN a card is declined THE SYSTEM SHALL say why\n",
        "specs/001-checkout/spec.md": "- **FR-001**: System MUST let a shopper pay by card\n",
        "openspec/specs/checkout/spec.md": "### Requirement: Card payment\nThe system SHALL take card payments.\n",
    }
    others = {".kiro/specs/x/design.md": "The design shall be simple.\n", "specs/001-checkout/plan.md": "The plan must be short.\n"}
    with tree({**CHECKOUT, **named, **others}) as root:
        listed, total = listing(run(command("Requirement files with stable IDs"), root))
    assert paths(listed) == sorted({**REQUIREMENT_FILES, **named}), f"the list is every requirement file and nothing else: {listed}"
    assert total == "8 requirement files in total", total


def test_content_checks_read_every_listed_file() -> None:
    with tree(CHECKOUT) as root:
        ears, statements = (int(count) for count in run(command("EARS-shaped criteria"), root))
        undecided = listing(run(command("Open questions"), root))
        vague = listing(run(command("Unmeasurable terms"), root))
    # REQ-001 and the bugfix file each hold one When ... shall statement; REQ-002 and REQ-003 have no keyword.
    assert ears == 2, f"EARS-shaped statements in the requirement files: {ears}"
    assert statements == 5, f"shall and must statements in the requirement files: {statements}"
    assert undecided == (["./spec/requirements/REQ-001.md:6:Retry policy: TBD"], "1 open questions in total"), f"the TBD of REQ-001: {undecided}"
    assert vague == (["./spec/requirements/REQ-001.md:5:The page must be fast."], "1 unmeasurable terms in total"), f"the word fast of REQ-001: {vague}"


def test_open_questions_and_unmeasurable_terms_are_counted_in_full() -> None:
    # The report takes one number from each command: more lines than the sample shows must still be counted.
    files = {
        "docs/requirements/limits.md": "".join(f"Limit {number}: TBD\n" for number in range(1, 31)),
        "docs/requirements/pages.md": "".join(f"Page {number} shall be fast.\n" for number in range(1, 23)),
    }
    with tree(files) as root:
        undecided, open_questions = listing(run(command("Open questions"), root))
        vague, unmeasurable = listing(run(command("Unmeasurable terms"), root))
    assert open_questions == "30 open questions in total" and len(undecided) == 20, f"30 TBD lines, 20 of them shown: {open_questions}, {len(undecided)} shown"
    assert unmeasurable == "22 unmeasurable terms in total" and len(vague) == 20, f"22 lines with fast, 20 of them shown: {unmeasurable}, {len(vague)} shown"
    assert all("limits.md" in text for text in undecided) and all("pages.md" in text for text in vague), "each command has its own pattern"


def test_every_cut_list_says_how_many_lines_there_are() -> None:
    files = {f"specs/{number:03d}-feature/spec.md": f"- **FR-{number:03d}**: System MUST do thing {number}\n" for number in range(1, 26)}
    files.update({f"features/f{number}.feature": f"@REQ-{number}\nFeature: {number}\n" for number in range(1, 26)})
    with tree(files) as root:
        layouts = run(after(QUALITY, "Spec-driven toolkit layouts"), root)  # two lists: the files, then the lines that hold an ID
        split = next((index for index, text in enumerate(layouts) if text.endswith("in total")), len(layouts) - 1) + 1
        printed = {
            "requirement files": (run(command("Requirement files with stable IDs"), root), 20),
            "feature files": (run(command("Executable acceptance (Gherkin)"), root), 20),
            "tagged lines": (run(command("Requirement tags in tests"), root), 15),
            "toolkit files": (layouts[:split], 20),
            "toolkit ID lines": (layouts[split:], 15),
        }
    for name, (lines, shown) in printed.items():
        sample, total = listing(lines)
        assert len(sample) == shown and total.startswith("25 "), f"{name}: 25 lines, {shown} of them shown: {len(sample)} shown, {total!r}"
    # A list that a later edit cuts with head or tail would lose its total again.
    for path in (SPEC, QUALITY):
        for body in blocks(path):
            assert not re.search(r"\|\s*(head|tail)\b", body), f"{path.name}: a command pipes into head or tail, so what it prints is cut without a total"


def test_tag_search_reads_tests_and_scenarios_only() -> None:
    with tree(CHECKOUT) as root:
        tagged, total = listing(run(command("Requirement tags in tests"), root))
    files = paths(text.split(":", 1)[0] for text in tagged)
    assert files == sorted(TAGGED), f"the five tagged tests and the scenario, no requirement file and no other file: {files}"
    assert all(re.fullmatch(r"\./[^:]+:1:.*REQ-00[12]", text) for text in tagged), f"each line is file:line:text: {tagged}"
    assert total == "6 tagged lines in total", total


def test_tag_search_covers_the_test_patterns_of_step_1() -> None:
    patterns = re.findall(r"`([^`]+)`", line(SKILL, "- Find tests ("))
    assert len(patterns) >= 9, f"Step 1 names fewer test patterns than before: {patterns}"
    # ponytail: one file per pattern, a directory pattern as a file in it and a name pattern with x for each *;
    # a pattern with another wildcard needs its own rule here.
    files = {
        (f"{pattern}case.txt" if pattern.endswith("/") else f"pkg{number}/{pattern.replace('*', 'x')}"): f"REQ-{number}\n"
        for number, pattern in enumerate(patterns, start=100)
    }
    with tree(files) as root:
        tagged, _ = listing(run(command("Requirement tags in tests"), root))
    found = paths(text.split(":", 1)[0] for text in tagged)
    assert found == sorted(files), f"a file for each test pattern of Step 1 {patterns}: {found}"


def test_link_command_counts_the_test_files_that_cite_each_id() -> None:
    with tree(CHECKOUT) as root:
        cited, total = links(run(command("Each requirement ID"), root))
    # REQ-001: four tests and the scenario, the test that names it twice counted once. A source file, the README,
    # a binary fixture and the requirement file kept under tests/ are not tests that cite an ID.
    assert cited == {"REQ-001": 5, "REQ-002": 1, "REQ-003": 0}, f"test and scenario files per requirement ID: {cited}"
    assert total == "3 requirement IDs in total, 2 cited by a test or scenario", total
    many = {f"docs/requirements/r{number}.md": f"REQ-{number:03d}\n" for number in range(1, 26)}
    many.update({f"tests/t{number}_test.py": f"# REQ-{number:03d}\n" for number in range(1, 8)})
    with tree(many) as root:
        cited, total = links(run(command("Each requirement ID"), root))
    assert len(cited) == 20 and total == "25 requirement IDs in total, 7 cited by a test or scenario", f"25 IDs, 20 of them shown: {len(cited)} shown, {total!r}"


def test_link_command_follows_a_declared_layout() -> None:
    with tree(BESIDE) as root:
        undeclared = links(run(command("Each requirement ID"), root))
        cited, total = links(run(command("Each requirement ID", BESIDE_IDS, BESIDE_LOCATION), root))
        tagged, _ = listing(run(command("Requirement tags in tests", BESIDE_IDS), root))
    assert undeclared == ({}, "0 requirement IDs in total, 0 cited by a test or scenario"), f"as written, the command reads the default layout only: {undeclared}"
    # Whole IDs: the tests for R1.100 and BILL-10, and the codes XR1.1 and ERROR1.10, cite none of the four.
    # The IDs in the root README and in docs/ are outside the declared location; the binary file in it holds none.
    assert cited == {"R1.1": 1, "R1.10": 0, "BILL-1": 1, "BILL-2": 0}, f"test files per declared requirement ID: {cited}"
    assert total == "4 requirement IDs in total, 2 cited by a test or scenario", total
    files = paths({text.split(":", 1)[0] for text in tagged})
    assert files == sorted(name for name in BESIDE if "Test.java" in name or ".test." in name), f"the tag search follows ids and prints tests only: {files}"


def test_every_place_accepts_a_test_that_carries_the_requirement_id() -> None:
    # Whether such a test counts must not depend on which sentence the reader gives more weight.
    places = {
        SPEC: ("| **Executable acceptance criteria** |", "| **51–75** |"),
        CATEGORIES: ("| Executable acceptance criteria |",),
        SKILL: ("- Executable acceptance criteria (",),
        ACTIONS: ("| Write acceptance criteria as ",),
    }
    for path, starts in places.items():
        for start in starts:
            assert "whose name or tag carries" in line(path, start), f"{path.name}, {start!r}: a test whose name or tag carries the requirement ID counts beside a scenario"
    # Requirements kept beside the code count only where they are declared, and every list of places says so.
    text = " ".join(SPEC.read_text(encoding="utf-8").split())
    for sentence in (
        "count as requirement files on one condition: the root README or an instruction file says where they are kept and what their IDs look like.",
        "Do not count a layout that is not declared there: never infer one from ID-shaped strings in code, comments or test names.",
        "count as requirement files, and so do requirements kept beside the code in a declared layout.",
    ):
        assert sentence in text, f"spec-first-artifacts.md: {sentence!r}"
    for path, start in ((SPEC, "| **Stable requirement IDs** |"), (CATEGORIES, "| Stable requirement IDs |"), (SKILL, "- **Spec-first artifacts**:")):
        found = line(path, start)
        assert "beside the code" in found and "declare" in found, f"{path.name}, {start!r}: requirements beside the code, where declared"


def test_discovery_block_runs_as_one_command() -> None:
    body = block(SPEC, "reqfiles()")
    cases = (
        (CHECKOUT, "3 requirement IDs in total, 2 cited by a test or scenario"),
        ({"README.md": "An empty project.\n"}, "0 requirement IDs in total, 0 cited by a test or scenario"),
    )
    for files, last in cases:
        with tree(files) as root:
            for name in ("bash", "zsh"):
                if not shutil.which(name):
                    continue
                done = shell(name, body, root)
                assert done.returncode == 0 and not done.stderr, f"{name} on {len(files)} files: exit {done.returncode}, stderr {done.stderr.strip()!r}"
            assert run(body, root)[-1] == last, f"as written the block reads the default layout, down to its last command: {last!r}"


def test_nested_checkout_is_not_read() -> None:
    # An agent worktree is a full copy of the repository in a directory below its root: read, it doubles every count.
    with tree({**CHECKOUT, **copies("worktrees/task")}) as root:
        git(root / "worktrees" / "task", "init", "-q", "-b", "main")
        git(root, "init", "-q", "-b", "main")
        printed = everything(root)
        listed = run(after(SPEC, "Run the block as one command") + "\nallfiles", root)
    assert printed == checkout_alone(), f"every command prints what it prints without the nested checkout: {printed}"
    named = [text for text in listed if "worktrees" in text]
    assert listed and not named, f"the list of files holds nothing of the nested checkout, not even its directory: {named}"


def test_ignored_directory_is_not_read() -> None:
    # Build output holds copies of the tests, and often of the documentation.
    with tree({**CHECKOUT, ".gitignore": "build/\n", **copies("build")}, commit=True) as root:
        printed = everything(root)
    assert printed == checkout_alone(), f"every command prints what it prints without the ignored directory: {printed}"


def test_untracked_file_that_is_not_ignored_is_read() -> None:
    # A requirement written since the last commit counts. Its name holds a letter that git prints quoted and escaped
    # unless it is asked for the name as it is: no program could open the file under the quoted name.
    # ponytail: one letter outside ASCII stands for every name git quotes. A name that holds a line break is still
    # read as two paths, because the list has one path per line.
    name = "requirements/REQ-004 paiement diff\u00e9r\u00e9.md"
    with tree(CHECKOUT, commit=True) as root:
        (root / name).write_text("---\nid: REQ-004\n---\nThe system shall take deferred payments. TBD\n", encoding="utf-8")
        listed, total = listing(run(command("Requirement files with stable IDs"), root))
        undecided, _ = listing(run(command("Open questions"), root))
        cited, _ = links(run(command("Each requirement ID"), root))
    assert f"./{name}" in listed and total == "5 requirement files in total", f"the new file is listed with the four committed ones: {listed}, {total!r}"
    assert f"./{name}:4:The system shall take deferred payments. TBD" in undecided, f"the new file is read under its name: {undecided}"
    assert cited.get("REQ-004") == 0, f"its ID is counted, with no test yet: {cited}"


def test_tree_that_is_not_a_git_repository_is_read_the_same() -> None:
    # Same files, same lines, same form of path: outside a git work tree the commands walk the tree.
    with tree(CHECKOUT, commit=True) as root:
        committed = everything(root)
    assert checkout_alone() == committed, f"the checkout example prints the same lines in a git repository and outside one: {committed}"
    # Not a work tree either: a plain directory inside a repository that ignores it (a home directory kept in git).
    # git answers there and lists no file.
    with tree({".gitignore": "*\n", **copies("project")}) as root:
        git(root, "init", "-q", "-b", "main")
        inside = everything(root / "project")
    assert inside == checkout_alone(), f"a directory that the repository around it ignores is walked: {inside}"


def test_toolkit_search_takes_the_same_list() -> None:
    # The toolkit layout search runs alone, so its block defines allfiles again: one text for both.
    found = [re.findall(r"(?ms)^allfiles\(\) \{.*?; \}$", "\n".join(blocks(path))) for path in (SPEC, QUALITY)]
    assert len(found[0]) == 1 and found[0] == found[1], f"allfiles is defined once in each block, with the same text: {found}"


if __name__ == "__main__":
    sys.exit(main(globals(), "Requirement command tests"))
