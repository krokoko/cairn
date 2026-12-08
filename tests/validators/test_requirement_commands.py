#!/usr/bin/env python3
"""The requirement commands of the readiness skill, run as the references give them on fixture trees.

Category 2.8 and the spec-first cap are decided on what these commands print, so each test builds a small
repository, runs the command read from the reference and compares what it prints with what the files hold.
"""

from __future__ import annotations

import re
import shutil
import sys
from typing import Iterable

from shipped import READINESS, after, block, blocks, line, main, run, shell, tree

SKILL = READINESS / "assess-readiness" / "SKILL.md"
SPEC = READINESS / "assess-readiness" / "references" / "spec-first-artifacts.md"
QUALITY = READINESS / "assess-readiness" / "references" / "requirement-quality.md"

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
    "tests/test_checkout.py": "# @REQ-001\n",
    "src/test/java/com/acme/checkout/CheckoutTest.java": "// REQ-001\n",
    "__tests__/checkout.test.ts": "// REQ-001\n",
    "src/checkout/checkout.test.ts": "// REQ-001\n",
    "internal/checkout/checkout_test.go": "// REQ-002\n",
    "features/checkout.feature": "@REQ-001\nFeature: Checkout\n",
}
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


def command(marker: str) -> str:
    """The command under the comment that holds the marker, after the lines that define the two file lists."""
    return after(SPEC, "Run the block as one command") + "\n" + after(SPEC, marker)


def paths(lines: Iterable[str]) -> list[str]:
    """Sorted paths without the ./ that find puts before each one."""
    return sorted(text[2:] if text.startswith("./") else text for text in lines)


def listing(lines: list[str]) -> tuple[list[str], str]:
    """A list as the commands print it: the sample, and the last line, which gives the total and says what it counts."""
    assert lines and re.fullmatch(r"\d+ .+ in total", lines[-1]), f"the last line gives the total: {lines[-1:]}"
    return lines[:-1], lines[-1]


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


def test_discovery_block_runs_as_one_command() -> None:
    body = block(SPEC, "reqfiles()")
    for files in (CHECKOUT, {"README.md": "An empty project.\n"}):
        with tree(files) as root:
            for name in ("bash", "zsh"):
                if not shutil.which(name):
                    continue
                done = shell(name, body, root)
                assert done.returncode == 0 and not done.stderr, f"{name} on {len(files)} files: exit {done.returncode}, stderr {done.stderr.strip()!r}"
            assert run(body, root), "the block prints its counts even where nothing is found"


if __name__ == "__main__":
    sys.exit(main(globals(), "Requirement command tests"))
