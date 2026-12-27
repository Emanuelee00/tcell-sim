"""A long read that can be interrupted and resumed, so an hour of requests is never thrown away.

**Copied from ms-contradictions' `src/ms_drylab/resuming.py`, not reinvented**, because the user's
rules say so and because that copy was already proven on a walk in progress. The two repositories do
not import each other (CLAUDE.md, "Where this project ends up"), so a shared pattern travels as a
copy, and this notice is what keeps it honest.

It earned its place here the same day: the baseline read 200 perturbations one at a time, an aiohttp
read timed out around row 150, and every request already made was lost, because the counts lived in
memory. 15 minutes of network for nothing.

Two files, not one, and the second is the point. Rows are written only where something was found, so
the rows alone cannot say which steps answered with nothing: without a separate record of what was
asked, a reader of a half-written file cannot tell "nothing in 200 perturbations" from "nothing in
the 12 so far". A failure read as an absence is the mistake this project exists to avoid.

**The final name is only ever worn by a finished read.** The partial files sit beside it and are
removed when the real one is written, so nothing downstream has to ask whether what it found is
complete. Each step is written and closed before the next is asked, which costs one file open a step
and is nothing beside a network read, and leaves nothing buffered when the process is killed.
"""

import csv
from pathlib import Path


def partial_of(out: Path) -> tuple[Path, Path]:
    """Where a walk in progress keeps its rows and the record of what it has asked."""
    return out.with_suffix(out.suffix + ".partial"), out.with_suffix(out.suffix + ".progress")


def resume_from(out: Path) -> tuple[list[dict[str, str]], dict[str, bool]]:
    """What an interrupted walk left behind.

    Args:
        out: The final path the walk writes to.

    Returns:
        The rows already found, and each step already asked mapped to whether it could be read. Both empty
        when there is nothing to resume from.
    """
    rows_at, progress_at = partial_of(out)
    asked: dict[str, bool] = {}
    if progress_at.is_file():
        for line in progress_at.read_text(encoding="utf-8").splitlines():
            step, _, state = line.partition("\t")
            if step:
                asked[step] = state != "failed"
    rows: list[dict[str, str]] = []
    if rows_at.is_file():
        with rows_at.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
    return rows, asked


def answered_in(asked: dict[str, bool]) -> set[str]:
    """Which steps a resumed walk may skip: the ones that answered, never the ones that failed.

    A step that failed is asked again. A failure is not an answer -- the distinction this project spent
    2026-12-26 learning -- and the ordinary cause here is one refused connection, which will not refuse twice.
    """
    return {step for step, ok in asked.items() if ok}


def note(out: Path, rows: list[dict[str, object]], step: str, failed: bool) -> None:
    """Write one step's rows and the fact that it was asked, closing both files before returning.

    Args:
        out: The final path; the partial files sit beside it.
        rows: What this step found, possibly none.
        step: What was asked, by an id a later run can match: a dataset id, a variant, a page number.
        failed: Whether the step could not be read at all.
    """
    rows_at, progress_at = partial_of(out)
    rows_at.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        new = not rows_at.is_file() or rows_at.stat().st_size == 0
        with rows_at.open("a", encoding="utf-8", newline="") as sink:
            writer = csv.DictWriter(sink, fieldnames=list(rows[0]), lineterminator="\n")
            if new:
                writer.writeheader()
            writer.writerows(rows)
    with progress_at.open("a", encoding="utf-8") as log:
        log.write(f"{step}\t{'failed' if failed else 'ok'}\n")


def finish(out: Path) -> None:
    """Remove the partial files once the final one is written, so only a whole walk carries the final name."""
    for path in partial_of(out):
        path.unlink(missing_ok=True)
