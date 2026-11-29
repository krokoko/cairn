#!/usr/bin/env bash
# Tests for the PostToolUse report validators in both plugins.
#
# Covers each validator branch (good report passes, report missing a section
# fails and names it, headings must be real H2 lines, score / level / category
# checks, leftover placeholders, non-report files are ignored, failures reach
# the model through additionalContext) plus a two-way template-drift guard:
# every section a validator requires must exist as a heading in the matching
# report template, and every H2 in a template must be required by its
# validator. The drift guard is what catches a validator falling out of sync
# with its template (the class of bug these tests were added for).
#
# Deps: bash, python3 (same as the validators themselves). Exit 0 = all pass.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
READINESS="$REPO_ROOT/plugins/codebase-ai-readiness/scripts/validate-report.sh"
VERIFICATION="$REPO_ROOT/plugins/software-verification/scripts/validate-verification-report.sh"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

PASS=0
FAIL=0

# run_validator <script> <report-filename> <body> -> echoes the validator's stdout
run_validator() {
  local script="$1" fname="$2" body="$3"
  local path="$TMP/$fname"
  printf '%s\n' "$body" >"$path"
  printf '{"tool_input":{"file_path":"%s"}}' "$path" | bash "$script"
}

# expect <description> <actual> <substring-that-must-appear>
expect() {
  local desc="$1" actual="$2" needle="$3"
  if [[ "$actual" == *"$needle"* ]]; then
    PASS=$((PASS + 1))
  else
    FAIL=$((FAIL + 1))
    echo "FAIL: $desc"
    echo "  expected to contain: $needle"
    echo "  actual:              $actual"
  fi
}

# expect_absent <description> <actual> <substring-that-must-not-appear>
expect_absent() {
  local desc="$1" actual="$2" needle="$3"
  if [[ "$actual" != *"$needle"* ]]; then
    PASS=$((PASS + 1))
  else
    FAIL=$((FAIL + 1))
    echo "FAIL: $desc"
    echo "  expected NOT to contain: $needle"
    echo "  actual:                  $actual"
  fi
}

# sections_required_by <script> <filename> -> prints one required section per line.
# Extracts the `for section in "A" "B" ...` list guarded by the matching filename.
sections_required_by() {
  local script="$1" fname="$2"
  python3 - "$script" "$fname" <<'PY'
import re, sys
script, fname = sys.argv[1], sys.argv[2]
text = open(script).read()
# Find the `if [[ "$FILENAME" == "<fname>" ]]; then ... for section in <list>` block.
block = re.search(
    re.escape(f'"$FILENAME" == "{fname}"') + r'.*?for section in (.*?);\s*do',
    text, re.S)
if not block:
    sys.exit(0)
for m in re.finditer(r'"([^"]+)"', block.group(1)):
    print(m.group(1))
PY
}

# ---------------------------------------------------------------------------
# Readiness validator
# ---------------------------------------------------------------------------
CATEGORY_ROWS=$(for i in $(seq 1 15); do printf '| Category %s | 50 | ok |\n' "$i"; done)
READINESS_REPORT_OK=$(cat <<EOF
## Overall Score
**Score: 50/100**
## Recommended Autonomy Level
**Level: L2 — Reviewed**
## Category Breakdown
| Category | Score | Notes |
|----------|-------|-------|
$CATEGORY_ROWS
## Workflow artifacts
## Collaboration effectiveness
## Blockers
## Roadmap
EOF
)

out=$(run_validator "$READINESS" "readiness-report.md" "$READINESS_REPORT_OK")
expect "readiness-report: complete report validates" "$out" "validated successfully"

# Missing one section
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/\#\# Blockers/}")
expect "readiness-report: missing Blockers is reported" "$out" "Blockers"
expect "readiness-report: missing section fails" "$out" "validation failed"

# Valid sections but no L0-L5 level
READINESS_BAD_LEVEL="${READINESS_REPORT_OK/L2/high autonomy}"
out=$(run_validator "$READINESS" "readiness-report.md" "$READINESS_BAD_LEVEL")
expect "readiness-report: invalid autonomy level fails" "$out" "L0-L5"

# Headings must be real H2 lines: an H3 with the same text does not count
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/\#\# Blockers/### Blockers}")
expect "readiness-report: H3 heading does not satisfy a required H2" "$out" "Missing required section: '## Blockers'"

# Heading case is not significant
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/\#\# Workflow artifacts/## Workflow Artifacts}")
expect "readiness-report: Title-Case heading validates" "$out" "validated successfully"

# A numeric score line is required
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/\*\*Score: 50\/100\*\*/Score pending}")
expect "readiness-report: missing score fails" "$out" "Overall Score must contain"

# All 15 category rows are required
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Category 15 | 50 | ok |/}")
expect "readiness-report: missing category row fails" "$out" "15 categories"

# A failure reaches the model (additionalContext); a pass stays a user-facing notice
expect "readiness-report: failure carries additionalContext" "$out" '"additionalContext"'
out=$(run_validator "$READINESS" "readiness-report.md" "$READINESS_REPORT_OK")
expect_absent "readiness-report: success has no additionalContext" "$out" "additionalContext"

# Roadmap file
ROADMAP_OK=$(cat <<'EOF'
## Critical path (must-do for next level)
## High-impact improvements
EOF
)
out=$(run_validator "$READINESS" "readiness-roadmap.md" "$ROADMAP_OK")
expect "readiness-roadmap: complete roadmap validates" "$out" "validated successfully"

out=$(run_validator "$READINESS" "readiness-roadmap.md" "## High-impact improvements")
expect "readiness-roadmap: missing Critical path fails" "$out" "validation failed"

# Non-report file is ignored (no output)
out=$(run_validator "$READINESS" "notes.md" "## Whatever")
expect_absent "readiness: unrelated file is ignored" "$out" "validation"

# ---------------------------------------------------------------------------
# Verification validator
# ---------------------------------------------------------------------------
# Build a complete report body from the validator's own required-section list,
# so this stays correct as sections are added.
build_body() {
  local script="$1" fname="$2"
  sections_required_by "$script" "$fname" | while IFS= read -r s; do
    printf '## %s\n' "$s"
  done
}

for fname in verification-report.md verification-strategy.md ai-smells-gates-report.md; do
  body="$(build_body "$VERIFICATION" "$fname")"
  out=$(run_validator "$VERIFICATION" "$fname" "$body")
  expect "$fname: complete report validates" "$out" "validated successfully"

  # Drop the last required section and confirm it is reported as missing.
  last_section="$(sections_required_by "$VERIFICATION" "$fname" | tail -1)"
  partial="$(printf '%s\n' "$body" | grep -vF "## $last_section")"
  out=$(run_validator "$VERIFICATION" "$fname" "$partial")
  expect "$fname: missing '$last_section' is reported" "$out" "$last_section"
  expect "$fname: missing section fails" "$out" "validation failed"
done

out=$(run_validator "$VERIFICATION" "notes.md" "## Whatever")
expect_absent "verification: unrelated file is ignored" "$out" "validation"

# Headings must be real H2 lines; leftover template placeholders fail
body="$(build_body "$VERIFICATION" verification-report.md)"
out=$(run_validator "$VERIFICATION" verification-report.md "${body//\#\# /### }")
expect "verification-report: H3 headings do not satisfy required H2s" "$out" "validation failed"
expect "verification-report: failure carries additionalContext" "$out" '"additionalContext"'
out=$(run_validator "$VERIFICATION" verification-report.md "$body"$'\n''**Overall tier**: X/5 — [Tier Name]')
expect "verification-report: template placeholder fails" "$out" "placeholders remain"

# Regression guard for the specific section whose omission was the original bug.
body="$(build_body "$VERIFICATION" verification-report.md)"
expect "verification-report: validator requires Requirement Traceability" "$body" "## Requirement Traceability"

# ---------------------------------------------------------------------------
# Template-drift guard, both directions: every section a validator requires
# must exist as a heading in the matching template, and every H2 inside a
# template's fenced block must be required by the validator. This is what
# catches validator/template drift before it ships.
# ---------------------------------------------------------------------------
check_template_coverage() {
  local script="$1" fname="$2" template="$3"
  if [[ ! -f "$template" ]]; then
    FAIL=$((FAIL + 1))
    echo "FAIL: template not found for $fname: $template"
    return
  fi
  while IFS= read -r section; do
    [[ -z "$section" ]] && continue
    if grep -qF "## $section" "$template"; then
      PASS=$((PASS + 1))
    else
      FAIL=$((FAIL + 1))
      echo "FAIL: drift — '$fname' validator requires '## $section' but it is absent from $(basename "$template")"
    fi
  done < <(sections_required_by "$script" "$fname")
}

# check_template_reverse <script> <report-filename> <template>: every "## Heading"
# inside the template's fenced block must be in the validator's required list.
check_template_reverse() {
  local script="$1" fname="$2" template="$3"
  local required
  required="$(sections_required_by "$script" "$fname")"
  while IFS= read -r heading; do
    [[ -z "$heading" ]] && continue
    if grep -qxF "$heading" <<< "$required"; then
      PASS=$((PASS + 1))
    else
      FAIL=$((FAIL + 1))
      echo "FAIL: drift — $(basename "$template") has '## $heading' but the '$fname' validator does not require it"
    fi
  done < <(awk '/^```/ { fence = !fence; next } fence && /^## / { sub(/^## /, ""); print }' "$template")
}

SV_REF="$REPO_ROOT/plugins/software-verification/skills"
check_template_coverage "$VERIFICATION" verification-report.md \
  "$SV_REF/assess-verification/references/report-template.md"
check_template_coverage "$VERIFICATION" verification-strategy.md \
  "$SV_REF/design-strategy/references/strategy-report-template.md"
check_template_coverage "$VERIFICATION" ai-smells-gates-report.md \
  "$SV_REF/detect-ai-smells/references/ai-smells-gates-report-template.md"
check_template_reverse "$VERIFICATION" verification-report.md \
  "$SV_REF/assess-verification/references/report-template.md"
check_template_reverse "$VERIFICATION" verification-strategy.md \
  "$SV_REF/design-strategy/references/strategy-report-template.md"
check_template_reverse "$VERIFICATION" ai-smells-gates-report.md \
  "$SV_REF/detect-ai-smells/references/ai-smells-gates-report-template.md"

# Readiness templates. The roadmap template has conditional sections, so it is
# checked in the forward direction only.
AR_REF="$REPO_ROOT/plugins/codebase-ai-readiness/skills"
check_template_coverage "$READINESS" readiness-report.md \
  "$AR_REF/assess-readiness/references/report-template.md"
check_template_reverse "$READINESS" readiness-report.md \
  "$AR_REF/assess-readiness/references/report-template.md"
check_template_coverage "$READINESS" readiness-roadmap.md \
  "$AR_REF/generate-roadmap/references/roadmap-template.md"

# ---------------------------------------------------------------------------
# Reference path resolution (validate-references.py)
# ---------------------------------------------------------------------------
REF_OUT="$(python3 "$REPO_ROOT/tests/validators/test_validate_references.py")"
REF_EXIT=$?
printf '%s\n' "$REF_OUT"
REF_FAILS=0
while IFS= read -r line; do
  case "$line" in
    PASS*) PASS=$((PASS + 1)) ;;
    FAIL*) FAIL=$((FAIL + 1)); REF_FAILS=$((REF_FAILS + 1)) ;;
  esac
done <<< "$REF_OUT"
if [[ "$REF_EXIT" -ne 0 && "$REF_FAILS" -eq 0 ]]; then
  # The module crashed (import error, syntax error) before it could report a failed test.
  FAIL=$((FAIL + 1))
  echo "FAIL: test_validate_references.py exited $REF_EXIT without reporting a failed test"
fi

# ---------------------------------------------------------------------------
echo
echo "Validator tests: $PASS passed, $FAIL failed"
[[ "$FAIL" -eq 0 ]]
