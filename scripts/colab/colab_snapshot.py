#!/usr/bin/env python3
"""Pack what a run produced into one archive, so a session that dies costs nothing.

A Colab VM is rented and can be reclaimed without warning: everything on it is lost, including a run that was
twenty minutes from finishing. This builds a small archive of what the run has produced so far, which a caller
downloads on a timer. It runs ON the VM; the pulling is a loop outside it.

"What the run produced" is decided by modification time, not by a list of paths: a file older than the run was
there before it and belongs to the checkout, not the result. That one rule keeps an archive at a few hundred
kilobytes instead of the ten megabytes a whole repository's worth of JSON and Markdown comes to.
"""

from __future__ import annotations

import argparse
import sys
import tarfile
import time
from pathlib import Path

# TOOLBOX: CONFIG BEGIN
#: Extensions worth keeping: a result, a figure, a log or a configuration. Never a binary intermediate.
KEEP = frozenset({".log", ".json", ".csv", ".tsv", ".txt", ".html", ".md", ".png", ".pdf", ".svg", ".yaml"})
#: Folders never worth packing, whatever they hold.
SKIP = ("/.git/", "/.venv/", "/__pycache__/", "/.nextflow/")
#: A single file over this is an intermediate, not a result, however it is named.
MAX_FILE = 20 * 1024 * 1024
# TOOLBOX: CONFIG END


def produced(roots: list[Path], since: float) -> list[Path]:
    """The files a run produced: new enough, small enough, and of a kind worth keeping.

    Args:
        roots: Where to look. A file given directly is always considered, whatever its age, because a log
            named on purpose is the one thing a caller always wants.
        since: Unix time the run started. Files older than this belong to the checkout.

    Returns:
        The paths to pack, in a stable order.
    """
    found: list[Path] = []
    for root in roots:
        if root.is_file():
            found.append(root)
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or any(s in f"{path}/" for s in SKIP):
                continue
            if path.suffix not in KEEP:
                continue
            stat = path.stat()
            if stat.st_mtime < since or stat.st_size > MAX_FILE:
                continue
            found.append(path)
    return found


def pack(paths: list[Path], out: Path) -> int:
    """Write the paths into one gzipped tar, keeping their absolute layout.

    Args:
        paths: What to pack.
        out: The archive to write, replaced if it exists.

    Returns:
        The archive's size in bytes.

    Raises:
        OSError: If the archive cannot be written.
    """
    with tarfile.open(out, "w:gz") as tar:
        for path in paths:
            tar.add(path, arcname=str(path).lstrip("/"))
    return out.stat().st_size


def report(paths: list[Path], size: int, out=None) -> None:
    """Say what was packed, and show the end of the newest log so a caller can follow the run."""
    out = sys.stdout if out is None else out
    raw = sum(p.stat().st_size for p in paths)
    print(f"{time.strftime('%H:%M:%S')}  {len(paths)} file, {raw / 1e6:.1f} MB -> {size / 1e6:.2f} MB", file=out)
    logs = [p for p in paths if p.suffix == ".log"]
    if logs:
        newest = max(logs, key=lambda p: p.stat().st_mtime)
        print(f"--- {newest} ---", file=out)
        print("\n".join(newest.read_text(errors="replace").splitlines()[-8:]), file=out)


def main(argv: list[str] | None = None) -> int:
    """Command line: pack what a run produced and say what went in."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("roots", nargs="+", help="folders to search, and files to always include")
    parser.add_argument("--out", default="/content/snapshot.tar.gz", help="the archive to write")
    parser.add_argument("--since", type=float, required=True, help="unix time the run started")
    args = parser.parse_args(argv)
    paths = produced([Path(r) for r in args.roots], args.since)
    if not paths:
        print("nothing produced yet", file=sys.stderr)
        return 1
    report(paths, pack(paths, Path(args.out)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
