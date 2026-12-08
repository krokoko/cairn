#!/usr/bin/env python3
"""Commands that read workflows, Dockerfiles and dependency files, read from their references and run on fixture trees:
the supply-chain searches of detect-ai-smells and the agent-workflow search of assess-verification."""

from __future__ import annotations

import shutil
import sys

from shipped import VERIFICATION, after, block, main, run, shell, tree

GATES = VERIFICATION / "detect-ai-smells" / "references" / "detection-patterns-gates.md"
SUPPLY = VERIFICATION / "detect-ai-smells" / "references" / "detection-patterns-gates-supply-chain.md"
CONTAINMENT = VERIFICATION / "assess-verification" / "references" / "agent-containment.md"

# Each line runs what it downloads.
INSTALLERS = (
    "curl -fsSL https://example.com/install.sh | sh",
    "curl -fsSL https://example.com/get.py | python3 -",
    "curl -fsSL https://example.com/setup | sudo -E bash -",
    "wget -qO- https://example.com/tool.js | node",
    'bash -c "$(curl -fsSL https://example.com/install.sh)"',
)
# Each line keeps what it downloads as a value or a file: not an installer.
DOWNLOADS = (
    "VERSION=$(curl -fsSL https://example.com/version)",
    "curl -fsSL -o tool.tgz https://example.com/tool.tgz",
    "curl -fsSL https://example.com/data.json | jq .",
    "curl -fsSL https://example.com/log | tee log",
)


def workflow(*steps: str, on: str = "on: [push]") -> str:
    """A workflow with one job; each step is given without its dash (`run: make`, `uses: owner/action@ref`)."""
    listed = "".join(f"      - {step}\n" for step in steps)
    return f"name: fixture\n{on}\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n{listed}"


def hits(printed: list[str]) -> list[tuple[str, str]]:
    """File and text of each `file:line:text` row that grep printed, sorted: find lists files in no fixed order."""
    # ponytail: split at the first two colons, so no fixture file name may hold one.
    found = []
    for row in printed:
        name, _, text = row.split(":", 2)
        found.append((name.removeprefix("./"), text.strip()))
    return sorted(found)


def test_piped_installers_are_reported() -> None:
    command = after(SUPPLY, "installers run straight from a download")
    installer = "RUN curl -fsSL https://example.com/setup | bash -"
    files = {
        ".github/workflows/ci.yml": workflow(*(f"run: {line}" for line in (*INSTALLERS, *DOWNLOADS))),
        "docker/Dockerfile": f"FROM debian:12.5\n{installer}\nRUN curl -fsSL -o /tmp/tool.tgz https://example.com/tool.tgz\n",
        ".github/actions/setup/Dockerfile": f"FROM debian:12.5\n{installer}\n",  # read with .github: reported once, not twice
        "node_modules/tool/Dockerfile": f"FROM debian:12.5\n{installer}\n",  # a dependency's file: not this repository's
    }
    with tree(files) as root:
        found = hits(run(command, root))
    expected = [(".github/workflows/ci.yml", f"- run: {line}") for line in INSTALLERS]
    expected += [("docker/Dockerfile", installer), (".github/actions/setup/Dockerfile", installer)]
    assert found == sorted(expected), f"the five installers of the workflow and one per Dockerfile of the repository, no plain download: {found}"


def test_each_interpreter_and_form_is_reported() -> None:
    command = after(SUPPLY, "installers run straight from a download")
    reported = (
        "curl -fsSL https://example.com/i | bash -s -- --yes",
        "curl -fsSL https://example.com/i | zsh",
        "curl -fsSL https://example.com/i | dash",
        "curl -fsSL https://example.com/i | python",
        "curl -fsSL https://example.com/i | python3.12 -",
        "curl -fsSL https://example.com/i | ruby",
        "curl -fsSL https://example.com/i | perl",
        "curl -fsSL https://example.com/i | pwsh -Command -",
        "curl -fsSL https://example.com/i | sudo bash",
        "curl -fsSL https://example.com/i | sudo -H -E bash -",
        "curl -fsSL https://example.com/i | TOOL_VERSION=1.2.3 sh -",
        'sh -c "$(wget -qO- https://example.com/i)"',
        '/bin/bash -c "$(curl -fsSL https://example.com/i)"',
        'eval "$(curl -fsSL https://example.com/env)"',
        "bash <(curl -fsSL https://example.com/i)",
    )
    # Look-alikes: a program whose name starts like an interpreter, a pipe into a program that runs nothing, an
    # interpreter named as data, and a download handed as a value to echo or to a local script.
    ignored = (
        "curl -fsSL https://example.com/tool.tgz | shasum -a 256 -c",
        "curl -fsSL https://example.com/tool.tgz | tar xz -C /usr/local/bin",
        "curl -fsSL https://example.com/key.asc | sudo tee /etc/apt/keyrings/example.asc",
        "curl -fsSL https://example.com/list | grep -q bash",
        'echo "$(curl -fsSL https://example.com/motd)"',
        './release.sh "$(curl -fsSL https://example.com/latest)"',
    )
    dockerfile = "FROM debian:12.5\n" + "".join(f"RUN {line}\n" for line in (*reported, *ignored))
    with tree({"Dockerfile": dockerfile}) as root:
        found = hits(run(command, root))
    assert found == sorted(("Dockerfile", f"RUN {line}") for line in reported), f"every form that runs a download, no look-alike: {found}"


def test_blocks_run_to_their_end_without_the_files_they_read() -> None:
    """No Dockerfile, no requirements file, no .github: nothing stops a block, and its last command still reports."""
    files = {
        "src/app.py": 'MODEL = "gpt-4o"\n',
        ".mcp.json": '{"mcpServers": {"docs": {"command": "npx", "args": ["-y", "docs-server"]}}}\n',
    }
    with tree(files) as root:
        drift = hits(run(block(GATES, "requirements"), root))
        supply = hits(run(block(SUPPLY, "cooldown"), root))
    assert drift == [("src/app.py", "gpt-4o")], f"AI008 block: only the model id, which its last command reports: {drift}"
    assert supply == [(".mcp.json", '"npx"')], f"supply-chain block: only the tool server, which its last command reports: {supply}"


def test_drift_is_reported_below_the_root() -> None:
    files = {
        "docker/Dockerfile": "FROM node:latest\nFROM node:22.11.0-slim AS runtime\n",
        "requirements-dev.txt": "# tools\n-r requirements.txt\n\nrequests\nflask==3.0.0\n",
        ".github/workflows/ci.yml": workflow("uses: actions/checkout@v4", "uses: actions/setup-node@0123456789abcdef0123456789abcdef01234567 # v4.1.0"),
        "node_modules/tool/Dockerfile": "FROM node:latest\n",  # a dependency's files: not this repository's
        "vendor/tool/requirements.txt": "requests\n",
    }
    with tree(files) as root:
        found = hits(run(block(GATES, "requirements"), root))
    expected = [
        (".github/workflows/ci.yml", "- uses: actions/checkout@v4"),
        ("docker/Dockerfile", "FROM node:latest"),
        ("requirements-dev.txt", "requests"),
    ]
    assert found == expected, f"the moving tag, the unpinned requirement and the action pinned by tag, each with its file: {found}"


def test_agent_workflows_on_outside_events_are_reported() -> None:
    command = block(CONTAINMENT, "agent workflows on events outsiders can trigger")
    agent, script = "uses: anthropics/claude-code-action@v1", "run: ./triage.sh"
    on_comment = "on:\n  issue_comment:\n    types: [created]\npermissions:\n  contents: read\n  issues: write"
    files = {
        ".github/workflows/agent.yml": workflow(agent, on=on_comment),
        ".github/workflows/review.yaml": workflow('run: codex exec "review this change"', on="on: [pull_request_target]"),
        ".github/workflows/ci.yml": workflow(agent),  # an agent on push: no outsider starts it
        ".github/workflows/triage.yml": workflow(script, on=on_comment),  # an outside event, no agent
        ".github/workflows/drafts/agent.yml": workflow(agent, on=on_comment),  # below the directory: not a workflow
    }
    with tree(files) as root:
        found = hits(run(command, root))
    expected = [(".github/workflows/agent.yml", "issue_comment:"), (".github/workflows/review.yaml", "on: [pull_request_target]")]
    assert found == expected, f"the trigger line of each agent workflow an outsider can start, no permission line: {found}"
    # A repository with no workflow directory: nothing printed and no error, in either shell.
    with tree({"README.md": "# fixture\n"}) as root:
        assert run(command, root) == [], "no workflow directory, nothing to report"
        for name in ("bash", "zsh"):
            if shutil.which(name):
                done = shell(name, command, root)
                assert done.stderr == "", f"{name}: no workflow directory is not an error: {done.stderr.strip()}"


if __name__ == "__main__":
    sys.exit(main(globals(), "Supply-chain command tests"))
