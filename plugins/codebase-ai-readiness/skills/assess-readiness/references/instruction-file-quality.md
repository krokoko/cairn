# Instruction File Quality

Score instruction files on what they say and whether it is still true, never on rule count or
growth. Every always-loaded line costs context in every session, these files tend to grow without
pruning, and agents tend to follow a stale instruction even when the code disagrees. Load
`agent-surfaces.md` for the formats to search.

## What a strong file contains

| Content | Why it earns its place |
|---------|------------------------|
| Verified build, test and lint commands | The agent can validate its own change; the commands run as written |
| Non-standard practices and change boundaries | Tooling, conventions and forbidden actions an agent would not infer from the code. Skip repository tours the agent can list itself |
| Constraints the code cannot show | Security, data-handling and compatibility decisions an agent would otherwise guess |
| A reason beside each prohibition | A rule whose reason is lost cannot be safely deleted, so the file only grows |
| Pointers with a purpose | A short map: each linked doc says what it holds and when to load it |
| A conflict rule | Says what to do when the file and the existing code disagree (for example: follow the code and report the mismatch) |

## Six configuration smells

| Smell | Definition | Check |
|-------|------------|-------|
| Context bloat | Always-loaded file overloaded with rules, examples and low-priority detail | Line count per always-loaded file, unscoped rule files included (see `agent-surfaces.md`); flag at about 200 lines (rule files scoped by frontmatter and skills do not count) |
| Init fossilization | Generated once, never revised | File history shows a single commit while the code around it kept changing (not inspectable on a shallow clone) |
| Lint leakage | Rules a formatter or linter already enforces: naming case, indentation, import order, line length | Style rules in the file while a formatter or linter config covers the same rule |
| Skill leakage | Rare, task-specific procedures in the always-loaded file (release or migration steps) | Multi-step procedures most tasks never need; they belong in a skill or a path-scoped rule |
| Blind or stale reference | A path, script or command with no stated purpose, or one that no longer exists | Path check below; bare "see X" lines |
| Conflicting instructions | Two rules that cannot both be followed, within one file or across formats | Compare commands and always/never pairs across every format; quote both lines |

Size and history are deterministic: report them as measured. The path check prints candidates: drop
branch refs, MIME types, URL routes and `owner/repo` slugs, and confirm each remaining path before
reporting it. The rest needs reading: cite file and line for each instance and mark it "candidate"
when unsure. Where git prints `fatal: not a git repository`, the block read no instruction file:
record size, history and the path check as "not checked", and find the files by reading.

```bash
# every instruction file in the tree, in any format listed in agent-surfaces.md (run the block as one command)
ifiles() { git ls-files -co --exclude-standard "$@" -- AGENTS.md '*/AGENTS.md' CLAUDE.md '*/CLAUDE.md' GEMINI.md \
  .cursorrules .github/copilot-instructions.md '.github/instructions/*' '.claude/rules/*' '.cursor/rules/*' '.kiro/steering/*' ':!.claude/worktrees'; }
# size and revision count per file
ifiles -z | LC_ALL=C tr '\0' '\n' | while IFS= read -r f; do
  echo "$f lines=$(wc -l < "$f" | tr -d ' ') commits=$(git log --oneline --follow -- "$f" | wc -l | tr -d ' ')"
done
# rule files scoped by frontmatter: not always loaded, so they do not count for context bloat
{ grep -rlE '^paths:' .claude/rules; grep -rLE '^alwaysApply: *true' .cursor/rules
  grep -rlE '^inclusion: *(fileMatch|manual|auto)' .kiro/steering
  grep -rLE '^applyTo: *.?\*\*(/\*)?.? *$' .github/instructions; } 2>/dev/null
# paths named in backticks that no longer exist (candidates: checked from the root and from the file's directory)
ifiles -z | LC_ALL=C tr '\0' '\n' | while IFS= read -r f; do d=$(dirname -- "$f")
  grep -oE '`[A-Za-z0-9_./-]+/[A-Za-z0-9_./-]*`' -- "$f" | tr -d '`' | sort -u |
    while IFS= read -r p; do [ -e "$p" ] || [ -e "$d/$p" ] || echo "$f: missing $p"; done; done
# style rules that a formatter or linter should own
ifiles -z | xargs -0 grep -HnEi 'camelCase|PascalCase|snake_case|indent|line length|import order|semicolon' -- 2>/dev/null
```

## Scoring profiles

| Profile | Signals |
|---------|---------|
| Strong | One consistent instruction set reaches every agent in use; commands are exercised by CI or a hook; named paths resolve; no bloat or fossilization; style rules live in tooling; procedures live in skills or path-scoped rules |
| Moderate | Present and current; one or two smells; commands present but never exercised |
| Weak | Generated and never revised, or a long file of mixed content, or formats that disagree, or names paths and commands that no longer exist |
| Absent | No always-loaded instruction file in any format (first row of the table in `agent-surfaces.md`) |

A file's profile (Strong, Moderate or Weak) sets the instruction-file line of the Feedforward band
with the same name; the band itself is decided with the other signals in `feedforward-surfaces.md`.

An instruction file is context, not enforcement: correctness still comes from oracles and gates. A
prohibition that matters must also be enforced; see "Enforced prohibitions" in `agent-containment.md`.

## Report fields

Record in the Feedforward surfaces notes: formats found; lines and commits per always-loaded file;
smells with file and line; cross-format conflicts; commands exercised (yes / no / not inspectable).
