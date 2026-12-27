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

**Reading the object without filling the machine.** `assays/SCT/data` is 23,384 features by 28,453
cells, stored column-major (CSC, one column a cell) with 76,570,051 non-zeros: 919 MB of values and
indices before anything is made dense. One comparison needs two cohorts -- 533 cells for TNFRSF1A
and 1,885 non-targeting -- which is 8.5% of the columns, and in a CSC a column is a contiguous
slice, so only those slices are read. The dense block that comes out is 23,384 by 2,418, 452 MB,
which this machine's 8.73 GB can hold; the whole matrix, dense, would be 5.3 GB and could not be
worked on.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import h5py
import numpy as np
from scipy.stats import mannwhitneyu

#: Seurat's `pseudocount.use`, added to both means before the ratio is taken.
PSEUDOCOUNT = 1.0

#: The assay the authors tested on: SCTransform's corrected, log-normalised counts.
ASSAY = "SCT"

#: The level of `meta.data$gene` that marks a non-targeting control cell.
CONTROL = "NO-TARGET"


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
    left = expression[:, perturbed]
    right = expression[:, control]
    multiplier = features if features is not None else len(genes)
    return _rows(genes, left, right, multiplier)


def _rows(genes: list[str], left: np.ndarray, right: np.ndarray, multiplier: int) -> list[Marker]:
    """Compute the four numbers for every gene and put them in the order the genes came in."""
    fold = _fold_change(left, right)
    # Wilcoxon row by row: scipy vectorises over an axis. A row that is constant everywhere -- and
    # transcriptome-wide, thousands of genes are detected in no cell at all -- has no rank
    # difference to find, and scipy answers nan where Seurat answers 1. Read as nan it would
    # silently drop out of every comparison that asks "is this below the threshold"; read as 1 it
    # says what is true, that nothing was found. Hence the substitution, and not a filter.
    statistic = mannwhitneyu(left, right, axis=1, alternative="two-sided")
    raw = np.nan_to_num(np.asarray(statistic.pvalue, dtype=float), nan=1.0)
    adjusted = np.minimum(raw * multiplier, 1.0)
    detected_left = np.count_nonzero(left, axis=1) / left.shape[1]
    detected_right = np.count_nonzero(right, axis=1) / right.shape[1]
    return [
        Marker(
            gene=name,
            log_fc=float(fold[row]),
            p_value=float(raw[row]),
            adj_p_value=float(adjusted[row]),
            pct_perturbed=float(detected_left[row]),
            pct_control=float(detected_right[row]),
        )
        for row, name in enumerate(genes)
    ]


def _fold_change(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Seurat's `avg_log2FC`: un-log, average, add a pseudocount, then log the ratio.

    The difference of the log means is not the same number and is the easy mistake here: a gene
    off in most cells and loud in a few moves the un-logged mean far more than the logged one.
    """
    return np.log2((np.expm1(left).mean(axis=1) + PSEUDOCOUNT) / (np.expm1(right).mean(axis=1) + PSEUDOCOUNT))


def features(path: Path, assay: str = ASSAY) -> list[str]:
    """Every gene the assay measured, in the order its rows are stored.

    Args:
        path: The `.h5Seurat` object.
        assay: Which assay to read. SCT, as the authors' script used.

    Returns:
        The feature names, 23,384 of them in the re-stimulated object.

    Raises:
        KeyError: If the object has no such assay.
        OSError: If the file cannot be read as HDF5.
    """
    with h5py.File(path, "r") as handle:
        return _text(handle["assays"][assay]["features"][:])


def cohorts(path: Path, gene: str) -> tuple[np.ndarray, np.ndarray]:
    """Which cells carry one gene's guides, and which carry the non-targeting ones.

    Args:
        path: The `.h5Seurat` object.
        gene: The CRISPRa target gene's symbol.

    Returns:
        The column indices of the perturbed cells and of the control cells, both sorted. Sorted
        because the matrix is read by contiguous column slices and an unsorted list would read the
        same slices twice.

    Raises:
        KeyError: If no guide in this experiment targeted that gene.
        OSError: If the file cannot be read as HDF5.
    """
    with h5py.File(path, "r") as handle:
        column = handle["meta.data"]["gene"]
        levels = _text(column["levels"][:])
        # R factors are one-based, and hdf5r stores the codes as R holds them.
        codes = column["values"][:]
    if gene not in levels:
        raise KeyError(f"no guide in this experiment targeted {gene}")
    perturbed = np.flatnonzero(codes == levels.index(gene) + 1)
    control = np.flatnonzero(codes == levels.index(CONTROL) + 1)
    if perturbed.size == 0:
        # Four of the 74 levels -- HELZ2, IRX4, PRDM1, TCF7 -- have no cell left after the authors'
        # filtering, which is why their published table covers 69 genes and not 73. A level is a
        # label the library carried, not evidence that anything was measured, and returning an empty
        # cohort here would read downstream as a gene with no effect.
        raise KeyError(f"{gene} is a level of this experiment but no cell carrying its guides survived")
    return perturbed, control


def expression(path: Path, columns: np.ndarray, assay: str = ASSAY) -> np.ndarray:
    """Read some cells' whole expression profile, dense, out of the column-major sparse matrix.

    Args:
        path: The `.h5Seurat` object.
        columns: The cell indices to read, sorted.
        assay: Which assay to read.

    Returns:
        A features-by-`columns` array of the log-normalised values, zeros where the sparse matrix
        stores nothing.

    Raises:
        KeyError: If the object has no such assay.
        OSError: If the file cannot be read as HDF5.
        ValueError: If `columns` is empty or names a cell the matrix does not hold.
    """
    if columns.size == 0:
        raise ValueError("no cells asked for")
    with h5py.File(path, "r") as handle:
        group = handle["assays"][assay]["data"]
        rows, cells = (int(n) for n in group.attrs["dims"])
        if int(columns.max()) >= cells or int(columns.min()) < 0:
            raise ValueError(f"cell {int(columns.max())} outside the {cells} this matrix holds")
        indptr = group["indptr"][:]
        block = np.zeros((rows, columns.size), dtype=np.float64)
        for position, cell in enumerate(columns):
            start, end = int(indptr[cell]), int(indptr[cell + 1])
            if end > start:
                block[group["indices"][start:end], position] = group["data"][start:end]
    return block


def _text(values: np.ndarray) -> list[str]:
    """HDF5 gives R's character vectors as bytes or as objects, depending on how they were written."""
    return [value.decode() if isinstance(value, bytes) else str(value) for value in values]
