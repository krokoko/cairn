#!/usr/bin/env bash
# Tests for the PostToolUse report validators in both plugins.
#
# Covers each validator branch (good report passes, report missing a section
# fails and names it, headings must be real H2 lines, score / level / category
# / tier checks, leftover placeholders, non-report files are ignored, failures
# reach the model through additionalContext), the hook contract (malformed
# input, a missing or failing python3, a json.py in the working directory),
# the content checks of the Verification Effectiveness and Assurance section,
# the judgment fixtures in tests/validators/fixtures (through
# test_effectiveness_fixtures.py), the other test_* modules beside this script,
# plus a two-way template-drift guard: every section a validator requires must
# exist as an H2 in the matching report template, and every H2 in a template
# must be required by its validator. The drift guard is what catches a
# validator falling out of sync with its template (the class of bug these
# tests were added for).
#
# Deps: bash, python3 (same as the validators themselves), git, node for the
# test_*.cjs modules, and unzip for the artifact read test (skipped without it,
# except on CI). Exit 0 = all pass.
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
CATEGORY_ROWS=$(printf '| %s | 50 | ok |\n' \
  "Structure and modularity" "Documentation" "Testable boundaries" "CI reliability" \
  "Typing strength" "Deterministic environment and deployment" "Architecture decisions" \
  "Machine-readable intent" "Progressive context disclosure" "Hidden state and magic" \
  "Repository-scale reasoning" "Failure mode legibility" "Feedforward surfaces" \
  "Compound engineering readiness" "Context engineering friendliness")
READINESS_REPORT_OK=$(cat <<EOF
## Overall Score
**Score: 50/100**
## Recommended Autonomy Level
**Level: L2 — Reviewed**
**Autonomy cap applied:** none
**Containment:** not inspectable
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

# with_score <N> <report> -> the report with Score: N/100 and each of its fifteen rows of 50 at N.
# The hook compares the score with the weighted sum of the rows, and the weights add up to 1, so
# fifteen rows of N give N: a case that needs another score than 50 keeps the two in agreement.
# ponytail: for a report that still reads "Score: 50/100" over rows of "| 50 | ok |", as the base one does.
with_score() {
  local report="${2/50\/100/$1/100}"
  printf '%s\n' "${report//| 50 | ok |/| $1 | ok |}"
}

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
expect_absent "readiness-report: a missing score is not also a level above the score" "$out" "is above"
expect_absent "readiness-report: a missing score is not compared with the rows" "$out" "does not match the Category Breakdown"

# All 15 categories are required, by name
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Typing strength |/| Types |}")
expect "readiness-report: renamed category row fails" "$out" "15 categories"
expect "readiness-report: missing category is named" "$out" "Typing strength"
expect_absent "readiness-report: with a category missing the score is not compared with the rows" "$out" "does not match the Category Breakdown"

# Each category row carries a score from 0 to 100 (generate-roadmap compares it with a floor)
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Documentation | 50 |/| Documentation | XX |}")
expect "readiness-report: an unfilled category score fails" "$out" "not scored: Documentation"
expect "readiness-report: the category error says where the score goes" "$out" "in the cell after its name"
expect_absent "readiness-report: with a row not scored the score is not compared with the rows" "$out" "does not match the Category Breakdown"
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Documentation | 50 |/| Documentation | 250 |}")
expect "readiness-report: a category score above 100 fails" "$out" "needs a score from 0 to 100"
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Documentation | 50 |/| Documentation |  |}")
expect "readiness-report: a blank category score fails" "$out" "not scored: Documentation"
# A row that leaves 50 moves the weighted sum, so the cases below state the score their rows give.
# Documentation weighs 0.06: the other fourteen rows of 50 give 47, and its own score adds 0.06 a point.
doc62="${READINESS_REPORT_OK/50\/100/51/100}" # 47 + 3.72 = 50.72
out=$(run_validator "$READINESS" "readiness-report.md" "${doc62/| Documentation | 50 |/| Documentation | **62**/100 |}")
expect "readiness-report: a bold or N/100 category score validates" "$out" "validated successfully"
for pair in "0 47" "7 47" "100 53"; do # 47.00, 47.42 and 53.00
  score="${pair% *}" stated="${pair#* }"
  rep="${READINESS_REPORT_OK/50\/100/$stated/100}"
  out=$(run_validator "$READINESS" "readiness-report.md" "${rep/| Documentation | 50 |/| Documentation | $score |}")
  expect "readiness-report: a category score of $score validates" "$out" "validated successfully"
done
out=$(run_validator "$READINESS" "readiness-report.md" "${doc62/| Documentation | 50 |/| Documentation | ~62 |}")
expect "readiness-report: a marker before a category score validates" "$out" "validated successfully"
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Documentation | 50 |/| Documentation | XX/100 |}")
expect "readiness-report: an XX/100 category score fails" "$out" "not scored: Documentation"

# The score is the weighted sum of the fifteen row scores, rounded to the nearest integer, with the
# weights of scoring-rubric.md. The report this check was added for: Score 95 over fifteen rows of 50.
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/50\/100/95/100}")
expect "readiness-report: a score that is not the weighted sum of the rows fails" "$out" "Score 95/100 does not match the Category Breakdown"
expect "readiness-report: the sum error names the sum and the score it rounds to" "$out" "add up to 50.00, which rounds to 50"
expect "readiness-report: the sum error names its remedy" "$out" "Write Score: 50/100, or correct the row score that is wrong; then check the level against the corrected score"
# Rows that differ: 8.00 + 3.60 + 11.70 + 8.50 + 4.90 + 4.55 + 0.80 + 7.50 + 1.20 + 1.00 + 1.40 +
# 1.60 + 4.50 + 0.32 + 1.80 = 61.37. Their plain mean is 51.87: a sum that left the weights out,
# or swapped two weights that differ, is not 61.37.
UNEVEN_ROWS=$(printf '| %s | ok |\n' \
  "Structure and modularity | 80" "Documentation | 60" "Testable boundaries | 90" "CI reliability | 85" \
  "Typing strength | 70" "Deterministic environment and deployment | 65" "Architecture decisions | 20" \
  "Machine-readable intent | 75" "Progressive context disclosure | 30" "Hidden state and magic | 25" \
  "Repository-scale reasoning | 35" "Failure mode legibility | 40" "Feedforward surfaces | 50" \
  "Compound engineering readiness | 8" "Context engineering friendliness | 45")
uneven="${READINESS_REPORT_OK/$CATEGORY_ROWS/$UNEVEN_ROWS}"
out=$(run_validator "$READINESS" "readiness-report.md" "${uneven/50\/100/61/100}")
expect "readiness-report: rows that differ validate with their rounded weighted sum" "$out" "validated successfully"
for score in 60 62; do
  out=$(run_validator "$READINESS" "readiness-report.md" "${uneven/50\/100/$score/100}")
  expect "readiness-report: a score of $score, one point off the rounded sum, fails" "$out" "add up to 61.37, which rounds to 61"
done
# A row is added up as the number it shows, whatever is written round it: the same rows, six of
# them written another way, give the same sum (08 is eight: no octal)
marked="${uneven/| 80 |/| ~80 |}"; marked="${marked/| 60 |/| 60/100 |}"; marked="${marked/| 90 |/| **90** |}"
marked="${marked/| 85 |/| **85**/100 |}"; marked="${marked/| Typing strength | 70 |/| **2.5 Typing strength** |70|}"
out=$(run_validator "$READINESS" "readiness-report.md" "${marked/| 8 |/| 08 |}")
expect "readiness-report: a marker, N/100, bold, a leading zero and a numbered name leave the row score as it shows" "$out" "add up to 61.37, which rounds to 61"
# An exact half rounds up, so one sum gives one score: fourteen rows of 50 and Documentation at
# 75 give 51.50
half="${READINESS_REPORT_OK/| Documentation | 50 |/| Documentation | 75 |}"
out=$(run_validator "$READINESS" "readiness-report.md" "${half/50\/100/52/100}")
expect "readiness-report: a sum of 51.50 validates with a score of 52" "$out" "validated successfully"
for score in 51 53; do
  out=$(run_validator "$READINESS" "readiness-report.md" "${half/50\/100/$score/100}")
  expect "readiness-report: a sum of 51.50 fails with a score of $score" "$out" "add up to 51.50, which rounds to 52"
done
# A row score is a whole number: a decimal cannot be added up with the others
for decimal in "62.5" "62,5"; do
  out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Documentation | 50 |/| Documentation | $decimal |}")
  expect "readiness-report: a row score of $decimal is not a score" "$out" "a whole number, in the cell after its name"
  expect "readiness-report: the row scored $decimal is named" "$out" "not scored: Documentation"
  expect_absent "readiness-report: no sum is given while a row has no whole number ($decimal)" "$out" "add up to"
done
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| Documentation | 50 |/| Documentation | 50. |}")
expect "readiness-report: a full stop after a row score leaves it a whole number" "$out" "validated successfully"
# A wrong score under a level above it gives one finding, the score: the level was compared with a
# score that is about to change, and "recommend L2 or lower" would lower a level that rows of 95 allow
wrong="${READINESS_REPORT_OK//| 50 | ok |/| 95 | ok |}"
out=$(run_validator "$READINESS" "readiness-report.md" "${wrong/L2 — Reviewed/L5 — End-to-end autonomous}")
expect "readiness-report: a wrong score under a level above it fails on the score" "$out" "add up to 95.00, which rounds to 95"
expect_absent "readiness-report: a wrong score is the only consistency finding" "$out" "is above"
# The comparison needs the Score line and the rows, not the level section
out=$(run_validator "$READINESS" "readiness-report.md" "$(grep -v '^## Recommended Autonomy Level' <<< "${READINESS_REPORT_OK/50\/100/95/100}")")
expect "readiness-report: the score is compared with the rows when the level section is missing" "$out" "add up to 50.00, which rounds to 50"
# Without the Overall Score section the hook names it and still reads the rows (it does not stop on a score it never read)
out=$(run_validator "$READINESS" "readiness-report.md" "$(grep -vE '^## Overall Score|^\*\*Score' <<< "$READINESS_REPORT_OK")")
expect "readiness-report: a missing Overall Score section is named" "$out" "Missing required section: '## Overall Score'"
# The letter case of a category name is not significant, for its row and for its score
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/| CI reliability |/| CI Reliability |}")
expect "readiness-report: a category name in another letter case validates" "$out" "validated successfully"
# A category listed twice is added up once, with the score of its first row
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/$CATEGORY_ROWS/$CATEGORY_ROWS$'\n'| Documentation | 100 | listed again |}")
expect "readiness-report: a category listed twice is added up once, with its first score" "$out" "validated successfully"
# A number that stands before the score in the cell after the name is the one added up (here a
# weight column): the finding shows what was read and says where the score goes before it names a score
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK//| 50 | ok |/| 10% | 50 | ok |}")
expect "readiness-report: the sum error shows the row scores it read" "$out" "Read as row scores: Structure and modularity 10; Documentation 10; "
expect "readiness-report: the sum error says where the score goes before it names a score to write" "$out" "in the first row that names the category. Otherwise: Write Score: 10/100"
# With a row not scored there is no sum: the level waits, as it does behind a score that does not match
# (rows of 95 under Score 50 and L5: "recommend L2 or lower" would lower a level those rows allow)
above="${wrong/L2 — Reviewed/L5 — End-to-end autonomous}"
out=$(run_validator "$READINESS" "readiness-report.md" "${above/| Documentation | 95 |/| Documentation | XX |}")
expect "readiness-report: a row not scored under a wrong score and a level above it fails on the row" "$out" "not scored: Documentation"
expect_absent "readiness-report: the level is not held against a score the rows could not confirm" "$out" "is above"
# A footnote mark after a score is no digit in any locale (in a negated range glibc reads ¹ as one of 0-9)
marked="${READINESS_REPORT_OK/50\/100\*\*/50/100¹**}"
printf '%s\n' "${marked/| Documentation | 50 |/| Documentation | 50¹ |}" >"$TMP/readiness-report.md"
out=$(printf '{"tool_input":{"file_path":"%s"}}' "$TMP/readiness-report.md" | LC_ALL=en_US.UTF-8 bash "$READINESS" 2>/dev/null)
expect "readiness-report: a footnote mark after the score and after a row score validates" "$out" "validated successfully"
# A non-breaking space is a space wherever the hook reads one: after a pipe, after "Score:", inside a category name
nbsp=$'\302\240'
spaced="${READINESS_REPORT_OK/Score: 50/Score:${nbsp}50}"; spaced="${spaced/| CI reliability | 50 |/|${nbsp}CI${nbsp}reliability${nbsp}|${nbsp}50${nbsp}|}"
out=$(run_validator "$READINESS" "readiness-report.md" "$spaced")
expect "readiness-report: non-breaking spaces validate" "$out" "validated successfully"
# The sum keeps its decimal point where the locale writes a comma (BSD awk follows the locale).
# ponytail: a system without this locale runs the case in the C locale, where it cannot fail.
printf '%s\n' "${READINESS_REPORT_OK/50\/100/95/100}" >"$TMP/readiness-report.md"
out=$(printf '{"tool_input":{"file_path":"%s"}}' "$TMP/readiness-report.md" | LC_ALL=de_DE.UTF-8 bash "$READINESS" 2>/dev/null)
expect "readiness-report: the sum is written with a decimal point in a comma locale" "$out" "add up to 50.00, which rounds to 50"

# The cap and containment lines are required (generate-roadmap reads them)
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/\*\*Containment:\*\* not inspectable/}")
expect "readiness-report: missing Containment line fails" "$out" "Containment:"

# A failure reaches the model (additionalContext); a pass stays a user-facing notice
expect "readiness-report: failure carries additionalContext" "$out" '"additionalContext"'
out=$(run_validator "$READINESS" "readiness-report.md" "$READINESS_REPORT_OK")
expect_absent "readiness-report: success has no additionalContext" "$out" "additionalContext"

# Emphasis placement on the score, level, cap and containment lines is not significant; the
# score is out of 100
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/\*\*Score: 50\/100\*\*/**Score:** **50**/**100**}")
expect "readiness-report: a score line with the number alone in bold validates" "$out" "validated successfully"
styled="${READINESS_REPORT_OK/\*\*Score: 50\/100\*\*/**Score**: 50/100}"
styled="${styled/\*\*Level: L2 — Reviewed\*\*/**Level**: **L2** — Reviewed}"
styled="${styled/\*\*Autonomy cap applied:\*\*/**Autonomy cap applied**:}"
styled="${styled/\*\*Containment:\*\*/**Containment**:}"
out=$(run_validator "$READINESS" "readiness-report.md" "$styled")
expect "readiness-report: label-style score, level, cap and containment lines validate" "$out" "validated successfully"
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/50\/100/50/1000}")
expect "readiness-report: score out of 1000 fails" "$out" "Overall Score must contain"

# A byte that is not valid UTF-8 must not abort the validator (BSD awk stops on it in a UTF-8 locale)
printf '%s\ncaf\xe9\n' "$READINESS_REPORT_OK" >"$TMP/readiness-report.md"
out=$(printf '{"tool_input":{"file_path":"%s"}}' "$TMP/readiness-report.md" | LC_ALL=en_US.UTF-8 bash "$READINESS" 2>/dev/null)
expect "readiness-report: a byte that is not valid UTF-8 does not abort validation" "$out" "validated successfully"

# Cross-field consistency: the level can exceed neither the score-mapped level nor a named cap
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/L2 — Reviewed/L5 — End-to-end autonomous}")
expect "readiness-report: a level above the score-mapped level fails" "$out" "Level L5 is above L2, the level a score of 50/100 maps to"
out=$(run_validator "$READINESS" "readiness-report.md" "$(with_score 55 "$READINESS_REPORT_OK")")
expect "readiness-report: the top of a score band keeps its level" "$out" "validated successfully"
edge="${READINESS_REPORT_OK/L2 — Reviewed/L3 — Bounded iteration}"
out=$(run_validator "$READINESS" "readiness-report.md" "$(with_score 55 "$edge")")
expect "readiness-report: one point below a band does not reach its level" "$out" "Level L3 is above L2, the level a score of 55/100 maps to"
out=$(run_validator "$READINESS" "readiness-report.md" "$(with_score 56 "$edge")")
expect "readiness-report: the bottom of a score band reaches its level" "$out" "validated successfully"
capped="$(with_score 80 "$READINESS_REPORT_OK")"; capped="${capped/L2 — Reviewed/L4 — Verified autonomy}"
named="**Autonomy cap applied:** Capped at L3: no requirement files"
out=$(run_validator "$READINESS" "readiness-report.md" "${capped/\*\*Autonomy cap applied:\*\* none/$named}")
expect "readiness-report: a level above the named cap fails" "$out" "Level L4 is above L3, the limit named on the Autonomy cap applied line"
lowered="${capped/L4 — Verified autonomy/L3 — Bounded iteration}"
out=$(run_validator "$READINESS" "readiness-report.md" "${lowered/\*\*Autonomy cap applied:\*\* none/$named}")
expect "readiness-report: a level at the named cap validates" "$out" "validated successfully"
top="$(with_score 95 "$READINESS_REPORT_OK")"; top="${top/L2 — Reviewed/L5 — End-to-end autonomous}"
out=$(run_validator "$READINESS" "readiness-report.md" "${top/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** L4, not L5: no telemetry that detects silent failures}")
expect "readiness-report: L5 beside a missing L5 prerequisite fails" "$out" "Level L5 is above L4, the limit named on the Autonomy cap applied line"
# Of several named limits the lowest binds, whatever its position or the case of "capped"
both="${top/L5 — End-to-end autonomous/L4 — Verified autonomy}"
out=$(run_validator "$READINESS" "readiness-report.md" "${both/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** L4, not L5: no telemetry; capped at L3: no requirement files}")
expect "readiness-report: the lowest of several named limits binds" "$out" "Level L4 is above L3, the limit named on the Autonomy cap applied line"
# The words of the rule table name a limit too, with the level in bold or not
out=$(run_validator "$READINESS" "readiness-report.md" "${capped/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** Spec-first cap: at most **L3**}")
expect "readiness-report: 'at most L3' names a limit, bold or not" "$out" "Level L4 is above L3, the limit named on the Autonomy cap applied line"
below="**Autonomy cap applied:** One level below the score-mapped level: oracle strength unknown"
rel="$(with_score 60 "$edge")"
out=$(run_validator "$READINESS" "readiness-report.md" "${rel/\*\*Autonomy cap applied:\*\* none/$below}")
expect "readiness-report: 'One level below' beside the score-mapped level fails" "$out" "Level L3 is above L2, the limit named on the Autonomy cap applied line"
rel="$(with_score 60 "$READINESS_REPORT_OK")"
out=$(run_validator "$READINESS" "readiness-report.md" "${rel/\*\*Autonomy cap applied:\*\* none/$below}")
expect "readiness-report: 'One level below' with the level lowered validates" "$out" "validated successfully"
# A list under the cap label is read; a limit phrase on the Containment line is not a named cap
listed=$'**Autonomy cap applied:**\n\n- Capped at L3: no requirement files\n- L4, not L5: no telemetry that detects silent failures'
out=$(run_validator "$READINESS" "readiness-report.md" "${top/\*\*Autonomy cap applied:\*\* none/$listed}")
expect "readiness-report: a limit in a list under the cap label is read" "$out" "Level L5 is above L3, the limit named on the Autonomy cap applied line"
out=$(run_validator "$READINESS" "readiness-report.md" "${capped/\*\*Containment:\*\* not inspectable/**Containment:** level 1; one agent job is capped at L2 by policy}")
expect "readiness-report: only the cap text names a limit" "$out" "validated successfully"
# Both conditions at once (the report this check was added for): one error, on the score, with its remedy
worst="$(with_score 41 "$READINESS_REPORT_OK")"; worst="${worst/L2 — Reviewed/L5 — End-to-end autonomous}"
out=$(run_validator "$READINESS" "readiness-report.md" "${worst/\*\*Autonomy cap applied:\*\* none/$named}")
expect "readiness-report: score 41, L5, Capped at L3 fails on the score" "$out" "Level L5 is above L2, the level a score of 41/100 maps to"
expect "readiness-report: the score error names its remedy" "$out" "so recommend L2 or lower"
expect_absent "readiness-report: one consistency error per report" "$out" "the limit named"
# "One level below" is one limit among the others: the lowest binds, and L0 has no level below it
out=$(run_validator "$READINESS" "readiness-report.md" "${both/\*\*Autonomy cap applied:\*\* none/$below; Capped at L3: no requirement files}")
expect "readiness-report: a named limit below 'One level below' binds" "$out" "Level L4 is above L3, the limit named on the Autonomy cap applied line"
rel="$(with_score 60 "$edge")"
out=$(run_validator "$READINESS" "readiness-report.md" "${rel/\*\*Autonomy cap applied:\*\* none/$below; Capped at L3: unqualified gating check (VD-4)}")
expect "readiness-report: 'One level below' binds beside a named limit at the score-mapped level" "$out" "Level L3 is above L2, the limit named on the Autonomy cap applied line"
for form in "One level below the mapped level: oracle strength unknown" "Oracle strength unknown: one level below L3"; do
  out=$(run_validator "$READINESS" "readiness-report.md" "${rel/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** $form}")
  expect "readiness-report: '$form' names a limit" "$out" "Level L3 is above L2, the limit named on the Autonomy cap applied line"
done
low="$(with_score 10 "$READINESS_REPORT_OK")"; low="${low/L2 — Reviewed/L0 — Human only}"
out=$(run_validator "$READINESS" "readiness-report.md" "${low/\*\*Autonomy cap applied:\*\* none/$below}")
expect "readiness-report: 'One level below' at a score that maps to L0 validates" "$out" "validated successfully"
low="$(with_score 20 "$READINESS_REPORT_OK")"; low="${low/L2 — Reviewed/L1 — Assisted}"
out=$(run_validator "$READINESS" "readiness-report.md" "${low/\*\*Autonomy cap applied:\*\* none/$below}")
expect "readiness-report: 'One level below' at a score that maps to L1 allows L0" "$out" "Level L1 is above L0, the limit named on the Autonomy cap applied line"
# In "LX, not LY" the limit is LX: an explanation such as "L3, not L2" does not name L2
out=$(run_validator "$READINESS" "readiness-report.md" "${rel/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** none: the score now maps to L3, not L2}")
expect "readiness-report: 'L3, not L2' names L3 as the limit, not L2" "$out" "validated successfully"
# The rule table's capital "At most", bold levels round "not", label-style cap and containment lines
out=$(run_validator "$READINESS" "readiness-report.md" "${capped/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** At most L3: Testable boundaries below 51}")
expect "readiness-report: 'At most L3' as the rule table writes it names a limit" "$out" "Level L4 is above L3, the limit named on the Autonomy cap applied line"
styledcap="${capped/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied**: Capped at L3: no requirement files}"
out=$(run_validator "$READINESS" "readiness-report.md" "${styledcap/\*\*Containment:\*\* not inspectable/**Containment**: level 1; one agent job is capped at L2 by policy}")
expect "readiness-report: label-style cap and containment lines bound the cap text" "$out" "Level L4 is above L3, the limit named on the Autonomy cap applied line"
out=$(run_validator "$READINESS" "readiness-report.md" "${top/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** **L4**, not **L5**: no telemetry that detects silent failures}")
expect "readiness-report: bold levels in 'L4, not L5' name a limit" "$out" "Level L5 is above L4, the limit named on the Autonomy cap applied line"
expect "readiness-report: the limit error says which text the hook reads" "$out" "or in the text under it, up to the Containment line"
expect "readiness-report: the limit error names its remedy" "$out" "recommend L4 or lower if that rule fired; if it did not, take it"
# "Provisional" (the Assurance not established rule) never goes with L5
out=$(run_validator "$READINESS" "readiness-report.md" "${top/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** Provisional: qualification of critical checks to confirm}")
expect "readiness-report: L5 beside 'Provisional' fails" "$out" "Level L5 is above L4, the limit named on the Autonomy cap applied line"
out=$(run_validator "$READINESS" "readiness-report.md" "${both/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** Provisional: qualification of critical checks to confirm}")
expect "readiness-report: L4 beside 'Provisional' validates" "$out" "validated successfully"
# The Missing basics rule caps at L1, below every score band from 36 up
basics="**Autonomy cap applied:** Capped at L1: no CI job runs the test suite before merge"
rel="$(with_score 60 "$READINESS_REPORT_OK")"
out=$(run_validator "$READINESS" "readiness-report.md" "${rel/\*\*Autonomy cap applied:\*\* none/$basics}")
expect "readiness-report: L2 beside the Missing basics cap fails" "$out" "Level L2 is above L1, the limit named on the Autonomy cap applied line"
low="${rel/L2 — Reviewed/L1 — Assisted}"
out=$(run_validator "$READINESS" "readiness-report.md" "${low/\*\*Autonomy cap applied:\*\* none/$basics}")
expect "readiness-report: L1 beside the Missing basics cap validates" "$out" "validated successfully"
# What the rule cannot read is a blocker to confirm: the wording the rule gives names no limit
rel="${rel/L2 — Reviewed/L3 — Bounded iteration}"
out=$(run_validator "$READINESS" "readiness-report.md" "${rel/\*\*Autonomy cap applied:\*\* none/**Autonomy cap applied:** Missing basics to confirm: CI is kept outside the repository}")
expect "readiness-report: 'Missing basics to confirm' is no cap" "$out" "validated successfully"
# The level line may also say what agents can do at that level
out=$(run_validator "$READINESS" "readiness-report.md" "${READINESS_REPORT_OK/L2 — Reviewed/L2 — Reviewed: small scoped PRs under full human review}")
expect "readiness-report: a level line that says what agents can do validates" "$out" "validated successfully"
# GREP_OPTIONS in the user's environment must not corrupt the numbers the hook reads (BSD grep honours it)
out=$(GREP_OPTIONS='--color=always' run_validator "$READINESS" "readiness-report.md" "${capped/\*\*Autonomy cap applied:\*\* none/$named}" 2>/dev/null)
expect "readiness-report: GREP_OPTIONS does not turn the cross-check off" "$out" "Level L4 is above L3, the limit named on the Autonomy cap applied line"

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
# Hook contract, both validators: a malformed input is named in the warning,
# stderr output from python3 is never mistaken for the file path, and without
# a usable python3 the hook is silent for other files, prints one JSON warning
# for a report and exits 0
# ---------------------------------------------------------------------------
mkdir -p "$TMP/noisy" "$TMP/nopy" "$TMP/badpy"
# noisy: a shim that warns on stderr, then runs the real interpreter
printf '#!/bin/sh\necho "shim warning" >&2\nexec "%s" "$@"\n' \
  "$(python3 -c 'import sys; print(sys.executable)')" >"$TMP/noisy/python3"
# nopy: a PATH with the tools the validators call and no python3
for tool in bash cat basename grep awk tr env; do ln -sf "$(command -v "$tool")" "$TMP/nopy/$tool"; done
# badpy: a python3 that fails to run (a broken interpreter or version-manager shim)
printf '#!/bin/sh\necho "python3: not usable" >&2\nexit 127\n' >"$TMP/badpy/python3"
chmod +x "$TMP/noisy/python3" "$TMP/badpy/python3"

for script in "$READINESS" "$VERIFICATION"; do
  name="$(basename "$script")"
  report="readiness-report.md"
  [[ "$script" == "$VERIFICATION" ]] && report="verification-report.md"
  printf '## Nothing\n' >"$TMP/$report"
  report_input="$(printf '{"tool_input":{"file_path":"%s"}}' "$TMP/$report")"
  other_input="$(printf '{"tool_input":{"file_path":"%s/notes.md"}}' "$TMP")"

  out=$(printf '%s {not json' "$report" | bash "$script"); code=$?
  expect "$name: parse warning names the JSON error" "$out" "JSONDecodeError"
  expect "$name: parse warning exits 0" "exit=$code" "exit=0"

  out=$(printf '%s' "$report_input" | PATH="$TMP/noisy:$PATH" bash "$script" 2>/dev/null)
  expect "$name: stderr from python3 does not hide a failure" "$out" "validation failed"

  out=$(printf '%s' "$other_input" | PATH="$TMP/nopy" bash "$script" 2>&1); code=$?
  expect "$name: without python3 an unrelated file is silent, exit 0" "[$out][$code]" "[][0]"
  out=$(printf '%s' "$report_input" | PATH="$TMP/nopy" bash "$script" 2>/dev/null); code=$?
  expect "$name: without python3 a report gets a warning" "$out" "needs a working python3"
  expect "$name: without python3 the hook exits 0" "exit=$code" "exit=0"

  out=$(printf '%s' "$report_input" | PATH="$TMP/badpy:$PATH" bash "$script" 2>/dev/null); code=$?
  expect "$name: a failing python3 still yields a JSON warning" "$out" '{"systemMessage": "WARNING'
  expect "$name: a failing python3 still exits 0" "exit=$code" "exit=0"
done

# ---------------------------------------------------------------------------
# Verification validator
# ---------------------------------------------------------------------------
# Build a complete report body from the validator's own required-section list,
# so this stays correct as sections are added.
build_body() {
  local script="$1" fname="$2"
  sections_required_by "$script" "$fname" | while IFS= read -r s; do
    printf '## %s\n' "$s"
    if [[ "$s" == "Verification Maturity" ]]; then
      printf '**Overall tier**: 3/5 — Generative\n'
    fi
    if [[ "$s" == "Verification Effectiveness and Assurance" ]]; then
      printf '**Qualified checks**: 1/1 (partially qualified 0, unqualified 0, stale 0, not inspectable 0; not applicable 0, outside the denominator)\n'
      printf '| Check / property | Risk class | Enforcement | Qualification | Qualified scope | Evidence (reference @ revision) | Last qualified |\n|---|---|---|---|---|---|---|\n'
      printf '| unit tests (totals conserve) | High | gating | qualified | sign faults; jest config | rule-test report @ 4f2a9c1 | 2026-11-20 |\n'
    fi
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

# A numeric maturity tier from 0 to 5 is required
out=$(run_validator "$VERIFICATION" verification-report.md "${body/3\/5/9/5}")
expect "verification-report: out-of-range tier fails" "$out" "Verification Maturity must contain"
out=$(run_validator "$VERIFICATION" verification-report.md "$(printf '%s\n' "$body" | grep -v 'Overall tier')")
expect "verification-report: missing tier line fails" "$out" "Verification Maturity must contain"

# Verification Effectiveness and Assurance: required, with a counts line that matches the table,
# one of the six statuses at the start of every Qualification cell, and evidence behind every claim
expect "verification-report: validator requires Verification Effectiveness and Assurance" "$body" "## Verification Effectiveness and Assurance"
qrow='| qualified | sign faults; jest config | rule-test report @ 4f2a9c1 | 2026-11-20 |'
out=$(run_validator "$VERIFICATION" verification-report.md "${body/: 1\/1 (/: X/N (}")
expect "verification-report: unfilled counts line fails" "$out" "must contain a counts line"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/| qualified |/| verified |}")
expect "verification-report: status outside the vocabulary fails" "$out" "does not start with unqualified"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/rule-test report @ 4f2a9c1/—}")
expect "verification-report: qualified with no evidence reference fails" "$out" "with none, the status is unqualified or not inspectable"
# Each claiming status and each of its three cells: the failure names the row and the empty cells
for row in 'Qualified scope, Evidence, Last qualified| stale | — | — | — |' 'Evidence| partially qualified | sign faults | — | 2026-11-20 |' \
  'Qualified scope| qualified | — | rule-test report @ 4f2a9c1 | 2026-11-20 |' 'Last qualified| qualified | sign faults | rule-test report @ 4f2a9c1 | (not recorded) |'; do
  cells="|${row#*|}"
  out=$(run_validator "$VERIFICATION" verification-report.md "${body/$qrow/$cells}")
  expect "verification-report: row '$cells' names its row and empty cells" "$out" "(row 1: ${row%%|*})"
done
for word in $'\302\240' Unknown "(None)" "N/A." "…" TBD never pending TODO missing "no evidence" "none retained" "not available"; do
  out=$(run_validator "$VERIFICATION" verification-report.md "${body/rule-test report @ 4f2a9c1/$word}")
  expect "verification-report: an evidence cell '$word' is empty" "$out" "(row 1: Evidence)"
done
out=$(run_validator "$VERIFICATION" verification-report.md "${body/| Qualified scope | Evidence (reference @ revision) | Last qualified |/|}")
expect "verification-report: a claim in a table without the three evidence columns fails" "$out" "(row 1: Qualified scope, Evidence, Last qualified)"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/sign faults; jest config/符号と境界の欠陥；設定}")
expect "verification-report: a cell in a non-Latin script is not empty" "$out" "validated successfully"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/: 1\/1 (/: 1/2 (}")
expect "verification-report: counts that do not match the table fail" "$out" "on its Qualified checks line"
unrated="${body/: 1\/1 (/: 0/1 (}"
out=$(run_validator "$VERIFICATION" verification-report.md "$unrated")
expect "verification-report: a wrong number of qualified checks fails" "$out" "on its Qualified checks line"
for label in "partially qualified" unqualified stale "not inspectable" "not applicable"; do
  out=$(run_validator "$VERIFICATION" verification-report.md "${body/$label 0/$label 1}")
  expect "verification-report: a wrong '$label' count fails" "$out" "on its Qualified checks line"
done
out=$(run_validator "$VERIFICATION" verification-report.md "${unrated/$qrow/| unqualified | — | — | — |}")
expect "verification-report: an understated status count fails" "$out" "on its Qualified checks line"
ten="$(for i in 1 2 3 4 5 6 7 8 9 10; do printf '| check %s | High | gating | unqualified | — | — | — |\n' "$i"; done)"
many="$(printf '%s\n' "$body" | grep -v '^| unit tests')"; many="${many/|---|---|---|---|---|---|---|/|---|---|---|---|---|---|---|$'\n'$ten}"; many="${many/: 1\/1 (/: 0/10 (}"
out=$(run_validator "$VERIFICATION" verification-report.md "${many/unqualified 0/unqualified 10}")
expect "verification-report: a two-digit status count validates" "$out" "validated successfully"
st="${unrated/stale 0/stale: **1**}"
out=$(run_validator "$VERIFICATION" verification-report.md "${st/$qrow/| stale | sign faults | probe job @ 4f2a9c1 | 2026-06-12 |}")
expect "verification-report: an emphasised status count validates" "$out" "validated successfully"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/stale 0/stale N}")
expect "verification-report: a status count left as N fails" "$out" "on its Qualified checks line"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/\*\*Qualified checks/**Unqualified checks}")
expect "verification-report: an Unqualified checks line is not the counts line" "$out" "must contain a counts line"
for row in 'unqualified| unqualified | — | — | — |' 'partially qualified| partially qualified | sign faults | probe job @ 4f2a9c1 | 2026-11-20 |' \
  'stale| **Stale** | sign faults | probe job @ 4f2a9c1 | 2026-06-12 |' 'not inspectable| not inspectable | — | — | — |'; do
  status="${row%%|*}" cells="|${row#*|}" counts="${unrated/$status 0/$status 1}"
  out=$(run_validator "$VERIFICATION" verification-report.md "${counts/$qrow/$cells}")
  expect "verification-report: row '$cells' validates" "$out" "validated successfully"
done
exempt='| Not applicable: Low risk | — | — | — |'
exempted="${body/not applicable 0/not applicable 1}"; exempted="${exempted/$qrow/$exempt}"
out=$(run_validator "$VERIFICATION" verification-report.md "${exempted/: 1\/1 (/: 0/1 (}")
expect "verification-report: not applicable counted in the denominator fails" "$out" "on its Qualified checks line"
out=$(run_validator "$VERIFICATION" verification-report.md "${exempted/: 1\/1 (/: 0/0 (}")
expect "verification-report: a not applicable row outside the denominator validates" "$out" "validated successfully"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/unit tests (totals/unit \\| lint (totals}")
expect "verification-report: an escaped pipe in a cell validates" "$out" "validated successfully"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/| Qualification |/| **Qualification** |}")
expect "verification-report: an emphasised column name validates" "$out" "validated successfully"
out=$(run_validator "$VERIFICATION" verification-report.md "${body//$'\n'/$'\r\n'}")
expect "verification-report: CRLF line endings validate" "$out" "validated successfully"
out=$(run_validator "$VERIFICATION" verification-report.md "$(printf '%s\n' "$body" | grep -v '^| unit tests')")
expect "verification-report: a table with no row fails" "$out" "at least one row"
out=$(run_validator "$VERIFICATION" verification-report.md "$(printf '%s\n' "$body" | grep -v '^|')")
expect "verification-report: a section with no table fails" "$out" "table with a Qualification column"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/| Risk class |/| Risk |}")
expect "verification-report: a table with no Risk class column fails" "$out" "Risk class and Enforcement columns"
out=$(run_validator "$VERIFICATION" verification-report.md "${body/| Enforcement |/| Status |}")
expect "verification-report: a table with no Enforcement column fails" "$out" "Risk class and Enforcement columns"
# Every row except a not applicable one starts its Risk class and its Enforcement with one of the
# template's values (the autonomy rules read both cells)
for cells in 'Risk class| — | gating |' 'Enforcement| High | — |' 'Risk class, Enforcement| — | — |' 'Risk class| Severe | gating |' \
  'Risk class| Highest | gating |' 'Enforcement| High | advisory |' 'Enforcement| High | present |'; do
  out=$(run_validator "$VERIFICATION" verification-report.md "${body/| High | gating |/|${cells#*|}}")
  expect "verification-report: a row with '|${cells#*|}' names its row and cells" "$out" "(row 1: ${cells%%|*})"
done
for cells in '| Critical | live |' '| Medium | enforcing |' "| **Low** | \`gating\` |" '| high | Live (required checks not inspectable) |'; do
  out=$(run_validator "$VERIFICATION" verification-report.md "${body/| High | gating |/$cells}")
  expect "verification-report: a row with '$cells' validates" "$out" "validated successfully"
done
outside="${exempted/: 1\/1 (/: 0/0 (}"
out=$(run_validator "$VERIFICATION" verification-report.md "${outside/| High | gating |/| — | — |}")
expect "verification-report: a not applicable row may leave Risk class and Enforcement empty" "$out" "validated successfully"
# An observed failure cites the record that shows it: a failed: gap needs an evidence reference, an absent: gap has none
gapped="${unrated/| Last qualified |/| Last qualified | Gap |}"; gapped="${gapped/|---|---|---|---|---|---|---|/|---|---|---|---|---|---|---|---|}"; gapped="${gapped/unqualified 0/unqualified 1}"
for row in 'validated successfully| unqualified | — | job log, run 1042 @ 3f9c2e1 | — | failed: Execution completeness: Zero execution |' \
  'validated successfully| unqualified | — | — | — | absent: Fault-detection effectiveness: Unrelated failure (the run failed on a timeout) |' \
  'Evidence cell is empty or missing (row 1)| unqualified | — | — | — | failed: Execution completeness: Zero execution |' \
  "Evidence cell is empty or missing (row 1)| unqualified | — | none | — | \`failed:\` Zero execution |" \
  'Evidence cell is empty or missing (row 1)| Unqualified | — | — | — | **Failed**: Zero execution |'; do
  out=$(run_validator "$VERIFICATION" verification-report.md "${gapped/$qrow/|${row#*|}}")
  expect "verification-report: row '|${row#*|}' gives '${row%%|*}'" "$out" "${row%%|*}"
done
nocol="${gapped/| Evidence (reference @ revision) |/| Record |}"
out=$(run_validator "$VERIFICATION" verification-report.md "${nocol/$qrow/| unqualified | — | job log, run 1042 @ 3f9c2e1 | — | failed: Zero execution |}")
expect "verification-report: a failed: gap in a table with no Evidence column fails" "$out" "Evidence cell is empty or missing (row 1)"
# Rows split over two tables: the failure names the second table, not the counts that cover both
split="${body/: 1\/1 (/: 2/2 (}" second=$'\n\n| Check | Qualification |\n|---|---|\n| lint '"$qrow"
out=$(run_validator "$VERIFICATION" verification-report.md "${split/$qrow/$qrow$second}")
expect "verification-report: a second table with a Qualification column fails" "$out" "more than one table"
expect_absent "verification-report: a second table is not reported as a count error" "$out" "on its Qualified checks line"
legend=$'\n\n| Meaning | Term |\n|---|---|\n| a debt type | Qualification gap |'
out=$(run_validator "$VERIFICATION" verification-report.md "${body/$qrow/$qrow$legend}")
expect "verification-report: a later table without a Qualification column is left alone" "$out" "validated successfully"
key=$'\n\n| Qualification | Meaning |\n|---|---|\n| qualified | retained evidence shows the check works |'
out=$(run_validator "$VERIFICATION" verification-report.md "${body/$qrow/$qrow$key}")
expect "verification-report: a later table that explains the statuses is left alone" "$out" "validated successfully"
moved="$(printf '%s\n' "$body" | grep -vE '^\*\*Qualified checks|^\|')"$'\n## Appendix\n'"$(printf '%s\n' "$body" | grep -E '^\*\*Qualified checks|^\|')"
out=$(run_validator "$VERIFICATION" verification-report.md "$moved")
expect "verification-report: a counts line and a table under another heading fail" "$out" "must contain a counts line"
# A report from an earlier plugin version has no such section: the failure says to re-run the assessment
earlier="$(printf '%s\n' "$body" | grep -vE '^## Verification Effectiveness|^\*\*Qualified checks|^\|')"
out=$(run_validator "$VERIFICATION" verification-report.md "$earlier")
expect "verification-report: an earlier-version report names the missing section" "$out" "Missing required section: '## Verification Effectiveness and Assurance'"
expect "verification-report: an earlier-version report is told to re-run the assessment" "$out" "re-run /assess-verification"
# A byte that is not valid UTF-8 must not abort the awk pass
printf '%s\ncaf\xe9\n' "$body" >"$TMP/verification-report.md"
out=$(printf '{"tool_input":{"file_path":"%s"}}' "$TMP/verification-report.md" | LC_ALL=en_US.UTF-8 bash "$VERIFICATION" 2>/dev/null)
expect "verification-report: a byte that is not valid UTF-8 does not abort validation" "$out" "validated successfully"
# A failing awk skips the content checks with a warning: the report is not at fault
mkdir -p "$TMP/badawk" && printf '#!/bin/sh\nexit 2\n' >"$TMP/badawk/awk" && chmod +x "$TMP/badawk/awk"
out=$(PATH="$TMP/badawk:$PATH" run_validator "$VERIFICATION" verification-report.md "$body")
expect "verification-report: a failing awk is a warning, not a report failure" "$out" "checks were skipped"

# Y/3 from the strategy template is a placeholder; version text such as 2.X/3.X is not
body="$(build_body "$VERIFICATION" verification-strategy.md)"
out=$(run_validator "$VERIFICATION" verification-strategy.md "$body"$'\n''**Current level**: 2/3 → **Target level**: Y/3')
expect "verification-strategy: Y/3 placeholder fails" "$out" "placeholders remain"
out=$(run_validator "$VERIFICATION" verification-strategy.md "$body"$'\n''Supports Python 2.X/3.X and Java 8.X/11.X.')
expect "verification-strategy: version text is not a placeholder" "$out" "validated successfully"

# Regression guard for the specific section whose omission was the original bug.
body="$(build_body "$VERIFICATION" verification-report.md)"
expect "verification-report: validator requires Requirement Traceability" "$body" "## Requirement Traceability"

# A json.py in the session's working directory must not be imported by the validators
# (hooks run in the session's current directory, usually the assessed repository).
SHADOW="$TMP/shadow"
mkdir -p "$SHADOW"
printf 'raise SystemExit("shadowed json imported")\n' >"$SHADOW/json.py"
out=$(cd "$SHADOW" && run_validator "$READINESS" "readiness-report.md" "$READINESS_REPORT_OK")
expect "readiness-report: a json.py in the working directory is not imported" "$out" "validated successfully"
out=$(cd "$SHADOW" && run_validator "$VERIFICATION" verification-report.md "$body")
expect "verification-report: a json.py in the working directory is not imported" "$out" "validated successfully"

# ---------------------------------------------------------------------------
# Template-drift guard, both directions: every section a validator requires
# must exist as an H2 inside the matching template's fenced block, and every
# H2 inside that block must be required by the validator. This is what
# catches validator/template drift before it ships.
# ---------------------------------------------------------------------------
# template_h2s <template> -> the text of every "## Heading" inside the template's fenced block
template_h2s() {
  awk '/^```/ { fence = !fence; next } fence && /^## / { sub(/^## /, ""); print }' "$1"
}

check_template_coverage() {
  local script="$1" fname="$2" template="$3"
  if [[ ! -f "$template" ]]; then
    FAIL=$((FAIL + 1))
    echo "FAIL: template not found for $fname: $template"
    return
  fi
  local headings
  headings="$(template_h2s "$template")"
  while IFS= read -r section; do
    [[ -z "$section" ]] && continue
    # Same rule as has_h2 in the validators: a real H2 in the fenced block, any case, suffix allowed.
    if grep -qiE "^${section}([[:space:]]|\$)" <<< "$headings"; then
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
  done < <(template_h2s "$template")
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

# The readiness validator also matches text inside sections (category names, score, level, cap
# and containment lines), so a report that follows the template must pass it.
filled="$(awk '/^```/ { fence = !fence; next } fence' "$AR_REF/assess-readiness/references/report-template.md" \
  | sed -e 's|XX/100|50/100|' -e 's|LX|L2|')"
out=$(run_validator "$READINESS" readiness-report.md "$filled")
expect "readiness-report: template category rows left at XX fail" "$out" "needs a score from 0 to 100"
out=$(run_validator "$READINESS" readiness-report.md "${filled//| XX |/| 50 |}")
expect "readiness-report: a report that follows the template validates" "$out" "validated successfully"

# The hook's score bands must be the bands of autonomy-levels.md: the first score of each band
# reaches its level and the score one point below does not
bands=0
while IFS='|' read -r _ range lvl _; do
  lo="${range//[[:space:]]/}"; lo="${lo%%-*}"; lvl="${lvl//[[:space:]]/}"; lvl="${lvl#L}"
  bands=$((bands + 1))
  rep="${READINESS_REPORT_OK/L2 — Reviewed/L$lvl — name}"
  out=$(run_validator "$READINESS" readiness-report.md "$(with_score "$lo" "$rep")")
  expect "readiness-report: a score of $lo reaches L$lvl (autonomy-levels.md)" "$out" "validated successfully"
  if [ "$lo" -gt 0 ]; then
    out=$(run_validator "$READINESS" readiness-report.md "$(with_score "$((lo - 1))" "$rep")")
    expect "readiness-report: a score of $((lo - 1)) does not reach L$lvl (autonomy-levels.md)" "$out" "Level L$lvl is above L$((lvl - 1)), the level a score of $((lo - 1))/100 maps to"
  fi
done < <(grep -E '^\|[[:space:]]*[0-9]+-[0-9]+[[:space:]]*\|[[:space:]]*L[0-5][[:space:]]*\|' "$AR_REF/assess-readiness/references/autonomy-levels.md")
expect "readiness-report: autonomy-levels.md lists six score bands" "bands=$bands" "bands=6"

# Report dating: each skill that reuses a report names the Source report line, the template it
# loads carries that line inside the fenced block, and the three places that date a report give
# the same commands. A rename or a drift on either side is caught here, not by a model run.
for pair in "generate-roadmap/SKILL.md|generate-roadmap/references/roadmap-template.md|$AR_REF" \
            "design-strategy/SKILL.md|design-strategy/references/strategy-report-template.md|$SV_REF"; do
  IFS='|' read -r skill template root <<< "$pair"
  expect "$skill names the Source report line" "$(cat "$root/$skill")" '**Source report**'
  expect "$skill points at the template for the dating commands" "$(cat "$root/$skill")" "(\`references/${template##*/}\` gives the commands)"
  expect "$template carries the Source report line" \
    "$(awk '/^```/ { fence = !fence; next } fence' "$root/$template")" '**Source report**'
done
for dated in "$AR_REF/generate-roadmap/references/roadmap-template.md" \
             "$SV_REF/design-strategy/references/strategy-report-template.md" \
             "$AR_REF/assess-readiness/references/autonomy-levels.md"; do
  text="$(tr '\n' ' ' < "$dated")"
  for command in "git log -1 --format='%h %cs%d' --name-only --full-diff -- <report> | awk 'NR<=30; END {print NR \" lines in total\"}'" \
                 'above 30 the list of files is cut' \
                 'git diff --name-only <commit> -- .' \
                 'git ls-files -o --exclude-standard' \
                 'git ls-files -z -co --exclude-standard' \
                 'if [ "$f" -nt <report> ]; then' \
                 'find . -newer <report> -type f' \
                 'edge of a shallow clone'; do
    expect "${dated##*/} dates a report with: $command" "$text" "$command"
  done
done
expect "autonomy-levels.md: code changes alone do not outdate a verification report" \
  "$(tr '\n' ' ' < "$AR_REF/assess-readiness/references/autonomy-levels.md")" "added tests and changes to the code under test alone are not material"

# Claims the skills once stated more strongly than the method shows must not come back
overclaims=$(grep -rlE 'Highest confidence|no breaking window at all|each phase ships reversibly|If mutations survive, tests are weak|cannot access or game them' \
  --include='*.md' "$REPO_ROOT/plugins" || true)
expect "skills and references: no corrected overclaim is back" "overclaims=[$overclaims]" "overclaims=[]"

# ---------------------------------------------------------------------------
# Test modules: every test_*.py (python3) and test_*.cjs (node) beside this script, so a new
# module needs no entry here. Each prints one PASS or FAIL line per test.
# ---------------------------------------------------------------------------
for path in "$REPO_ROOT"/tests/validators/test_*.py "$REPO_ROOT"/tests/validators/test_*.cjs; do
  [[ -e "$path" ]] || continue # a pattern that matches no file stays as written
  module=${path##*/}
  case "$module" in *.py) runner=python3 ;; *) runner=node ;; esac
  MOD_OUT="$("$runner" "$path")"
  MOD_EXIT=$?
  printf '%s\n' "$MOD_OUT"
  MOD_FAILS=0
  while IFS= read -r line; do
    case "$line" in
      PASS*) PASS=$((PASS + 1)) ;;
      FAIL*) FAIL=$((FAIL + 1)); MOD_FAILS=$((MOD_FAILS + 1)) ;;
    esac
  done <<< "$MOD_OUT"
  if [[ "$MOD_EXIT" -ne 0 && "$MOD_FAILS" -eq 0 ]]; then
    # The module crashed (import error, syntax error) before it could report a failed test.
    FAIL=$((FAIL + 1))
    echo "FAIL: $module exited $MOD_EXIT without reporting a failed test"
  fi
done

# ---------------------------------------------------------------------------
echo
echo "Validator tests: $PASS passed, $FAIL failed"
[[ "$FAIL" -eq 0 ]]
