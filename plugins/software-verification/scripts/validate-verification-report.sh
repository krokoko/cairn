#!/usr/bin/env bash
set -euo pipefail

# PostToolUse hook: validates the structure of verification-report.md, verification-strategy.md
# and ai-smells-gates-report.md.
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
  emit warn "WARNING: validate-verification-report.sh could not parse hook input: ${FIRST_LINE}. Validation skipped."
  exit 0
fi

FILENAME=$(basename "$FILE_PATH")

# Only validate known report files
if [[ "$FILENAME" != "verification-report.md" ]] && [[ "$FILENAME" != "verification-strategy.md" ]] && [[ "$FILENAME" != "ai-smells-gates-report.md" ]]; then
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

ERRORS=""

# Check for verification-report.md sections
if [[ "$FILENAME" == "verification-report.md" ]]; then
  for section in "Verification Maturity" "Component Breakdown" "Bug-Surface Classification" "Missing Oracles" "Exactness Analysis" "Human Review Requirements" "Autonomy Candidates" "Feedback Loop Completeness" "Workflow Gate Assessment" "Shift-Left Assessment" "Documentation Verification" "AgentOps Telemetry" "Requirement Traceability" "Verification Debt"; do
    if ! has_h2 "$section"; then
      ERRORS="${ERRORS}Missing required section: '## ${section}'. "
    fi
  done
fi

# Check for verification-strategy.md sections
if [[ "$FILENAME" == "verification-strategy.md" ]]; then
  for section in "Component Strategies" "Oracle Strategy" "Evidence Pipeline" "Verification Cost Tiers" "Shift-Left Recommendations" "Feedback Loop Improvements" "Workflow Gate Optimization" "Architecture Fitness Functions" "Eval Framework" "Generator-Evaluator Recommendations" "Documentation Verification" "Requirement Traceability" "Safe Evolution" "Implementation Roadmap"; do
    if ! has_h2 "$section"; then
      ERRORS="${ERRORS}Missing required section: '## ${section}'. "
    fi
  done
fi

# Check for ai-smells-gates-report.md sections
if [[ "$FILENAME" == "ai-smells-gates-report.md" ]]; then
  for section in "Gate Coverage Summary" "Coverage Matrix" "Git History Hygiene" "Gap Analysis" "Recommendations" "Human Review Heuristics"; do
    if ! has_h2 "$section"; then
      ERRORS="${ERRORS}Missing required section: '## ${section}'. "
    fi
  done
fi

# Leftover template placeholders mean a summary line was copied from the template, not assessed
if grep -qE '(^|[^A-Za-z0-9])X/(3|5|11)([^0-9]|$)|\[Tier Name\]|\[Level Name\]' "$FILE_PATH"; then
  ERRORS="${ERRORS}Template placeholders remain (X/5, X/3, X/11, [Tier Name] or [Level Name]): replace them with assessed values. "
fi

if [ -n "$ERRORS" ]; then
  emit fail "Report validation failed: ${ERRORS}Please fix the report structure." \
    "${FILENAME} does not match its report template. ${ERRORS}"
else
  emit ok "Report structure validated successfully."
fi

exit 0
