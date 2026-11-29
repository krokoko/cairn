#!/usr/bin/env python3
"""Unit tests for tools/validate-references.py path resolution."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

spec = importlib.util.spec_from_file_location(
    "validate_references",
    REPO_ROOT / "tools" / "validate-references.py",
)
vr = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(vr)

SV = REPO_ROOT / "plugins" / "software-verification" / "skills"


def assert_broken(source: Path, ref: str) -> None:
    assert vr.ref_is_broken(ref, source), f"expected broken: {source} -> {ref!r}"


def assert_not_broken(source: Path, ref: str) -> None:
    assert not vr.ref_is_broken(ref, source), f"expected valid: {source} -> {ref!r}"


def test_skill_cross_skill_relative_path() -> None:
    skill = SV / "detect-ai-smells" / "SKILL.md"
    assert_not_broken(skill, "../design-strategy/references/gate-design-patterns.md")
    assert_broken(skill, "../../design-strategy/references/gate-design-patterns.md")


def test_reference_cross_skill_relative_path() -> None:
    source = SV / "design-strategy" / "references" / "verification-cost-tiers.md"
    assert_not_broken(source, "../../assess-verification/references/bug-surface-routing.md")
    assert_broken(source, "../assess-verification/references/bug-surface-routing.md")


def test_reference_same_skill_relative_path() -> None:
    source = SV / "detect-ai-smells" / "references" / "detection-patterns-gates-formal.md"
    assert_not_broken(source, "../../design-strategy/references/gate-design-patterns.md")


def test_skill_local_reference_path() -> None:
    skill = SV / "detect-ai-smells" / "SKILL.md"
    assert_not_broken(skill, "references/ai-smells-taxonomy.md")


def test_cwd_relative_does_not_use_skill_root_fallback() -> None:
    skill = SV / "detect-ai-smells" / "SKILL.md"
    wrong = "../../design-strategy/references/gate-design-patterns.md"
    candidates = vr.resolve_ref(wrong, skill)
    assert len(candidates) == 1
    assert not candidates[0].exists()


def test_cross_skill_path_within_plugin() -> None:
    skill = REPO_ROOT / "plugins/codebase-ai-readiness/skills/assess-readiness/SKILL.md"
    assert_not_broken(skill, "../generate-roadmap/references/l2-to-l3-hinge.md")
    assert not vr.ref_crosses_plugin("../generate-roadmap/references/l2-to-l3-hinge.md", skill)


def test_cross_plugin_link_is_rejected() -> None:
    skill = REPO_ROOT / "plugins/codebase-ai-readiness/skills/assess-readiness/SKILL.md"
    other = "../../../software-verification/skills/assess-verification/references/maturity-model.md"
    assert vr.ref_crosses_plugin(other, skill), "a link into another plugin must be reported"


def test_cross_plugin_link_in_plugin_readme_is_rejected() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "README.md").write_text("# Root\n", encoding="utf-8")
        for name in ("alpha", "beta"):
            (root / "plugins" / name).mkdir(parents=True)
            (root / "plugins" / name / "README.md").write_text(f"# {name}\n", encoding="utf-8")
        readme = root / "plugins" / "alpha" / "README.md"
        readme.write_text(
            "[file](../beta/README.md) [anchor](../beta/README.md#usage) [dir](../beta/)\n"
            "[root](../../README.md#getting-started) [own](./README.md) [web](https://example.com/a.md)\n",
            encoding="utf-8",
        )
        saved = (vr.ROOT, vr.PLUGINS_DIR)
        vr.ROOT, vr.PLUGINS_DIR = root, root / "plugins"
        try:
            assert readme in vr.collect_plugin_docs(), "plugin READMEs must be scanned"
            hits = vr.doc_cross_plugin_links(readme)
        finally:
            vr.ROOT, vr.PLUGINS_DIR = saved
    assert hits == ["../beta/", "../beta/README.md", "../beta/README.md#usage"], hits


def test_orphan_reference_fails_the_run() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        skill_dir = root / "plugins" / "demo" / "skills" / "demo-skill"
        (skill_dir / "references").mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("Load `references/linked.md`.\n", encoding="utf-8")
        (skill_dir / "references" / "linked.md").write_text("# Linked\n", encoding="utf-8")
        orphan = skill_dir / "references" / "orphan.md"
        orphan.write_text("# Orphan\n", encoding="utf-8")
        saved = (vr.ROOT, vr.PLUGINS_DIR)
        vr.ROOT, vr.PLUGINS_DIR = root, root / "plugins"
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                with_orphan = vr.main()
                orphan.unlink()
                without_orphan = vr.main()
        finally:
            vr.ROOT, vr.PLUGINS_DIR = saved
    assert with_orphan == 1, "an orphaned reference must fail the run"
    assert without_orphan == 0, "a fully linked tree must pass"


def run_tree(files: dict[str, str]) -> int:
    """Exit code of the validator on a throwaway repository made of `files`."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for rel, text in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        saved = (vr.ROOT, vr.PLUGINS_DIR)
        vr.ROOT, vr.PLUGINS_DIR = root, root / "plugins"
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return vr.main()
        finally:
            vr.ROOT, vr.PLUGINS_DIR = saved


TREE = {
    "plugins/alpha/skills/one/SKILL.md": "Load `references/linked.md`.\n",
    "plugins/alpha/skills/one/references/linked.md": "# Linked\n",
    "plugins/beta/skills/uno/SKILL.md": "Load `references/b.md`.\n",
    "plugins/beta/skills/uno/references/b.md": "# B\n",
}
ALPHA_SKILL = "plugins/alpha/skills/one/SKILL.md"


def test_cross_plugin_link_forms_fail_the_run() -> None:
    other = "../../../beta/skills/uno/references/b.md"
    for text in (
        f"Load `references/linked.md` and [tiers]({other}#tiers).\n",
        f"Load `references/linked.md`, then read {other} for tiers.\n",
        f"Load `references/linked.md` and [tiers][t].\n\n[t]: {other}\n",
    ):
        assert run_tree({**TREE, ALPHA_SKILL: text}) == 1, f"not reported: {text!r}"


def test_link_out_of_the_plugin_fails_the_run() -> None:
    text = "Load `references/linked.md` and `../../../../docs/GUIDE.md`.\n"
    assert run_tree({**TREE, ALPHA_SKILL: text, "docs/GUIDE.md": "# Guide\n"}) == 1


def test_plugin_readme_may_link_to_repository_files() -> None:
    # A skill must not leave its plugin, but a plugin README may point at the root README.
    tree = {**TREE, "README.md": "# Root\n"}
    root_link = "[root README](../../README.md#getting-started)\n"
    assert run_tree({**tree, "plugins/alpha/README.md": root_link}) == 0
    other_plugin = "[other plugin](../beta/skills/uno/SKILL.md)\n"
    assert run_tree({**tree, "plugins/alpha/README.md": other_plugin}) == 1


def test_broken_cross_skill_link_with_anchor_fails_the_run() -> None:
    text = "Load `references/linked.md` and [x](../two/references/missing.md#a).\n"
    assert run_tree({**TREE, ALPHA_SKILL: text}) == 1


def test_hidden_files_are_not_orphans() -> None:
    assert run_tree({**TREE, "plugins/alpha/skills/one/references/.DS_Store": "x"}) == 0


def test_assessed_repository_paths_are_not_broken_links() -> None:
    text = (
        "Load `references/linked.md`. Look for `./manage.py`, `./scripts/verify.sh` "
        "and `references/<topic>.md`.\n"
    )
    assert run_tree({**TREE, ALPHA_SKILL: text}) == 0


def test_unresolved_plugin_paths_still_fail_the_run() -> None:
    for ref in (
        "./linkd.md",
        "../two/references/missing.md",
        "docs/references/api.md",
        "plugins/beta/skills/uno/references/b.md",
    ):
        text = f"Load `references/linked.md` and `{ref}`.\n"
        assert run_tree({**TREE, ALPHA_SKILL: text}) == 1, f"not reported: {ref}"


def test_bare_filename_examples_are_not_internal_links() -> None:
    skill = SV / "detect-ai-smells" / "SKILL.md"
    assert not vr.ref_is_internal_link("AGENTS.md")
    assert not vr.ref_is_broken("AGENTS.md", skill)


def main() -> int:
    tests = [
        test_skill_cross_skill_relative_path,
        test_reference_cross_skill_relative_path,
        test_reference_same_skill_relative_path,
        test_skill_local_reference_path,
        test_cwd_relative_does_not_use_skill_root_fallback,
        test_cross_skill_path_within_plugin,
        test_cross_plugin_link_is_rejected,
        test_cross_plugin_link_in_plugin_readme_is_rejected,
        test_orphan_reference_fails_the_run,
        test_cross_plugin_link_forms_fail_the_run,
        test_link_out_of_the_plugin_fails_the_run,
        test_plugin_readme_may_link_to_repository_files,
        test_broken_cross_skill_link_with_anchor_fails_the_run,
        test_hidden_files_are_not_orphans,
        test_assessed_repository_paths_are_not_broken_links,
        test_unresolved_plugin_paths_still_fail_the_run,
        test_bare_filename_examples_are_not_internal_links,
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
    print(f"\nReference validator tests: {len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
