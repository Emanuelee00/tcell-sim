r"""Ask whether one gene is moved by one perturbation in particular, or by any of them.

Activating TNFRSF1A raises PLEKHG6 (log2FC +0.0780, q = 7.31e-18, detected in 5.5% of perturbed
cells against 0.1% of controls). Three things could produce that number and they lead different
ways:

1. **Biology.** TNFRSF1A signalling really does drive PLEKHG6.
2. **Proximity.** CRISPRa parks an activator on the TNFRSF1A promoter and PLEKHG6 sits beside it on
   the same locus -- the whole premise of rs1800693 -- so the neighbour is lifted by the activator
   and not by any signal.
3. **Nothing in particular.** PLEKHG6 moves under many perturbations, and this one is unremarkable.

The third is cheap to rule out and nobody had: recompute every perturbation in the matrix and look
at what each does to the one readout gene. If the gene's own neighbour sits in the middle of that
distribution, the effect is noise and neither of the first two readings is needed. If it sits at
the end, the effect is specific, and the choice between biology and proximity stays open -- which
is a smaller and more honest claim than the one the raw number invites.

This is rule 10 pointed at an artifact rather than at a result: a number means nothing until you
know what the others do.

Usage:
    uv run python scripts/audit/neighbour_lift.py --readout PLEKHG6 --of TNFRSF1A \\
        --object data/phase1/HuTcellsCRISPRaPerturbSeq_Resting.h5Seurat \\
        --progress data/phase1/plekhg6_lift.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import TextIO

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))

# The recomputation itself lives beside the fetchers, where it was written and where it is checked
# against the authors' published table. Importing it is better than copying its twenty-five lines
# of glue here, which would leave two versions to keep in step; TECH_DEBT.md notes that it would
# sit more naturally in the package.
from activation_transcriptome import recompute  # noqa: E402

from tcell_sim.resuming import answered_in, finish, note, resume_from  # noqa: E402

#: The CRISPRa matrix read by default: the resting one, which is the condition-matched counterpart
#: of the CRISPRi's Rest and therefore where the phase 1 result lives.
OBJECT = Path("data/phase1/HuTcellsCRISPRaPerturbSeq_Resting.h5Seurat")


def perturbed(path: Path) -> list[str]:
    """Every gene the matrix perturbs, control included, in the order its factor levels give.

    Args:
        path: The h5Seurat.

    Returns:
        The perturbation labels. The control level is left in: a caller that wants to exclude it
        knows its name, and dropping it here would hide from the caller that it exists.
    """
    import h5py

    with h5py.File(path, "r") as handle:
        levels = handle["meta.data"]["gene"]["levels"][:]
    return [x.decode() if isinstance(x, bytes) else str(x) for x in levels]


def lift(path: Path, gene: str, readout: str) -> float | None:
    """What perturbing one gene does to one readout gene.

    Args:
        path: The h5Seurat.
        gene: The perturbation.
        readout: The gene to read.

    Returns:
        The log2 fold change against the control, or `None` when this perturbation has no surviving
        cell or the readout is absent. `None` is not zero: a perturbation nobody could measure and
        one that changed nothing are different facts, and averaging them together would be the
        error this project has already made once.
    """
    try:
        found = recompute(path, gene, only=[readout])
    except KeyError:
        return None
    return found[0].log_fc if found else None


def place(found: dict[str, float], of: str) -> tuple[float, int, float, float]:
    """Where one perturbation's effect sits among all the others.

    Args:
        found: One log2 fold change a perturbation.
        of: The perturbation to place.

    Returns:
        Its own effect, how many others it was placed against, their median, and the share of them
        it exceeds in absolute value, as a percentile.

    Raises:
        KeyError: If `of` was never measured, because a placing without the thing being placed is
            a number that looks like an answer.
    """
    own = found[of]
    others = [value for gene, value in found.items() if gene != of]
    if not others:
        return own, 0, float("nan"), float("nan")
    ordered = sorted(others)
    middle = len(ordered) // 2
    median = ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    beaten = sum(1 for value in others if abs(value) < abs(own))
    return own, len(others), median, 100.0 * beaten / len(others)


def report(readout: str, of: str, found: dict[str, float], out: TextIO | None = None) -> int:
    """Say whether the effect is specific to that perturbation or ordinary among them.

    Returns:
        0 when the effect is in the top tenth by absolute size, so specific enough that proximity
        and biology are both still live; 1 when it is ordinary, which rules both of them out.
    """
    sink = out if out is not None else sys.stdout
    own, others, median, percentile = place(found, of)
    print(f"{readout} under {others + 1} perturbations of this matrix", file=sink)
    print(f"  {of}: log2FC {own:+.4f}", file=sink)
    print(f"  the other {others}: median {median:+.4f}", file=sink)
    print(f"  larger in absolute size than {percentile:.1f}% of them", file=sink)
    if percentile >= 90.0:
        print(f"  specific: {of} is not doing to {readout} what the others do", file=sink)
        return 0
    print(f"  ordinary: {readout} moves under many perturbations, so this one says little", file=sink)
    return 1


def main(argv: list[str] | None = None, out: TextIO | None = None) -> int:
    """Measure one readout gene under every perturbation, saving each before asking the next."""
    sink = out if out is not None else sys.stdout
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readout", default="PLEKHG6")
    parser.add_argument("--of", default="TNFRSF1A")
    parser.add_argument("--object", type=Path, default=OBJECT)
    parser.add_argument("--control", default="NO-TARGET")
    parser.add_argument("--progress", type=Path, help="write each perturbation before asking the next")
    args = parser.parse_args(argv)

    wanted = [g for g in perturbed(args.object) if g != args.control]
    found: dict[str, float] = {}
    if args.progress is not None:
        kept, asked = resume_from(args.progress)
        found = {r["gene"]: float(r["log_fc"]) for r in kept}
        wanted = [g for g in wanted if g not in answered_in(asked)]
    print(f"{len(found)} already measured, {len(wanted)} to go", file=sink)

    for gene in wanted:
        value = lift(args.object, gene, args.readout)
        if args.progress is not None:
            rows = [] if value is None else [{"gene": gene, "log_fc": value}]
            note(args.progress, rows, gene, failed=False)
        if value is not None:
            found[gene] = value
        print(f"  {gene}: {'-' if value is None else f'{value:+.4f}'}", file=sink, flush=True)

    if args.of not in found:
        print(f"{args.of} could not be measured, so there is nothing to place", file=sink)
        return 2
    if args.progress is not None:
        _save(args.progress, found)
        finish(args.progress)
    return report(args.readout, args.of, found, out=sink)


def _save(out: Path, found: dict[str, float]) -> None:
    """Write the finished table before `finish` deletes the partial files that held it."""
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["gene", "log_fc"])
        writer.writeheader()
        for gene in sorted(found):
            writer.writerow({"gene": gene, "log_fc": f"{found[gene]:.6f}"})


if __name__ == "__main__":
    raise SystemExit(main())
