# Agent Surfaces

Where each harness keeps the files an agent reads or obeys. Use this table for Step 1 discovery and
wherever another reference says "instruction file", "agent skill" or "agent hook". Any format
counts: score content and enforcement, not the vendor.

## Paths by surface

| Surface | Paths |
|---------|-------|
| Instruction files (always loaded) | `AGENTS.md` at the root and in subdirectories (cross-agent); `CLAUDE.md`, `.claude/CLAUDE.md`; `.github/copilot-instructions.md`; `GEMINI.md`; legacy `.cursorrules` |
| Scoped rules (loaded by path or on demand) | `.claude/rules/`; `.cursor/rules/*.mdc`; `.github/instructions/*.instructions.md`; `.kiro/steering/` |
| Skills and packaged workflows | `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, `.kiro/skills/` |
| Subagents | `.claude/agents/` |
| Hooks | `hooks` in `.claude/settings.json`; `.codex/hooks.json`; `.cursor/hooks.json`; a plugin's `hooks/hooks.json` |
| Permissions and sandbox | `permissions` and `sandbox` in `.claude/settings.json`; `.codex/config.toml`; `.codex/rules/` — score with `agent-containment.md` |
| Tool servers (MCP) | `.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`, `.kiro/settings/mcp.json` |
| Spec-driven work | `.kiro/specs/`, `.specify/` with `specs/<NNN-feature>/`, `openspec/` — score with `requirement-quality.md` |
| Agent environment | `.github/workflows/copilot-setup-steps.yml`, `.cursor/environment.json`, `.devcontainer/` |

User-level and managed settings live outside the repository. When the working tree shows nothing
for a surface, record "not inspectable", not "absent", wherever the harness can also read it from
user or organization settings (permissions, sandbox, hooks, telemetry).

## One instruction set, not several

Resolve pointers before counting: a `CLAUDE.md` that only imports or points to `AGENTS.md` is one
instruction set, not two.

| Check | Fails when |
|-------|-----------|
| No shadowed file | `CLAUDE.md` and `AGENTS.md` sit side by side with no `@AGENTS.md` import, symlink or pointer (Claude Code then reads only `CLAUDE.md`); rules exist only in `AGENTS.override.md`; `.cursor/rules/` holds only plain `.md` files, which Cursor ignores |
| No contradiction | Two formats give different build, test or lint commands, or opposite always/never rules — quote both lines |
| Chain fits the budget | The root-to-leaf `AGENTS.md` chain exceeds 32 KiB (Codex stops adding files there), or an always-loaded file runs past about 200 lines |
| Nested where needed | A monorepo with distinct packages has only a root file |

Score instruction-file content with `instruction-file-quality.md`.
