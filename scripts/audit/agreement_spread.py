"""Read a baseline sweep and say what its distribution looks like, not just where one gene sits.

`agreement_baseline.py` answers one question -- where does this gene fall among the others -- and
throws the rest away. The rest is worth looking at. A percentile of 100 means the same thing whether
the other genes are scattered or piled at zero, and the two cases say different things about the
method: if every other gene sits at zero, nothing is being measured except the one; if the ranking
below the top is biologically sensible, the method is finding signal wherever there is signal.

That is what this found on 2026-12-28, which is why it exists. Of the eight most anti-correlated
genes, six are central machinery of a T cell: CD247 is the CD3 zeta chain, VAV1 and SLA2 are
TCR-proximal adaptors, CD2 is adhesion, and TBX21 and GATA3 are the master regulators of Th1 and
Th2. The method is strong where a T cell immunologist would expect it to be.

**What this is not.** It is a ranking, not an enrichment test. Saying "enriched" needs a defined gene
set and a test against it, and neither is here. Printing the ranking and calling it an observation is
the honest version; a tool that printed "enriched in TCR signalling" from this would be inventing a
statistic that was never computed.

Usage:
    uv run python scripts/audit/agreement_spread.py data/phase1/agreement_baseline_resting.csv
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
from pathlib import Path
from typing import TextIO

#: How many genes to name at each end. Enough to see whether the top is one gene or a group, few
#: enough that nobody reads the list as a result in itself.
SHOWN = 8


def spread(values: dict[str, float]) -> dict[str, float]:
    """The shape of a distribution of correlations.

    Args:
        values: One correlation a gene.

    Returns:
        Its count, mean, population standard deviation, median, quartiles and ends. The standard
        deviation is the population one, because these are all the genes the two experiments share
        and not a sample drawn from a larger set.

    Raises:
        ValueError: If fewer than four genes, where quartiles are a fiction.
    """
    if len(values) < 4:
        raise ValueError(f"{len(values)} genes is too few to have a shape")
    ordered = sorted(values.values())
    return {
        "n": len(ordered),
        "mean": statistics.mean(ordered),
        "sd": statistics.pstdev(ordered),
        "median": statistics.median(ordered),
        "q1": ordered[len(ordered) // 4],
        "q3": ordered[3 * len(ordered) // 4],
        "min": ordered[0],
        "max": ordered[-1],
    }


def ends(values: dict[str, float], shown: int = SHOWN) -> tuple[list[tuple[str, float]], list[tuple[str, float]]]:
    """The most negative genes and the most positive ones, each in order.

    Args:
        values: One correlation a gene.
        shown: How many to take from each end.

    Returns:
        The negative end ascending and the positive end descending. Both ends, never only the one
        being argued for: a ranking shown from one side is a ranking chosen to persuade.
    """
    ordered = sorted(values.items(), key=lambda pair: pair[1])
    return ordered[:shown], list(reversed(ordered[-shown:]))


def read(path: Path, column: str = "pearson") -> dict[str, float]:
    """Load a finished baseline table.

    Raises:
        FileNotFoundError: If the path does not exist, which usually means the sweep is still
            running and only its `.partial` is there -- a half sweep has no shape worth printing.
    """
    with path.open(encoding="utf-8") as handle:
        return {row["gene"]: float(row[column]) for row in csv.DictReader(handle)}


def report(values: dict[str, float], of: str | None = None, out: TextIO | None = None) -> int:
    """Print the shape and both ends, and where one named gene sits in standard deviations."""
    sink = out if out is not None else sys.stdout
    shape = spread(values)
    print(
        f"n={shape['n']:.0f}  min={shape['min']:+.4f}  q1={shape['q1']:+.4f}  "
        f"median={shape['median']:+.4f}  q3={shape['q3']:+.4f}  max={shape['max']:+.4f}",
        file=sink,
    )
    print(f"mean={shape['mean']:+.4f}  sd={shape['sd']:.4f}", file=sink)
    low, high = ends(values)
    print("most anti-correlated:", file=sink)
    for gene, value in low:
        print(f"  {gene:<12} {value:+.4f}", file=sink)
    print("most positively correlated:", file=sink)
    for gene, value in high:
        print(f"  {gene:<12} {value:+.4f}", file=sink)
    if of is not None:
        if of not in values:
            print(f"{of} is not in this table", file=sink)
            return 2
        away = (values[of] - shape["mean"]) / shape["sd"] if shape["sd"] else float("nan")
        print(f"{of}: {values[of]:+.4f}, {away:.2f} sd from the mean", file=sink)
    print("a ranking, not an enrichment test: no gene set was defined and none was tested", file=sink)
    return 0


def main(argv: list[str] | None = None, out: TextIO | None = None) -> int:
    """Describe one finished baseline sweep."""
    sink = out if out is not None else sys.stdout
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("--of", default="TNFRSF1A")
    parser.add_argument("--column", default="pearson")
    args = parser.parse_args(argv)
    try:
        values = read(args.table, args.column)
    except FileNotFoundError:
        print(f"{args.table} is not there; a sweep still running has only its .partial", file=sink)
        return 2
    return report(values, of=args.of, out=sink)


if __name__ == "__main__":
    raise SystemExit(main())
