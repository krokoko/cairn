#!/usr/bin/env python3
"""The website on this branch holds together, and says what the plugins on main say.

Run it before you push:  python3 tools/check.py

Its links land, its elements are closed, the files it names exist, it loads nothing from another origin,
its script parses and finds what it asks for, and the generated art is what tools/site-map draws. Every
command that has a Copy button is a line of a code block in the README; the levels, the kinds of mistake
and the report files it names are those of the two plugins; Fig. 3 shows the score of the sheet beside it.

The README and the plugins are not on this branch. They are read from git, from origin/main (or from the
ref named in the environment variable CAIRN_MAIN), so run "git fetch origin main" first. Needs python3,
git and node. The page is published under /cairn/, so every address inside it is relative.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = os.environ.get("CAIRN_MAIN", "origin/main")


class OnMain:
    """A file of the main branch, read from git. It answers the two questions the tests ask of a path."""

    def __init__(self, path: str = "") -> None:
        self.path = path

    def __truediv__(self, part: str) -> "OnMain":
        return OnMain(f"{self.path}/{part}".lstrip("/"))

    def _show(self) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(ROOT), "show", f"{MAIN}:{self.path}"], capture_output=True, text=True, encoding="utf-8")

    def is_file(self) -> bool:
        return self._show().returncode == 0

    def read_text(self, encoding: str = "utf-8") -> str:
        shown = self._show()
        assert shown.returncode == 0, f"cannot read {self.path} from {MAIN}: run git fetch origin main ({shown.stderr.strip()})"
        return shown.stdout


def main(namespace: dict[str, object], title: str) -> int:
    """Run every test_* function; one PASS or FAIL line for each."""
    tests = [value for name, value in namespace.items() if name.startswith("test_") and callable(value)]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS {test.__name__}")
        except Exception as exc:  # noqa: BLE001 - a crash in one test must count as a failure
            failed += 1
            print(f"FAIL {test.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{title}: {len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


REPO_ROOT = OnMain()
READINESS = REPO_ROOT / "plugins" / "codebase-ai-readiness" / "skills"
VERIFICATION = REPO_ROOT / "plugins" / "software-verification" / "skills"
SITE = ROOT
GENERATOR = ROOT / "tools" / "site-map"
ELSEWHERE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)  # https:, mailto:, data:, //host
ID_LISTS = ("aria-labelledby", "aria-describedby", "aria-controls", "for")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}  # written without an end tag


class Page(HTMLParser):
    """What the tests read from the page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.wanted_ids: list[str] = []  # targets of #links, of <use> and of the aria attributes
        self.loads: list[str] = []  # addresses the browser fetches to draw the page
        self.links: list[str] = []  # where an <a> goes
        self.meta: dict[str, str] = {}
        self.styles: list[str] = []  # the text of each <style> element
        self.open: list[str] = []  # the elements not closed yet
        self.misnested: list[str] = []  # end tags that do not close the element opened last
        self.copy_buttons = 0
        self.commands: list[str] = []  # what each Copy button copies: the text of the code element right before it
        self.loose: list[str] = []  # text of a command line that stands outside its word spans
        self._in_lines = 0
        self._code: list[str] | None = None
        self._spans = 0
        self._before: str | None = None  # the command that ended at the last tag, if it was a command

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        at = {name: value or "" for name, value in attrs}
        if tag not in VOID:
            self.open.append(tag)
        if "id" in at:
            self.ids.append(at["id"])
        for name in ID_LISTS:
            self.wanted_ids += at.get(name, "").split()
        href = at.get("href", "")
        if tag == "a":
            self.links.append(href)
        elif tag in ("use", "image"):
            self.loads.append(href or at.get("xlink:href", ""))
        elif tag == "link":
            self.loads.append(href) if at.get("rel") != "canonical" else self.meta.update(canonical=href)
        if "src" in at:
            self.loads.append(at["src"])
        self.loads += [part.split()[0] for part in at.get("srcset", "").split(",") if part.strip()]
        self.loads += re.findall(r"url\(([^)]*)\)", at.get("style", ""))
        if tag == "meta" and at.get("property"):
            self.meta[at["property"]] = at.get("content", "")
        if tag == "ol" and (self._in_lines or "term-lines" in at.get("class", "").split()):
            self._in_lines += 1
        if self._code is not None:
            # one span for each word, one space between two: no element inside a word, no word over two spans
            if tag != "span" or self._spans or (self._code and self._code[-1] != " "):
                self.loose.append(f"<{tag}>")
            self._spans += tag == "span"
        if tag == "code" and self._in_lines:
            self._code = []
        if "copy" in at.get("class", "").split():
            self.copy_buttons += 1
            if self._before is not None:
                self.commands.append(self._before)
        self._before = None

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            return
        if self.open and self.open[-1] == tag:
            self.open.pop()
        else:
            self.misnested.append(f"line {self.getpos()[0]}: </{tag}> closes <{self.open[-1] if self.open else 'nothing'}>")
            if tag in self.open:
                while self.open.pop() != tag:
                    pass
        self._before = None
        if tag == "ol" and self._in_lines:
            self._in_lines -= 1
        if self._code is not None and tag == "span":
            self._spans -= 1
        if tag == "code" and self._code is not None:
            self._before = "".join(self._code)
            self._code = None

    def handle_data(self, data: str) -> None:
        if self.open and self.open[-1] == "style":
            self.styles.append(data)
        if self._code is not None:
            self._code.append(data)
            if not self._spans and data != " ":
                self.loose.append(data)
        if data.strip():
            self._before = None


def html() -> str:
    return (SITE / "index.html").read_text(encoding="utf-8")


def page() -> Page:
    parsed = Page()
    parsed.feed(html())
    return parsed


def css_urls(css: str) -> list[str]:
    return [url.strip("'\" ") for url in re.findall(r"url\(([^)]*)\)", css)]


def local(address: str) -> bool:
    return bool(address) and not address.startswith("#") and not ELSEWHERE.match(address)


def test_every_link_inside_the_page_lands_on_an_id() -> None:
    parsed = page()
    wanted = parsed.wanted_ids + [a[1:] for a in parsed.links + parsed.loads if a.startswith("#") and len(a) > 1]
    assert len(wanted) > 20, f"the page has only {len(wanted)} links to its own ids: has the markup changed?"
    lost = sorted(set(wanted) - set(parsed.ids))
    assert not lost, f"no element has the id: {lost}"


def test_ids_are_unique() -> None:
    ids = page().ids
    twice = sorted({i for i in ids if ids.count(i) > 1})
    assert not twice, f"id used more than once: {twice}"


def test_every_element_of_the_page_is_closed() -> None:
    parsed = page()
    assert not parsed.misnested, f"end tags out of place: {parsed.misnested[:3]}"
    assert not parsed.open, f"never closed: {parsed.open}"


def test_the_page_loads_nothing_from_another_origin() -> None:
    parsed = page()
    assert len(parsed.loads) > 5, "found almost nothing the page loads: has the markup changed?"
    sheets = [(SITE / "site.css").read_text(encoding="utf-8"), *parsed.styles]
    addresses = parsed.loads + [url for css in sheets for url in css_urls(css)]
    foreign = sorted({a for a in addresses if ELSEWHERE.match(a) and not a.startswith("data:")})
    assert not foreign, f"loaded from another origin: {foreign}"
    assert not any("@import" in css for css in sheets), "a stylesheet of the page imports another one"


def test_every_file_the_page_names_exists_and_is_named_relatively() -> None:
    parsed = page()
    named = [a.split("#")[0].split("?")[0] for a in parsed.loads + parsed.links + css_urls((SITE / "site.css").read_text(encoding="utf-8")) if local(a)]
    outside = sorted({a for a in named if a.startswith("/") or ".." in a.split("/")})
    assert not outside, f"starts with / or climbs with .., which leaves /cairn/ on GitHub Pages: {outside}"
    missing = sorted({a for a in named if not (SITE / a).is_file()})
    assert not missing, f"not on this branch: {missing}"
    # The social image is named by its public address; it is the file og.png.
    base, image = parsed.meta.get("canonical", ""), parsed.meta.get("og:image", "")
    assert base and image.startswith(base), f"og:image {image!r} is not under the canonical address {base!r}"
    assert (SITE / image[len(base):]).is_file(), f"og:image names a file that is not on this branch: {image}"


def test_the_script_parses_and_finds_what_it_asks_for() -> None:
    script = SITE / "site.js"
    check = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
    assert check.returncode == 0, check.stderr.strip()
    source, parsed = html(), page()
    assert "site.js" in parsed.loads, "the page does not load site.js"
    # A missing element makes the script throw while it measures: then the menu of a phone is a dead button.
    asked_ids = set(re.findall(r"byId\('([^']+)'\)", script.read_text(encoding="utf-8")))
    selectors = re.findall(r"(?:querySelector|all)\('([^']+)'\)", script.read_text(encoding="utf-8"))
    asked_classes = {name for selector in selectors for name in re.findall(r"\.([A-Za-z][\w-]*)", selector)}
    assert len(asked_ids) > 5 and len(asked_classes) > 5, "found almost nothing site.js asks for: has the script changed?"
    classes = {name for group in re.findall(r'class="([^"]*)"', source) for name in group.split()}
    assert not asked_ids - set(parsed.ids), f"site.js asks for ids the page does not have: {sorted(asked_ids - set(parsed.ids))}"
    assert not asked_classes - classes, f"site.js asks for classes the page does not have: {sorted(asked_classes - classes)}"


def test_commands_with_a_copy_button_are_commands_of_the_readme() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    fenced = {line.strip() for block in re.findall(r"^ *```[^\n]*\n(.*?)^ *```", readme, re.S | re.M) for line in block.splitlines()}
    parsed = page()
    assert parsed.copy_buttons >= 20, f"found only {parsed.copy_buttons} Copy buttons: has the markup changed?"
    # A button copies the element right before it: that must be the command, and nothing else.
    assert len(parsed.commands) == parsed.copy_buttons, f"{parsed.copy_buttons - len(parsed.commands)} Copy buttons do not stand right after the code element of a command"
    strangers = [c for c in parsed.commands if c not in fenced]
    assert not strangers, f"not a line of a code block in README.md: {strangers}"
    # A command wraps at its spaces and nowhere else: each word is a span, with one space between two.
    assert not parsed.loose, f"words of a command outside a span, where a line could break inside them: {parsed.loose}"


def test_the_levels_are_those_of_the_plugin() -> None:
    reference = (READINESS / "assess-readiness" / "references" / "autonomy-levels.md").read_text(encoding="utf-8")
    lowest = {level: int(low) for low, level in re.findall(r"^\| (\d+)-\d+ \| (L\d) \|", reference, re.M)}
    names = dict(re.findall(r"^\| (L\d) \| ([^|]+?) \|", reference, re.M))
    assert len(lowest) == 6 and len(names) == 6, "the plugin's tables of levels have changed their form"
    source = html()
    drawn = re.findall(r"\{ id: '(L\d)', name: \[([^\]]*)\], score: (\d+)", (GENERATOR / "profile.mjs").read_text(encoding="utf-8"))
    fig2 = {level: (" ".join(re.findall(r"'([^']*)'", name)), int(score)) for level, name, score in drawn}
    assert fig2 == {level: (names[level], lowest[level]) for level in lowest}, f"Fig. 2 is drawn with {fig2}"
    said = re.search(r'aria-label="([^"]*L0 from[^"]*)"', source)
    assert said and {level: int(score) for level, score in re.findall(r"(L\d) from (\d+)", said.group(1))} == lowest, "the accessible name of Fig. 2 gives other lowest scores"
    assert dict(re.findall(r'<h3><span class="step-id">(L\d)</span> ([^<]+)</h3>', source)) == names, "the six level notes have other names"
    assert dict(re.findall(r'<text class="pan-label[^"]*"[^>]*>(L\d) ([^<]+)</text>', source)) == names, "the closing panorama has other names"
    assert f"A score from {lowest['L2']} to {lowest['L3'] - 1} gives L2" in source, "the caption of the example report gives another range for L2"


def test_fig3_is_fig2_at_half_size_with_its_ring_at_the_score_of_the_sheet() -> None:
    """Fig. 3 is drawn by hand. Fig. 2 teaches that height is score, so the ring stands where the sheet says."""
    source = html()

    def points(name: str) -> list[tuple[float, float]]:
        d = re.search(rf'<path class="{name}" d="([^"]+)"', source).group(1)
        return [(float(x), float(y)) for x, y in re.findall(r"[ML](-?[\d.]+) (-?[\d.]+)", d)]

    def y_on(line: list[tuple[float, float]], x: float) -> float:
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            if x0 <= x <= x1:
                return y0 + (y1 - y0) * (x - x0) / ((x1 - x0) or 1)
        raise AssertionError(f"x {x} is not on the line")

    big, small = points("p-line"), points("f3-line")
    assert len(big) > 50 and len(small) > 50, "found almost nothing of the two profiles: has the markup changed?"
    off = [y - y_on(big, 2 * x) / 2 for x, y in small]
    assert max(off) - min(off) < 1, f"Fig. 3 is not Fig. 2 at half size: it is off by {min(off):.1f} to {max(off):.1f} units"
    scores = set(re.findall(r'<p class="md-score">Score: (\d+)/100</p>', source))
    assert len(scores) == 1, f"the example has the scores {sorted(scores)}"
    ring = re.search(r'<circle class="f3-ring" cx="([\d.]+)" cy="([\d.]+)"', source)
    assert ring, "Fig. 3 has no ring: has the markup changed?"
    x, y = float(ring.group(1)), float(ring.group(2))
    zero, full = small[0][1], small[-1][1]  # the line starts at a score of 0 and ends at 100
    there = zero - int(scores.pop()) * (zero - full) / 100
    assert abs(y - there) < 0.5, f"the ring of Fig. 3 stands at y {y}; the score of the sheet is at y {there:.1f}"
    assert abs(y - y_on(small, x)) < 0.5, "the ring of Fig. 3 does not stand on its line"
    walked = points("f3-walked")
    assert walked[-1] == (x, y), "the red line of Fig. 3 does not end in its ring"


def test_the_kinds_are_those_of_the_plugin() -> None:
    taxonomy = (VERIFICATION / "detect-ai-smells" / "references" / "ai-smells-taxonomy.md").read_text(encoding="utf-8")
    listed = dict(re.findall(r"^\| (AI\d{3}) \| ([^|]+?) \|", taxonomy, re.M))
    shown = dict(re.findall(r'<h4 class="kind-name"><span class="kind-code">(AI\d{3})</span> ([^<]+)</h4>', html()))
    assert len(listed) == 11, "the plugin's table of kinds has changed its form"
    assert shown == listed, f"the page shows {shown}, the plugin lists {listed}"


def test_each_skill_row_names_a_skill_and_the_file_it_writes() -> None:
    source = html()
    rows = re.findall(
        r'<dt>Plugin</dt><dd><code>([^<]+)</code></dd></div>\s*<div class="m-cmd"><dt>Command</dt><dd><code>/([^<]+)</code></dd><dt>File</dt><dd><code>([^<]+)</code>',
        source,
    )
    assert len(rows) == 5, f"found {len(rows)} skill rows: has the markup changed?"
    assert len({report for _, _, report in rows}) == 5, "two skill rows name the same file"
    for plugin, skill, report in rows:
        skill_file = REPO_ROOT / "plugins" / plugin / "skills" / skill / "SKILL.md"
        assert skill_file.is_file(), f"the plugin {plugin} has no skill {skill}"
        assert report in skill_file.read_text(encoding="utf-8"), f"the skill {skill} does not name the file {report}"
    table = re.findall(r'<tr><td><code>/([^<]+)</code></td><td><svg[^>]*><use href="#sheet"/></svg><code>([^<]+)</code></td></tr>', source)
    assert table == [(skill, report) for _, skill, report in rows], "the table of five commands and the five skill rows disagree"


def test_the_readme_has_the_heading_the_page_links_to() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    anchors = {a.split("#", 1)[1] for a in page().links if a.startswith("https://github.com/krokoko/cairn#")}
    assert anchors, "the page no longer links to a heading of the README: has the markup changed?"
    for anchor in sorted(anchors):
        heading = re.escape(anchor).replace(r"\-", " ")
        assert re.search(rf"^#+ {heading}\s*$", readme, re.M | re.I), f"README.md has no heading for #{anchor}"


def test_the_generated_art_is_what_the_generator_draws() -> None:
    check = subprocess.run(["node", str(GENERATOR / "paste.mjs"), "--check"], capture_output=True, text=True)
    assert check.returncode == 0, (check.stderr or check.stdout).strip()


if __name__ == "__main__":
    sys.exit(main(globals(), "Site tests"))
