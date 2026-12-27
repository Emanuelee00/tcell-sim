"""Gene perturbed in, expression change out, read from measured data and never predicted.

This is phase 1. It answers one question -- what happens to a T cell's transcriptome when one gene
is knocked down -- and it answers it from the genome-scale CRISPRi Perturb-seq of Zhu, Dann et al.
(Cell 189:6988-7012, 2026), read over HTTP range requests rather than downloaded.

Two modules, two jobs:

- `measured` reads the file: which perturbations exist, what one of them did, and how many genes
  responded to several of them.
- `baseline` places one perturbation among the others (CLAUDE.md rule 10), because "47 genes
  responded" is a number only once you know what the usual perturbation does.

What this package must never be read as saying is which gene a variant regulates: that belongs to
eQTL and fine-mapping (CLAUDE.md rule 15). It says what a gene does once something perturbs it.
"""

from tcell_sim.expression.baseline import Standing, standing
from tcell_sim.expression.measured import DE_STATS_URL, FDR, Effect, effect, perturbations, responders

__all__ = [
    "DE_STATS_URL",
    "FDR",
    "Effect",
    "Standing",
    "effect",
    "perturbations",
    "responders",
    "standing",
]
