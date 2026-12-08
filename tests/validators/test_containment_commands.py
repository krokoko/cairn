#!/usr/bin/env python3
"""The bypass search of the readiness containment reference, run on a fixture tree.

A hit is a blocker at any autonomy level, so a hit in a copy of the repository is a false blocker.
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
    }
    with tree(files) as root:
        found = sorted(text.split(":", 1)[0] for text in run(after(CONTAINMENT, "flags and modes that switch containment off"), root))
    assert found == [".claude/settings.json", "scripts/agent.sh"], f"the two hits of the repository, none from the copy under .claude/worktrees: {found}"


if __name__ == "__main__":
    sys.exit(main(globals(), "Containment command tests"))
