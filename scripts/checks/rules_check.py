#!/usr/bin/env python3
"""Check that the rules name things that exist.

A rule that points at a moved file or a renamed target is worse than no rule: the next session
follows it, finds nothing, and learns that the rules here are approximate. In ms-contradictions it happened
twice in one day -- the map named `docs/studies/` after the
studies had moved, and seven package rules still pointed at the old test paths -- so it is checked,
not remembered.

Copy this file into the project's `scripts/`, add a `rules` target and put it in `make check`. A
project whose rules name things in their own way adds a base or a waiver below.

It reads every CLAUDE.md in the tree, takes what they write in backticks, and asks of each one:
does this path exist, and does this `make` target exist? A span holding a placeholder (`<stage>`,
`*`) is prose, not a reference, and is skipped; so is a path under a folder that is not committed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def _project_root() -> Path:
    """The nearest folder above this script that looks like a project root.

    Walked, not counted. These scripts used to assume they sat exactly one level under the root, and
    grouping `scripts/` into sub-folders broke that silently: the notebook was looked for inside
    `scripts/`, and the structure check started at the wrong tree. Several markers and not just
    `pyproject.toml`, because this script is copied into projects that are not Python.
    """
    markers = ("pyproject.toml", "package.json", "Cargo.toml", "pubspec.yaml", "go.mod", ".git")
    here = Path(__file__).resolve()
    for folder in here.parents:
        if any((folder / marker).exists() for marker in markers):
            return folder
    return here.parent.parent


ROOT = _project_root()
SPAN = re.compile(r"`([^`\n]+)`")
MAKE = re.compile(r"^make ([a-z][\w-]*)")
TARGET = re.compile(r"^([a-z][\w-]*):", re.M)
# A span is a path when it holds a slash or ends in a suffix we keep sources in. Prose in backticks
# (`uv add`, `pub fn`, a config key) holds neither.
PATHISH = re.compile(r"^[\w./-]+$")
SUFFIXES = (".py", ".md", ".toml", ".lock", ".rs", ".R", ".m", ".json", ".css", ".html", ".jsonl")
UNCOMMITTED = ("data/",)
# TOOLBOX: CONFIG BEGIN -- this project's own settings. Everything outside these markers is the
# toolbox's logic, which `toolbox_sync.py` compares, so a change there is seen instead of lost.
WAIVED: dict[str, str] = {
    # <span>: why it is named although the tree does not hold it. Two kinds turn up everywhere:
    # a path inside someone else's format (an XML element, a JSON key), and a file named as a
    # convention rather than as this project's own file. The second kind is the same everywhere,
    # so it is waived here rather than copied into every project by hand.
    "mod.rs": "named as what a Rust module file is called, not as a file this tree holds",
    "Dockerfile": "named as what such a file is called, not as a file this tree holds",
    "__init__.py": "named as what such a file is called, not as one file of this tree",
    "conftest.py": "named as what such a file is called, not as one file of this tree",
    # This project's own: the map marks a folder with the phase that creates it, because an empty
    # package for a future phase is decoration. Naming it now fixes its place; the waiver goes away
    # when the phase starts and the folder appears.
    "expression/": "phase 1 creates it; the map names it now so its place is decided, not improvised",
    "viewer/": "phase 4 creates it; the map names it now so its place is decided, not improvised",
    "package.json": "named as what a TypeScript manifest is called; viewer/ arrives in phase 4",
    "rust/": "named conditionally ('Rust, if it ever arrives'), as the place it would go, not a folder held",
    "Cargo.toml": "named as what a Rust manifest is called, not as a file this tree holds",
}
# TOOLBOX: CONFIG END


def mentions(text: str) -> list[str]:
    """Every backtick span of a document, in the order written, duplicates kept out.

    Args:
        text: the Markdown to read.

    Returns:
        The spans, each once.
    """
    return list(dict.fromkeys(SPAN.findall(text)))


def targets(makefile: Path) -> set[str]:
    """The names a Makefile defines as targets.

    Args:
        makefile: the Makefile to read; a missing one gives nothing.

    Returns:
        Every target name it declares.
    """
    if not makefile.exists():
        return set()
    return set(TARGET.findall(makefile.read_text(encoding="utf-8")))


def problem_with(
    span: str,
    root: Path,
    known: set[str],
    here: Path | None = None,
    names: frozenset[str] = frozenset(),
    bases: tuple[Path, ...] = (),
) -> str | None:
    """Say what is wrong with one mention, or nothing when it stands.

    Args:
        span: the text inside the backticks.
        root: the repository root a path is read against.
        known: the Makefile's target names.
        here: the folder of the document that holds the span. A package's CLAUDE.md names its own
            files bare (`rules.py`), so a path is tried beside the document before the root.
        names: every file name in the tree, for a bare name that belongs to no one folder
            (`__init__.py`) or that a run writes (`report.md`).
        bases: the other folders a path may be written against, chiefly the source roots: the root
            CLAUDE.md writes `core/models.py` for the package's own core, as its map does.

    Returns:
        A sentence naming the problem, or None when the span is fine or is not a reference at all.
    """
    if made := MAKE.match(span):
        return None if made.group(1) in known else f"`{span}`: the Makefile has no target {made.group(1)!r}"
    if "<" in span or ">" in span or "*" in span or span in WAIVED:
        return None
    if not PATHISH.match(span) or not ("/" in span or span.endswith(SUFFIXES)):
        return None
    if span.startswith(UNCOMMITTED) or (root / span).exists():
        return None
    if here and (here / span).exists():
        return None
    if any((base / span).exists() for base in bases):
        return None
    if "/" not in span.rstrip("/") and span in names:
        return None
    return f"`{span}`: named in the rules, not in the tree"


def check(root: Path = ROOT) -> list[tuple[Path, str]]:
    """Read every CLAUDE.md under the root and collect what each one gets wrong.

    Args:
        root: the repository root.

    Returns:
        One pair a problem: the document that holds it and the sentence naming it.
    """
    known = targets(root / "Makefile")
    names = frozenset(path.name for path in root.rglob("*") if path.is_file())
    bases = tuple(sorted(package for package in (root / "src").glob("*") if package.is_dir()))
    found: list[tuple[Path, str]] = []
    for document in sorted(root.rglob("CLAUDE.md")):
        if any(part in {".venv", "node_modules", "build"} for part in document.parts):
            continue
        for span in mentions(document.read_text(encoding="utf-8")):
            if trouble := problem_with(span, root, known, document.parent, names, bases):
                found.append((document.relative_to(root), trouble))
    return found


def main() -> int:
    """Print every rule that names something missing. Returns the exit status."""
    found = check()
    for document, trouble in found:
        print(f"rules: {document}: {trouble}", file=sys.stderr)
    documents = len(list(ROOT.rglob("CLAUDE.md")))
    print(f"rules: {documents} CLAUDE.md read, {len(found)} mentions that name nothing")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
