#!/usr/bin/env bash
set -euo pipefail

# PostToolUse hook: validates the structure of readiness-report.md and readiness-roadmap.md.
# Receives the hook JSON on stdin and reads tool_input.file_path (Claude Code Write/Edit events).
# Always exits 0 so the JSON printed on stdout is honoured. `systemMessage` is shown to the user;
# on failure `hookSpecificOutput.additionalContext` carries the finding into the model's context.

trap 'echo "{\"systemMessage\": \"WARNING: Report validation timed out.\"}"; exit 0' TERM

# emit <ok|warn|fail> <user message> [model context] -> one JSON object on stdout
emit() {
  python3 -c '
import json, sys
status, message = sys.argv[1], sys.argv[2]
out = {"systemMessage": message}
if status == "fail":
    context = sys.argv[3] if len(sys.argv) > 3 else message
    out["hookSpecificOutput"] = {"hookEventName": "PostToolUse", "additionalContext": context}
print(json.dumps(out))
' "$@"
}

INPUT=$(cat)
PARSE_ERROR=""
FILE_PATH=$(echo "$INPUT" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('tool_input',{}).get('file_path',''))" 2>&1) || PARSE_ERROR="$FILE_PATH"

if [ -n "$PARSE_ERROR" ]; then
  FIRST_LINE=${PARSE_ERROR%%$'\n'*}
  emit warn "WARNING: validate-report.sh could not parse hook input: ${FIRST_LINE}. Validation skipped."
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

# section_body <heading text> -> the lines of that H2 section, heading excluded
section_body() {
  awk -v want="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')" '
    /^##[ \t]/ {
      line = tolower($0)
      sub(/^##[ \t]+/, "", line)
      inside = (index(line, want) == 1)
      next
    }
    inside { print }
  ' "$FILE_PATH"
}

ERRORS=""

if [[ "$FILENAME" == "readiness-report.md" ]]; then
  # Check required sections
  for section in "Overall Score" "Category Breakdown" "Recommended Autonomy Level" "Workflow artifacts" "Collaboration effectiveness" "Blockers" "Roadmap"; do
    if ! has_h2 "$section"; then
      ERRORS="${ERRORS}Missing required section: '## ${section}'. "
    fi
  done

  # Overall score: a "Score: N/100" line with N from 0 to 100
  if has_h2 "Overall Score"; then
    body=$(section_body "Overall Score")
    if ! grep -qE 'Score:[*]*[[:space:]]*(100|[0-9]{1,2})[[:space:]]*/[[:space:]]*100' <<< "$body"; then
      ERRORS="${ERRORS}Overall Score must contain a line such as '**Score: 62/100**'. "
    fi
  fi

  # Autonomy level: a "Level: L0-L5" line anywhere in the section
  if has_h2 "Recommended Autonomy Level"; then
    body=$(section_body "Recommended Autonomy Level")
    if ! grep -qE 'Level:[*]*[[:space:]]*L[0-5]([^0-9]|$)' <<< "$body"; then
      ERRORS="${ERRORS}Autonomy level must be L0-L5 on a 'Level:' line. "
    fi
  fi

  # Category breakdown: one table row per category
  if has_h2 "Category Breakdown"; then
    body=$(section_body "Category Breakdown")
    rows=$(grep -E '^\|' <<< "$body" | grep -vcE '^\|[[:space:]]*(Category[[:space:]]*\||:?-)' || true)
    if [ "${rows:-0}" -lt 15 ]; then
      ERRORS="${ERRORS}Category Breakdown must list all 15 categories (found ${rows:-0} rows). "
    fi
  fi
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
    "${FILENAME} does not match its report template. ${ERRORS}"
else
  emit ok "Report structure validated successfully."
fi

exit 0
