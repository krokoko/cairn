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

from shipped import READINESS, after, block, line, main, run, shell, tree

SKILL = READINESS / "assess-readiness" / "SKILL.md"
SPEC = READINESS / "assess-readiness" / "references" / "spec-first-artifacts.md"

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
        listed = paths(run(command("Requirement files with stable IDs"), root))
    assert listed == sorted({**REQUIREMENT_FILES, **named}), f"the list is every requirement file and nothing else: {listed}"


def test_content_checks_read_every_listed_file() -> None:
    with tree(CHECKOUT) as root:
        ears, statements = (int(count) for count in run(command("EARS-shaped criteria"), root))
        vague = run(command("Unmeasurable terms and open questions"), root)
    # REQ-001 and the bugfix file each hold one When ... shall statement; REQ-002 and REQ-003 have no keyword.
    assert ears == 2, f"EARS-shaped statements in the requirement files: {ears}"
    assert statements == 5, f"shall and must statements in the requirement files: {statements}"
    found = sorted(text.split(":", 2)[:2] for text in vague)
    assert found == [["./spec/requirements/REQ-001.md", "5"], ["./spec/requirements/REQ-001.md", "6"]], f"the word fast and the TBD of REQ-001: {vague}"


def test_tag_search_reads_tests_and_scenarios_only() -> None:
    with tree(CHECKOUT) as root:
        tagged = run(command("Requirement tags in tests"), root)
    files = paths(text.split(":", 1)[0] for text in tagged)
    assert files == sorted(TAGGED), f"the five tagged tests and the scenario, no requirement file and no other file: {files}"
    assert all(re.fullmatch(r"\./[^:]+:1:.*REQ-00[12]", text) for text in tagged), f"each line is file:line:text: {tagged}"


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
        tagged = run(command("Requirement tags in tests"), root)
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
