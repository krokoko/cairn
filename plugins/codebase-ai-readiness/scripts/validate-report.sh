#!/usr/bin/env bash
set -euo pipefail

# PostToolUse hook: validates the structure of readiness-report.md and readiness-roadmap.md.
# Receives the hook JSON on stdin and reads tool_input.file_path (Claude Code Write/Edit events).
# Always exits 0 so the JSON printed on stdout is honoured. `systemMessage` is shown to the user;
# on failure `hookSpecificOutput.additionalContext` carries the finding into the model's context.

trap 'echo "{\"systemMessage\": \"WARNING: Report validation timed out.\"}"; exit 0' TERM

# emit <ok|warn|fail> <user message> [model context] -> one JSON object on stdout.
# Falls back to a fixed warning when python3 is missing or broken, so the hook still exits 0.
# -I (isolated mode) keeps a json.py in the session's working directory from being imported.
emit() {
  python3 -I -c '
import json, sys
status, message = sys.argv[1], sys.argv[2]
out = {"systemMessage": message}
if status == "fail":
    context = sys.argv[3] if len(sys.argv) > 3 else message
    out["hookSpecificOutput"] = {"hookEventName": "PostToolUse", "additionalContext": context}
print(json.dumps(out))
' "$@" 2>/dev/null \
    || printf '%s\n' '{"systemMessage": "WARNING: validate-report.sh needs a working python3 on PATH. Report validation skipped."}'
}

INPUT=$(cat)

# Only report files matter: leave every other Write/Edit without starting Python.
case "$INPUT" in
  *readiness-report.md* | *readiness-roadmap.md*) ;;
  *) exit 0 ;;
esac

# Python prints the path, or a one-line error, on stdout; stderr (interpreter or shim warnings) is
# dropped so that it can never be mistaken for the path.
PARSE_ERROR=""
FILE_PATH=$({ printf '%s' "$INPUT" | python3 -I -c '
import json, sys
try:
    data = json.load(sys.stdin)
    tool_input = data.get("tool_input") if isinstance(data, dict) else None
    path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    print(path if isinstance(path, str) else "")
except Exception as exc:
    print(f"{type(exc).__name__}: {exc}")
    sys.exit(1)
'; } 2>/dev/null) || PARSE_ERROR=${FILE_PATH:-python3 is missing or failed to start}

if [ -n "$PARSE_ERROR" ]; then
  emit warn "WARNING: validate-report.sh could not parse hook input: ${PARSE_ERROR}. Validation skipped."
  exit 0
fi

FILENAME=$(basename "$FILE_PATH")

# Only validate known report files
if [[ "$FILENAME" != "readiness-report.md" ]] && [[ "$FILENAME" != "readiness-roadmap.md" ]]; then
  exit 0
fi

if [ ! -f "$FILE_PATH" ]; then
  exit 0
fi

# has_h2 <heading text> -> true when the file has that H2 at the start of a line (any case).
# "### Heading" and prose mentions do not count; a suffix after the name is allowed.
has_h2() {
  grep -qiE "^##[[:space:]]+${1}([[:space:]]|\$)" "$FILE_PATH"
}

# section_body <heading text> -> the lines of that H2 section, heading excluded.
# LC_ALL=C: section names are ASCII, and BSD awk aborts on a byte that is not valid UTF-8.
section_body() {
  LC_ALL=C awk -v want="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')" '
    /^##[ \t]/ {
      line = tolower($0)
      sub(/^##[ \t]+/, "", line)
      inside = (index(line, want) == 1)
      next
    }
    inside { gsub(/\302\240/, " "); print } # a non-breaking space is a space: GNU grep keeps it out of [[:space:]]
  ' "$FILE_PATH"
}

ERRORS=""
unset GREP_OPTIONS # BSD grep honours it: --color=always would corrupt the numbers read below

if [[ "$FILENAME" == "readiness-report.md" ]]; then
  # Check required sections
  for section in "Overall Score" "Category Breakdown" "Recommended Autonomy Level" "Workflow artifacts" "Collaboration effectiveness" "Blockers" "Roadmap"; do
    if ! has_h2 "$section"; then
      ERRORS="${ERRORS}Missing required section: '## ${section}'. "
    fi
  done

  # Overall score: a "Score: N/100" line with N from 0 to 100 (emphasis placement is free)
  score=""
  if has_h2 "Overall Score"; then
    score=$(section_body "Overall Score" | grep -aoE 'Score[*]*:[*[:space:]]*(100|[0-9]{1,2})[*[:space:]]*/[*[:space:]]*100([^0123456789]|$)' | head -1 | grep -oE '[0-9]+' | head -1 || true)
    if [ -z "$score" ]; then
      ERRORS="${ERRORS}Overall Score must contain a line such as '**Score: 62/100**'. "
    fi
  fi

  # Autonomy level: a "Level: L0-L5" line anywhere in the section, plus the cap and containment
  # lines that generate-roadmap reads back
  if has_h2 "Recommended Autonomy Level"; then
    body=$(section_body "Recommended Autonomy Level")
    if ! grep -qE 'Level[*]*:[*[:space:]]*L[0-5]([^0123456789]|$)' <<< "$body"; then
      ERRORS="${ERRORS}Autonomy level must be L0-L5 on a 'Level:' line. "
    fi
    for label in "Autonomy cap applied" "Containment"; do
      if ! grep -qE "${label}[*]*:" <<< "$body"; then
        ERRORS="${ERRORS}Recommended Autonomy Level must contain a '**${label}:**' line. "
      fi
    done
  fi

  # Cross-field consistency: the cap rules only lower a level, so the stated level can exceed
  # neither the level its score maps to (bands of autonomy-levels.md) nor a limit named after the
  # cap label ("Capped at L3: ...", "at most L3", "L4, not L5: ...", "One level below ...").
  # The cap text runs from its label to the Containment line, so a wrapped line or a list under
  # the label is read. It stops there: a containment level can be written "L1, not L2". A
  # "Containment:" entry inside the cap text ends it early. In "LX, not LY" the limit is LX.
  # The finding is held in level_error until the score has been compared with the category rows.
  level_error=""
  if has_h2 "Overall Score" && has_h2 "Recommended Autonomy Level"; then
    level=$(section_body "Recommended Autonomy Level" | grep -aoE 'Level[*]*:[*[:space:]]*L[0-5]([^0123456789]|$)' | head -1 | grep -oE 'L[0-5]' | grep -oE '[0-5]' || true)
    captext=$(section_body "Recommended Autonomy Level" | LC_ALL=C awk '/Containment[*]*:/ { on = 0 } /Autonomy cap applied[*]*:/ { on = 1 } on' || true)
    limit=$(LC_ALL=C grep -aoE '([Cc]apped at|[Aa]t most) [*]*L[0-5]|L[0-5][*]*, not [*]*L[0-5]' <<< "$captext" | LC_ALL=C awk '{ sub(/, not .*/, ""); print }' | grep -oE 'L[0-5]' | grep -oE '[0-5]' | sort -n | head -1 || true)
    if [ -n "$score" ] && [ -n "$level" ]; then
      mapped=0
      for bound in 16 36 56 76 91; do
        if [ "$score" -ge "$bound" ]; then mapped=$((mapped + 1)); fi
      done
      # "One level below the score-mapped level" (the Unknown oracle strength rule) names a limit too
      if [ "$mapped" -gt 0 ] && LC_ALL=C grep -aqiE 'one level below (the (score|mapped)|L[0-5])' <<< "$captext" \
        && { [ -z "$limit" ] || [ "$limit" -ge "$mapped" ]; }; then
        limit=$((mapped - 1))
      fi
      # "Provisional" (the Assurance not established rule) never goes with L5: at 91+ that rule gives L4
      if LC_ALL=C grep -aqE '[Pp]rovisional' <<< "$captext" && { [ -z "$limit" ] || [ "$limit" -gt 4 ]; }; then
        limit=4
      fi
      if [ "$level" -gt "$mapped" ]; then
        level_error="Level L${level} is above L${mapped}, the level a score of ${score}/100 maps to: the cap rules only lower a level, so recommend L${mapped} or lower. "
      elif [ -n "$limit" ] && [ "$level" -gt "$limit" ]; then
        level_error="Level L${level} is above L${limit}, the limit named on the Autonomy cap applied line or in the text under it, up to the Containment line: recommend L${limit} or lower if that rule fired; if it did not, take it out of that text, which names only the rules that fired. "
      fi
    fi
  fi

  # Category breakdown: one row per category, matched by name (generate-roadmap keys on the names).
  # After "=" comes the weight of the category in scoring-rubric.md, in hundredths.
  if has_h2 "Category Breakdown"; then
    body=$(section_body "Category Breakdown")
    missing=""
    unscored=""
    weighted=""
    seen=""
    for entry in "Structure and modularity=10" "Documentation=6" "Testable boundaries=13" "CI reliability=10" \
      "Typing strength=7" "Deterministic environment and deployment=7" "Architecture decisions=4" \
      "Machine-readable intent=10" "Progressive context disclosure=4" "Hidden state and magic=4" \
      "Repository-scale reasoning=4" "Failure mode legibility=4" "Feedforward surfaces=9" \
      "Compound engineering readiness=4" "Context engineering friendliness=4"; do
      category=${entry%=*}
      row="^\|[[:space:]*]*([0-9.]+[[:space:]]+)?${category}[[:space:]*]*\|"
      if ! grep -qiE "$row" <<< "$body"; then
        missing="${missing}${category}; "
      elif ! cell=$(grep -m 1 -aoiE "${row}[^|0123456789/]*(100|[0-9]{1,2})([^0123456789.,]|[.,]([^0123456789]|\$)|\$)" <<< "$body"); then
        # generate-roadmap compares each category score with a floor: a template placeholder,
        # a blank or a number above 100 gives it nothing to compare. A marker before the number
        # ("~62", "**62**") is allowed; the score sits in the cell after the name. A decimal
        # ("62.5", "62,5") is no score either: the sum below adds whole numbers.
        unscored="${unscored}${category}; "
      else
        # The weight, then the row from its start to the character after its score (the first
        # scored row when a category is listed twice): the score is the last number of that line.
        weighted="${weighted}${entry#*=} ${cell}"$'\n'
        # The same number beside its name, for the finding below to show what was read
        digits=${cell%"${cell##*[0123456789]}"}
        seen="${seen}${category} ${digits##*[!0123456789]}; "
      fi
    done
    if [ -n "$missing" ]; then
      ERRORS="${ERRORS}Category Breakdown must list all 15 categories by name, each alone in the first cell of a table row that starts with '|', as in '| Documentation | 62 | notes |' (bold, or its number before it as in '2.2 Documentation', is read; a link, a suffix or a column before the name is not); missing: ${missing}"
    fi
    if [ -n "$missing" ] || [ -n "$unscored" ]; then
      # No sum to hold the score against: the level finding waits for the rows, as it waits below
      # behind a score that does not match them.
      level_error=""
    fi
    if [ -n "$unscored" ]; then
      ERRORS="${ERRORS}Every Category Breakdown row needs a score from 0 to 100, a whole number, in the cell after its name, as in '| Documentation | 62 | notes |'; not scored: ${unscored}"
    fi
    # The score is the weighted sum of the 15 row scores, rounded to the nearest integer, a half
    # up (scoring-rubric.md): one sum gives one score, so two runs cannot part at a band edge.
    # Without all 15 row scores there is no sum, and the errors above say what to fix.
    # LC_ALL=C: BSD awk writes the decimal separator of the locale.
    if [ -z "$missing" ] && [ -z "$unscored" ] && [ -n "$score" ]; then
      sum=$(LC_ALL=C awk -v stated="$score" '
        # keep the last number of the line, the row score, and add it up with its weight
        NF { weight = $1; sub(/[^0-9]*$/, ""); sub(/.*[^0-9]/, ""); hundredths += $0 * weight }
        END {
          rounded = int((hundredths + 50) / 100)
          if (stated + 0 != rounded) printf "%.2f %d", hundredths / 100, rounded
        }' <<< "$weighted" || true)
      if [ -n "$sum" ]; then
        ERRORS="${ERRORS}Score ${score}/100 does not match the Category Breakdown: the 15 row scores (the first number in the cell after each name), weighted as in scoring-rubric.md, add up to ${sum% *}, which rounds to ${sum#* }. Read as row scores: ${seen}if one of these is not the score of its row (a weight, an earlier score, a row of another table), put the score first in the cell after the name, in the first row that names the category. Otherwise: Write Score: ${sum#* }/100, or correct the row score that is wrong; then check the level against the corrected score. "
        # The level was compared with a score that is about to change: that finding is dropped.
        # ponytail: so is one against a limit named on the cap line, which does not depend on the
        # score. It comes back on the next write, once the score matches the rows.
        level_error=""
      fi
    fi
  fi
  ERRORS="${ERRORS}${level_error}"
fi

if [[ "$FILENAME" == "readiness-roadmap.md" ]]; then
  for section in "Critical path" "High-impact improvements"; do
    if ! has_h2 "$section"; then
      ERRORS="${ERRORS}Missing required section: '## ${section}'. "
    fi
  done
fi

if [ -n "$ERRORS" ]; then
  emit fail "Report validation failed: ${ERRORS}Please fix the report structure." \
    "${FILENAME} does not match the codebase-ai-readiness report template. ${ERRORS}This check applies to the report written by the plugin's skills; a file with the same name from another source is not expected to match."
else
  emit ok "Report structure validated successfully."
fi

exit 0
