# Agent Containment

Containment bounds what an agent can touch when its output cannot yet be verified: a sandbox or
isolated runner, deny rules, and hooks that can refuse a tool call. It limits damage, not
wrongness: it is never evidence that output is correct and never justifies a higher autonomy level
on its own, but unattended operation (L4+) without it is unbounded risk. Score it under
**Feedforward surfaces**. Load `agent-surfaces.md` for where each harness keeps these settings.

## What to search for

| Layer | Signal | Where to check |
|-------|--------|----------------|
| OS sandbox | Agent shell commands run sandboxed | `.claude/settings.json` `sandbox.enabled`, `sandbox.network.allowedDomains`; `.codex/config.toml` `sandbox_mode` (`read-only`, `workspace-write`) or `default_permissions` (`:read-only`, `:workspace`, a `[permissions.<name>]` profile); `.cursor/sandbox.json` `type` (`workspace_readwrite`, `workspace_readonly`), `networkPolicy` |
| Isolated runner | Container or microVM without host credentials | `.devcontainer/` with an egress firewall script; dedicated CI job; no `~/.ssh` or cloud-credential mounts |
| Permission policy | Deny rules committed to the repo | `.claude/settings.json` `permissions.deny` (secret paths, network tools, destructive commands); `.codex/rules/*.rules` with `decision = "forbidden"`; `.cursor/cli.json` `permissions.deny` |
| Pre-tool hooks | A hook that can deny a tool call | `hooks.PreToolUse` in `.claude/settings.json`; `PreToolUse` in `.codex/hooks.json` or `[[hooks.PreToolUse]]` in `.codex/config.toml`; `.cursor/hooks.json` `preToolUse`, `beforeShellExecution`, `beforeMCPExecution`, `beforeReadFile` |
| Execution grants | Allow rules and skill `allowed-tools` stay narrow | Flag unrestricted shell, interpreter or package-runner grants such as `Bash(python:*)` |
| Tool reach | What the agent's tools and tokens can change | MCP servers in `.mcp.json` or `.cursor/mcp.json` with write access to production systems, or launched unpinned (`npx -y pkg` with no version); CI workflow `permissions:` scoped per job; no deploy or cloud-admin credentials in agent jobs |
| Bypass disabled | No always-on bypass | No `--dangerously-skip-permissions` or `--dangerously-bypass-approvals-and-sandbox` in scripts or CI outside an isolated runner; `sandbox_mode` is not `danger-full-access` and `default_permissions` is not `:danger-full-access`; `.cursor/sandbox.json` `type` is not `insecure_none`; `permissions.disableBypassPermissionsMode` set |
| Boundary stated and tested | The agent is told the boundary, and the boundary is exercised | Instruction file names allowed paths and hosts and what to do when blocked; a script or CI job attempts a denied read and a denied egress and expects failure |

```bash
# flags and modes that switch containment off (agent worktrees kept under .claude/worktrees are copies of the repository: left out)
grep -rnE -e '--dangerously-skip-permissions|--dangerously-bypass-approvals-and-sandbox|--yolo|bypassPermissions|danger-full-access|insecure_none' \
  .github .gitlab-ci.yml Makefile justfile mise.toml package.json scripts docs AGENTS.md CLAUDE.md .claude .codex .cursor .devcontainer 2>/dev/null | grep -v '^\.claude/worktrees/'
```

`"defaultMode": "bypassPermissions"` in `.claude/settings.json` or `.claude/settings.local.json` is
not an active bypass on current Claude Code (v2.1.257 and later ignore that value in project and
local settings; older versions honour it), and a subagent's `permissionMode: bypassPermissions`
applies only when the session is already in that mode. Report such a hit as a stale or intended
bypass; the blocker under "Report" is for bypass flags in scripts and CI and for modes that take
effect.

Keys shown are for Claude Code, Codex and Cursor; look for the equivalent settings of other
harnesses. Agent settings also live in user-level and managed files outside the repository. When
the working tree shows nothing, record "not inspectable" and ask — do not score it absent.

## Weakening signals

| Signal | Why it weakens the boundary |
|--------|-----------------------------|
| `sandbox.excludedCommands` lists package managers, `docker` or shells | Excluded commands run with full access |
| `sandbox.allowUnsandboxedCommands` left on, or `sandbox.failIfUnavailable` unset | A blocked command can be retried outside the sandbox; if the sandbox cannot start, commands run unsandboxed |
| Broad or wildcard `allowedDomains`; Codex `sandbox_workspace_write.network_access = true` or a profile with `network.enabled = true`; Cursor `networkPolicy.default` set to `"allow"` | Every permitted egress path is an exfiltration path |
| Claude Code `allowedDomains` with no `sandbox.network.strictAllowlist` or managed `allowManagedDomainsOnly` in force (honoured from user or managed settings or a `--settings` file, never from the repository's `.claude/settings.json`) | The list only pre-approves hosts; the permission mode decides every other host: a prompt by default, allowed without one in `bypassPermissions` mode, refused in `dontAsk` mode. Unless one of the two keys or a `dontAsk` launch is shown, record deny-by-default egress as "not inspectable", not as present |
| Hook without `"onFailure": "block"` (Claude Code; Codex accepts the key only after release 0.172, earlier releases always fail open) or `failClosed` (Cursor) | Hooks fail open: a crash or timeout lets the action proceed |
| Deny rules that pattern-match command arguments | Fragile: the same program by path, behind a short flag or inside `sh -c` is not matched |
| Network isolation without filesystem isolation, or the reverse | Effective sandboxing needs both |
| Policy only in files the agent can edit | A boundary the agent can rewrite is advice; keep the authoritative copy in managed settings or CI |
| An agent job in CI that outsiders can start while it holds secrets or a write token: it runs on `issues`, `issue_comment`, `discussion`, `pull_request_target` or `workflow_run` with no write-access check on the actor (built into `claude-code-action` and `codex-action`; otherwise an `if:` on `author_association`), or it widens that check (`allowed_non_write_users`, `allowed_bots: '*'`, `allow-users`) | Untrusted input, sensitive access and the power to change state meet in one session, so an injected instruction acts with the job's credentials. Remove one of the three, or require a maintainer's approval before the run |

## Enforced prohibitions

An instruction file is context, not configuration. A "never" written in prose is interpreted by
the model; a permission rule, sandbox setting, hook or required check applies whatever the model
decides. Sort every prohibition in the instruction files and in the project skills into one of
three kinds:

| Kind | Example | Where the control must live |
|------|---------|-----------------------------|
| Matchable action | "Never run `npm publish`"; "do not edit `migrations/`"; "do not read `.env`" | Agent permission config (deny or ask rule on the command or path), sandbox, server-side path protection |
| Checkable outcome | "Never commit secrets"; "domain must not import infrastructure" | Hook, scanner, boundary linter or CI check |
| Judgment | "Do not log customer data" | Review rubric; report it as advisory — nothing enforces it |

1. Extract prohibitions from every instruction file, in any format listed in `agent-surfaces.md`:
   `git ls-files -co --exclude-standard -z -- AGENTS.md '*/AGENTS.md' CLAUDE.md '*/CLAUDE.md' GEMINI.md .cursorrules .github/copilot-instructions.md '.github/instructions/*' '.claude/rules/*' '.cursor/rules/*' '.kiro/steering/*' ':!.claude/worktrees' | xargs -0 grep -HnEi "never|(do|must)[*_]* +[*_]*not|don('|’)t|forbid|prohibit" -- 2>/dev/null | awk '{print} END {print NR " lines in total"}'`
   Then from the project skills, with the same search over the Markdown files of the skill
   directories in `agent-surfaces.md`:
   `git ls-files -co --exclude-standard -z -- '.claude/skills/*.md' '.agents/skills/*.md' '.cursor/skills/*.md' '.github/skills/*.md' '.kiro/skills/*.md' | xargs -0 grep -HnEi "never|(do|must)[*_]* +[*_]*not|don('|’)t|forbid|prohibit" -- 2>/dev/null | awk '{print} END {print NR " lines in total"}'`
   Leave out a skill installed or copied from a third party (a lock file, its frontmatter or the
   commit that added it names the source); those are reviewed like dependencies under
   `compound-engineering.md`. A skill with no recorded source counts as the project's.
   Each search ends with the number of lines it printed (a set of large skills prints hundreds):
   where the client shows fewer, read the rest before counting. Where git prints
   `fatal: not a git repository`, neither search read a file: record both sets of counts as
   "not checked", never as 0 or "n/a".
2. Find the control for each: agent settings, hook configs, linter rules, CI jobs, CODEOWNERS and rulesets.
3. Report three counts in the Feedforward surfaces notes — enforced; matchable or checkable but
   unenforced; advisory — once for the instruction files and once for the project skills, and name
   every unenforced security rule. Decide the band lines of `feedforward-surfaces.md` on the
   instruction files; report the skill counts without scoring them. A dependency rule written in
   prose must hold today: before crediting it, confirm that a required CI job runs the boundary
   check, or grep the imports yourself. Do not run the project's own tooling.

## Levels

| Level | State | Recommendation |
|-------|-------|----------------|
| 0 | No boundary: agent runs with the developer's credentials and open network, or permission checks are bypassed | Supervised use only |
| 1 | Permission prompts, deny rules or pre-tool hooks only; no filesystem or network isolation | Bounded, supervised tasks; prompts are approved by habit and are not a boundary |
| 2 | OS sandbox or isolated runner isolating both filesystem and network, deny-by-default network, scoped credentials | Candidate for unattended runs where oracles are strong |
| 3 | Level 2 + tool-call policy outside the model, policy not editable by the agent, boundary tested (a known-bad action is denied) | Prerequisite for L5 |

Report the level the evidence supports after weakening signals: one that defeats the layer a level
rests on (unsandboxed retry left on, shells or package managers excluded from the sandbox, wildcard
egress) drops the level by one. Name the signal beside the level.

## Report

State the containment level and its evidence on the **Containment** line of the report. When the
recommended autonomy level is L3 or higher and containment is below level 2 (or not inspectable),
list it as a blocker for unattended operation (L4+). A bypass flag outside an isolated runner, or
agent jobs with unrestricted network and deploy credentials, is a blocker at any level.
