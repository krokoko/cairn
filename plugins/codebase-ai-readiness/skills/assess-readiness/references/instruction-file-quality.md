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
| Context bloat | Always-loaded file overloaded with rules, examples and low-priority detail | Line count per always-loaded file; flag at about 200 lines (path-scoped rules and skills do not count) |
| Init fossilization | Generated once, never revised | File history shows a single commit while the code around it kept changing (not inspectable on a shallow clone) |
| Lint leakage | Rules a formatter or linter already enforces: naming case, indentation, import order, line length | Style rules in the file while a formatter or linter config covers the same rule |
| Skill leakage | Rare, task-specific procedures in the always-loaded file (release or migration steps) | Multi-step procedures most tasks never need; they belong in a skill or a path-scoped rule |
| Blind or stale reference | A path, script or command with no stated purpose, or one that no longer exists | Path check below; bare "see X" lines |
| Conflicting instructions | Two rules that cannot both be followed, within one file or across formats | Compare commands and always/never pairs across every format; quote both lines |

Size, history and missing paths are deterministic: report them as measured. The rest needs reading:
cite file and line for each instance and mark it "candidate" when unsure.

```bash
# size and revision count of always-loaded instruction files
for f in AGENTS.md CLAUDE.md .claude/CLAUDE.md .github/copilot-instructions.md .cursorrules GEMINI.md; do
  [ -f "$f" ] || continue
  echo "$f lines=$(wc -l < "$f" | tr -d ' ') commits=$(git log --oneline --follow -- "$f" | wc -l | tr -d ' ')"
done
# paths named in backticks that no longer exist (candidates: a path may be relative to a subdirectory)
for f in AGENTS.md CLAUDE.md .github/copilot-instructions.md; do [ -f "$f" ] || continue
  grep -oE '`[A-Za-z0-9_./-]+/[A-Za-z0-9_./-]*`' "$f" | tr -d '`' | sort -u |
    while read -r p; do [ -e "$p" ] || echo "$f: missing $p"; done; done
# style rules that a formatter or linter should own
grep -nEi 'camelCase|PascalCase|snake_case|indent|line length|import order|semicolon' \
  AGENTS.md CLAUDE.md .github/copilot-instructions.md 2>/dev/null
```

## Scoring profiles

| Profile | Signals |
|---------|---------|
| Strong | One consistent instruction set reaches every agent in use; commands are exercised by CI or a hook; named paths resolve; no bloat or fossilization; style rules live in tooling; procedures live in skills or path-scoped rules |
| Moderate | Present and current; one or two smells; commands present but never exercised |
| Weak | Generated and never revised, or a long file of mixed content, or formats that disagree, or names paths and commands that no longer exist |
| Absent | No instruction file in any format |

An instruction file is context, not enforcement: correctness still comes from oracles and gates. A
prohibition that matters must also be enforced; see "Enforced prohibitions" in `agent-containment.md`.

## Report fields

Record in the Feedforward surfaces notes: formats found; lines and commits per always-loaded file;
smells with file and line; cross-format conflicts; commands exercised (yes / no / not inspectable).
