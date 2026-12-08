#!/usr/bin/env python3
"""Checks that hold across the commands the skills ship. Tests of one command live in the module of its topic."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys

from shipped import READINESS, VERIFICATION, after, blocks, line, main, run, shell, span, tree

# A block that holds a <placeholder> is a form to fill in, not a command to run: the shell reads `<` as a redirect.
PLACEHOLDER = re.compile(r"<[a-z][a-z0-9 _-]*>")
GH = re.compile(r"(?m)(^|[|;&({])\s*gh\s")  # gh where a command starts: it reads GitHub, which a test has no access to
# The blocks that cannot run as written, each with its reason. Every other block is run in an empty repository.
LEFT_OUT = {
    "assess-readiness/references/collaboration-metrics.md#0": "calls gh for the pull requests of the repository",
    "assess-verification/references/gate-integrity.md#0": "calls gh for the review history of the repository",
    "assess-verification/references/verification-effectiveness-signals.md#0": "placeholders for a workflow, a run, a job and an artifact, and calls gh",
    "detect-ai-smells/references/git-history-signals.md#5": "a placeholder for a pull request number, and calls gh",
}
# What no block may print on stderr. Every git call in the blocks that run either works on one commit or silences its
# own error and says in its comment what it prints then (the default branch is unknown), so a git error here
# is a fault of the command, not of the fixture. A missing file or directory is no fault: grep says so and goes on.
FAULTS = {
    "command not found": "the shell runs a word that is no command",
    "syntax error": "bash or awk cannot parse the command",
    "parse error": "zsh cannot parse the command",
    "fatal:": "a git command fails in a repository with one commit and no remote",
    "usage:": "a program rejects its options and prints how to call it",
    "Usage:": "a program rejects its options and prints how to call it",
    "invalid option": "a program rejects an option",
    "illegal option": "a program rejects an option",
}
SIGNALS = VERIFICATION / "assess-verification" / "references" / "verification-effectiveness-signals.md"
PROOFS = VERIFICATION / "detect-ai-smells" / "references" / "detection-patterns-gates-proofs.md"
REVIEW = VERIFICATION / "design-strategy" / "references" / "review-gate-design.md"


def shipped_blocks() -> list[tuple[str, str]]:
    """Every fenced shell block of the skills and their references, named by its file under the skills directory."""
    return [
        (f"{path.relative_to(skills).as_posix()}#{index}", body)
        for skills in (READINESS, VERIFICATION)
        for path in sorted(skills.rglob("*.md"))
        for index, body in enumerate(blocks(path))
    ]


def test_shell_blocks_parse() -> None:
    found = shipped_blocks()
    # Every fence that names what its block holds names a shell, which the tests read, or a format that holds no command.
    opened = [
        info.strip()
        for skills in (READINESS, VERIFICATION)
        for path in sorted(skills.rglob("*.md"))
        for info in re.findall(r"(?m)^```([^`\n]+)$", path.read_text(encoding="utf-8"))
    ]
    unread = sorted(set(opened) - {"bash", "sh", "shell", "markdown", "toml", "yaml"})
    assert not unread, f"a fenced block is neither a shell block nor a data block, so no test reads it: {unread}"
    fences = sum(info in ("bash", "sh", "shell") for info in opened)
    assert found and len(found) == fences, f"{fences} fences open a shell block and the fence pattern finds {len(found)}"
    for name, body in found:
        if PLACEHOLDER.search(body):
            continue
        done = subprocess.run(["bash", "-n", "-c", body], capture_output=True, text=True, check=False)
        assert done.returncode == 0, f"{name} is not valid shell: {done.stderr.strip()}"


def faults(script: str) -> list[str]:
    """What goes wrong when the script runs in a repository of one empty commit, in bash and in zsh; nothing when it runs to its end."""
    with tree({}, commit=True) as root:
        try:
            run(script, root)  # no glob that matches nothing, and the same output in both shells
        except AssertionError as exc:
            return [str(exc)]
        found = []
        for name in ("bash", "zsh"):
            if shutil.which(name):
                printed = shell(name, script, root).stderr
                found += [f"in {name}, {reason}: {printed.strip()}" for fault, reason in FAULTS.items() if fault in printed]
        return found


def test_blocks_run_in_an_empty_repository() -> None:
    """Each block runs to its end, in bash and in zsh, where nothing it reads exists: a repository of one empty commit.

    That is where a command first breaks for a user: a glob that matches nothing stops zsh, the default shell on macOS.
    """
    found = dict(shipped_blocks())
    unrunnable = {name for name, body in found.items() if PLACEHOLDER.search(body) or GH.search(body)}
    assert unrunnable == set(LEFT_OUT), (
        f"LEFT_OUT lists the blocks that hold a placeholder or call gh, each with its reason: "
        f"add {sorted(unrunnable - set(LEFT_OUT))}, remove {sorted(set(LEFT_OUT) - unrunnable)}"
    )
    # Controls: the check sees each fault in a command that has it, and none in a command that has none.
    controls = {
        "a glob passed to a program": "grep -c FROM Dockerfile*",
        "a loop over a glob": 'for f in .github/workflows/*.yml; do echo "$f"; done',
        "a line that lost its continuation": "grep -rn TODO src 2>/dev/null\n  --include='*.py'",
        "an if that is not closed": "if true; then echo yes",
        "a branch the repository does not have": "git diff --stat origin/main...",
        "an option the program does not know": "git ls-files -Z | wc -l",
    }
    for what, script in controls.items():
        assert faults(script), f"control: {what} goes unseen in {script!r}"
    assert not faults("grep -rn TODO src 2>/dev/null; git log --oneline -1"), "control: a fault is seen in a command that has none"
    failed = [f"{name}: {fault}" for name, body in found.items() if name not in LEFT_OUT for fault in faults(body)]
    assert not failed, f"{len(failed)} faults in the {len(found) - len(LEFT_OUT)} blocks that run:\n" + "\n".join(failed)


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
            content = "".join(f"{before}{match.format(n=n)}\n" for n in numbers)
            # The copy stands for an agent worktree, a second checkout below the root: its lines are not counted.
            with tree({path: content, f".claude/worktrees/task-1/{path}": content}) as root:
                printed = run(command, root)
            kept = numbers[-shown:] if last else numbers[:shown]
            assert printed[-1:] == [f"{total} matches in total"], f"{name}: the last line states the {total} matches: {printed[-1:]}"
            rows = printed[:-1]
            assert len(rows) == len(kept) and all(row.endswith(match.format(n=n)) for row, n in zip(rows, kept)), (
                f"{name}: of {total} matches, the {'last' if last else 'first'} {shown} at most, in order: {rows}"
            )


if __name__ == "__main__":
    sys.exit(main(globals(), "Shipped command tests"))
