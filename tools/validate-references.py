#!/usr/bin/env python3
"""Detect broken links, cross-plugin links and orphaned reference files across all plugins."""

from __future__ import annotations

import re
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS_DIR = ROOT / "plugins"

EXT = r"md|py|sh|json|yaml|yml|toml"
INLINE_CODE_RE = re.compile(rf"`([^`]+\.(?:{EXT}))`")
# [text](path.md), [text](path.md#anchor), [text](<path.md> "title")
MD_LINK_RE = re.compile(rf"\[(?:[^\]]*)\]\(\s*<?([^)\s<>#]+\.(?:{EXT}))>?(?:#[^)\s]*)?(?:\s[^)]*)?\)")
# [label]: path.md  (reference-style link definition)
MD_REF_DEF_RE = re.compile(rf"^ {{0,3}}\[[^\]]+\]:\s*<?([^\s<>#]+\.(?:{EXT}))", re.M)
MD_DIR_LINK_RE = re.compile(r"\[(?:[^\]]*)\]\((\.\./[^)]+/)\)")
PLAIN_REF_RE = re.compile(rf"(?<![/\w])(?:\./|\.\./)?references/[^\s`)\]]+\.(?:{EXT})")
# ../skill/references/x.md or ../x.md written without backticks (Markdown targets only, so that
# ../fixtures/data.json in a code example is not read as a link)
PARENT_PATH_RE = re.compile(r"(?<![\w./-])(?:\.\./)+[\w./-]+\.md(?![\w-])")
MD_TARGET_RE = re.compile(r"\]\(([^)\s]+)\)")  # any Markdown link target, anchor included
PLACEHOLDER_CHARS = "*?<>{}"


def extract_refs(text: str) -> set[str]:
    refs: set[str] = set()
    refs.update(INLINE_CODE_RE.findall(text))
    refs.update(MD_LINK_RE.findall(text))
    refs.update(MD_REF_DEF_RE.findall(text))
    refs.update(PLAIN_REF_RE.findall(text))
    refs.update(PARENT_PATH_RE.findall(text))
    for dir_ref in MD_DIR_LINK_RE.findall(text):
        refs.add(dir_ref + "SKILL.md")
    return refs


def find_skill_root(source_file: Path) -> Path | None:
    resolved = source_file.resolve()
    for parent in resolved.parents:
        if parent.parent.name == "skills":
            try:
                parent.relative_to(PLUGINS_DIR)
                return parent
            except ValueError:
                pass
    return None


def is_under_root(resolved: Path) -> bool:
    try:
        resolved.relative_to(ROOT)
        return True
    except ValueError:
        return False


def is_cwd_relative_ref(ref: str) -> bool:
    return ref.startswith(("./", "../")) or ref.startswith("../")


def resolve_ref(ref: str, source_file: Path) -> list[Path]:
    """Resolve a reference the way a reader at source_file would.

    Paths starting with ./ or ../ must resolve from source_file.parent only.
    Other paths (e.g. references/foo.md from SKILL.md) may also resolve via
    skill_root fallbacks.
    """
    if ref.startswith(("http://", "https://", "mailto:", "#")):
        return []

    candidates: list[Path] = []

    def add(raw: Path) -> None:
        resolved = raw.resolve()
        if is_under_root(resolved) and resolved not in candidates:
            candidates.append(resolved)

    add(source_file.parent / ref)

    if is_cwd_relative_ref(ref):
        return candidates

    skill_root = find_skill_root(source_file)
    if skill_root:
        add(skill_root / ref)
        add(skill_root / "references" / ref)
    return candidates


def ref_is_internal_link(ref: str) -> bool:
    """True when ref is meant to point at another file in this repo (not a search example)."""
    if ref.startswith(("http://", "https://", "mailto:", "#")):
        return False
    if is_cwd_relative_ref(ref):
        return True
    return ref.startswith("references/") or "references/" in ref


def is_assessed_repo_path(ref: str) -> bool:
    """./manage.py, ./scripts/verify.sh: a file of the repository under assessment, not a link.

    Links to plugin content are Markdown files, live under references/ or climb with ../, so
    those must still resolve.
    """
    return (
        ref.startswith("./")
        and ".." not in ref
        and "references/" not in ref
        and not ref.endswith(".md")
    )


def ref_is_broken(ref: str, source_file: Path) -> bool:
    if not ref_is_internal_link(ref):
        return False
    if any(ch in ref for ch in PLACEHOLDER_CHARS) or is_assessed_repo_path(ref):
        return False
    candidates = resolve_ref(ref, source_file)
    if not candidates:
        return True
    return not any(path.exists() for path in candidates)


def plugin_of(path: Path) -> str | None:
    """Name of the plugin a path belongs to, or None when it is outside plugins/."""
    try:
        parts = path.resolve().relative_to(PLUGINS_DIR).parts
    except ValueError:
        return None
    return parts[0] if parts else None


def ref_crosses_plugin(ref: str, source_file: Path, *, repo_files_allowed: bool = False) -> bool:
    """True when ref resolves to an existing file outside the source plugin: another plugin, or
    a repository file that is not shipped with the plugin (plugins are self-contained).

    repo_files_allowed is for plugin-level docs: a README may link to the repository's own files
    (the root README), so only a link into another plugin counts there.
    """
    if not ref_is_internal_link(ref) or any(ch in ref for ch in PLACEHOLDER_CHARS):
        return False
    source_plugin = plugin_of(source_file)
    if source_plugin is None:
        return False
    allowed = (source_plugin, None) if repo_files_allowed else (source_plugin,)
    return any(
        path.exists() and plugin_of(path) not in allowed
        for path in resolve_ref(ref, source_file)
    )


def collect_all_resource_files() -> set[Path]:
    files: set[Path] = set()
    for refs_dir in PLUGINS_DIR.glob("*/skills/*/references"):
        if refs_dir.is_dir():
            for file_path in refs_dir.rglob("*"):
                if any(part.startswith(".") for part in file_path.relative_to(refs_dir).parts):
                    continue  # .DS_Store, editor swap files: git-ignored, never linked
                if file_path.is_file():
                    files.add(file_path.resolve())
    return files


def collect_entry_points() -> list[Path]:
    return sorted(PLUGINS_DIR.glob("*/skills/*/SKILL.md"))


def collect_plugin_docs() -> list[Path]:
    """Plugin-level Markdown outside skills/ (README.md): scanned for cross-plugin links only."""
    return sorted(PLUGINS_DIR.glob("*/*.md"))


def doc_cross_plugin_links(doc: Path) -> list[str]:
    """Links and backticked paths in a plugin-level doc that resolve into another plugin."""
    text = doc.read_text(encoding="utf-8")
    hits = {
        ref for ref in extract_refs(text) if ref_crosses_plugin(ref, doc, repo_files_allowed=True)
    }
    for target in MD_TARGET_RE.findall(text):
        path = target.split("#", 1)[0]
        if not path or "://" in path or path.startswith("mailto:"):
            continue
        if plugin_of(doc.parent / path) not in (None, plugin_of(doc)):
            hits.add(target)
    return sorted(hits)


def main() -> int:
    if not PLUGINS_DIR.is_dir():
        print("WARN: No plugins/ directory found")
        return 0

    all_resources = collect_all_resource_files()
    entry_points = collect_entry_points()
    if not entry_points:
        print("WARN: No SKILL.md entry points found")
        return 0

    reachable: set[Path] = set()
    broken_links: list[tuple[Path, str]] = []
    cross_plugin_links: list[tuple[Path, str]] = []
    queue: deque[Path] = deque(entry_points)
    visited: set[Path] = set()

    while queue:
        current = queue.popleft()
        resolved = current.resolve()
        if resolved in visited or not current.exists():
            continue
        visited.add(resolved)

        refs = extract_refs(current.read_text(encoding="utf-8"))
        for ref in refs:
            if ref_is_broken(ref, current):
                broken_links.append((current, ref))
                continue
            if ref_crosses_plugin(ref, current):
                cross_plugin_links.append((current, ref))
                continue
            for candidate in resolve_ref(ref, current):
                if candidate.exists():
                    reachable.add(candidate)
                    if candidate.suffix == ".md" and candidate.resolve() not in visited:
                        queue.append(candidate)

    for doc in collect_plugin_docs():
        cross_plugin_links.extend((doc, ref) for ref in doc_cross_plugin_links(doc))

    orphans = all_resources - reachable

    print("Reference Integrity Check")
    print(f"Entry points: {len(entry_points)}, Resource files: {len(all_resources)}\n")

    if broken_links:
        print(f"Broken links ({len(broken_links)}):")
        for source, ref in sorted(broken_links, key=lambda item: (str(item[0]), item[1])):
            print(f"  BROKEN {source.relative_to(ROOT)} -> {ref}")
        print()

    if cross_plugin_links:
        print(f"Cross-plugin links ({len(cross_plugin_links)}) — plugins must be self-contained:")
        for source, ref in sorted(cross_plugin_links, key=lambda item: (str(item[0]), item[1])):
            print(f"  CROSS-PLUGIN {source.relative_to(ROOT)} -> {ref}")
        print()

    if orphans:
        print(f"Orphaned files ({len(orphans)}):")
        for path in sorted(orphans):
            print(f"  ORPHAN {path.relative_to(ROOT)}")
        print()

    failed = bool(broken_links or cross_plugin_links or orphans)
    if not failed:
        print(f"All {len(all_resources)} reference files are reachable. No broken links.\n")

    print(
        f"Summary: {len(all_resources) - len(orphans)}/{len(all_resources)} reachable, "
        f"{len(orphans)} orphaned, {len(broken_links)} broken, {len(cross_plugin_links)} cross-plugin"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
