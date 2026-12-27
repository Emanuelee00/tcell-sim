"""Read what a vEcoli workflow run produced and print the numbers the protocol asks for.

The protocol beside this file demands four things: the Pearson coefficients against Schmidt 2015
and Wisniewski 2014, the elapsed time against the 37 min 20 s of vEcoli's own CI, the real peak
memory, and whatever failed. All four are in two files the run writes, and this script reads them
rather than having anyone copy numbers by eye:

  out/<experiment>/analyses/variant=0/plots/analysis=protein_counts_validation/*.html
  out/<experiment>/nextflow/<experiment>_report.html

The validation plot is a Vega-Lite spec whose data is embedded, so the coefficient is recomputed
from the points instead of being read off a rounded title. The Nextflow report embeds the same
per-task fields as the trace file -- realtime, peak_rss, exit, status -- which is what makes it a
usable stand-in when the run was configured without `-with-trace`.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# vEcoli's CI runs this same workflow on every pull request on a 3-core, 7 GB runner.
# Recorded in the protocol; the comparison is the point of the number, so it lives here.
CI_SECONDS = 37 * 60 + 20


@dataclass(frozen=True)
class Fit:
    """How well the simulation's protein counts match one published proteome."""

    dataset: str
    pearson: float
    n: int
    title: str


@dataclass(frozen=True)
class Task:
    """One Nextflow task, with what it cost and when it held that cost.

    The window matters as much as the peak: Nextflow runs some tasks at the same time, so what a
    machine must hold is the tasks overlapping at the worst moment, not the largest single one.
    """

    process: str
    status: str
    exit_code: str
    seconds: float
    peak_rss: int
    started: int
    completed: int


def validation(path: Path) -> list[Fit]:
    """Read the protein_counts_validation plot and return one Fit per published dataset.

    Args:
        path: the `protein_counts_validation.html` the analysis wrote.

    Returns:
        A Fit for every scatter panel in the plot, in the order the panels appear.

    Raises:
        ValueError: if the file holds no Vega spec, or a panel has no usable data.
    """
    spec = _spec(path.read_text())
    panels = spec.get("hconcat") or [spec]
    fits: list[Fit] = []
    for panel in panels:
        for layer in panel.get("layer", [panel]):
            encoding = layer.get("encoding", {})
            x_field = encoding.get("x", {}).get("field")
            y_field = encoding.get("y", {}).get("field")
            if x_field is None or y_field != "sim":
                continue  # the diagonal reference line, not a comparison
            rows = spec["datasets"][layer["data"]["name"]]
            fits.append(
                Fit(
                    dataset=x_field,
                    pearson=_pearson([r[x_field] for r in rows], [r[y_field] for r in rows]),
                    n=len(rows),
                    title=str(layer.get("title", "")),
                )
            )
    if not fits:
        raise ValueError(f"no comparison panel in {path}")
    return fits


def tasks(path: Path) -> list[Task]:
    """Read a Nextflow HTML report and return every task it traced.

    Args:
        path: the `<experiment>_report.html` Nextflow wrote.

    Returns:
        The tasks, in the order the report lists them.

    Raises:
        ValueError: if the report carries no trace data.
    """
    text = path.read_text()
    marker = "window.data ="
    if marker not in text:
        raise ValueError(f"no trace data in {path}")
    start = text.index(marker) + len(marker)
    # Nextflow escapes shell quotes the JavaScript way (\'), which JSON rejects.
    raw = text[start:].lstrip().replace("\\'", "'")
    data, _ = json.JSONDecoder().raw_decode(raw)
    return [
        Task(
            process=t["process"],
            status=t["status"],
            exit_code=t["exit"],
            seconds=int(t["realtime"]) / 1000,
            peak_rss=int(t["peak_rss"]),
            started=int(t["start"]),
            completed=int(t["complete"]),
        )
        for t in data["trace"]
    ]


def wall_clock(path: Path) -> float:
    """Return the seconds between the first task submitted and the last one complete.

    Args:
        path: the `<experiment>_report.html` Nextflow wrote.

    Returns:
        The elapsed wall-clock time of the whole workflow, in seconds. This is not the sum of the
        tasks: Nextflow runs some of them at the same time, and that is what the user waited for.
    """
    text = path.read_text()
    start = text.index("window.data =") + len("window.data =")
    data, _ = json.JSONDecoder().raw_decode(text[start:].lstrip().replace("\\'", "'"))
    trace = data["trace"]
    first = min(int(t["submit"]) for t in trace)
    last = max(int(t["complete"]) for t in trace)
    return (last - first) / 1000


def report(fits: list[Fit], traced: list[Task], elapsed: float, out=None) -> int:
    """Print the four things the protocol asks for, and say whether the run can close phase 0.

    Args:
        fits: what `validation` returned.
        traced: what `tasks` returned.
        elapsed: what `wall_clock` returned, in seconds.
        out: where to write; standard output when None.

    Returns:
        0 when every task completed with exit 0, 1 when any did not.
    """
    out = sys.stdout if out is None else out
    for fit in fits:
        print(f"{fit.dataset:14s} Pearson r = {fit.pearson:.4f}  n = {fit.n}  ({fit.title})", file=out)
    print(file=out)
    print(
        f"elapsed      {elapsed:.0f} s = {elapsed / 60:.1f} min"
        f"   ({elapsed / CI_SECONDS:.2f}x their CI's {CI_SECONDS} s)",
        file=out,
    )
    peak = max(traced, key=lambda t: t.peak_rss)
    print(
        f"peak memory  {peak.peak_rss / 2**30:.2f} GiB, measured on {peak.process} (of {len(traced)} tasks)",
        file=out,
    )
    print(
        f"             {_overlap(traced) / 2**30:.2f} GiB if every task overlapping at the worst"
        " moment held its own peak at once",
        file=out,
    )
    failed = [t for t in traced if t.status != "COMPLETED" or t.exit_code != "0"]
    if failed:
        for t in failed:
            print(f"FAILED       {t.process}: status {t.status}, exit {t.exit_code}", file=out)
        return 1
    print(f"failures     none: {len(traced)} tasks COMPLETED, all exit 0", file=out)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Read one run's two HTML files and print the protocol's four numbers.

    With --trace-csv, also write the per-task rows out: the Nextflow report that carries them is
    3 MB of embedded JavaScript, too big to commit beside the study, while the rows are 14 lines.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validation_html", type=Path)
    parser.add_argument("report_html", type=Path)
    parser.add_argument("--trace-csv", type=Path, default=None)
    args = parser.parse_args(argv)
    traced = tasks(args.report_html)
    if args.trace_csv is not None:
        with args.trace_csv.open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["process", "status", "exit", "seconds", "peak_rss_bytes"])
            for task in traced:
                writer.writerow([task.process, task.status, task.exit_code, f"{task.seconds:.3f}", task.peak_rss])
    return report(validation(args.validation_html), traced, wall_clock(args.report_html))


def _spec(text: str) -> dict:
    """Pull the Vega-Lite spec out of an Altair-written HTML page."""
    match = re.search(r"var spec = (\{.*?\});\n", text, re.S)
    if match is None:
        raise ValueError("no Vega spec in this page")
    return json.loads(match.group(1))


def _overlap(traced: list[Task]) -> int:
    """Upper bound on the bytes a machine had to hold: the worst sum of overlapping task peaks.

    An upper bound and not a measurement, because two tasks running together need not reach their
    own peaks at the same instant. It is the honest number to compare against a machine's RAM: it
    cannot be exceeded, and the largest single task can be.
    """
    if not traced:
        return 0
    events = [(t.started, t.peak_rss) for t in traced]
    events += [(t.completed, -t.peak_rss) for t in traced]
    events.sort()
    held = worst = 0
    for _, delta in events:
        held += delta
        worst = max(worst, held)
    return worst


def _pearson(xs: list[float], ys: list[float]) -> float:
    """Pearson correlation of two equally long sequences, computed here so nothing is rounded."""
    n = len(xs)
    if n < 2:
        raise ValueError("a correlation needs at least two points")
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        raise ValueError("a correlation needs both axes to vary")
    return sxy / math.sqrt(sxx * syy)


if __name__ == "__main__":
    raise SystemExit(main())
