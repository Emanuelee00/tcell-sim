"""Do two opposite perturbations of the same gene disagree in the way they should?

This is the question phase 1 closes on. One laboratory knocked TNFRSF1A down in primary CD4+ T cells
(CRISPRi, `measured.py`); another raised it in primary T cells (CRISPRa, `recomputed.py`). If both
measured a real effect of the same gene, a gene that goes up when TNFRSF1A is raised should go down
when it is silenced. **Agreement here means anti-correlation**, and a positive correlation would be
the finding that something is wrong.

Three numbers, because any one of them alone can mislead:

- the correlation across every gene both experiments measured, which says whether the two agree at
  all and cannot be chosen after the fact;
- how many genes each called significant and how many both did, which says whether there was any
  power to agree with;
- among the genes both called, how often the signs are opposite, with the probability of seeing at
  least that many under a coin toss -- because 7 out of 9 is a different claim from 700 out of 900.

**What this module cannot do** is make the two thresholds comparable. The CRISPRi q-values are
Benjamini-Hochberg over 10,282 genes; the CRISPRa q-values are Bonferroni over 23,384. They are
reported as each laboratory computed them and never pooled.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import binomtest, pearsonr, spearmanr


@dataclass(frozen=True)
class Agreement:
    """What two opposite perturbations of one gene say about each other.

    Attributes:
        gene: The perturbed gene.
        condition: The CRISPRi culture condition compared against the CRISPRa.
        shared: How many genes both experiments measured.
        pearson: Correlation of the two log2 fold changes over `shared`. Negative is agreement.
        spearman: The same, on ranks, so one loud gene cannot carry it.
        called_knockdown: How many genes the knockdown called significant, among `shared`.
        called_activation: How many the activation called, among `shared`.
        called_both: How many both called.
        opposite: Of `called_both`, how many have opposite signs.
        opposite_p: The probability of at least `opposite` of `called_both` being opposite under a
            coin toss. Meaningless when `called_both` is small, which is why both are reported.
    """

    gene: str
    condition: str
    shared: int
    pearson: float
    spearman: float
    called_knockdown: int
    called_activation: int
    called_both: int
    opposite: int
    opposite_p: float


def compare(
    gene: str,
    condition: str,
    knockdown: dict[str, tuple[float, float]],
    activation: dict[str, tuple[float, float]],
    knockdown_fdr: float = 0.10,
    activation_fdr: float = 0.05,
) -> Agreement:
    """Measure the agreement between a knockdown and an activation of the same gene.

    Args:
        gene: The perturbed gene, for the record.
        condition: The CRISPRi condition, for the record.
        knockdown: Gene to (log2 fold change, adjusted p-value), from the CRISPRi.
        activation: The same, from the CRISPRa.
        knockdown_fdr: The threshold the CRISPRi's own q-values are read against.
        activation_fdr: The threshold the CRISPRa's own q-values are read against. Different from
            the first on purpose: the two corrections are not the same correction.

    Returns:
        The three numbers, with what they were computed on.

    Raises:
        ValueError: If fewer than three genes are measured by both, which is too few to correlate.
    """
    shared = sorted(set(knockdown) & set(activation))
    shared = [name for name in shared if np.isfinite(knockdown[name][0]) and np.isfinite(activation[name][0])]
    if len(shared) < 3:
        raise ValueError(f"{len(shared)} genes measured by both: too few to correlate")
    down = np.array([knockdown[name][0] for name in shared])
    up = np.array([activation[name][0] for name in shared])
    called_down = np.array([knockdown[name][1] <= knockdown_fdr for name in shared])
    called_up = np.array([activation[name][1] <= activation_fdr for name in shared])
    both = called_down & called_up
    opposite = int(np.count_nonzero(np.sign(down[both]) != np.sign(up[both])))
    return Agreement(
        gene=gene,
        condition=condition,
        shared=len(shared),
        pearson=float(pearsonr(down, up).statistic),
        spearman=float(spearmanr(down, up).statistic),
        called_knockdown=int(np.count_nonzero(called_down)),
        called_activation=int(np.count_nonzero(called_up)),
        called_both=int(np.count_nonzero(both)),
        opposite=opposite,
        opposite_p=_coin(opposite, int(np.count_nonzero(both))),
    )


def _coin(opposite: int, total: int) -> float:
    """The chance of at least `opposite` opposite signs out of `total` under a coin toss.

    One-sided, because the claim being tested is directional: two opposite perturbations should
    disagree more often than chance, not merely differ from chance.
    """
    if total == 0:
        return float("nan")
    return float(binomtest(opposite, total, 0.5, alternative="greater").pvalue)


@dataclass(frozen=True)
class Placing:
    """Where one gene's agreement sits among the agreements of every other gene tested the same way.

    Rule 10 again, and for the same reason it applied to the responder count: "the two directions are
    anti-correlated at -0.31" is a number only once you know what a gene picked at random gives. If
    most genes in the same two experiments come out around -0.3, the finding is about the experiments
    and not about this gene.

    Attributes:
        gene: The gene being placed.
        condition: The CRISPRi condition the placing was computed in.
        pearson: That gene's correlation.
        percentile: What share of the others this gene is more negative than, as a percentage.
        sample_size: How many other genes it was placed against.
        sample_median: Their median correlation.
    """

    gene: str
    condition: str
    pearson: float
    percentile: float
    sample_size: int
    sample_median: float


def placing(gene: str, condition: str, found: dict[str, Agreement]) -> Placing:
    """Place one gene's correlation among the others measured in the same two experiments.

    Args:
        gene: The gene to place.
        condition: For the record; `found` is expected to be one condition's results.
        found: Every gene's `Agreement`, including `gene`'s.

    Returns:
        Where that gene sits. More negative is stronger agreement, so the percentile counts the
        others this gene is *below*.

    Raises:
        KeyError: If `gene` is not in `found`.
        ValueError: If there is no other gene to place it against.
    """
    mine = found[gene].pearson
    others = [one.pearson for name, one in found.items() if name != gene]
    if not others:
        raise ValueError(f"nothing to place {gene} against")
    below = sum(1 for value in others if mine < value)
    return Placing(
        gene=gene,
        condition=condition,
        pearson=mine,
        percentile=100.0 * below / len(others),
        sample_size=len(others),
        sample_median=float(np.median(others)),
    )
