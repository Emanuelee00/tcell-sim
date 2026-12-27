"""Differential expression computed here, the way the authors computed theirs, on every gene.

`activation.py` reads the CRISPRa table the authors published. That table stops at 173 cytokine
readouts because their script passes `features =` to Seurat's `FindMarkers`, and phase 1 needs the
comparison on the whole transcriptome. This module does the same test without that argument.

**It is a reimplementation, so it must agree with theirs before it is believed.** Seurat v4's
`FindMarkers` with the default `wilcox` test is three steps, and each one is a choice this module
copies on purpose:

- the fold change is `log2((mean(expm1(data_1)) + 1) / (mean(expm1(data_2)) + 1))`, not the
  difference of the log means: Seurat un-logs, averages, then logs again, with a pseudocount of 1;
- the p-value is a two-sided Wilcoxon rank-sum over the cells, not over pseudobulk samples;
- `p_val_adj` is Bonferroni over **every feature of the object**, not over the features tested. The
  published table's multiplier is 23,384 on all 679 of its rows with q < 1, which is how many
  features the re-stimulated object holds.

The check that this module is right is therefore not a unit test: it is running it on the 181
readouts the authors tested and getting their numbers back, exactly as phase 0 was checked by
recomputing vEcoli's Pearson and finding it rounded to vEcoli's own printed title.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import mannwhitneyu

#: Seurat's `pseudocount.use`, added to both means before the ratio is taken.
PSEUDOCOUNT = 1.0


@dataclass(frozen=True)
class Marker:
    """One gene's response, in the columns Seurat's `FindMarkers` returns.

    Attributes:
        gene: The measured gene.
        log_fc: `avg_log2FC`: log2 of the ratio of the un-logged means, pseudocount 1.
        p_value: The two-sided Wilcoxon rank-sum p-value over cells.
        adj_p_value: `p_value` times the number of features in the object, capped at 1.
        pct_perturbed: The fraction of perturbed cells in which the gene is detected (`pct.1`).
        pct_control: The same among the control cells (`pct.2`).
    """

    gene: str
    log_fc: float
    p_value: float
    adj_p_value: float
    pct_perturbed: float
    pct_control: float


def markers(
    expression: np.ndarray,
    genes: list[str],
    perturbed: np.ndarray,
    control: np.ndarray,
    features: int | None = None,
) -> list[Marker]:
    """Test every row of `expression` for a difference between two sets of cells.

    Args:
        expression: Log-normalised expression, genes in rows and cells in columns, as Seurat's
            `data` slot holds it. Dense: the caller decides which genes are worth materialising.
        genes: One name per row of `expression`, in the same order.
        perturbed: Column indices of the cells carrying the gene's guides.
        control: Column indices of the non-targeting cells.
        features: How many features the whole object holds, for the Bonferroni correction. When
            None, `len(genes)` is used, which is only right if every feature is being tested --
            and in the published table it is not, so passing this wrong makes a q-value that
            cannot be compared with theirs.

    Returns:
        One `Marker` per row, in the order of `genes`.

    Raises:
        ValueError: If `genes` does not name every row, or if either set of cells is empty.
    """
    if expression.shape[0] != len(genes):
        raise ValueError(f"{expression.shape[0]} rows against {len(genes)} names")
    if perturbed.size == 0 or control.size == 0:
        raise ValueError(f"{perturbed.size} perturbed cells against {control.size} control cells")
    multiplier = features if features is not None else len(genes)
    left = expression[:, perturbed]
    right = expression[:, control]
    fold = _fold_change(left, right)
    # Wilcoxon row by row: scipy vectorises over an axis. A row that is constant everywhere -- and
    # transcriptome-wide, thousands of genes are detected in no cell at all -- has no rank
    # difference to find, and scipy answers nan where Seurat answers 1. Read as nan it would
    # silently drop out of every comparison that asks "is this below the threshold"; read as 1 it
    # says what is true, that nothing was found. Hence the substitution, and not a filter.
    statistic = mannwhitneyu(left, right, axis=1, alternative="two-sided")
    raw = np.nan_to_num(np.asarray(statistic.pvalue, dtype=float), nan=1.0)
    adjusted = np.minimum(raw * multiplier, 1.0)
    return [
        Marker(
            gene=name,
            log_fc=float(fold[row]),
            p_value=float(raw[row]),
            adj_p_value=float(adjusted[row]),
            pct_perturbed=float(np.count_nonzero(left[row]) / left.shape[1]),
            pct_control=float(np.count_nonzero(right[row]) / right.shape[1]),
        )
        for row, name in enumerate(genes)
    ]


def _fold_change(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Seurat's `avg_log2FC`: un-log, average, add a pseudocount, then log the ratio.

    The difference of the log means is not the same number and is the easy mistake here: a gene
    off in most cells and loud in a few moves the un-logged mean far more than the logged one.
    """
    return np.log2((np.expm1(left).mean(axis=1) + PSEUDOCOUNT) / (np.expm1(right).mean(axis=1) + PSEUDOCOUNT))
