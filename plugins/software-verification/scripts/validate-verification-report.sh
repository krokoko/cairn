#!/usr/bin/env bash
set -euo pipefail

# PostToolUse hook: validates the structure of verification-report.md, verification-strategy.md
# and ai-smells-gates-report.md.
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
    || printf '%s\n' '{"systemMessage": "WARNING: validate-verification-report.sh needs a working python3 on PATH. Report validation skipped."}'
}

INPUT=$(cat)

# Only report files matter: leave every other Write/Edit without starting Python.
case "$INPUT" in
  *verification-report.md* | *verification-strategy.md* | *ai-smells-gates-report.md*) ;;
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
  emit warn "WARNING: validate-verification-report.sh could not parse hook input: ${PARSE_ERROR}. Validation skipped."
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
  for section in "Verification Maturity" "Component Breakdown" "Bug-Surface Classification" "Missing Oracles" "Exactness Analysis" "Human Review Requirements" "Autonomy Candidates" "Feedback Loop Completeness" "Workflow Gate Assessment" "Shift-Left Assessment" "Documentation Verification" "AgentOps Telemetry" "Requirement Traceability" "Verification Effectiveness and Assurance" "Verification Debt"; do
    if ! has_h2 "$section"; then
      ERRORS="${ERRORS}Missing required section: '## ${section}'. "
    fi
  done

  # Maturity tier: an "Overall tier: N/5" line with N from 0 to 5
  if has_h2 "Verification Maturity" \
    && ! grep -qiE 'tier[*]*:[*[:space:]]*[0-5][[:space:]]*/[[:space:]]*5([^0-9]|$)' "$FILE_PATH"; then
    ERRORS="${ERRORS}Verification Maturity must contain a line such as '**Overall tier**: 3/5 — Tier name'. "
  fi

  # Verification Effectiveness and Assurance. A report without it predates the section: say how to
  # migrate. Otherwise one awk pass over the section checks the counts line and the table: a
  # Qualification column whose cells start with one of the six statuses, a scope, an evidence
  # reference and a last qualified date behind every claim, and counts that match the rows.
  # LC_ALL=C: BSD awk aborts on a byte that is not valid UTF-8.
  if ! has_h2 "Verification Effectiveness and Assurance"; then
    ERRORS="${ERRORS}A report from an earlier plugin version has no Verification Effectiveness and Assurance section: re-run /assess-verification to assess it (debt IDs are kept); do not add the heading by hand. "
  else
    ERRORS="${ERRORS}$(LC_ALL=C awk -F'|' '
      function blank(cell) { cell = tolower(cell); gsub(/[ \t*`]/, "", cell); return (cell !~ /[0-9a-z]/ || cell ~ /^(none|never|n\/a|tbd)$/) }
      /^##[ \t]/ { h = tolower($0); sub(/^##[ \t]+/, "", h); inside = (index(h, "verification effectiveness and assurance") == 1); next }
      !inside { next }
      !counted && match(tolower($0), /qualified checks[*]*:[* \t]*[0-9]+[ \t]*\/[ \t]*[0-9]+/) {
        s = substr(tolower($0), RSTART, RLENGTH); sub(/^[^0-9]*/, "", s); split(s, part, "/"); cq = part[1] + 0; cn = part[2] + 0; counted = 1; next }
      !/^\|/ { if (rows) done = 1; next }
      done { next }
      { gsub(/\\[|]/, "/") }
      !col { for (i = 2; i < NF; i++) { c = tolower($i); gsub(/^[ \t*`]+/, "", c)
               if (c ~ /^qualification/) col = i; else if (c ~ /^qualified scope/) sc = i
               else if (c ~ /^evidence/) ev = i; else if (c ~ /^last qualified/) lq = i }
             next }
      /^\|[ \t:|-]*$/ { next }
      { rows++; s = tolower($col); gsub(/^[ \t*`]+/, "", s)
        if (s ~ /^not applicable/) na++
        else if (s ~ /^unqualified/ || s ~ /^not inspectable/) other++
        else if (s ~ /^partially qualified/ || s ~ /^stale/ || s ~ /^qualified/) {
          if (s ~ /^qualified/) q++
          if (!sc || !ev || !lq || blank($sc) || blank($ev) || blank($lq)) bare++ }
        else bad++ }
      END {
        p = "Verification Effectiveness and Assurance "
        if (!counted) printf "%smust contain a counts line such as **Qualified checks**: 3/12 (partially qualified 2, unqualified 4, stale 1, not inspectable 2; not applicable 3, outside the denominator). ", p
        if (!col) { printf "%smust contain a table with a Qualification column. ", p; exit }
        if (!rows) printf "%smust rate at least one row (with nothing to rate, one not applicable row that says why). ", p
        if (bad) printf "%shas %d row(s) whose Qualification cell does not start with unqualified, partially qualified, qualified, stale, not inspectable or not applicable (write a literal | inside a cell as \\|). ", p, bad
        if (bare) printf "%shas %d qualified, partially qualified or stale row(s) with no qualified scope, evidence reference or last qualified date: with none, the status is unqualified or not inspectable. ", p, bare
        if (counted && rows && !bad && (cq != q || cn != rows - na)) printf "%scounts %d/%d on its Qualified checks line, but the table has %d qualified row(s) out of %d that are not marked not applicable. ", p, cq, cn, q, rows - na
      }' "$FILE_PATH" 2>/dev/null || printf '%s' "The Verification Effectiveness and Assurance checks could not run. ")"
  fi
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

# Leftover template placeholders mean a summary line was copied from the template, not assessed.
# They follow a "Label:"; version text such as "2.X/3.X" is not a placeholder.
if grep -qE ':[*]*[[:space:]]*[XY]/[0-9]|\[Tier Name\]|\[Level Name\]' "$FILE_PATH"; then
  ERRORS="${ERRORS}Template placeholders remain (X/5, X/3, Y/3, X/11, [Tier Name] or [Level Name]) where an assessed value is expected. "
fi

if [ -n "$ERRORS" ]; then
  emit fail "Report validation failed: ${ERRORS}Please fix the report structure." \
    "${FILENAME} does not match the software-verification report template. ${ERRORS}This check applies to the report written by the plugin's skills; a file with the same name from another source is not expected to match."
else
  emit ok "Report structure validated successfully."
fi

exit 0
