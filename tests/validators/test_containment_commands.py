#!/usr/bin/env python3
"""The bypass search of the readiness containment reference, run on fixture trees.

A hit is a blocker at any autonomy level, so a hit in a copy of the repository is a false blocker,
and a flag or mode the search does not report is a blocker missed.
"""

from __future__ import annotations

import sys

from shipped import READINESS, after, main, run, tree

CONTAINMENT = READINESS / "assess-readiness" / "references" / "agent-containment.md"


def test_bypass_search_leaves_agent_worktrees_out() -> None:
    launch = "claude --dangerously-skip-permissions -p fix\n"
    files = {
        "scripts/agent.sh": launch,
        ".claude/settings.json": '{"permissions": {"defaultMode": "bypassPermissions"}}\n',
        # ponytail: a plain directory stands for a worktree. grep reads files, it does not ask git what a directory is.
        ".claude/worktrees/task-1/scripts/agent.sh": launch,
        ".claude/worktrees/task-1/.claude/settings.json": '{"permissions": {"defaultMode": "bypassPermissions"}}\n',
        "docs/usage.md": "Run the tests with `make test`.\n",
        "scripts/worktrees/launch.sh": launch,  # a directory of that name outside .claude is the repository's own
    }
    with tree(files) as root:
        found = sorted(text.split(":", 1)[0] for text in run(after(CONTAINMENT, "flags and modes that switch containment off"), root))
    expected = [".claude/settings.json", "scripts/agent.sh", "scripts/worktrees/launch.sh"]
    assert found == expected, f"the three hits of the repository, none from the copy under .claude/worktrees: {found}"


def test_bypass_search_reports_each_flag_and_mode() -> None:
    # One line per alternative of the pattern, each in another of the places the command reads.
    hits = {
        ".github/workflows/agent.yml": "      - run: claude --dangerously-skip-permissions -p fix",
        "Makefile": "\tcodex --dangerously-bypass-approvals-and-sandbox exec fix",
        "package.json": '  "scripts": {"agent": "gemini --yolo"}',
        ".codex/config.toml": 'sandbox_mode = "danger-full-access"',
        ".cursor/sandbox.json": '{"type": "insecure_none"}',
        ".devcontainer/devcontainer.json": '{"postStartCommand": "claude --permission-mode bypassPermissions"}',
    }
    with tree({name: text + "\n" for name, text in hits.items()}) as root:
        found = sorted(text.split(":", 1)[0] for text in run(after(CONTAINMENT, "flags and modes that switch containment off"), root))
    assert found == sorted(hits), f"one hit for each flag or mode, each in its place: {found}"


if __name__ == "__main__":
    sys.exit(main(globals(), "Containment command tests"))
