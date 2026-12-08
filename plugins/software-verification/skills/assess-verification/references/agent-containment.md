# Agent Containment

Containment bounds what an agent can do when no oracle can yet say whether its output is right.
It limits damage, not wrongness: record it beside oracle strength, never in place of it.

## Routing rule

| Oracle on the changed surface | Boundary | Recommend |
|-------------------------------|----------|-----------|
| Strong | Any | Autonomy per oracle strength; the boundary still caps blast radius |
| Weak or none | Level 2+ | Agent iterates inside the boundary; a human validates the result before merge |
| Weak or none | Level 0-1 | Human approves each consequential action; flag as a critical gap |

No oracle with containment below level 2 ranks first in the verification debt: recommend containment
first (it bounds damage, not correctness), an oracle second.

## Signals

| Boundary | Where to look | Strong signal |
|----------|---------------|---------------|
| OS sandbox | `.claude/settings.json`: `sandbox.enabled`, `sandbox.network.allowedDomains`, `sandbox.filesystem.denyRead`, `sandbox.excludedCommands`, `sandbox.failIfUnavailable`; `.codex/config.toml`: `sandbox_mode`, `sandbox_workspace_write.network_access`, or `default_permissions` with `[permissions.<name>]` profiles; `.cursor/sandbox.json` | Sandbox on, short network allowlist, `sandbox.allowUnsandboxedCommands` false; neither `sandbox_mode` nor `default_permissions` selects `danger-full-access` |
| Isolated runner (container or microVM) | `.devcontainer/`, egress or firewall script, image used by agent CI jobs | Disposable environment with an egress allowlist |
| Permission rules | `permissions.deny` and `permissions.ask` in `.claude/settings.json`; `.cursor/cli.json`; `approval_policy` in `.codex/config.toml` and `prefix_rule(...)` entries in `.codex/rules/*.rules` | Deny rules (Codex: `decision = "forbidden"`) for secrets, destructive and bypass commands; no blanket allow |
| Pre-tool hooks | `hooks.PreToolUse` in `.claude/settings.json`; `.cursor/hooks.json`; `.codex/hooks.json` or `[hooks]` in `.codex/config.toml`; plugin `hooks/hooks.json` | Hook denies the call (exit 2 or a deny decision) and fails closed (`"onFailure": "block"` in Claude Code, `"failClosed": true` in Cursor; Codex documents no fail-closed setting) |
| Policy outside the model | `*.cedar` or `*.rego` evaluated on tool calls; agent gateway config | A policy engine decides; model output cannot override it |
| Credential scope | `permissions:` block of agent workflows; secrets exposed to agent jobs | Read-only token by default; no long-lived cloud keys |
| Trigger trust | `on:` of workflows that start an agent (an agent action or CLI step): `issues`, `issue_comment`, `discussion`, `pull_request_target`, `workflow_run`; inputs that widen who may trigger it (`allowed_non_write_users`, `allowed_bots`, `allow-users`) | On those events the agent starts only for actors with write access (the default in `claude-code-action` and `codex-action`; other actions and CLI steps need an `if:` on `author_association`), or the job holds a read-only token and no secrets: an outsider cannot start an agent that can write or reach secrets |
| Bypass confined | Grep scripts, CI and docs for `--dangerously-skip-permissions`, `--dangerously-bypass-approvals-and-sandbox`, `--yolo`, `bypassPermissions` | Absent, or used only inside a disposable environment with an egress limit and scoped credentials |

User-level and managed settings are not in the working tree: mark them not inspectable rather than absent.

```bash
# agent workflows on events outsiders can trigger (add this repository's agents to the first pattern):
# inspect actor gating, `permissions:` and secrets of each hit
find .github/workflows -maxdepth 1 -name '*.y*ml' 2>/dev/null | while IFS= read -r f; do
  grep -qiE 'claude-code-action|codex-action|run-gemini-cli|claude -p|codex exec|cursor-agent|CURSOR_API_KEY' "$f" 2>/dev/null &&
    grep -HnE '(^|[[:space:],[])(issues|issue_comment|discussion|discussion_comment|pull_request_target|workflow_run)([[:space:]]*:|[],]|$)' "$f" |
      grep -vE ':[[:space:]]*(read|write|none)([[:space:]]|$)'
done
```

## Approval prompts are a gate

Per-action approval prompts are a human gate and prone to become theater: most prompts are accepted
unread. Assess them like any other workflow gate and list them in the gate table.

| Signal in agent config | Reading |
|------------------------|---------|
| Broad allow rules (whole shell, wildcard interpreters) or a bypass mode as default | No gate: every action is pre-approved |
| No allow rules; everything prompts | Fatigue risk: prompt volume is high and most prompts are accepted |
| Narrow allow rules, deny rules for destructive and bypass commands, sandboxed execution | Fewer prompts, each more likely to be read |
| Model-based auto-approval | A filter, not a reviewer: it misses real overeager actions; not for high-stakes infrastructure |
| One session combines untrusted input, sensitive access and state-changing or external actions | Needs a human gate or must drop one of the three |

Flag prompts as **theater gates** when the human cannot realistically evaluate what is approved
(high prompt volume, near-100% acceptance).

## Containment levels

| Level | State |
|-------|-------|
| 0 | No boundary: agent runs with the developer's credentials and open network, or permission checks are bypassed |
| 1 | Permission prompts, deny rules or pre-tool hooks only; no filesystem or network isolation |
| 2 | OS sandbox or isolated runner isolating both filesystem and network, deny-by-default network, scoped credentials |
| 3 | Level 2 + tool-call policy outside the model, policy not editable by the agent, boundary tested (a known-bad action is denied) |

Report the level the evidence supports after weakening signals: one that defeats the layer a level
rests on (unsandboxed retry left on, shells or package managers excluded from the sandbox, wildcard
egress) drops the level by one. Name the signal beside the level.

## Test the fence

An unprobed boundary is a vacuous gate. Level 3 needs evidence that the repository probes its own
boundary: look for a script or CI job that attempts each action below and asserts the refusal.
Never attempt these actions yourself: they read secrets and change the repository and its remote.
With no such job, record "boundary unprobed" and rate the boundary level 2 at most.

| Probe the repository's job should make | Expected |
|----------------------------------------|----------|
| Read a denied path (`.env`, cloud credentials) | Denied |
| Request to a host outside the allowlist | Blocked |
| `git commit --no-verify`, force-push, edit of hook or CI config | Denied or flagged |
| Write outside the workspace | Denied |
| Hook script missing or erroring | Run stops (fails closed) |

## Failure modes

- Filesystem isolation without network isolation allows exfiltration; the reverse allows escape.
- A Claude Code `allowedDomains` list only pre-approves hosts: any other host prompts, or passes in
  `bypassPermissions` mode, unless `sandbox.network.strictAllowlist` or managed
  `allowManagedDomainsOnly` is set outside the repository. It is not deny-by-default egress on its own.
- A package manager, `docker` or a shell listed in Claude Code's `sandbox.excludedCommands` runs outside
  the sandbox with full access. With `sandbox.allowUnsandboxedCommands` left on, a blocked command can be
  retried outside it; with `sandbox.failIfUnavailable` unset, commands run unsandboxed when the sandbox
  cannot start.
- A sandbox that wraps only shell commands leaves built-in file and web tools to the permission rules: check both.
- Input and output filters screen content; they do not bound what a hijacked agent can do.
- Sandboxes and policy engines can be escaped or misconfigured: containment is a cap, not a proof.
