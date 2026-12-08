#!/usr/bin/env python3
"""Checks that hold across the commands the skills ship. Tests of one command live in the module of its topic."""

from __future__ import annotations

import re
import subprocess
import sys

from shipped import READINESS, VERIFICATION, after, blocks, line, main, run, span, tree

# A block that holds a <placeholder> is a form to fill in, not a command to run: the shell reads `<` as a redirect.
PLACEHOLDER = re.compile(r"<[a-z][a-z0-9 _-]*>")
SIGNALS = VERIFICATION / "assess-verification" / "references" / "verification-effectiveness-signals.md"
PROOFS = VERIFICATION / "detect-ai-smells" / "references" / "detection-patterns-gates-proofs.md"
REVIEW = VERIFICATION / "design-strategy" / "references" / "review-gate-design.md"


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


def test_cut_lists_end_with_their_total() -> None:
    """A list that a command cuts for inspection states how many matches there are in all, cut or not.

    A ranking (`sort -rn | head`) shows its top rows on purpose and states no total.
    """
    job_log = "gh run view --job <job-id> --log"  # the one stand-in: the job log is a file of the fixture
    stamp = "build\tRun tests\t2026-01-01T00:00:00.0000000Z "
    # ponytail: each fixture holds one kind of matching line; which lines a filter matches is not under test here.
    # Name, command, fixture file, text before each match, the match (n numbers it), rows shown, whether they are the last ones.
    cases = (
        ("Kani bounds", after(PROOFS, "Bounds, assumptions and disabled unwinding checks"), "src/harness.rs", "", "kani::assume(x < {n});", 40, False),
        ("obligation tags", span(REVIEW, "grep -rnE '(SAFETY|INVARIANT"), "src/lib.rs", "", "// SAFETY: invariant {n} holds", 20, False),
        ("tested commit", line(SIGNALS, "(HEAD is now at |"), "job.log", stamp, "HEAD is now at {n:07x}", 3, False),
        ("runner counts", line(SIGNALS, "(ok|FAIL)[[:space:]]"), "job.log", stamp, "ok  \texample.com/pkg{n}\t0.01s", 20, True),
    )
    for name, command, path, before, match, shown, last in cases:
        if path == "job.log":
            assert job_log in command, f"{name}: the command reads the job log with `{job_log}`"
            command = command.replace(job_log, "cat job.log")
        for total in (shown + 5, 2):  # more matches than the list shows, then fewer
            numbers = list(range(1, total + 1))
            with tree({path: "".join(f"{before}{match.format(n=n)}\n" for n in numbers)}) as root:
                printed = run(command, root)
            kept = numbers[-shown:] if last else numbers[:shown]
            assert printed[-1:] == [f"{total} matches in total"], f"{name}: the last line states the {total} matches: {printed[-1:]}"
            rows = printed[:-1]
            assert len(rows) == len(kept) and all(row.endswith(match.format(n=n)) for row, n in zip(rows, kept)), (
                f"{name}: of {total} matches, the {'last' if last else 'first'} {shown} at most, in order: {rows}"
            )


if __name__ == "__main__":
    sys.exit(main(globals(), "Shipped command tests"))
