"""What one CRISPRi perturbation did to every measured gene, read without downloading the file.

The genome-scale Perturb-seq DE results (`GWCD4i.DE_stats.h5ad`, 16.79 GB) hold one row per
perturbation-and-condition and one column per measured gene, in six uncompressed float64 layers. Uncompressed
and unchunked is what makes this possible: one row is a contiguous slab of n_genes * 8 bytes, about 82 KB, so a
single HTTP range request fetches exactly the perturbation asked for and nothing else.

Measured 2026-12-27 on this machine: the whole answer for one gene costs about a minute and a few MB, against
16.79 GB and the disk to hold it. The same trick as `gene_in_library.py`, on a much larger file.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import fsspec
import h5py
import numpy as np

from tcell_sim.resuming import answered_in, note, resume_from

# TOOLBOX: CONFIG BEGIN
#: The DE results of Zhu, Dann et al., Cell 189:6988-7012 (2026), on the CZI Virtual Cell Models platform.
#: A public bucket: no credentials, and `fsspec`'s https filesystem speaks range requests to it.
DE_STATS_URL = "https://genome-scale-tcell-perturb-seq.s3.amazonaws.com/marson2025_data/GWCD4i.DE_stats.h5ad"
#: The paper's own threshold, used for every count it reports.
FDR = 0.10
# TOOLBOX: CONFIG END


@dataclass(frozen=True)
class Effect:
    """One gene's response to one perturbation, as DESeq2 estimated it.

    Attributes:
        gene: The measured gene's symbol.
        log_fc: Log2 fold change against the non-targeting controls.
        adj_p_value: The FDR-adjusted p-value.
    """

    gene: str
    log_fc: float
    adj_p_value: float


def _category(group: h5py.Group) -> np.ndarray:
    """Read an AnnData column, whether it is categorical (codes plus categories) or a plain string array."""
    if isinstance(group, h5py.Group) and "categories" in group:
        return np.asarray(group["categories"].asstr()[:])[group["codes"][:]]
    return np.asarray(group.asstr()[:])


def perturbations(url: str = DE_STATS_URL) -> dict[tuple[str, str], int]:
    """Every perturbation the file holds, and the row each one sits on.

    Reads only the observation annotations, not the matrices.

    Args:
        url: The .h5ad file, local path or https URL.

    Returns:
        A mapping from (perturbed gene symbol, culture condition) to its row index.

    Raises:
        OSError: If the file cannot be opened or read.
    """
    with _open(url) as f:
        genes = _category(f["obs"]["target_contrast_gene_name"])
        conditions = _category(f["obs"]["culture_condition"])
    return {(g, c): i for i, (g, c) in enumerate(zip(genes, conditions, strict=True))}


def effect(gene: str, condition: str, url: str = DE_STATS_URL, fdr: float = FDR) -> list[Effect]:
    """What perturbing one gene did, in one condition, to the genes that responded.

    Args:
        gene: The perturbed gene's symbol, as the file spells it.
        condition: Rest, Stim8hr or Stim48hr.
        url: The .h5ad file, local path or https URL.
        fdr: Keep only genes at or below this adjusted p-value.

    Returns:
        The significant effects, strongest absolute fold change first. The perturbed gene itself is included
        when it is measured: its own knockdown is the evidence that the guide worked, and dropping it would
        hide a failed perturbation.

    Raises:
        KeyError: If that gene and condition are not in the file.
        OSError: If the file cannot be opened or read.
    """
    with _open(url) as f:
        genes = _category(f["obs"]["target_contrast_gene_name"])
        conditions = _category(f["obs"]["culture_condition"])
        rows = np.where((genes == gene) & (conditions == condition))[0]
        if not len(rows):
            raise KeyError(f"{gene} in {condition} is not among the {len(genes)} perturbations tested")
        row = int(rows[0])
        measured = _category(f["var"]["gene_name"])
        # One contiguous read per layer: this is the whole point of the module.
        log_fc = f["layers"]["log_fc"][row, :]
        adj_p = f["layers"]["adj_p_value"][row, :]
    keep = np.where((adj_p <= fdr) & np.isfinite(log_fc))[0]
    keep = keep[np.argsort(-np.abs(log_fc[keep]))]
    return [Effect(str(measured[j]), float(log_fc[j]), float(adj_p[j])) for j in keep]


def at_rows(rows: dict[str, int], url: str = DE_STATS_URL, fdr: float = FDR) -> Iterator[tuple[str, list[Effect]]]:
    """Read several perturbations' rows in one pass over the file, yielding each as it arrives.

    `effect` opens the file, decodes the 33,983 perturbation labels in `.obs` to find one row, and
    closes it again: about four minutes, almost all of it the decoding. Asking for twenty genes that
    way costs eighty. This asks for the rows by index instead, with `perturbations` paying the
    decoding once.

    **A generator, and not a dict, on purpose.** The first version returned every row at once, and a
    single `FSTimeoutError` on the fifty-somethingth row threw away twenty minutes of reading that
    had never touched the disk. Yielding lets the caller write each row before the next is asked,
    which is what rule 14 requires, and lets a caller decide for itself whether a refused read ends
    the walk or is noted and retried later.

    Args:
        rows: A label of the caller's choosing mapped to the row index to read, as `perturbations`
            gives it.
        url: The .h5ad file, local path or https URL.
        fdr: Keep only genes at or below this adjusted p-value. Above 1 keeps every gene that has a
            usable estimate.

    Yields:
        Each label with that row's effects, strongest absolute fold change first, in the order the
        labels were given.

    Raises:
        OSError: If the file cannot be opened, or a row cannot be read. The rows already yielded
            stand.
    """
    with _open(url) as f:
        measured = _category(f["var"]["gene_name"])
        log_fc_layer = f["layers"]["log_fc"]
        adj_p_layer = f["layers"]["adj_p_value"]
        for label, row in rows.items():
            log_fc = log_fc_layer[row, :]
            adj_p = adj_p_layer[row, :]
            keep = np.where((adj_p <= fdr) & np.isfinite(log_fc))[0]
            keep = keep[np.argsort(-np.abs(log_fc[keep]))]
            yield label, [Effect(str(measured[j]), float(log_fc[j]), float(adj_p[j])) for j in keep]


def _open(url: str):
    """Open a .h5ad over https with range requests, or from disk when it is a path."""
    if url.startswith(("http://", "https://")):
        return h5py.File(fsspec.filesystem("https").open(url, "rb"), "r")
    return h5py.File(url, "r")


def responders(
    rows: list[int],
    url: str = DE_STATS_URL,
    fdr: float = FDR,
    progress: Path | None = None,
) -> dict[int, int]:
    """How many genes responded to each of several perturbations, by row index.

    This exists for the baseline (CLAUDE.md rule 10), which needs the count for hundreds of
    perturbations and not the full effect of any of them. It opens the file once and reads two
    contiguous slabs per row, so the cost is the rows asked for and not the 16.79 GB file.

    Args:
        rows: Row indices, as `perturbations` returns them.
        url: The .h5ad file, local path or https URL.
        fdr: Count a gene as responding at or below this adjusted p-value.
        progress: When given, the final path a caller will write to. Each row's count is written
            beside it and closed before the next row is asked, and a row already answered is not
            asked again. Without it, an interruption throws away every request already made -- which
            is exactly what happened on 2026-12-27, 15 minutes in.

    Returns:
        A mapping from row index to the number of genes at or below the threshold.

    Raises:
        OSError: If the file cannot be opened or read.
    """
    counts: dict[int, int] = {}
    if progress is not None:
        done, asked = resume_from(progress)
        counts = {int(r["row"]): int(r["responders"]) for r in done if int(r["row"]) in set(rows)}
        rows = [r for r in rows if str(r) not in answered_in(asked)]
    with _open(url) as f:
        log_fc_layer = f["layers"]["log_fc"]
        adj_p_layer = f["layers"]["adj_p_value"]
        for row in rows:
            try:
                log_fc = log_fc_layer[row, :]
                adj_p = adj_p_layer[row, :]
            except OSError:
                # One refused or timed-out range request. Recorded as failed, so a later run asks
                # again: a failure is not an answer, and reading it as one would turn a network
                # hiccup into "this perturbation changed nothing".
                if progress is not None:
                    note(progress, [], str(row), failed=True)
                raise
            counts[row] = int(np.count_nonzero((adj_p <= fdr) & np.isfinite(log_fc)))
            if progress is not None:
                note(progress, [{"row": row, "responders": counts[row]}], str(row), failed=False)
    return counts
