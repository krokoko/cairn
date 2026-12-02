#!/usr/bin/env python3
"""Checks the verification-effectiveness fixtures against the shipped rules, template and validator.

No model runs in the build, so these tests pin what is deterministic: every fixture agrees with the
rule row it names in verification-effectiveness-signals.md, with the worked examples and the status
vocabulary of verification-effectiveness.md and with the debt types of the report template; a report
rendered from the fixtures passes the real validator hook; every `must_fail` variant is rejected;
and the strings that cross skills and plugins are spelled the same everywhere.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SV = REPO_ROOT / "plugins" / "software-verification"
AR = REPO_ROOT / "plugins" / "codebase-ai-readiness"
REFS = SV / "skills" / "assess-verification" / "references"
RULES = REFS / "verification-effectiveness.md"
SIGNALS = REFS / "verification-effectiveness-signals.md"
TEMPLATE = REFS / "report-template.md"
MATURITY = REFS / "maturity-model.md"
VALIDATOR = SV / "scripts" / "validate-verification-report.sh"
AUTONOMY = AR / "skills" / "assess-readiness" / "references" / "autonomy-levels.md"
CONSUMERS = [
    SV / "skills" / "design-strategy" / "SKILL.md",
    AR / "skills" / "assess-readiness" / "SKILL.md",
    AUTONOMY,
]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "verification-effectiveness.json"

HEADING = "Verification Effectiveness and Assurance"
STATUSES = ["unqualified", "partially qualified", "qualified", "stale", "not inspectable", "not applicable"]
EVIDENCED = {"qualified", "partially qualified", "stale"}
LIABILITIES = {"unqualified", "partially qualified", "stale"}
DIMENSIONS = [
    "Execution completeness",
    "Fault-detection effectiveness",
    "Behavioral discrimination",
    "Gate independence",
    "Reviewer qualification",
    "Evidence traceability and freshness",
    "Verification boundedness",
]
SCENARIOS = [
    "Zero execution",
    "Partial execution",
    "Surviving meaningful fault",
    "Unrelated failure",
    "Known-bad fails, clean control passes",
    "New-behavior test passes on baseline",
    "Preservation test",
    "Agent-writable gate",
    "Incomplete reviewer",
    "Stale evidence",
    "Budget exhaustion",
    "Inaccessible evidence",
    "Justified exclusions",
    "Low-risk non-applicability",
]
COLUMNS = [
    "Check / property", "Component", "Risk class", "Enforcement", "Qualification", "Qualified scope",
    "Evidence", "Last qualified", "Observed scope", "Gap", "Remediation",
]
MATERIAL = (
    "whose Enforcement is `gating` or `enforcing`, whose Risk class is Critical or High, "
    "and whose Qualification is `unqualified` or `stale`"
)
RECORD_AS = re.compile(r"`([^`]+)`: (.+?)(?: \((.*)\))?$")
UNREAD = "live (required checks not inspectable)"


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def tables(path: Path) -> list[tuple[str, list[str], list[list[str]]]]:
    """(H2 heading, header cells, data rows) of every pipe table in a Markdown file."""
    found, heading, block = [], "", []
    for line in path.read_text(encoding="utf-8").splitlines() + [""]:
        if line.startswith("## "):
            heading = line[3:].strip()
        if line.startswith("|"):
            block.append(cells(line))
            continue
        if len(block) >= 2:
            found.append((heading, block[0], block[2:]))
        block = []
    return found


def rule_rows() -> dict[str, dict[str, str]]:
    """Gap rules of the signals reference: label -> dimension, status and absent:/failed: marker."""
    rules: dict[str, dict[str, str]] = {}
    for heading, header, rows in tables(SIGNALS):
        if header[:2] != ["Observation", "Record as"]:
            continue
        for row in rows:
            match = RECORD_AS.match(row[1])
            assert match, f"{heading}: Record as cell is not `status`: Label: {row[1]!r}"
            status, label, note = match.group(1), match.group(2), match.group(3) or ""
            assert label not in rules, f"rule label used twice: {label!r}"
            marker = next((m for m in ("failed:", "absent:") if m in note), "")
            rules[label] = {"dimension": heading, "status": status, "marker": marker, "remediation": row[2]}
    return rules


def debt_types() -> list[str]:
    row = next(row for _, _, rows in tables(TEMPLATE) for row in rows if row and row[0] == "VD-1")
    return [name.strip() for name in row[2].split(" / ")]


def validator_sections() -> list[str]:
    text = VALIDATOR.read_text(encoding="utf-8")
    block = re.search(
        re.escape('"$FILENAME" == "verification-report.md"') + r".*?for section in (.*?);\s*do", text, re.S
    )
    assert block, "verification-report.md section list not found in the validator"
    return re.findall(r'"([^"]+)"', block.group(1))


def load() -> dict:
    return json.loads(FIXTURES.read_text(encoding="utf-8"))


def count_line(cases: list[dict]) -> str:
    """The counting rule of the reference: N is every row except `not applicable`."""
    n = {status: sum(case["expected"]["status"] == status for case in cases) for status in STATUSES}
    rated = len(cases) - n["not applicable"]
    return (
        f"**Qualified checks**: {n['qualified']}/{rated} (partially qualified {n['partially qualified']}, "
        f"unqualified {n['unqualified']}, stale {n['stale']}, not inspectable {n['not inspectable']}; "
        f"not applicable {n['not applicable']}, outside the denominator)"
    )


def render(cases: list[dict], counts: str | None = None, drop_section: bool = False) -> str:
    """A report body with every required section and one effectiveness row per case."""
    header = next(header for heading, header, _ in tables(TEMPLATE) if heading == HEADING)
    lines = []
    for section in validator_sections():
        if section == HEADING and drop_section:
            continue
        lines.append(f"## {section}")
        if section == "Verification Maturity":
            lines.append("**Overall tier**: 4/5 — Formal + Operational (qualification gaps: VD-1, VD-3)")
        if section == HEADING:
            lines += ["", counts or count_line(cases), ""]
            lines += ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
            for number, case in enumerate(cases, start=1):
                exp = case["expected"]
                to_confirm = f"to confirm: {exp['to_confirm']}" if exp.get("to_confirm") else None
                row = [
                    case["check"], case["component"], case["risk_class"], case["enforcement"], exp["status"],
                    exp.get("qualified_scope"), exp.get("evidence_ref"), exp.get("last_qualified"),
                    exp.get("observed_scope"), exp.get("gap") or to_confirm or exp.get("reason"),
                    f"VD-{number} ({exp['debt_type']})" if exp.get("debt_type") else None,
                ]
                lines.append("| " + " | ".join(cell or "—" for cell in row) + " |")
            lines.append("")
    return "\n".join(lines) + "\n"


def hook(body: str) -> str:
    """Run the real validator hook on a report body and return what it prints."""
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "verification-report.md"
        report.write_text(body, encoding="utf-8")
        event = json.dumps({"tool_input": {"file_path": str(report)}})
        done = subprocess.run(
            ["bash", str(VALIDATOR)], input=event, capture_output=True, text=True, check=False, timeout=60
        )
    return done.stdout


def violations(case: dict, rules: dict[str, dict[str, str]], types: list[str]) -> list[str]:
    """Why a case disagrees with the shipped rules (empty when it follows them)."""
    if case["enforcement"] == UNREAD:  # required checks not read: the check is rated as `live`
        case = {**case, "enforcement": "live"}
    exp = case["expected"]
    status, gap = exp["status"], exp.get("gap") or ""
    rule = rules.get(case["rule"])
    if rule is None:
        return [f"rule label {case['rule']!r} is not in the signals reference"]
    found = []
    if rule["dimension"] != case["dimension"]:
        found.append(f"rule {case['rule']!r} belongs to {rule['dimension']!r}")
    verdict = exp.get("dimension_status", status)
    if rule["status"] != verdict:
        found.append(f"rule {case['rule']!r} records `{rule['status']}`, the case says `{verdict}`")
    if status not in STATUSES:
        found.append(f"status {status!r} is outside the vocabulary")
    if case["risk_class"] not in ("Critical", "High", "Medium", "Low"):
        found.append("risk class is not Critical, High, Medium or Low")
    if case["enforcement"] not in ("live", "gating", "enforcing"):
        found.append("enforcement is not live, gating or enforcing")
    claims = [exp.get("qualified_scope"), exp.get("evidence_ref"), exp.get("last_qualified")]
    if status in EVIDENCED and not all(claims):
        found.append(f"`{status}` needs a scope, an evidence reference and a last qualified date")
    if status not in EVIDENCED and (exp.get("qualified_scope") or exp.get("last_qualified")):
        found.append(f"`{status}` claims a scope or a date without a qualifying run")
    if status in LIABILITIES:
        if case["dimension"] not in gap or case["rule"] not in gap:
            found.append("the gap must name the dimension and the rule label")
        if status == "unqualified" and "dimension_status" not in exp:
            if not rule["marker"] or not gap.startswith(rule["marker"]):
                found.append(f"the gap must start with {rule['marker'] or 'absent: or failed:'}")
            if gap.startswith("absent:") and exp.get("evidence_ref"):
                found.append("an absent: gap cites no evidence reference")
        if exp.get("debt_type") not in types:
            found.append("a liability needs a debt type from the report template")
    elif gap or exp.get("debt_type") or exp.get("material") or (status != "qualified" and exp.get("evidence_ref")):
        found.append(f"`{status}` carries no gap, debt or cap")
    if status == "not inspectable" and not exp.get("to_confirm"):
        found.append("`not inspectable` names what could not be read")
    if status == "not applicable" and not exp.get("reason"):
        found.append("`not applicable` states its reason")
    material = (
        case["enforcement"] in ("gating", "enforcing")
        and case["risk_class"] in ("Critical", "High")
        and status in ("unqualified", "stale")
    )
    if bool(exp.get("material")) != material:
        found.append("the material flag does not follow the definition")
    if not case.get("evidence") or not case.get("must_not"):
        found.append("a case states its retained evidence and what must not be recorded")
    return found


def test_statuses_are_one_vocabulary() -> None:
    table = next(rows for heading, _, rows in tables(RULES) if heading == "Qualification status")
    assert [row[0].strip("`") for row in table] == STATUSES, "status table of the rules reference"
    hint = next(rows for heading, _, rows in tables(TEMPLATE) if heading == HEADING)[0]
    assert hint[COLUMNS.index("Qualification")].split(" / ") == STATUSES, "status hint of the report template"
    skill = (SV / "skills" / "assess-verification" / "SKILL.md").read_text(encoding="utf-8")
    assert ", ".join(f"`{status}`" for status in STATUSES) in skill, "status list of the assess-verification step"
    duplicate = [p for p in AUTONOMY.read_text(encoding="utf-8").split("\n\n") if p.startswith("Qualification is a second finding")]
    assert duplicate and re.findall(r"`([^`]+)`", duplicate[0]) == STATUSES, "status definitions of the readiness plugin"
    validator = VALIDATOR.read_text(encoding="utf-8")
    assert not [status for status in STATUSES if f"^{status}/" not in validator], "status patterns of the validator"


def test_seven_dimensions_are_documented() -> None:
    by_heading = {heading: (header, rows) for heading, header, rows in tables(SIGNALS)}
    text = SIGNALS.read_text(encoding="utf-8")
    for dimension in DIMENSIONS:
        assert dimension in by_heading, f"no rule table under '## {dimension}'"
        header, rows = by_heading[dimension]
        assert header == ["Observation", "Record as", "Remediation"], f"{dimension}: table header {header}"
        assert len(rows) >= 4 and all(row[2] for row in rows), f"{dimension}: every gap rule names a remediation"
        section = text.split(f"## {dimension}\n", 1)[1].split("\n## ", 1)[0]
        assert "**Applies**" in section and "**Inspect**" in section, f"{dimension}: Applies and Inspect lines"
    recorded = {rule["status"] for rule in rule_rows().values()}
    assert recorded == set(STATUSES), f"statuses no rule records: {set(STATUSES) - recorded}"


def test_required_scenarios_are_covered() -> None:
    cases = load()["cases"]
    names = [case["example"] for case in cases]
    assert len(names) == len(set(names)), "fixture names are unique"
    assert not [name for name in SCENARIOS if name not in names], "a required scenario has no case"
    assert {case["dimension"] for case in cases} == set(DIMENSIONS), "every dimension has a case"
    assert {case["expected"]["status"] for case in cases} == set(STATUSES), "every status has a case"


def test_cases_follow_the_rules() -> None:
    rules, types = rule_rows(), debt_types()
    assert "Qualification gap" in types, "debt type list of the report template"
    problems = {case["example"]: violations(case, rules, types) for case in load()["cases"]}
    assert not any(problems.values()), {name: found for name, found in problems.items() if found}
    preserved = next(case for case in load()["cases"] if case["example"] == "Preservation test")["expected"]
    assert preserved["dimension_status"] == "not applicable" and preserved["status"] == "qualified", (
        "a dimension that does not apply must not make the row not applicable"
    )


def test_worked_examples_match_the_fixtures() -> None:
    rows = next(rows for heading, header, rows in tables(RULES) if heading == "Worked examples")
    shipped = {row[0]: row[2].strip("`") for row in rows}
    expected = {case["example"]: case["expected"]["status"] for case in load()["cases"]}
    assert shipped == expected, {
        "only in the reference": sorted(set(shipped) - set(expected)),
        "only in the fixtures": sorted(set(expected) - set(shipped)),
        "status differs": sorted(name for name in set(shipped) & set(expected) if shipped[name] != expected[name]),
    }


def test_rendered_report_passes_the_validator() -> None:
    doc = load()
    header = next(header for heading, header, _ in tables(TEMPLATE) if heading == HEADING)
    assert len(header) == len(COLUMNS) and all(cell.startswith(name) for cell, name in zip(header, COLUMNS)), header
    counts = count_line(doc["cases"])
    assert counts == doc["count_line"], f"count line computed from the cases: {counts}"
    template_line = next(line for line in TEMPLATE.read_text(encoding="utf-8").splitlines() if "Qualified checks" in line)
    assert re.sub(r"\d+", "N", counts) == template_line.replace("X/N", "N/N"), "count line format of the template"
    out = hook(render(doc["cases"]))
    assert "validated successfully" in out, out


def test_must_fail_variants_are_rejected() -> None:
    doc = load()
    rules, types = rule_rows(), debt_types()
    assert len(doc["must_fail"]) >= 4, "negative variants are present"
    for variant in doc["must_fail"]:
        cases = json.loads(json.dumps(doc["cases"]))
        changed = next((case for case in cases if case["example"] == variant.get("base")), None)
        if changed:
            changed["expected"].update(variant.get("set", {}))
        if variant["caught_by"] == "rules":
            found = violations(changed, rules, types)
            assert any(variant["expect"] in problem for problem in found), (variant["name"], found)
        else:
            out = hook(render(cases, variant.get("count_line"), variant.get("drop_section", False)))
            assert "validation failed" in out and variant["expect"] in out, (variant["name"], out)


def test_consumers_share_the_contract() -> None:
    assert f"\n## {HEADING}\n" in TEMPLATE.read_text(encoding="utf-8"), "report template heading"
    for path in CONSUMERS:
        assert HEADING in path.read_text(encoding="utf-8"), f"{path.parent.name}/{path.name} does not name the section"
    for path in (RULES, MATURITY, AUTONOMY):
        assert MATERIAL in path.read_text(encoding="utf-8"), f"{path.name}: definition of a material qualification gap"
    for path in (RULES, AUTONOMY):
        assert f"`{UNREAD}`" in path.read_text(encoding="utf-8"), f"{path.name}: Enforcement of a check whose required status was not read"


def main() -> int:
    tests = [
        test_statuses_are_one_vocabulary,
        test_seven_dimensions_are_documented,
        test_required_scenarios_are_covered,
        test_cases_follow_the_rules,
        test_worked_examples_match_the_fixtures,
        test_rendered_report_passes_the_validator,
        test_must_fail_variants_are_rejected,
        test_consumers_share_the_contract,
    ]
    failed = 0
    for test in tests:
        name = test.__name__
        try:
            test()
            print(f"PASS {name}")
        except Exception as exc:  # noqa: BLE001 - a crash in one test must count as a failure
            failed += 1
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
    print(f"\nVerification effectiveness fixture tests: {len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
