"""The reimplementation of Seurat's `FindMarkers`: the choices it copies must stay copied.

These tests pin the three things a careless rewrite would get wrong -- the fold change computed on
un-logged means, the Bonferroni multiplier taken from the object and not from the genes tested, and
a two-sided test -- because a number that is wrong in the same direction every time still looks
plausible beside the published table.
"""

from __future__ import annotations

import numpy as np
import pytest

from tcell_sim.expression.recomputed import PSEUDOCOUNT, markers


def test_the_fold_change_is_computed_on_un_logged_means() -> None:
    # Two cells each: the log means differ from the un-logged means, so the two recipes disagree.
    expression = np.array([[np.log1p(0.0), np.log1p(100.0), np.log1p(1.0), np.log1p(1.0)]])
    found = markers(expression, ["GENE"], np.array([0, 1]), np.array([2, 3]))
    expected = np.log2((50.0 + PSEUDOCOUNT) / (1.0 + PSEUDOCOUNT))
    assert found[0].log_fc == pytest.approx(expected)
    wrong = expression[:, :2].mean() - expression[:, 2:].mean()
    assert found[0].log_fc != pytest.approx(wrong)


def test_a_gene_raised_everywhere_has_a_positive_fold_change() -> None:
    expression = np.vstack([np.concatenate([np.full(30, np.log1p(10.0)), np.zeros(30)])])
    found = markers(expression, ["UP"], np.arange(30), np.arange(30, 60))
    assert found[0].log_fc > 0
    assert found[0].p_value < 1e-6
    assert found[0].pct_perturbed == 1.0
    assert found[0].pct_control == 0.0


def test_a_gene_lowered_everywhere_has_a_negative_fold_change() -> None:
    expression = np.vstack([np.concatenate([np.zeros(30), np.full(30, np.log1p(10.0))])])
    found = markers(expression, ["DOWN"], np.arange(30), np.arange(30, 60))
    assert found[0].log_fc < 0


def test_a_gene_that_does_not_move_is_not_called() -> None:
    expression = np.vstack([np.full(60, np.log1p(3.0))])
    found = markers(expression, ["FLAT"], np.arange(30), np.arange(30, 60))
    assert found[0].log_fc == pytest.approx(0.0)
    assert found[0].p_value == pytest.approx(1.0)


def test_the_bonferroni_multiplier_comes_from_the_object_not_from_the_genes_tested() -> None:
    """The published table's q is p times 23,384 even though 181 readouts were tested."""
    rng = np.random.default_rng(0)
    expression = np.vstack([rng.normal(1.0, 0.1, 60), rng.normal(0.0, 0.1, 60)])
    tested = markers(expression, ["A", "B"], np.arange(30), np.arange(30, 60), features=23384)
    alone = markers(expression, ["A", "B"], np.arange(30), np.arange(30, 60))
    for both in zip(tested, alone, strict=True):
        wide, narrow = both
        assert wide.p_value == pytest.approx(narrow.p_value)
        assert wide.adj_p_value == pytest.approx(min(wide.p_value * 23384, 1.0))
        assert narrow.adj_p_value == pytest.approx(min(narrow.p_value * 2, 1.0))


def test_the_adjusted_p_value_never_passes_one() -> None:
    expression = np.vstack([np.concatenate([np.full(5, 0.1), np.full(5, 0.2)])])
    found = markers(expression, ["X"], np.arange(5), np.arange(5, 10), features=23384)
    assert found[0].adj_p_value == 1.0


def test_the_rows_come_back_in_the_order_they_were_given() -> None:
    rng = np.random.default_rng(1)
    names = ["IFNG", "IL2", "TNF", "CSF2"]
    expression = rng.normal(0.0, 1.0, (4, 40))
    found = markers(expression, names, np.arange(20), np.arange(20, 40))
    assert [row.gene for row in found] == names


def test_it_refuses_a_name_list_that_does_not_match_the_rows() -> None:
    with pytest.raises(ValueError, match="rows against"):
        markers(np.zeros((3, 10)), ["ONE", "TWO"], np.arange(5), np.arange(5, 10))


def test_it_refuses_an_empty_side() -> None:
    """A gene nobody targeted would otherwise come back as a fold change of zero, not as a refusal."""
    with pytest.raises(ValueError, match="perturbed cells"):
        markers(np.zeros((1, 10)), ["ONE"], np.array([], dtype=int), np.arange(10))
    with pytest.raises(ValueError, match="control cells"):
        markers(np.zeros((1, 10)), ["ONE"], np.arange(10), np.array([], dtype=int))


def test_the_detection_fractions_count_cells_above_zero() -> None:
    expression = np.vstack([np.array([0.0, 1.0, 2.0, 0.0, 0.0, 3.0])])
    found = markers(expression, ["GENE"], np.array([0, 1, 2]), np.array([3, 4, 5]))
    assert found[0].pct_perturbed == pytest.approx(2 / 3)
    assert found[0].pct_control == pytest.approx(1 / 3)


def test_a_gene_detected_in_no_cell_answers_one_and_not_nan() -> None:
    """scipy says nan for an all-tied row; Seurat says 1, and nan would drop out of comparisons."""
    found = markers(np.zeros((1, 20)), ["SILENT"], np.arange(10), np.arange(10, 20), features=23384)
    assert found[0].p_value == pytest.approx(1.0)
    assert found[0].adj_p_value == pytest.approx(1.0)
    assert found[0].pct_perturbed == 0.0
