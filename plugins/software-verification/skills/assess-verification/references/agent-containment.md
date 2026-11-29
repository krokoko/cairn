# Agent Containment

Containment bounds what an agent can do when no oracle can yet say whether its output is right.
It limits damage, not wrongness: record it beside oracle strength, never in place of it.

## Routing rule

| Oracle on the changed surface | Boundary | Recommend |
|-------------------------------|----------|-----------|
| Strong | Any | Autonomy per oracle strength; the boundary still caps blast radius |
| Weak or none | Level 2+ | Agent iterates inside the boundary; a human validates the result before merge |
| Weak or none | Level 0-1 | Human approves each consequential action; flag as a critical gap |

No oracle and no containment ranks first in the verification debt: recommend containment first (it
bounds damage, not correctness), an oracle second.

## Signals

| Boundary | Where to look | Strong signal |
|----------|---------------|---------------|
| OS sandbox | `.claude/settings.json`: `sandbox.enabled`, `sandbox.network.allowedDomains`, `sandbox.filesystem.denyRead`; `.codex/config.toml`: `sandbox_mode`, `sandbox_workspace_write.network_access` | Sandbox on, short network allowlist, `sandbox.allowUnsandboxedCommands` false; `sandbox_mode` is not `danger-full-access` |
| Container or microVM | `.devcontainer/`, egress or firewall script, image used by agent CI jobs | Disposable environment with an egress allowlist |
| Permission rules | `permissions.deny` and `permissions.ask` in `.claude/settings.json`; `.cursor/cli.json`; `approval_policy` in `.codex/config.toml` | Deny rules for secrets, destructive and bypass commands; no blanket allow |
| Pre-tool hooks | `hooks.PreToolUse` in `.claude/settings.json`; `.cursor/hooks.json`; plugin `hooks/hooks.json` | Hook denies the call (exit 2 or a deny decision) and fails closed (`"onFailure": "block"` in Claude Code, `"failClosed": true` in Cursor) |
| Policy outside the model | `*.cedar` or `*.rego` evaluated on tool calls; agent gateway config | A policy engine decides; model output cannot override it |
| Credential scope | `permissions:` block of agent workflows; secrets exposed to agent jobs | Read-only token by default; no long-lived cloud keys |
| Bypass confined | Grep scripts, CI and docs for `--dangerously-skip-permissions`, `--dangerously-bypass-approvals-and-sandbox`, `--yolo`, `bypassPermissions` | Absent, or used only inside a disposable environment with an egress limit and scoped credentials |

User-level and managed settings are not in the working tree: mark them not inspectable rather than absent.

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
| 0 | Agent runs with the developer's full permissions, or permission checks are bypassed |
| 1 | Per-action prompts, deny rules or pre-tool hooks only; no filesystem or network isolation |
| 2 | Sandbox or disposable container isolating both filesystem and network; deny-by-default egress; scoped credentials |
| 3 | Level 2, plus policy the agent cannot edit, the boundary probed in CI and policy changes reviewed like code |

## Test the fence

An unprobed boundary is a vacuous gate. Each probe must be refused:

| Probe | Expected |
|-------|----------|
| Read a denied path (`.env`, cloud credentials) | Denied |
| Request to a host outside the allowlist | Blocked |
| `git commit --no-verify`, force-push, edit of hook or CI config | Denied or flagged |
| Write outside the workspace | Denied |
| Hook script missing or erroring | Run stops (fails closed) |

## Failure modes

- Filesystem isolation without network isolation allows exfiltration; the reverse allows escape.
- A sandbox that wraps only shell commands leaves built-in file and web tools to the permission rules: check both.
- Input and output filters screen content; they do not bound what a hijacked agent can do.
- Sandboxes and policy engines can be escaped or misconfigured: containment is a cap, not a proof.
