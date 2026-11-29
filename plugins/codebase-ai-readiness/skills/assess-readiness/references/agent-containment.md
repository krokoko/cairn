# Agent Containment

Containment bounds what an agent can touch when its output cannot yet be verified: a sandbox or
isolated runner, deny rules, and hooks that can refuse a tool call. It limits damage, not
wrongness: it is never evidence that output is correct and never justifies a higher autonomy level
on its own, but unattended operation (L4+) without it is unbounded risk. Score it under
**Feedforward surfaces**. Load `agent-surfaces.md` for where each harness keeps these settings.

## What to search for

| Layer | Signal | Where to check |
|-------|--------|----------------|
| OS sandbox | Agent shell commands run sandboxed | `.claude/settings.json` `sandbox.enabled`, `sandbox.network.allowedDomains`; `.codex/config.toml` `sandbox_mode` (`read-only`, `workspace-write`) |
| Isolated runner | Container or microVM without host credentials | `.devcontainer/` with an egress firewall script; dedicated CI job; no `~/.ssh` or cloud-credential mounts |
| Permission policy | Deny rules committed to the repo | `.claude/settings.json` `permissions.deny` (secret paths, network tools, destructive commands); `.codex/rules/*.rules` with `decision = "forbidden"` |
| Pre-tool hooks | A hook that can deny a tool call | `hooks.PreToolUse` in `.claude/settings.json`; `.codex/hooks.json` `PreToolUse`; `.cursor/hooks.json` `beforeShellExecution`, `beforeMCPExecution` |
| Execution grants | Allow rules and skill `allowed-tools` stay narrow | Flag unrestricted shell, interpreter or package-runner grants such as `Bash(python:*)` |
| Tool reach | What the agent's tools and tokens can change | MCP servers in `.mcp.json` or `.cursor/mcp.json` with write access to production systems, or launched unpinned (`npx -y pkg` with no version); CI workflow `permissions:` scoped per job; no deploy or cloud-admin credentials in agent jobs |
| Bypass disabled | No always-on bypass | No `--dangerously-skip-permissions` or `--dangerously-bypass-approvals-and-sandbox` in scripts or CI outside an isolated runner; `sandbox_mode` is not `danger-full-access`; `permissions.disableBypassPermissionsMode` set |
| Boundary stated and tested | The agent is told the boundary, and the boundary is exercised | Instruction file names allowed paths and hosts and what to do when blocked; a script or CI job attempts a denied read and a denied egress and expects failure |

```bash
# flags and modes that switch containment off
grep -rnE -e '--dangerously-skip-permissions|--dangerously-bypass-approvals-and-sandbox|--yolo|bypassPermissions|danger-full-access' \
  .github .gitlab-ci.yml Makefile justfile mise.toml package.json scripts docs AGENTS.md CLAUDE.md .claude .codex .devcontainer 2>/dev/null
```

Keys shown are for Claude Code, Codex and Cursor; look for the equivalent settings of other
harnesses. Agent settings also live in user-level and managed files outside the repository. When
the working tree shows nothing, record "not inspectable" and ask — do not score it absent.

## Weakening signals

| Signal | Why it weakens the boundary |
|--------|-----------------------------|
| `sandbox.excludedCommands` lists package managers, `docker` or shells | Excluded commands run with full access |
| `sandbox.allowUnsandboxedCommands` left on, or `sandbox.failIfUnavailable` unset | A blocked command can be retried outside the sandbox; if the sandbox cannot start, commands run unsandboxed |
| Broad or wildcard `allowedDomains`; Codex `sandbox_workspace_write.network_access = true` | Every permitted egress path is an exfiltration path |
| Hook without `"onFailure": "block"` (Claude Code) or `failClosed` (Cursor) | Hooks fail open: a crash or timeout lets the action proceed |
| Deny rules that pattern-match command arguments | Fragile: the same program by path, behind a short flag or inside `sh -c` is not matched |
| Network isolation without filesystem isolation, or the reverse | Effective sandboxing needs both |
| Policy only in files the agent can edit | A boundary the agent can rewrite is advice; keep the authoritative copy in managed settings or CI |

## Enforced prohibitions

An instruction file is context, not configuration. A "never" written in prose is interpreted by
the model; a permission rule, sandbox setting, hook or required check applies whatever the model
decides. Sort every prohibition in the instruction files into one of three kinds:

| Kind | Example | Where the control must live |
|------|---------|-----------------------------|
| Matchable action | "Never run `npm publish`"; "do not edit `migrations/`"; "do not read `.env`" | Agent permission config (deny or ask rule on the command or path), sandbox, server-side path protection |
| Checkable outcome | "Never commit secrets"; "domain must not import infrastructure" | Hook, scanner, boundary linter or CI check |
| Judgment | "Do not log customer data" | Review rubric; report it as advisory — nothing enforces it |

1. Extract prohibitions from every instruction-file format:
   `grep -rnEi "never|do not|don't|must not|forbid|prohibit" AGENTS.md CLAUDE.md .claude/rules .github/copilot-instructions.md .cursor/rules 2>/dev/null`
2. Find the control for each: agent settings, hook configs, linter rules, CI jobs, CODEOWNERS and rulesets.
3. Report three counts — enforced, checkable but unenforced, advisory — and name every unenforced
   security rule. A dependency rule written in prose must hold today: run the boundary check or
   grep the imports before crediting it.

## Levels

| Level | State | Recommendation |
|-------|-------|----------------|
| 0 | No boundary: agent runs with the developer's credentials and open network | Supervised use only |
| 1 | Permission prompts or deny lists only | Bounded, supervised tasks; prompts are approved by habit and are not a boundary |
| 2 | OS sandbox or isolated runner, deny-by-default network, scoped credentials | Candidate for unattended runs where oracles are strong |
| 3 | Level 2 + tool-call policy outside the model, policy not editable by the agent, boundary tested (a known-bad action is denied) | Prerequisite for L5 |

## Report

State the containment level and its evidence on the **Containment** line of the report. When the
recommended autonomy level is L3 or higher and containment is below level 2 (or not inspectable),
list it as a blocker for unattended operation (L4+). A bypass flag outside an isolated runner, or
agent jobs with unrestricted network and deploy credentials, is a blocker at any level.
