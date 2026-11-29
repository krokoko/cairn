# Agent Surfaces

Where each harness keeps the files an agent reads or obeys. Use this table for Step 1 discovery and
wherever another reference says "instruction file", "agent skill" or "agent hook". Any format
counts: score content and enforcement, not the vendor.

## Paths by surface

| Surface | Paths |
|---------|-------|
| Instruction files (always loaded) | `AGENTS.md` at the root and in subdirectories (cross-agent); `CLAUDE.md`, `.claude/CLAUDE.md`; `.github/copilot-instructions.md`; `GEMINI.md`; legacy `.cursorrules`; unscoped rule files: `.claude/rules/*.md` without `paths:`, `.cursor/rules/*.mdc` with `alwaysApply: true`, `.kiro/steering/*.md` with `inclusion: always` or no `inclusion:` key (the default), `.github/instructions/*.instructions.md` with `applyTo: "**"` |
| Scoped rules (loaded by path or on demand) | The same rule directories when frontmatter scopes the file: `paths:` in `.claude/rules/`; `globs:` or a `description` with `alwaysApply: false` in `.cursor/rules/*.mdc`; a narrower `applyTo:` in `.github/instructions/`; `inclusion: fileMatch`, `manual` or `auto` in `.kiro/steering/` |
| Skills and packaged workflows | `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, `.kiro/skills/` |
| Subagents | `.claude/agents/`, `.cursor/agents/`, `.codex/agents/` (TOML), `.github/agents/`, `.kiro/agents/` |
| Hooks | `hooks` in `.claude/settings.json`; `.codex/hooks.json` or `[hooks]` in `.codex/config.toml`; `.cursor/hooks.json`; `.github/hooks/*.json`; `.kiro/hooks/`; a plugin's `hooks/hooks.json` |
| Permissions and sandbox | `permissions` and `sandbox` in `.claude/settings.json`; `.codex/config.toml`; `.codex/rules/`; `.cursor/sandbox.json`, `.cursor/cli.json` — score with `agent-containment.md` |
| Tool servers (MCP) | `.mcp.json`, `.cursor/mcp.json`, `.vscode/mcp.json`, `.kiro/settings/mcp.json`; `[mcp_servers.<id>]` in `.codex/config.toml`; `mcpServers` in `.gemini/settings.json` |
| Spec-driven work | `.kiro/specs/`, `.specify/` with `specs/<NNN-feature>/`, `openspec/` — score with `requirement-quality.md` |
| Agent environment | `.github/workflows/copilot-setup-steps.yml`, `.cursor/environment.json`, `.devcontainer/` |

User-level and managed settings live outside the repository. When the working tree shows nothing
for a surface, record "not inspectable", not "absent", wherever the harness can also read it from
user or organization settings (permissions, sandbox, hooks, telemetry).

## One instruction set, not several

Resolve imports and symlinks before counting: a `CLAUDE.md` that only imports `AGENTS.md`
(`@AGENTS.md`), or is a symlink to it, is one instruction set, not two.

| Check | Fails when |
|-------|-----------|
| No shadowed file | `CLAUDE.md` and `AGENTS.md` sit side by side with no `@AGENTS.md` import or symlink (Claude Code then reads only `CLAUDE.md`; a prose "see AGENTS.md" line does not load it); rules exist only in `AGENTS.override.md`; `.cursor/rules/` holds only plain `.md` files, which Cursor ignores |
| Chain fits the budget | The root-to-leaf `AGENTS.md` chain exceeds 32 KiB (Codex stops adding files there) |
| Nested where needed | A monorepo with distinct packages has only a root file |

Score instruction-file content once, under Feedforward surfaces, with `instruction-file-quality.md`:
that includes file size and contradictions between formats.
