#!/usr/bin/env python3
"""The commands that date a report, read from the three references that give them and run on fixture repositories.

A verification report older than a material change keeps its caps and establishes nothing, and a roadmap or a
strategy names the report it was built on: what these commands print decides both.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from shipped import READINESS, VERIFICATION, git, main, run, span, tree

DATED = (
    READINESS / "assess-readiness" / "references" / "autonomy-levels.md",
    READINESS / "generate-roadmap" / "references" / "roadmap-template.md",
    VERIFICATION / "design-strategy" / "references" / "strategy-report-template.md",
)
REPORT = "verification-report.md"
FILES = {REPORT: "# Verification report\n", "src/a.py": "a = 1\n", "src/b.py": "b = 2\n"}


def filled(path: Path, start: str, **values: str) -> str:
    """The command of the reference that starts with the given text, each <placeholder> replaced by its value."""
    command = span(path, start)
    for name, value in values.items():
        assert f"<{name}>" in command, f"{path.name}: the command has no <{name}> to fill in: {command}"
        command = command.replace(f"<{name}>", value)
    return command


def test_last_commit_of_the_report_is_printed_with_the_files_committed_with_it() -> None:
    for path in DATED:
        command = filled(path, "git log -1 --format='%h %cs%d'", report=REPORT)
        with tree(FILES, commit=True) as root:
            first = git(root, "rev-parse", "--short", "HEAD").strip()
            (root / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
            git(root, "commit", "-q", "-am", "a later change that leaves the report alone")
            printed = run(command, root)
        assert printed[0] == f"{first} 2026-01-01", f"{path.name}: the commit and day of the report, not of the later commit: {printed[:1]}"
        assert sorted(printed[2:-1]) == sorted(FILES), f"{path.name}: the files committed with the report: {printed}"
        assert printed[-1] == "5 lines in total", f"{path.name}: {printed[-1:]}"
        # A report committed with more files than the list shows: 30 lines, and a total that says the list is cut.
        many = {**FILES, **{f"src/f{number:02d}.py": "x = 1\n" for number in range(40)}}
        with tree(many, commit=True) as root:
            printed = run(command, root)
        assert len(printed) == 31 and printed[-1] == "45 lines in total", f"{path.name}: 30 lines shown of 45: {len(printed) - 1} shown, {printed[-1:]}"
        # A report that git holds no commit of: nothing but the total.
        with tree({"src/a.py": "a = 1\n"}, commit=True) as root:
            (root / REPORT).write_text(FILES[REPORT], encoding="utf-8")
            assert run(command, root) == ["0 lines in total"], f"{path.name}: a report that was never committed has no commit line"


def test_changes_since_the_report_are_listed() -> None:
    for path in DATED:
        with tree({**FILES, ".gitignore": "build/\n"}, commit=True) as root:
            commit = git(root, "rev-parse", "--short", "HEAD").strip()
            (root / "src" / "a.py").write_text("a = 2\n", encoding="utf-8")
            git(root, "commit", "-q", "-am", "a later change")
            (root / "src" / "new.py").write_text("new = 1\n", encoding="utf-8")
            (root / "build").mkdir()
            (root / "build" / "out.py").write_text("out = 1\n", encoding="utf-8")
            changed = run(filled(path, "git diff --name-only <commit>", commit=commit), root)
            added = run(span(path, "git ls-files -o --exclude-standard"), root)
        assert changed == ["src/a.py"], f"{path.name}: the file committed after the report: {changed}"
        assert added == ["src/new.py"], f"{path.name}: the new file, not the ignored one: {added}"


def test_files_written_after_the_report_are_listed_by_file_time() -> None:
    def age(root: Path, name: str, seconds: int) -> None:
        os.utime(root / name, (1_800_000_000 + seconds, 1_800_000_000 + seconds))

    for path in DATED:
        newer = filled(path, "git ls-files -z -co --exclude-standard | tr", report=REPORT)
        walk = filled(path, "find . -newer", report=REPORT)
        files = {**FILES, ".gitignore": "build/\n", "src/new file.py": "new = 1\n", "build/out.py": "out = 1\n"}
        for commit in (True, False):  # a git repository, then a plain directory
            with tree(files, commit=commit) as root:
                for name in files:
                    age(root, name, -100)
                age(root, REPORT, 0)
                for name in ("src/b.py", "src/new file.py", "build/out.py"):
                    age(root, name, 100)
                outside = {} if commit else {"GIT_CEILING_DIRECTORIES": str(root.parent)}
                printed = sorted(run(newer if commit else walk, root, outside))
            expected = ["src/b.py", "src/new file.py"] if commit else ["./build/out.py", "./src/b.py", "./src/new file.py"]
            assert printed == expected, f"{path.name}, {'git' if commit else 'no git'}: the files written after the report: {printed}"


if __name__ == "__main__":
    sys.exit(main(globals(), "Report dating command tests"))
