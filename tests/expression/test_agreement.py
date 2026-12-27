"""Agreement between two opposite perturbations means anti-correlation, and the sign must not slip."""

from __future__ import annotations

import math

import numpy as np
import pytest

from tcell_sim.expression.agreement import compare


def _pair(log_fc: float, q: float) -> tuple[float, float]:
    return (log_fc, q)


def test_two_opposite_perturbations_that_agree_come_out_anti_correlated() -> None:
    names = [f"G{i}" for i in range(20)]
    rng = np.random.default_rng(0)
    down_values = rng.normal(0.0, 1.0, 20)
    knockdown = {name: _pair(value, 0.01) for name, value in zip(names, down_values, strict=True)}
    activation = {name: _pair(-value, 0.01) for name, value in zip(names, down_values, strict=True)}
    found = compare("TNFRSF1A", "Stim8hr", knockdown, activation)
    assert found.pearson == pytest.approx(-1.0)
    assert found.spearman == pytest.approx(-1.0)
    assert found.called_both == 20
    assert found.opposite == 20
    assert found.opposite_p < 1e-5


def test_two_perturbations_that_move_the_same_way_come_out_positive() -> None:
    """The finding this would be is that something is wrong, not that the two confirm each other."""
    names = [f"G{i}" for i in range(20)]
    rng = np.random.default_rng(1)
    values = rng.normal(0.0, 1.0, 20)
    same = {name: _pair(value, 0.01) for name, value in zip(names, values, strict=True)}
    found = compare("TNFRSF1A", "Stim8hr", same, dict(same))
    assert found.pearson == pytest.approx(1.0)
    assert found.opposite == 0
    assert found.opposite_p == pytest.approx(1.0)


def test_only_genes_both_experiments_measured_are_counted() -> None:
    knockdown = {
        "A": _pair(1.0, 0.01),
        "B": _pair(-1.0, 0.01),
        "C": _pair(2.0, 0.01),
        "D": _pair(0.5, 0.01),
    }
    activation = {
        "B": _pair(1.0, 0.01),
        "C": _pair(-2.0, 0.01),
        "D": _pair(-0.5, 0.01),
        "E": _pair(5.0, 0.01),
    }
    found = compare("X", "Rest", knockdown, activation)
    assert found.shared == 3


def test_a_gene_with_no_usable_estimate_is_dropped() -> None:
    """An FDR of nan with a log2FC of nan is not a measurement, and reading it as one was the error
    that produced a wrong recommendation on 27/12 at 04:00."""
    knockdown = {
        "A": _pair(1.0, 0.01),
        "B": _pair(-1.0, 0.01),
        "C": _pair(2.0, 0.01),
        "D": _pair(float("nan"), float("nan")),
    }
    activation = {name: _pair(-value[0], 0.01) for name, value in knockdown.items()}
    found = compare("X", "Rest", knockdown, activation)
    assert found.shared == 3


def test_the_two_thresholds_are_applied_separately() -> None:
    # q = 0.08 passes the CRISPRi's 0.10 and fails the CRISPRa's 0.05.
    knockdown = {name: _pair(float(i + 1), 0.08) for i, name in enumerate("ABCD")}
    activation = {name: _pair(-float(i + 1), 0.08) for i, name in enumerate("ABCD")}
    found = compare("X", "Rest", knockdown, activation)
    assert found.called_knockdown == 4
    assert found.called_activation == 0
    assert found.called_both == 0
    assert math.isnan(found.opposite_p)


def test_with_nothing_called_by_both_the_coin_toss_is_not_a_number() -> None:
    """A p-value of 1 would read as 'tested and found nothing'; nan says 'there was no test'."""
    knockdown = {name: _pair(float(i + 1), 0.5) for i, name in enumerate("ABCD")}
    activation = {name: _pair(-float(i + 1), 0.5) for i, name in enumerate("ABCD")}
    found = compare("X", "Rest", knockdown, activation)
    assert found.called_both == 0
    assert math.isnan(found.opposite_p)


def test_the_coin_toss_is_one_sided_towards_disagreement() -> None:
    # Eight of nine opposite: unlikely under a coin toss in the direction being claimed.
    names = [f"G{i}" for i in range(9)]
    knockdown = {name: _pair(float(i + 1), 0.01) for i, name in enumerate(names)}
    activation = {name: _pair(-float(i + 1), 0.01) for i, name in enumerate(names)}
    activation[names[0]] = _pair(1.0, 0.01)
    found = compare("X", "Rest", knockdown, activation)
    assert found.opposite == 8
    assert found.opposite_p == pytest.approx(0.01953125)


def test_too_few_shared_genes_is_a_refusal_and_not_a_correlation() -> None:
    with pytest.raises(ValueError, match="too few to correlate"):
        compare("X", "Rest", {"A": _pair(1.0, 0.01)}, {"A": _pair(-1.0, 0.01)})


def test_what_was_compared_is_carried_with_the_numbers() -> None:
    names = [f"G{i}" for i in range(10)]
    rng = np.random.default_rng(2)
    values = rng.normal(0.0, 1.0, 10)
    knockdown = {name: _pair(value, 0.01) for name, value in zip(names, values, strict=True)}
    activation = {name: _pair(-value, 0.01) for name, value in zip(names, values, strict=True)}
    found = compare("TNFRSF1A", "Stim48hr", knockdown, activation)
    assert found.gene == "TNFRSF1A"
    assert found.condition == "Stim48hr"


# --- rule 10: placing one gene's agreement among the others --------------------------------------


def _stub(gene: str, pearson: float):
    from tcell_sim.expression.agreement import Agreement

    return Agreement(
        gene=gene,
        condition="Rest",
        shared=3104,
        pearson=pearson,
        spearman=pearson,
        called_knockdown=0,
        called_activation=0,
        called_both=0,
        opposite=0,
        opposite_p=float("nan"),
    )


def test_placing_counts_the_genes_this_one_is_more_negative_than() -> None:
    from tcell_sim.expression.agreement import placing

    found = {"A": _stub("A", -0.5), "B": _stub("B", 0.0), "C": _stub("C", 0.1), "D": _stub("D", 0.2)}
    place = placing("A", "Rest", found)
    assert place.percentile == 100.0
    assert place.sample_size == 3
    assert place.sample_median == pytest.approx(0.1)


def test_a_gene_in_the_middle_is_not_at_the_edge() -> None:
    from tcell_sim.expression.agreement import placing

    found = {name: _stub(name, value) for name, value in zip("ABCDE", [-0.4, -0.2, 0.0, 0.2, 0.4], strict=True)}
    place = placing("C", "Rest", found)
    assert place.percentile == pytest.approx(50.0)
    assert place.pearson == pytest.approx(0.0)


def test_placing_refuses_a_gene_it_has_no_others_to_compare_with() -> None:
    from tcell_sim.expression.agreement import placing

    with pytest.raises(ValueError, match="nothing to place"):
        placing("A", "Rest", {"A": _stub("A", -0.5)})


def test_placing_refuses_a_gene_it_was_not_given() -> None:
    from tcell_sim.expression.agreement import placing

    with pytest.raises(KeyError):
        placing("Z", "Rest", {"A": _stub("A", -0.5), "B": _stub("B", 0.1)})
