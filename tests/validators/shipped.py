"""Helpers that run the commands the skill references ship, as written, on small fixture trees.

A reference is the only place such a command exists, so a test reads the command from the reference
and runs it on files it writes to a temporary directory: an edit that breaks the command breaks the
test. A tree committed under tests/ would be linted by the build, so none is. No model runs.

Not a test module: run.sh runs the test_*.py files beside this one, and each of them imports it.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator

REPO_ROOT = Path(__file__).resolve().parents[2]
READINESS = REPO_ROOT / "plugins" / "codebase-ai-readiness" / "skills"
VERIFICATION = REPO_ROOT / "plugins" / "software-verification" / "skills"
FENCE = re.compile(r"^```(?:bash|sh|shell)[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)


def utf8_locale() -> str:
    """A UTF-8 locale this machine has: for one it lacks, bash prints a warning on standard error."""
    try:
        listed = subprocess.run(["locale", "-a"], capture_output=True, text=True, check=False).stdout.split()
    except OSError:  # no `locale` program: a C library that takes any name
        return "en_US.UTF-8"
    return next((name for name in ("en_US.UTF-8", "en_US.utf8", "C.UTF-8", "C.utf8") if name in listed), "C")


# One environment on every machine: no user git configuration, fixed commit dates, no grep options.
ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "XDG_CONFIG_HOME": os.devnull,  # git reads $XDG_CONFIG_HOME/git/ignore, or ~/.config/git/ignore, whatever GIT_CONFIG_GLOBAL says
    "GIT_AUTHOR_NAME": "fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.com",
    "GIT_COMMITTER_NAME": "fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.com",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
    "LC_ALL": utf8_locale(),
    "TZ": "UTC",
}


def blocks(path: Path) -> list[str]:
    """The fenced shell blocks of a Markdown file, in order."""
    return FENCE.findall(path.read_text(encoding="utf-8"))


def block(path: Path, marker: str) -> str:
    """The one fenced shell block of the file that contains the marker."""
    found = [body for body in blocks(path) if marker in body]
    assert len(found) == 1, f"{path.name}: {len(found)} shell blocks contain {marker!r}"
    return found[0]


def after(path: Path, marker: str) -> str:
    """The command under the comment that contains the marker: the lines up to the next comment or blank line."""
    lines = block(path, marker).splitlines()
    start = next(i for i, text in enumerate(lines) if text.lstrip().startswith("#") and marker in text) + 1
    while lines[start].lstrip().startswith("#"):  # a comment that runs over several lines
        start += 1
    end = next((i for i in range(start, len(lines)) if not lines[i].strip() or lines[i].lstrip().startswith("#")), len(lines))
    return "\n".join(lines[start:end])


def line(path: Path, fragment: str) -> str:
    """The one line of the file that contains the fragment."""
    found = [text for text in path.read_text(encoding="utf-8").splitlines() if fragment in text]
    assert len(found) == 1, f"{path.name}: {len(found)} lines contain {fragment!r}"
    return found[0]


def span(path: Path, start: str) -> str:
    """The one backticked span of the file that starts with the given text (a command written in a sentence)."""
    found = [text for text in re.findall(r"`([^`\n]+)`", path.read_text(encoding="utf-8")) if text.startswith(start)]
    assert len(found) == 1, f"{path.name}: {len(found)} code spans start with {start!r}"
    return found[0]


def inherited() -> dict[str, str]:
    """The caller's environment without GREP_OPTIONS and without any GIT_ variable: git gives a hook, and a command
    run by `git rebase -x` in a linked worktree, GIT_DIR or GIT_INDEX_FILE, and with them every git command of a
    fixture would act on the repository the tests are run from."""
    return {key: value for key, value in os.environ.items() if key != "GREP_OPTIONS" and not key.startswith("GIT_")}


def shells() -> list[str]:
    """bash, and zsh where it is installed. On CI zsh must be there, or no command is run in the shell macOS gives an agent."""
    assert shutil.which("zsh") or not os.environ.get("CI"), "zsh is missing on CI: the commands would be run in bash only"
    return [name for name in ("bash", "zsh") if shutil.which(name)]


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, env={**inherited(), **ENV}, capture_output=True, text=True, check=True)
    return done.stdout


@contextmanager
def tree(files: dict[str, str], commit: bool = False) -> Iterator[Path]:
    """A temporary directory holding the given files; with commit, a git repository with one commit of them."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, content in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(content, encoding="utf-8")
        if commit:
            git(root, "init", "-q", "-b", "main")
            git(root, "add", "-A")
            git(root, "commit", "-q", "--allow-empty", "-m", "fixture")
        yield root


def shell(name: str, script: str, cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """The script in a child shell. bash runs with failglob, so an unmatched glob is an error there as it is in zsh."""
    args = {"bash": ["bash", "-O", "failglob", "-c"], "zsh": ["zsh", "-f", "-c"]}[name]
    return subprocess.run(
        [*args, script], cwd=cwd, env={**inherited(), **ENV, **(env or {})}, capture_output=True, text=True, errors="replace", check=False, timeout=120
    )


def run(script: str, cwd: Path, env: dict[str, str] | None = None) -> list[str]:
    """The lines the script prints, in bash and, where zsh is installed, in zsh too (macOS runs agents' commands in zsh)."""
    printed = None
    for name in shells():
        done = shell(name, script, cwd, env)
        assert "no match" not in done.stderr, f"{name}: a glob that matches nothing stops the command: {done.stderr.strip()}"
        if printed is None:
            printed = done.stdout.splitlines()
        assert done.stdout.splitlines() == printed, f"{name} prints something else than bash: {done.stdout!r} (stderr: {done.stderr.strip()!r})"
    assert printed is not None, "bash is not installed"
    return printed


def main(namespace: dict[str, object], title: str) -> int:
    """Run every test_* function of a module; one PASS or FAIL line per test, as run.sh counts them."""
    tests: list[Callable[[], None]] = [value for name, value in namespace.items() if name.startswith("test_") and callable(value)]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS {test.__name__}")
        except Exception as exc:  # noqa: BLE001 - a crash in one test must count as a failure
            failed += 1
            print(f"FAIL {test.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{title}: {len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0
