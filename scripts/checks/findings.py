#!/usr/bin/env python3
"""The project's notebook: what has been established, with the number and where it came from.

A finding is anything this project would otherwise work out twice: a result, a value, a verdict, a
measurement, a query or command that failed and why. It is kept in `docs/findings.md` (or
`FINDINGS.md` when the project has no `docs/`), one entry of four lines, because a file in the
repository travels with the work, is read by a person, and exports by being copied.

The numbers are not retyped by a model: `add` records them and `check` makes sure every source still
resolves, so an entry can never quietly become a number with nothing behind it.

Copy this file into the project's `scripts/`, add a `findings` target and put it in `make check`.
A project with its own kinds of source (a PMID, a run id, a ticket) adds them to SOURCES below.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date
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
HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}) · (.+)$")
FIELD = re.compile(r"^- \*\*(Value|Source|Matters):\*\* (.+)$")
# What counts as a source besides a path in the repository. Add this project's own kinds here.
# Folders this project deliberately does not commit: a source there is recorded, not refused.
# TOOLBOX: CONFIG BEGIN -- this project's own settings. Everything outside these markers is the
# toolbox's logic, which `toolbox_sync.py` compares, so a change there is seen instead of lost.
NOTEBOOK = ROOT / "docs" / "findings.md" if (ROOT / "docs").is_dir() else ROOT / "FINDINGS.md"

UNCOMMITTED = ("data", "__pycache__", "node_modules", "viewer/dist")

SOURCES = (
    re.compile(r"^https?://\S+$"),  # a page, which the entry itself should date
    re.compile(r"^PMID \d{7,9}$"),  # a study on PubMed
    re.compile(r"^doi:10\.\d{4,9}/\S+$"),  # a DOI, for a paper or a preprint
    re.compile(r"^(GSE\d+|E-\w+-\d+)$"),  # a dataset in GEO or ArrayExpress
    re.compile(r"^[\w.-]+/[\w.-]+@[0-9a-f]{7,40}$"),  # a repository at one commit
    re.compile(r"^run [\w.:-]+$"),  # a run of this project
)
# TOOLBOX: CONFIG END


@dataclass
class Finding:
    """One entry: when it was established, what it says, where it came from, why it matters."""

    day: str
    title: str
    value: str
    source: str
    matters: str


def read_findings(notebook: Path = NOTEBOOK) -> list[Finding]:
    """Read every entry of the notebook.

    Args:
        notebook: the Markdown file to read.

    Returns:
        The entries in the order they appear.

    Raises:
        ValueError: an entry is missing a field or holds one that is not recognised.
    """
    findings: list[Finding] = []
    fields: dict[str, str] = {}
    head: tuple[str, str] | None = None
    for number, line in enumerate(notebook.read_text(encoding="utf-8").splitlines(), 1):
        if match := HEAD.match(line):
            if head:
                findings.append(_close(head, fields, number))
            head, fields = (match.group(1), match.group(2)), {}
        elif match := FIELD.match(line):
            if not head:
                raise ValueError(f"{notebook.name}:{number}: a field before any entry's heading")
            fields[match.group(1).lower()] = match.group(2).strip()
    if head:
        findings.append(_close(head, fields, 0))
    return findings


def _close(head: tuple[str, str], fields: dict[str, str], number: int) -> Finding:
    """Turn a heading and its fields into a Finding, or say which field is missing."""
    missing = [name for name in ("value", "source", "matters") if name not in fields]
    if missing:
        where = f" (before line {number})" if number else ""
        raise ValueError(f"the entry {head[1]!r}{where} has no {', '.join(missing)}")
    return Finding(head[0], head[1], fields["value"], fields["source"], fields["matters"])


def check_source(source: str, root: Path = ROOT) -> str | None:
    """Say what is wrong with a source, or nothing when it stands.

    Args:
        source: a repository path (with an optional `:line`), or one of the kinds in SOURCES.
        root: the repository root the path is read against.

    Returns:
        A sentence naming the problem, or None. A path under a folder the repository does not commit
        is not a problem: such an entry is the only record of a number whose file does not travel.
    """
    if any(kind.match(source) for kind in SOURCES):
        return None
    path = root / source.split(":")[0]
    if path.exists():
        return None
    if any(source.startswith(f"{folder}/") for folder in UNCOMMITTED):
        return None
    return f"the source {source!r} is neither a file in this repository nor one of its kinds of source"


def add_finding(title: str, value: str, source: str, matters: str, notebook: Path = NOTEBOOK) -> Finding:
    """Append one entry to the notebook, refusing a source that does not resolve.

    Args:
        title: what was established, in a line.
        value: the number or verdict itself.
        source: where it came from (see `check_source`).
        matters: why it is worth not working out twice.
        notebook: the file to append to.

    Returns:
        The entry as it was written.

    Raises:
        ValueError: the source does not resolve.
    """
    if problem := check_source(source, notebook.resolve().parent.parent):
        raise ValueError(problem)
    finding = Finding(date.today().isoformat(), title, value, source, matters)
    entry = (
        f"\n## {finding.day} · {finding.title}\n"
        f"- **Value:** {finding.value}\n"
        f"- **Source:** {finding.source}\n"
        f"- **Matters:** {finding.matters}\n"
    )
    with notebook.open("a", encoding="utf-8") as out:
        out.write(entry)
    return finding


def main(argv: list[str] | None = None) -> int:
    """Run the notebook's commands: check, add or export. Returns the exit status."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="every entry is whole and every source resolves")
    sub.add_parser("export", help="write the notebook as JSON on standard output")
    new = sub.add_parser("add", help="append one finding")
    for field in ("title", "value", "source", "matters"):
        new.add_argument(f"--{field}", required=True)
    args = parser.parse_args(argv)

    if args.command == "add":
        print(f"written: {add_finding(args.title, args.value, args.source, args.matters).title}")
        return 0

    findings = read_findings()
    if args.command == "export":
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
        return 0
    problems = [(f.title, problem) for f in findings if (problem := check_source(f.source))]
    for title, problem in problems:
        print(f"findings: {title}: {problem}", file=sys.stderr)
    print(f"findings: {len(findings)} entries, {len(problems)} with a source that does not resolve")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
