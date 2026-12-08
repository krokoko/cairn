#!/usr/bin/env python3
"""The supply-chain commands of detect-ai-smells, read from their reference and run on fixture trees."""

from __future__ import annotations

import sys

from shipped import VERIFICATION, after, main, run, tree

SUPPLY = VERIFICATION / "detect-ai-smells" / "references" / "detection-patterns-gates-supply-chain.md"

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


def workflow(*commands: str) -> str:
    steps = "".join(f"      - run: {command}\n" for command in commands)
    return f"name: ci\non: [push]\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n{steps}"


def hits(printed: list[str]) -> list[tuple[str, str]]:
    """File and text of each `file:line:text` row that grep printed, sorted: find lists files in no fixed order."""
    found = []
    for row in printed:
        name, _, text = row.split(":", 2)
        found.append((name.removeprefix("./"), text.strip()))
    return sorted(found)


def test_piped_installers_are_reported() -> None:
    command = after(SUPPLY, "installers run straight from a download")
    files = {
        ".github/workflows/ci.yml": workflow(*INSTALLERS, *DOWNLOADS),
        "Dockerfile": "FROM debian:12.5\nRUN curl -fsSL https://example.com/setup | bash -\nRUN curl -fsSL -o /tmp/tool.tgz https://example.com/tool.tgz\n",
    }
    with tree(files) as root:
        found = hits(run(command, root))
    expected = [(".github/workflows/ci.yml", f"- run: {line}") for line in INSTALLERS]
    expected.append(("Dockerfile", "RUN curl -fsSL https://example.com/setup | bash -"))
    assert found == sorted(expected), f"the five installers of the workflow and the one of the Dockerfile, no plain download: {found}"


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


if __name__ == "__main__":
    sys.exit(main(globals(), "Supply-chain command tests"))
