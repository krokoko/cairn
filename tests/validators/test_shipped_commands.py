#!/usr/bin/env python3
"""Checks that hold for every command block the skills ship. Tests of one command live in the module of its topic."""

from __future__ import annotations

import re
import subprocess
import sys

from shipped import READINESS, VERIFICATION, blocks, main

# A block that holds a <placeholder> is a form to fill in, not a command to run: the shell reads `<` as a redirect.
PLACEHOLDER = re.compile(r"<[a-z][a-z0-9 _-]*>")


def shipped_blocks() -> list[tuple[str, str]]:
    """Every fenced shell block of the skills and their references, with a name that says where it is."""
    return [
        (f"{path.parent.name}/{path.name}#{index}", body)
        for skills in (READINESS, VERIFICATION)
        for path in sorted(skills.rglob("*.md"))
        for index, body in enumerate(blocks(path))
    ]


def test_shell_blocks_parse() -> None:
    found = shipped_blocks()
    assert len(found) >= 25, f"the skills ship more shell blocks than the {len(found)} found: the fence pattern no longer matches them"
    for name, body in found:
        if PLACEHOLDER.search(body):
            continue
        done = subprocess.run(["bash", "-n", "-c", body], capture_output=True, text=True, check=False)
        assert done.returncode == 0, f"{name} is not valid shell: {done.stderr.strip()}"


if __name__ == "__main__":
    sys.exit(main(globals(), "Shipped command tests"))
