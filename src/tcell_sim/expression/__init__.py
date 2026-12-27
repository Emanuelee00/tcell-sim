"""Gene perturbed in, expression change out, read from measured data and never predicted.

This is phase 1. It answers one question -- what happens to a T cell's transcriptome when one gene
is knocked down -- and it answers it from the genome-scale CRISPRi Perturb-seq of Zhu, Dann et al.
(Cell 189:6988-7012, 2026), read over HTTP range requests rather than downloaded.

Three modules, three jobs:

- `measured` reads the CRISPRi knockdowns: which perturbations exist, what one of them did, and how
  many genes responded to several of them.
- `activation` reads the other direction, the CRISPRa of Schmidt and Steinhart et al. 2022, out of a
  3.1 GB Zenodo archive that is never downloaded. It covers 69 activated genes against 173 cytokine
  readouts and **is not a transcriptome**: a gene absent from it was not tested, not found unchanged.
- `archive` pulls one large member out of that same Zenodo archive a chunk at a time, resuming,
  for the two matrices that are too big to hold in memory.
- `recomputed` redoes the CRISPRa differential expression here, the way the authors' script did
  it, but on every gene instead of the 173 their `features =` argument kept.
- `baseline` places one perturbation among the others (CLAUDE.md rule 10), because "47 genes
  responded" is a number only once you know what the usual perturbation does.

What this package must never be read as saying is which gene a variant regulates: that belongs to
eQTL and fine-mapping (CLAUDE.md rule 15). It says what a gene does once something perturbs it.
"""

from tcell_sim.expression.activation import Activation, activated, activation, fetch, readouts
from tcell_sim.expression.archive import Member, download, locate
from tcell_sim.expression.baseline import Standing, standing
from tcell_sim.expression.measured import (
    DE_STATS_URL,
    FDR,
    Effect,
    at_rows,
    effect,
    perturbations,
    responders,
)
from tcell_sim.expression.recomputed import Marker, markers

__all__ = [
    "DE_STATS_URL",
    "FDR",
    "Activation",
    "Effect",
    "Marker",
    "Member",
    "Standing",
    "activated",
    "activation",
    "at_rows",
    "download",
    "effect",
    "fetch",
    "locate",
    "markers",
    "perturbations",
    "readouts",
    "responders",
    "standing",
]
