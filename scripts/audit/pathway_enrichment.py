r"""Test whether a defined gene set really is concentrated at one end of a sweep, instead of eyeballing it.

`agreement_spread.py` prints a ranking and says, every time, that a ranking is not an enrichment. This
is the test it keeps refusing to pretend to have done. It takes a gene set by name from a GMT file,
splits the sweep's genes into members and non-members, and runs a one-sided Mann-Whitney U on their
correlations.

**Why a rank test on the values and not a hypergeometric on a cut.** A hypergeometric asks how many
set members fall above a threshold, which means choosing the threshold, and a threshold chosen after
seeing the ranking is the ranking's own conclusion handed back as evidence. The rank test uses every
gene's value and needs no cut.

**What it found the first time it was run, on 2026-12-28, and why that is recorded here.** The eight
most anti-correlated genes of the resting sweep looked, to the eye, like the core of a T cell: CD247,
VAV1, SLA2, CD2, TBX21, GATA3. The test says no. Against Reactome's "TCR signaling" the p-value is
0.33, against "Adaptive Immune System" 0.43, against "Immune System" 0.24. Two reasons, and the
second matters more than the first: only five of the fifty-nine genes are in the TCR set, which is
very little power, and the sets do not contain what the eye was looking at -- SLA2, TBX21, CD2 and
GATA3 are T cell genes and are not in "TCR signaling". An impression that names its own gene set
after forming itself is not testable by that set.

So the impression stands as an impression and nothing more. That is the whole reason this file
exists: to make the difference between the two checkable rather than rhetorical.

Usage:
    uv run python scripts/audit/pathway_enrichment.py data/phase1/agreement_baseline_resting.csv \\
        --sets data/reactome/ReactomePathways.gmt --pathway "TCR signaling"
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
from pathlib import Path
from typing import TextIO

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

#: Below this many members found in the sweep, the test is reported but its answer is not trusted:
#: a rank test on a handful of genes cannot distinguish a real shift from nothing, so a p-value
#: above the line would be read as evidence of absence when it is only absence of evidence.
ENOUGH = 8


def gene_sets(path: Path) -> dict[str, set[str]]:
    """Read a GMT file: one gene set a line, name and identifier first, then its genes.

    Args:
        path: The `.gmt`.

    Returns:
        Every set by name. Reactome's own file is the one this was written for; the format is
        standard, so any GMT works.
    """
    found: dict[str, set[str]] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if len(fields) > 2:
                found[fields[0]] = set(fields[2:])
    return found


def split(values: dict[str, float], members: set[str]) -> tuple[list[float], list[float]]:
    """The sweep's values for genes in the set, and for the rest.

    Both lists are returned even when one is empty, because the caller has to see that it is: a
    test silently skipped reads exactly like a test passed.
    """
    inside = [value for gene, value in values.items() if gene in members]
    outside = [value for gene, value in values.items() if gene not in members]
    return inside, outside


def test(inside: list[float], outside: list[float]) -> float:
    """One-sided Mann-Whitney U: are the set's genes more negative than the rest?

    Returns:
        The p-value, or `nan` when either side is empty, which is not a result and must not be
        rounded into one.
    """
    if not inside or not outside:
        return float("nan")
    from scipy.stats import mannwhitneyu

    return float(mannwhitneyu(inside, outside, alternative="less").pvalue)


def report(name: str, inside: list[float], outside: list[float], out: TextIO | None = None) -> int:
    """Print the comparison and say plainly whether it supports anything.

    Returns:
        0 when the set is significantly more negative at 0.05 and had enough members to say so,
        1 otherwise. 1 means "not supported", never "refuted": the two are different and the
        printed line says which this is.
    """
    sink = out if out is not None else sys.stdout
    p_value = test(inside, outside)
    print(f"{name}: {len(inside)} of {len(inside) + len(outside)} genes of the sweep", file=sink)
    if not inside or not outside:
        print("  nothing to compare: one side is empty", file=sink)
        return 1
    print(
        f"  median inside {statistics.median(inside):+.4f}, outside "
        f"{statistics.median(outside):+.4f}, p = {p_value:.4f} (one-sided Mann-Whitney)",
        file=sink,
    )
    if len(inside) < ENOUGH:
        print(
            f"  only {len(inside)} members: too few to trust either answer, so this is absence of "
            "evidence and not evidence of absence",
            file=sink,
        )
        return 1
    if p_value <= 0.05:
        print("  supported: the set really does sit at the negative end", file=sink)
        return 0
    print("  not supported: the set is not concentrated at either end of this sweep", file=sink)
    return 1


def main(argv: list[str] | None = None, out: TextIO | None = None) -> int:
    """Test one or more gene sets against one sweep."""
    sink = out if out is not None else sys.stdout
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("--sets", type=Path, default=Path("data/reactome/ReactomePathways.gmt"))
    parser.add_argument("--pathway", action="append", default=None)
    parser.add_argument("--column", default="pearson")
    args = parser.parse_args(argv)
    wanted = args.pathway or ["TCR signaling", "Adaptive Immune System", "Immune System"]

    if not args.table.exists():
        print(f"{args.table} is not there", file=sink)
        return 2
    if not args.sets.exists():
        print(f"{args.sets} is not there: the gene sets are not committed, see docs/dati.md", file=sink)
        return 2
    with args.table.open(encoding="utf-8") as handle:
        values = {row["gene"]: float(row[args.column]) for row in csv.DictReader(handle)}
    sets = gene_sets(args.sets)

    worst = 1
    for name in wanted:
        if name not in sets:
            print(f"{name}: no such set in {args.sets}", file=sink)
            continue
        inside, outside = split(values, sets[name])
        worst = min(worst, report(name, inside, outside, out=sink))
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
