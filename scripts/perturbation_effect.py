#!/usr/bin/env python3
"""What one CRISPRi perturbation did to every measured gene, read without downloading the file.

The genome-scale Perturb-seq DE results (`GWCD4i.DE_stats.h5ad`, 16.79 GB) hold one row per
perturbation-and-condition and one column per measured gene, in six uncompressed float64 layers. Uncompressed
and unchunked is what makes this possible: one row is a contiguous slab of n_genes * 8 bytes, about 82 KB, so a
single HTTP range request fetches exactly the perturbation asked for and nothing else.

Measured 2026-12-27 on this machine: the whole answer for one gene costs about a minute and a few MB, against
16.79 GB and the disk to hold it. The same trick as `gene_in_library.py`, on a much larger file.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

import fsspec
import h5py
import numpy as np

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


def report(gene: str, effects: list[Effect], out=None) -> int:
    """Print the effects as a table, and say whether the perturbation itself worked.

    Args:
        gene: The perturbed gene, so its own knockdown can be named.
        effects: What `effect` returned.
        out: Where to write; stdout when left out. Bound here and not in the signature, because a default
            evaluated at import time keeps writing to the stdout of that moment and ignores redirection.

    Returns:
        0 if the perturbed gene was itself significantly knocked down, 1 otherwise: a perturbation that did not
        take hold is not a result, and the exit code says so without anyone having to read the table.
    """
    out = sys.stdout if out is None else out
    on_target = next((e for e in effects if e.gene == gene), None)
    print(f"  {'gene':<14} {'log2FC':>8}  {'FDR':>9}", file=out)
    for e in effects:
        mark = "  <- on target" if e is on_target else ""
        print(f"  {e.gene:<14} {e.log_fc:+8.3f}  {e.adj_p_value:9.2e}{mark}", file=out)
    print(f"\n{len(effects)} genes at or below the threshold", file=out)
    if on_target is None:
        print(f"NO on-target knockdown for {gene}: nothing here can be trusted as its effect", file=out)
        return 1
    print(f"on target: {gene} {on_target.log_fc:+.3f}, FDR {on_target.adj_p_value:.2e}", file=out)
    return 0


def _open(url: str):
    """Open a .h5ad over https with range requests, or from disk when it is a path."""
    if url.startswith(("http://", "https://")):
        return h5py.File(fsspec.filesystem("https").open(url, "rb"), "r")
    return h5py.File(url, "r")


def main(argv: list[str] | None = None) -> int:
    """Command line: the effect of one perturbation in one condition."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gene", required=True, help="the perturbed gene's symbol")
    parser.add_argument("--condition", default="Rest", help="Rest, Stim8hr or Stim48hr (default: Rest)")
    parser.add_argument("--url", default=DE_STATS_URL, help="the .h5ad file, local or https")
    parser.add_argument("--fdr", type=float, default=FDR, help=f"adjusted p-value threshold (default {FDR})")
    args = parser.parse_args(argv)
    try:
        found = effect(args.gene, args.condition, url=args.url, fdr=args.fdr)
    except KeyError as missing:
        print(missing.args[0], file=sys.stderr)
        return 2
    return report(args.gene, found)


if __name__ == "__main__":
    raise SystemExit(main())
