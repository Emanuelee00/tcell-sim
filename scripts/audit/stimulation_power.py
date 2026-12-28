"""Ask of the flat stimulated comparison whether it is a real nothing or a failure to measure.

The phase 1 result is that the two directions oppose each other at rest (Pearson -0.4847) and not
under stimulation (+0.0647 and -0.0137). A flat number has two readings and they lead opposite
ways: either the opposition genuinely is not there once the cell is stimulated, or the experiment
could not see it and the zero is an absence of measurement wearing the clothes of a measurement.

Nothing here is new data. It reads what is already on disk and asks three questions a reviewer
would ask first:

1. **Did the knockdown work in every condition?** If TNFRSF1A is barely knocked down under
   stimulation, there is nothing for the activation to be the opposite of, and the flatness says
   nothing about biology.
2. **How many genes could be estimated in each?** Fewer genes is less to correlate over.
3. **How precisely is each correlation pinned?** A Pearson of +0.06 over ten thousand genes and the
   same number over thirty are not the same claim, and only one of them rules out -0.48.

Exit code 0 when the flat conditions are well enough measured for their flatness to mean something,
1 when they are not and the comparison should not be read as evidence of absence.

Usage:
    uv run python scripts/audit/stimulation_power.py --gene TNFRSF1A
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

#: Where direction_agreement.py leaves each condition's CRISPRi row.
CACHE = Path("data/phase1/crispri")

#: Below this absolute log2 fold change on the perturbed gene itself, the knockdown is too weak for
#: the condition to say anything: there is no perturbation for the activation to be the opposite of.
#: Set against what the experiment actually achieved -- -2.55, -2.47, -2.23 across the three
#: conditions -- so it marks a condition that failed, not one that merely did less well.
WORKED = 1.0


@dataclass(frozen=True)
class Strength:
    """What one condition managed, before any correlation is read from it."""

    condition: str
    log_fc: float
    adj_p: float
    estimated: int


def strengths(cache: Path, gene: str) -> list[Strength]:
    """Read, for every cached condition, how hard the gene itself was knocked down.

    Args:
        cache: The folder holding `<gene>_<condition>.tsv`.
        gene: The perturbed gene.

    Returns:
        One `Strength` a condition, in alphabetical order of condition.

    Raises:
        FileNotFoundError: If the cache holds no row for this gene, which means the comparison was
            never run and there is nothing to audit.
    """
    found = []
    for path in sorted(cache.glob(f"{gene}_*.tsv")):
        condition = path.stem.removeprefix(f"{gene}_")
        rows = list(csv.DictReader(path.open(encoding="utf-8"), delimiter="\t"))
        own = next((r for r in rows if r["gene"] == gene), None)
        if own is None:
            continue
        found.append(
            Strength(
                condition=condition,
                log_fc=float(own["log2_fold_change"]),
                adj_p=float(own["adjusted_p_value"]),
                estimated=len(rows),
            )
        )
    if not found:
        raise FileNotFoundError(f"no cached CRISPRi rows for {gene} in {cache}")
    return found


def interval(r: float, n: int) -> tuple[float, float]:
    """The 95% interval around a Pearson correlation, through Fisher's transformation.

    Args:
        r: The correlation.
        n: How many pairs it was computed over.

    Returns:
        The lower and upper bound. Fisher's z is used rather than a normal approximation on r itself
        because r is bounded at -1 and 1, so a symmetric interval around a large r would run off the
        end; the transformation is what makes an interval around -0.48 meaningful at all.

    Raises:
        ValueError: If `n` is below 4, where the interval is undefined rather than merely wide.
    """
    if n < 4:
        raise ValueError(f"a correlation over {n} pairs has no usable interval")
    z = math.atanh(max(min(r, 0.999_999), -0.999_999))
    half = 1.96 / math.sqrt(n - 3)
    return math.tanh(z - half), math.tanh(z + half)


def report(found: list[Strength], flat: dict[str, tuple[float, int]], out: TextIO | None = None) -> int:
    """Say whether the flat conditions are measured well enough for their flatness to be evidence.

    Args:
        found: What each condition managed, from `strengths`.
        flat: The correlation and its number of pairs, per condition, for the conditions read as flat.
        out: Where to print; stdout by default.

    Returns:
        0 when every flat condition both knocked the gene down and pins its correlation away from the
        resting one, 1 otherwise.
    """
    sink = out if out is not None else sys.stdout
    print(f"{'condition':<10} {'log2FC':>9} {'adj p':>11} {'estimated':>10}", file=sink)
    for one in found:
        print(
            f"{one.condition:<10} {one.log_fc:>9.3f} {one.adj_p:>11.2e} {one.estimated:>10}",
            file=sink,
        )
    weak = [one.condition for one in found if abs(one.log_fc) < WORKED]
    if weak:
        print(f"the knockdown did not work in: {', '.join(weak)}", file=sink)
        return 1
    print("the knockdown worked in every condition, so each one had something to measure", file=sink)

    vague = []
    for condition, (r, n) in sorted(flat.items()):
        low, high = interval(r, n)
        print(f"{condition}: r = {r:+.4f} over {n} genes, 95% [{low:+.4f}, {high:+.4f}]", file=sink)
        if low < -0.2:
            vague.append(condition)
    if vague:
        print(f"too vague to be evidence of absence: {', '.join(vague)}", file=sink)
        return 1
    print("the flat conditions are pinned: their zero is a measurement, not a shrug", file=sink)
    return 0


def main(argv: list[str] | None = None, out: TextIO | None = None) -> int:
    """Audit the flat stimulated comparisons of one gene."""
    sink = out if out is not None else sys.stdout
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gene", default="TNFRSF1A")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument(
        "--flat",
        nargs="*",
        default=["Stim8hr=0.0647:10107", "Stim48hr=-0.0137:10107"],
        help="condition=pearson:pairs, for each comparison read as flat",
    )
    args = parser.parse_args(argv)

    try:
        found = strengths(args.cache, args.gene)
    except FileNotFoundError as error:
        print(error, file=sink)
        return 2
    flat = {}
    for item in args.flat:
        condition, rest = item.split("=", 1)
        r, pairs = rest.split(":", 1)
        flat[condition] = (float(r), int(pairs))
    return report(found, flat, out=sink)


if __name__ == "__main__":
    raise SystemExit(main())
