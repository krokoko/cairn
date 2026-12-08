#!/usr/bin/env python3
"""Commands that read workflows, Dockerfiles and dependency files, read from their references and run on fixture trees:
the supply-chain searches of detect-ai-smells and the agent-workflow search of assess-verification."""

from __future__ import annotations

import shutil
import sys

from shipped import VERIFICATION, after, block, git, line, main, run, shell, tree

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
    """File and text of each `file:line:text` row that grep printed, sorted: the commands list files in no fixed order."""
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
        "node_modules/tool/Dockerfile": f"FROM debian:12.5\n{installer}\n",  # a dependency's file, even committed: not this repository's
    }
    with tree(files, commit=True) as root:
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
    with tree({"Dockerfile": dockerfile}, commit=True) as root:
        found = hits(run(command, root))
    assert found == sorted(("Dockerfile", f"RUN {line}") for line in reported), f"every form that runs a download, no look-alike: {found}"


def test_blocks_run_to_their_end_without_the_files_they_read() -> None:
    """No Dockerfile, no requirements file, no .github: nothing stops a block, and its last command still reports."""
    files = {
        "src/app.py": 'MODEL = "gpt-4o"\n',
        ".mcp.json": '{"mcpServers": {"docs": {"command": "npx", "args": ["-y", "docs-server"]}}}\n',
    }
    with tree(files, commit=True) as root:
        drift = hits(run(block(GATES, "requirements"), root))
        supply = hits(run(block(SUPPLY, "cooldown"), root))
    assert drift == [("src/app.py", "gpt-4o")], f"AI008 block: only the model id, which its last command reports: {drift}"
    assert supply == [(".mcp.json", '"npx"')], f"supply-chain block: only the tool server, which its last command reports: {supply}"


def test_drift_is_reported_below_the_root() -> None:
    files = {
        "docker/Dockerfile": "FROM node:latest\nFROM node:22.11.0-slim AS runtime\n",
        "requirements-dev.txt": "# tools\n-r requirements.txt\n\nrequests\nflask==3.0.0\n",
        ".github/workflows/ci.yml": workflow("uses: actions/checkout@v4", "uses: actions/setup-node@0123456789abcdef0123456789abcdef01234567 # v4.1.0"),
        "node_modules/tool/Dockerfile": "FROM node:latest\n",  # a dependency's files, even committed: not this repository's
        "vendor/tool/requirements.txt": "requests\n",
    }
    with tree(files, commit=True) as root:
        found = hits(run(block(GATES, "requirements"), root))
    expected = [
        (".github/workflows/ci.yml", "- uses: actions/checkout@v4"),
        ("docker/Dockerfile", "FROM node:latest"),
        ("requirements-dev.txt", "requests"),
    ]
    assert found == expected, f"the moving tag, the unpinned requirement and the action pinned by tag, each with its file: {found}"


def test_nested_checkouts_and_ignored_directories_are_not_read() -> None:
    """The Dockerfile and requirements lists come from git: the tracked files, and the untracked ones that are not ignored."""
    installer = "RUN curl -fsSL https://example.com/setup | bash -"
    drift = {"Dockerfile": f"FROM node:latest\n{installer}\n", "requirements.txt": "requests\n"}
    # ponytail: one linked worktree and one ignored directory stand for every nested checkout, virtualenv and build output.
    files = {".gitignore": "build/\n", **drift, **{f"build/{name}": text for name, text in drift.items()}}
    with tree(files, commit=True) as root:
        git(root, "worktree", "add", "-q", ".claude/worktrees/agent", "-b", "agent")  # a second checkout of the commit, with its own .git
        (root / "services").mkdir()
        for name, text in drift.items():  # the same files as new work, not committed
            (root / "services" / name).write_text(text, encoding="utf-8")
        copies = sorted(path.relative_to(root).as_posix() for path in root.rglob("Dockerfile"))
        found = hits(run(block(GATES, "requirements"), root))
        installers = hits(run(after(SUPPLY, "installers run straight from a download"), root))
    assert copies == [".claude/worktrees/agent/Dockerfile", "Dockerfile", "build/Dockerfile", "services/Dockerfile"], f"control: four copies in the tree: {copies}"
    expected = [
        ("Dockerfile", "FROM node:latest"),
        ("requirements.txt", "requests"),
        ("services/Dockerfile", "FROM node:latest"),
        ("services/requirements.txt", "requests"),
    ]
    assert found == expected, f"the tracked and the untracked files of the tree, none of the nested checkout or the ignored directory: {found}"
    assert installers == [("Dockerfile", installer), ("services/Dockerfile", installer)], f"one installer per Dockerfile of the tree: {installers}"


def test_files_with_hard_names_are_read() -> None:
    """A path with a non-ASCII letter (git quotes it unless asked with -z) and one that starts with a dash (an option to grep)."""
    installer = "RUN curl -fsSL https://example.com/setup | bash -"
    files = {"déploiement/Dockerfile": f"FROM node:latest\n{installer}\n", "-x/requirements.txt": "requests\n"}
    with tree(files, commit=True) as root:
        found = hits(run(block(GATES, "requirements"), root))
        installers = hits(run(after(SUPPLY, "installers run straight from a download"), root))
    assert found == [("-x/requirements.txt", "requests"), ("déploiement/Dockerfile", "FROM node:latest")], f"both files are read under their own names: {found}"
    assert installers == [("déploiement/Dockerfile", installer)], installers


def test_outside_a_git_repository_the_git_lists_are_empty_and_git_says_so() -> None:
    """A plain directory, such as an unpacked source archive: the commands that list files from git read none of them."""
    step = f"run: {INSTALLERS[0]}"
    files = {
        "Dockerfile": f"FROM node:latest\nRUN {INSTALLERS[0]}\n",
        "requirements.txt": "requests\n",
        ".github/workflows/ci.yml": workflow(step),
        "src/app.py": 'MODEL = "gpt-4o"\n',
    }
    scripts = {GATES: block(GATES, "requirements"), SUPPLY: after(SUPPLY, "installers run straight from a download")}
    found, refused = {}, {}
    with tree(files) as root:
        outside = {"GIT_CEILING_DIRECTORIES": str(root.parent)}  # git looks no higher, were the temporary directory inside a repository
        for path, script in scripts.items():
            found[path.name] = hits(run(script, root, outside))
            refused[path.name] = shell("bash", script, root, outside).stderr.count("fatal: not a git repository")
    # What each script still reports without git: the model id of the AI008 block, the installer of the workflow.
    expected = {GATES.name: [("src/app.py", "gpt-4o")], SUPPLY.name: [(".github/workflows/ci.yml", f"- {step}")]}
    assert found == expected, f"a command reads the Dockerfile or the requirements file without git: the references must stop calling them not checked: {found}"
    assert refused == {GATES.name: 2, SUPPLY.name: 1}, f"git says so once for each list it could not give: {refused}"
    for path in scripts:
        assert '"not checked"' in line(path, "not a git repository"), f"{path.name} does not say how to record a list that git could not give"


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
