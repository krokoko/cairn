# Design Guidelines

This document describes how to design plugins for the Cairn marketplace.

## Plugin philosophy

Plugins are **declarative**. They consist of JSON manifests, Markdown skill definitions, shell scripts for hooks, and Markdown reference documents. There is no compilation step. The AI agent (Claude Code, Codex, Cursor, Kiro, or another Agent Plugins client) reads the skill instructions and uses its own capabilities to execute them.

A plugin packages **domain expertise** into a form that AI agents can consume. The skill tells the agent _what to do_ and _how to do it_; the reference documents provide the _knowledge_ the agent needs to make good decisions.

## Plugin roles (taxonomy)

Use these roles when naming and scoping plugins. Existing plugins already fit; **do not
rename plugin directories** to match—the taxonomy is for design and documentation only.

| Role | Purpose | Examples in this marketplace |
|------|---------|--------------------------------|
| **Assess** | Diagnose one dimension; produce a scored report | `assess-readiness`, `assess-verification`, `detect-ai-smells` |
| **Prescribe** | Turn assessment into prioritized actions or strategy | `generate-roadmap`, `design-strategy` |
| **Harden** | Enforce structure via hooks or gate patterns (validation, not generation) | PostToolUse validators, CI integration references in smells skill |

A single plugin may contain multiple skills across roles (e.g. diagnose + prescribe). Prefer
adding a new skill under an existing plugin when the domain matches; add a new plugin when the
domain or audience differs (readiness vs verification).

## Anatomy of a plugin

```text
plugins/<plugin-name>/
  plugin.json                 # Portable Agent Plugins manifest (agent-plugins.org): $schema, name, version, description, author, ...
  .claude-plugin/
    plugin.json               # Claude manifest: name, version, description, author, keywords, license
  .codex-plugin/
    plugin.json               # Codex manifest: name, version, description, author, interface
  hooks/
    hooks.json                # PostToolUse hook definitions
  scripts/
    *.sh                      # Shell scripts invoked by hooks
  skills/
    <skill-name>/
      SKILL.md                # Skill definition (YAML frontmatter + Markdown body)
      references/
        *.md                  # On-demand reference documents
  README.md                   # Plugin documentation
```

## Plugin manifest (`plugin.json`)

Three manifests describe the same plugin. The root `plugin.json` follows the [Agent Plugins specification](https://github.com/agentplugins/agent-plugins-spec) (v1.0.0) and is what spec-conformant clients such as Cursor, Kiro, and Codex load; Codex still reads `.codex-plugin/plugin.json` for its `interface` settings. Its schema is closed: only `$schema`, `name`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords`, and `extensions` are allowed, and `$schema` must be `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`. Skills are discovered from `skills/` by convention; hooks are not part of the published 1.0.0 spec (the 1.1.0 working draft adds portable hooks), so Cairn's `hooks/hooks.json` is written for and tested in Claude Code only: Codex does not load hooks from a package that has a root Agent Plugins manifest, and clients that do load Claude-format plugin hooks (Factory Droid and Junie document this) are untested. Keep `name` and `version` identical across all three manifests (`mise run lint:cross-refs` enforces this).

Common fields:

- `name`: Required. Kebab-case identifier (`^[a-z][a-z0-9]*(-[a-z0-9]+)*$`: no leading, trailing or doubled hyphen), max 64 characters.
- `version`: Semantic version (e.g., `0.1.0`).
- `description`: Max 500 characters. Explain what the plugin does in one sentence.
- `author`: Object with `name` (required by the Claude and Codex schemas) and optional `email` and `url`.
- `keywords`: Array of search terms.
- `license`: SPDX identifier (e.g., `Apache-2.0`).

## SKILL.md authoring rules

### Size limits

- **SKILL.md**: Maximum 400 lines. If your skill needs more, split it into multiple skills or move knowledge into reference documents.
- **Reference documents**: Maximum 150 lines each. Keep them focused on one topic.

### YAML frontmatter

Every SKILL.md must start with YAML frontmatter between `---` delimiters:

```yaml
---
name: my-skill-name
description: |
  What this skill does and when to invoke it. Include trigger phrases
  that users or agents might use: "assess readiness", "check my codebase"
  Optional argument: [optional-arg-description]
allowed-tools: Read Glob Grep
---
```

Write `description` as a block scalar (`description: |`, then the text on indented lines), as the template does: on the key line, a YAML parser rejects a description that holds a colon followed by a space and cuts one short at a space followed by `#`. The linter also rejects any other value that a YAML parser would not read as the text written, and says how to write it.

Required fields: `name`, `description`. Only fields from the [Agent Skills specification](https://agentskills.io/specification) are allowed (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`). The Agent Skills reference validator (`skills-ref`) and Anthropic's skill packaging tools reject unknown keys, and Agent Plugins clients must skip non-conformant skills, so client-specific keys such as `argument-hint` or `user-invocable` are rejected by the linter. Describe arguments in the description instead.

`allowed-tools` is a grant, not a description of what the skill uses. The specification defines it as the tools that are pre-approved to run and leaves support to each client. As read in December 2026, Claude Code and GitHub Copilot run the listed tools without asking while the skill is active and still offer every other tool behind its usual prompt; Codex and Gemini CLI do not read the line; no client documents it as a limit on what a skill may call. Keep the grant to the tools that only read: `Read Glob Grep`.

- Do not list `Bash`. It pre-approves every shell command for a skill that reads a repository it does not control, which is the grant the readiness plugin tells projects to flag (`agent-containment.md`, Execution grants). The linter rejects `Bash` with no command. With `Bash` left out, shell commands follow the user's own permission settings: a command the client treats as read-only runs as usual, and the client asks before the others.
- Do not list the write tool. Each skill writes one report, and the prompt for that write is intended: the user sees the file a read-only skill creates. No portable entry limits a write to one file.
- Do not replace `Bash` with a list of programs. The shipped commands are pipelines that run `awk` and `xargs`, which can start any program, so a list that covers them grants as much as `Bash` does, and an entry that holds a space (`Bash(git log:*)`) is split by clients that cut the line at spaces.

### Markdown body

The body should contain:

1. **Context**: One paragraph explaining what the skill produces and why.
2. **Workflow**: Numbered steps the agent should follow. Be specific about what tools to use, what to look for, and what to output.
3. **Output format**: In the last step, name the report template reference that holds the required sections and tables, and tell the agent to write the file with the file-write tool and then re-check the required headings (hooks do not run in every client).
4. **References**: Cite each `references/*.md` file in the step that needs it, in a sentence that starts with "Load" and states what the file is for, not in a list at the end.

### Writing effective instructions

- Write for an agent, not a human. Be explicit about what to search for, what patterns to match, what tools to use.
- Use imperative language: "Search for", "Read", "Calculate", "Write".
- Include concrete examples of patterns the agent should look for (file names, config keys, directory structures).
- Specify the output format precisely (section headings, table columns, score ranges).

## Reference documents

Reference documents contain domain knowledge that skills need. They are loaded on-demand by the agent when the skill references them.

- One topic per file. Don't combine scoring rubrics with tool catalogs.
- Use tables for structured data (scoring criteria, tool comparisons, decision matrices).
- Keep content actionable: the agent should be able to directly apply what it reads.
- Avoid narrative. Prefer structured formats: tables, lists, decision trees.
- Detection first: prefer signals an agent can search for (files, config keys, packages, CI steps) and the rule for scoring them over background prose.
- Route, do not catalogue: name one or two canonical tools per method and ecosystem, and keep dated statistics and long tool lists out. The companion [Software Verification Landscape](https://krokoko.github.io/verification-landscape/) holds the full, dated directory.
- No external URLs in skills or references (the landscape pointer in `toolchain-catalog.md` is the one exception). Primary-source URLs for new tools and claims go in the pull request description.

### Shell commands in references

An agent runs these commands as written, in bash or in zsh, and puts what they print into a report.

- Take a file list from git and filter it on the path: `git ls-files -z -co --exclude-standard | LC_ALL=C tr '\0' '\n' | grep -E '<path pattern>' | tr '\n' '\0' | xargs -0 -r grep ... --`. Do not walk the tree with `find .` and do not pass a bare glob: git leaves out ignored files and nested checkouts (an agent worktree inside the repository is a full copy of it), and a glob that matches nothing stops the command in zsh. Without `-z` git quotes a path that holds a non-ASCII letter, and that file is not read. Without `--` a path that starts with a dash is read as an option, and grep then reads no file at all. Without `LC_ALL=C`, `tr` on macOS stops at a path that is not valid UTF-8, and the list ends there. Where the command discards stderr, nothing says so. Leave out `node_modules`, `vendor` and `.claude/worktrees` by path as well (`grep -vE '(^|/)(node_modules|vendor|\.claude/worktrees)/'`): git lists a dependency directory that is not ignored, and every file of a worktree whose link no longer resolves, as when the repository is mounted under another path.
- git lists nothing where the codebase is not a git repository. Walk the tree there instead (the `allfiles` function of `spec-first-artifacts.md` does), or say beside the command that the result is then "not checked".
- Commands that answer one question read one file list. Write the list once in the block, as a shell function, and say in the first comment that the block runs as one command.
- When a list is cut, print the total and say what it counts: `... | awk 'NR<=20; END {print NR " open questions in total"}'`. A number the report asks for never comes from cut output. A ranking that shows its top rows on purpose (`sort -rn | head -10`) states no total: say in its comment how many rows it shows.
- Say in the comment which languages or layouts a command selects. Where it selects nothing, the result is "not checked", never zero: say so beside the command.
- Give a command that decides a score, a cap or a count a test that reads it from the reference and runs it on a tree built in a temporary directory (`tests/validators/shipped.py`; see the development guide).

## Hooks

Hooks are shell scripts that run after the agent performs certain actions (e.g., writing a file). They validate output and provide feedback.

### Design principles

- **PostToolUse only**: Hooks fire after the agent uses a tool (Write, Edit).
- **Validation, not generation**: Hooks check that output meets structural requirements. They do not generate content.
- **Fast and idempotent**: Hooks should complete in seconds. They should produce the same result if run multiple times.
- **Graceful degradation**: If a dependency is missing, warn but do not fail with a confusing error.
- **JSON feedback**: Hook scripts print one JSON object and exit 0. `systemMessage` is shown to the user only; to reach the agent on failure, also set `hookSpecificOutput.additionalContext` (with `hookEventName: "PostToolUse"`), worded as a statement of what is missing.
- **Anchored checks**: Match required sections as real headings at the start of a line (`^## Name`), and keep the validator's section list equal to the template's H2 list (`mise run test:validators` checks both directions).

### hooks.json format

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "bash \"${CLAUDE_PLUGIN_ROOT}/scripts/validate-report.sh\"",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

Quote the path placeholder and run the script through `bash`: an unquoted `${CLAUDE_PLUGIN_ROOT}` fails to start when the plugin is installed under a path that contains a space, and some clients copy plugins without the executable bit.

## Naming conventions

- Plugin names: kebab-case (`codebase-ai-readiness`)
- Skill names: kebab-case, must match directory name (`assess-readiness`)
- Script files: kebab-case (`validate-report.sh`)
- Reference files: kebab-case (`scoring-rubric.md`)

## Self-contained plugins

Each plugin must be fully self-contained. Do not reference files from other plugins. If two plugins share a concept (e.g., autonomy levels), duplicate the relevant content compactly in each plugin's reference documents. Word the sentences that decide a level or a rating the same in both copies and pin them in `tests/validators/test_shared_rules.py`: two copies that no test compares drift apart. `tools/validate-references.py` fails on a link that resolves into another plugin; links between skills of the same plugin are allowed.
