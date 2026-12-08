# Development Guide

This guide explains how to create, validate, and test plugins for the Cairn marketplace.

## Prerequisites

- [mise](https://mise.jdx.dev/) for task running and tool management
- Node.js 24+ (via mise) for markdownlint and ajv
- Python 3.11+ for reference integrity checks
- Bash for hook scripts
- `unzip` for the validator tests (without it the artifact read test is skipped, or fails on CI)
- git for the tests that run shipped commands: they build repositories in a temporary directory. Where zsh is installed they run each command in zsh too; on CI zsh must be there, and the workflow installs it

Install tools:

```bash
mise install
```

`mise.toml` gives every tool an exact version, and the CI workflow names the mise release it installs. To update a tool, change its version there and run `mise run build`.

## Repository tooling

| Task | Command | What it checks |
|------|---------|----------------|
| Full CI build | `mise run build` | Lint + validate |
| Alias | `mise run check` | Same as build |
| Markdown | `mise run lint:md` | All `**/*.md` + custom SKILL/reference rules |
| Manifests | `mise run lint:manifests` | JSON Schema via ajv: Claude, Codex, and Agent Plugins manifests plus the three marketplace registries |
| Cross-refs | `mise run lint:cross-refs` | Claude + Codex + Cursor marketplaces vs plugin dirs; version sync across manifests |
| JSON | `mise run lint:json` | JSON validity of all `.json` files |
| References | `mise run validate:refs` | Broken links, links that cross plugins, and orphan reference files (each fails the task) |
| Validators | `mise run test:validators` | Report-validator hook scripts + two-way template-drift guard + every `test_*` module beside `tests/validators/run.sh`: reference validator, verification-effectiveness fixtures (`tests/validators/fixtures/`), the commands the references ship, the rules both plugins share, the readiness score weights, the frontmatter lint rule |
| Secrets | `mise run security:secrets` | gitleaks scan of the current branch history (runs as part of `build`) |
| Pre-commit | `mise run pre-commit` | Optional local hook bundle |

Custom markdownlint rules in `tools/`:

- `markdownlint-skill-length.cjs` — SKILL.md hard max 400 lines / 6500 words (fails build); 350-line / 5500-word advisory printed to stderr without failing
- `markdownlint-reference-length.cjs` — references max 150 lines
- `markdownlint-frontmatter.cjs` — SKILL frontmatter: allowed keys (read from the schema), name format, length and directory match, description as a block scalar and its length, `compatibility` length, `allowed-tools` as one line with no `Bash` that names no command, and no value that a YAML parser would reject, cut short or read as another type (the rule uses no YAML library and accepts only the forms it can read; `tests/validators/test_frontmatter_lint.cjs` tests it)
- `markdownlint-no-external-urls.cjs` — no external URLs in skills or references (the landscape link in `toolchain-catalog.md` is allowlisted)

## Creating a new plugin

### 1. Create the directory structure

```bash
mkdir -p plugins/my-plugin/.claude-plugin
mkdir -p plugins/my-plugin/.codex-plugin
mkdir -p plugins/my-plugin/hooks
mkdir -p plugins/my-plugin/scripts
mkdir -p plugins/my-plugin/skills/my-skill/references
```

### 2. Write manifests

Create `plugins/my-plugin/plugin.json` (portable Agent Plugins manifest, `schemas/agent-plugins-plugin.schema.json`), `plugins/my-plugin/.claude-plugin/plugin.json` (`schemas/plugin.schema.json`), and `plugins/my-plugin/.codex-plugin/plugin.json` (`schemas/codex-plugin.schema.json`). See existing plugins for Codex `interface` fields.

### 3. Write your first skill

Create `plugins/my-plugin/skills/my-skill/SKILL.md` with YAML frontmatter and a step-by-step workflow. See `docs/DESIGN_GUIDELINES.md`.

### 4. Add reference documents

Create `plugins/my-plugin/skills/my-skill/references/*.md`. Keep each file under 150 lines. Link them from `SKILL.md` (or from another linked reference) so `tools/validate-references.py` can reach them; an unlinked reference fails `mise run validate:refs`.

A shell command in a reference is the only copy of that command, so a test reads it from the reference. `tests/validators/shipped.py` reads a command from its reference (a fenced block, the lines under a comment, one line or a code span) and runs it on files the test writes to a temporary directory, in bash with `failglob` and in zsh where it is installed. Add the test to the `test_*_commands.py` module of its topic, or to a new `tests/validators/test_*.py`: `run.sh` runs every such module. `test_shipped_commands.py` runs every fenced shell block of the skills in an empty repository; a block that holds a `<placeholder>` or calls `gh` is listed there with its reason.

### 5. Add hooks (optional)

If your skill produces a structured output file, add a PostToolUse hook and a report template reference, and keep the validator's section list equal to the template's H2 headings. Register the validator and template pair in `tests/validators/run.sh` (`check_template_coverage` and `check_template_reverse`): the drift guard only checks the pairs listed there. See `docs/DESIGN_GUIDELINES.md`. A new required section is a report-format change: bump the plugin version, give the validator a hint for reports written before the section existed, state the migration in the plugin README, and give every skill that reads the report a fallback for a report without it. The verification-effectiveness judgment cases live in `tests/validators/fixtures/`; `tests/validators/test_effectiveness_fixtures.py` pins their rule labels, statuses and debt types to the references: change one together with its case. Validator content checks are tested inline in `tests/validators/run.sh`.

### 6. Register in all marketplaces

Add entries to `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, and `.cursor-plugin/marketplace.json`. See existing plugins for each entry shape. Keep `version` in sync across marketplaces and all three manifest files (`mise run lint:cross-refs` fails on drift).

## Testing a plugin

**Claude Code:** `claude --plugin-dir ./plugins` loads every plugin in your working tree for one session (`/plugin marketplace add krokoko/cairn` installs the published default branch, not your local changes). Before a release, `claude plugin validate plugins/<plugin-name> --strict` checks the manifest and hooks; it needs the Claude Code CLI, so it is not part of `mise run build`.

**Codex:** from the repository root, `codex plugin marketplace add "$PWD"` registers the working tree as a local marketplace; then `codex plugin add <plugin-name>@cairn` and start a new session.

**Cursor (Agent Plugins):** copy the plugin folder into `~/.cursor/plugins/local/<plugin-name>` and run **Developer: Reload Window**; Cursor reads each plugin's root `plugin.json`. A team marketplace imported from the repository uses `.cursor-plugin/marketplace.json`.

**Kiro:** `kiro-cli powers install ./plugins/<plugin-name>`, or in the IDE **Powers** → **Add Custom Power** → **Import power from a folder**.

Verify each skill follows its workflow, loads references, produces the expected report format, and hooks validate output when applicable (hooks run in Claude Code only; in other clients the skill's last step re-checks the report headings).

## Code style

- JSON: 2-space indentation
- Markdown: ATX headings; run `mise run lint:md` before committing
- Shell scripts: `set -euo pipefail`, quote variables
- A comment that starts with `ponytail:` marks a deliberate shortcut: it names the limit of the simple version and when to replace it
