"""The simple baseline every module is measured against (CLAUDE.md rule 10).

The measured answer for TNFRSF1A is "47 genes respond at 10% FDR". On its own that number means
nothing: a perturbation that changes 47 genes is remarkable only if the usual perturbation changes
far fewer. So the baseline here is not a model at all -- it is **other perturbations in the same
file, in the same condition, read the same way**. If the candidate gene does not stand out against
them, this project has added nothing to what a list of genes already says.

The baseline is a sample and not the whole file on purpose: all 33,983 rows would be 5.6 GB of range
requests, and a few hundred rows already place a gene in the distribution to within a few percent.
The sample is seeded, so the number in a report can be reproduced exactly.
"""

from __future__ import annotations

import random
import sys
from dataclasses import dataclass
from pathlib import Path

from tcell_sim.expression.measured import DE_STATS_URL, FDR, perturbations, responders
from tcell_sim.resuming import finish


@dataclass(frozen=True)
class Standing:
    """Where one perturbation sits among the others tested in its condition.

    Attributes:
        gene: The perturbed gene.
        condition: The culture condition the comparison was made within.
        responders: How many genes responded to this perturbation.
        percentile: The share of the sampled perturbations with fewer responders, 0 to 100.
        sample_size: How many other perturbations the comparison rests on.
        sample_median: The median number of responders among them.
        seed: The seed that chose the sample, so the number can be reproduced.
    """

    gene: str
    condition: str
    responders: int
    percentile: float
    sample_size: int
    sample_median: float
    seed: int


def sample_rows(index: dict[tuple[str, str], int], condition: str, size: int, seed: int) -> list[int]:
    """Choose rows at random among the perturbations tested in one condition.

    Args:
        index: What `perturbations` returned.
        condition: Rest, Stim8hr or Stim48hr. Only rows in this condition are eligible, because the
            number of responders depends on the condition as much as on the gene.
        size: How many rows to draw. Drawn without replacement; when fewer rows exist than asked
            for, every row in the condition is returned.
        seed: Seeds the draw, so a reported percentile can be reproduced.

    Returns:
        The chosen row indices, sorted, which is also the order that reads them fastest.

    Raises:
        ValueError: If the condition names nothing in the index.
    """
    eligible = [row for (_, c), row in index.items() if c == condition]
    if not eligible:
        raise ValueError(f"no perturbation in condition {condition!r}")
    chosen = sorted(random.Random(seed).sample(eligible, min(size, len(eligible))))
    return chosen


def standing(
    gene: str,
    condition: str,
    url: str = DE_STATS_URL,
    size: int = 200,
    seed: int = 0,
    fdr: float = FDR,
    progress: Path | None = None,
) -> Standing:
    """Place one perturbation against a random sample of the others in its condition.

    Args:
        gene: The perturbed gene's symbol.
        condition: Rest, Stim8hr or Stim48hr.
        url: The .h5ad file, local path or https URL.
        size: How many other perturbations to compare against.
        seed: Seeds the sample.
        fdr: The adjusted p-value threshold, the same one on both sides of the comparison.
        progress: When given, where the counts are kept as they arrive, so an interrupted run
            resumes instead of starting over. Two hundred rows are about fifteen minutes of
            requests, and a single timed-out read used to cost all of them.

    Returns:
        Where the gene sits among them.

    Raises:
        KeyError: If that gene and condition are not in the file.
        OSError: If the file cannot be opened or read.
    """
    index = perturbations(url)
    if (gene, condition) not in index:
        raise KeyError(f"{gene} in {condition} is not among the {len(index)} perturbations tested")
    target = index[(gene, condition)]
    rows = [r for r in sample_rows(index, condition, size, seed) if r != target]
    counts = responders([target, *rows], url=url, fdr=fdr, progress=progress)
    mine = counts[target]
    others = sorted(counts[r] for r in rows)
    if progress is not None:
        finish(progress)
    return Standing(
        gene=gene,
        condition=condition,
        responders=mine,
        percentile=100.0 * sum(1 for c in others if c < mine) / len(others),
        sample_size=len(others),
        sample_median=_median(others),
        seed=seed,
    )


def report(where: Standing, out=None) -> int:
    """Print the comparison and say whether the gene stands out.

    Args:
        where: What `standing` returned.
        out: Where to write; stdout when left out.

    Returns:
        0 when the gene is above the median of the sample, 1 when it is not. A candidate whose
        perturbation moves fewer genes than the typical one is not evidence, and the exit code says
        so without anyone having to read the numbers.
    """
    out = sys.stdout if out is None else out
    print(f"{where.gene} in {where.condition}: {where.responders} genes respond", file=out)
    print(
        f"  against {where.sample_size} other perturbations in the same condition"
        f" (seed {where.seed}): median {where.sample_median:.1f}",
        file=out,
    )
    print(f"  percentile: {where.percentile:.1f}", file=out)
    if where.responders <= where.sample_median:
        print("  NOT above the median: this perturbation is unremarkable here", file=out)
        return 1
    print(f"  above the median by {where.responders / max(where.sample_median, 1):.1f}x", file=out)
    return 0


def _median(values: list[int]) -> float:
    """The median of an already sorted list."""
    if not values:
        raise ValueError("a median needs at least one value")
    middle = len(values) // 2
    if len(values) % 2:
        return float(values[middle])
    return (values[middle - 1] + values[middle]) / 2
