"""The other direction: what *activating* a gene did, from the CRISPRa Perturb-seq of 2022.

Where `measured.py` reads a knockdown (CRISPRi, Zhu and Dann et al. 2026), this reads an activation
(CRISPRa, Schmidt and Steinhart et al. 2022, PMID 35113687) in the same cell type. Two laboratories,
opposite perturbations, one gene: that is the comparison phase 1 is meant to close on.

**The 3.1 GB archive is never downloaded.** Zenodo answers HTTP range requests, so `zipfile` over an
`fsspec` file object reads the archive's central directory -- 148 members -- and pulls the one that
matters, 210 KB compressed. The same trick as `measured.py`, on a zip instead of an HDF5.

What comes out is already differential expression, computed by the authors: a pseudobulk comparison
of non-targeting guides against each gene's guides, in re-stimulated primary T cells. Their script
is in the same archive (`Perturb-seq/R/11_cytokine-pseudobulk-DE-re-stim.R`).

**The limit of this file, which matters more than its contents**: it covers only the 173 readouts of
GO:0005125, cytokine activity. It is not a transcriptome. A gene absent from it was not tested here,
not found unchanged.
"""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

import fsspec

#: The Zenodo archive of Schmidt and Steinhart et al. 2022. Record licence: CC-BY-4.0.
ZIP_URL = "https://zenodo.org/records/5784651/files/CRISPRa-Perturb-seq.zip?download=1"

#: The one member worth reading: 681,704 bytes uncompressed, 11,937 rows.
DE_MEMBER = "Perturb-seq/data/DE_NT-vs-sgRNA_cytokine-genes_re-stim.txt"


@dataclass(frozen=True)
class Activation:
    """One readout's response to activating one gene, as the authors' Seurat pseudobulk found it.

    Attributes:
        gene: The gene the CRISPRa guides activated.
        readout: The cytokine-activity gene that was measured.
        log_fc: Average log2 fold change against the non-targeting guides.
        adj_p_value: The adjusted p-value, Bonferroni over all genes as their script computes it.
    """

    gene: str
    readout: str
    log_fc: float
    adj_p_value: float


def fetch(cache: Path, url: str = ZIP_URL, member: str = DE_MEMBER) -> Path:
    """Pull the one DE table out of the remote archive, once, and keep it.

    Args:
        cache: Where to keep the extracted table. Returned unchanged if it is already there, so a
            second call costs nothing and no run depends on Zenodo being up.
        url: The archive. Must be served by something that answers range requests.
        member: The path inside the archive.

    Returns:
        The path the table now sits at.

    Raises:
        KeyError: If the archive does not hold that member.
        OSError: If the archive cannot be read.
    """
    if cache.is_file() and cache.stat().st_size > 0:
        return cache
    with fsspec.filesystem("https").open(url, "rb") as remote, zipfile.ZipFile(remote) as archive:
        data = archive.read(member)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(data)
    return cache


def activation(gene: str, path: Path, fdr: float = 0.05) -> list[Activation]:
    """What activating one gene did to the cytokine readouts that responded.

    Args:
        gene: The activated gene's symbol.
        path: The extracted DE table, as `fetch` returns it.
        fdr: Keep only readouts at or below this adjusted p-value. The default is 0.05 and not the
            0.10 of `measured.py` because this table's p-values are Bonferroni-corrected, which is
            a stricter correction already: the two thresholds are not comparable and must not be
            quietly made to look as if they were.

    Returns:
        The significant responses, strongest absolute fold change first.

    Raises:
        KeyError: If that gene was not activated in this experiment.
    """
    found = [row for row in _rows(path) if row.gene == gene]
    if not found:
        raise KeyError(f"{gene} was not activated in this experiment")
    kept = [row for row in found if row.adj_p_value <= fdr]
    return sorted(kept, key=lambda row: -abs(row.log_fc))


def readouts(path: Path) -> set[str]:
    """Every gene this experiment measured, significant or not.

    Args:
        path: The extracted DE table.

    Returns:
        The measured readouts. A gene outside this set was **not tested**, which is a different
        thing from tested and unchanged, and the whole reason this function exists separately.
    """
    return {row.readout for row in _rows(path)}


def activated(path: Path) -> set[str]:
    """Every gene this experiment activated.

    Args:
        path: The extracted DE table.

    Returns:
        The 69 genes whose guides were tested.
    """
    return {row.gene for row in _rows(path)}


def _rows(path: Path) -> list[Activation]:
    """Read the whole tab-separated table. It is 11,937 rows: small enough not to stream."""
    with path.open(encoding="utf-8", newline="") as handle:
        return [
            Activation(
                gene=row["crispr_gene"],
                readout=row["mRNA_gene"],
                log_fc=float(row["avg_log2FC"]),
                adj_p_value=float(row["p_val_adj"]),
            )
            for row in csv.DictReader(handle, delimiter="\t")
        ]


def _table(rows: list[Activation]) -> str:
    """The table as the archive spells it, for tests to write without a network."""
    sink = io.StringIO()
    writer = csv.writer(sink, delimiter="\t", lineterminator="\n")
    writer.writerow(["crispr_gene", "mRNA_gene", "p_val", "avg_log2FC", "pct.1", "pct.2", "p_val_adj"])
    for row in rows:
        writer.writerow([row.gene, row.readout, row.adj_p_value, row.log_fc, 0.5, 0.5, row.adj_p_value])
    return sink.getvalue()
