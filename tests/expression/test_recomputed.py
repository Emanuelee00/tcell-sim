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


# --- reading the object -------------------------------------------------------------------------


@pytest.fixture
def seurat(tmp_path):
    """A small .h5Seurat laid out the way SeuratDisk writes one: CSC by cell, R's 1-based factors."""
    import h5py
    from scipy import sparse

    # Three genes, six cells. Cells 0-2 carry GENEX's guides, 3-5 the non-targeting ones.
    dense = np.array(
        [
            [1.0, 2.0, 3.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 1.0, 1.0, 1.0],
            [5.0, 5.0, 5.0, 5.0, 5.0, 5.0],
        ]
    )
    matrix = sparse.csc_matrix(dense)
    path = tmp_path / "small.h5Seurat"
    with h5py.File(path, "w") as handle:
        data = handle.create_group("assays/SCT/data")
        data.attrs["dims"] = np.array(dense.shape, dtype=np.int32)
        data.create_dataset("data", data=matrix.data.astype(np.float64))
        data.create_dataset("indices", data=matrix.indices.astype(np.int32))
        data.create_dataset("indptr", data=matrix.indptr.astype(np.int32))
        handle.create_dataset("assays/SCT/features", data=np.array([b"AAA", b"BBB", b"CCC"], dtype="S3"))
        column = handle.create_group("meta.data/gene")
        column.create_dataset("levels", data=np.array([b"GENEX", b"NO-TARGET"], dtype="S9"))
        column.create_dataset("values", data=np.array([1, 1, 1, 2, 2, 2], dtype=np.int32))
    return path, dense


def test_features_reads_the_names_in_row_order(seurat) -> None:
    path, _ = seurat
    from tcell_sim.expression.recomputed import features

    assert features(path) == ["AAA", "BBB", "CCC"]


def test_cohorts_reads_r_factors_as_one_based(seurat) -> None:
    """Zero-based codes would put the control cells where the perturbed ones are, silently."""
    path, _ = seurat
    from tcell_sim.expression.recomputed import cohorts

    perturbed, control = cohorts(path, "GENEX")
    assert list(perturbed) == [0, 1, 2]
    assert list(control) == [3, 4, 5]


def test_cohorts_refuses_a_gene_nobody_targeted(seurat) -> None:
    path, _ = seurat
    from tcell_sim.expression.recomputed import cohorts

    with pytest.raises(KeyError, match="targeted ABSENT"):
        cohorts(path, "ABSENT")


def test_expression_rebuilds_the_dense_block_from_the_sparse_columns(seurat) -> None:
    path, dense = seurat
    from tcell_sim.expression.recomputed import expression

    block = expression(path, np.array([0, 2, 4]))
    assert np.array_equal(block, dense[:, [0, 2, 4]])


def test_expression_refuses_an_empty_request(seurat) -> None:
    path, _ = seurat
    from tcell_sim.expression.recomputed import expression

    with pytest.raises(ValueError, match="no cells"):
        expression(path, np.array([], dtype=int))


def test_expression_refuses_a_cell_the_matrix_does_not_hold(seurat) -> None:
    path, _ = seurat
    from tcell_sim.expression.recomputed import expression

    with pytest.raises(ValueError, match="outside"):
        expression(path, np.array([0, 99]))


def test_the_whole_round_trip_finds_the_gene_that_moved(seurat) -> None:
    path, _ = seurat
    from tcell_sim.expression.recomputed import cohorts, expression, features

    names = features(path)
    perturbed, control = cohorts(path, "GENEX")
    columns = np.sort(np.concatenate([perturbed, control]))
    block = expression(path, columns)
    seat = {cell: position for position, cell in enumerate(columns)}
    found = markers(
        block,
        names,
        np.array([seat[c] for c in perturbed]),
        np.array([seat[c] for c in control]),
        features=len(names),
    )
    by_name = {row.gene: row for row in found}
    assert by_name["AAA"].log_fc > 0
    assert by_name["BBB"].log_fc < 0
    assert by_name["CCC"].log_fc == pytest.approx(0.0)


def test_cohorts_refuses_a_level_whose_cells_all_got_filtered_out(tmp_path) -> None:
    """Four of the real object's 74 levels have no cell left; an empty cohort must not read as zero
    effect."""
    import h5py
    from scipy import sparse

    from tcell_sim.expression.recomputed import cohorts

    dense = np.array([[1.0, 2.0, 0.0]])
    matrix = sparse.csc_matrix(dense)
    path = tmp_path / "empty.h5Seurat"
    with h5py.File(path, "w") as handle:
        data = handle.create_group("assays/SCT/data")
        data.attrs["dims"] = np.array(dense.shape, dtype=np.int32)
        data.create_dataset("data", data=matrix.data.astype(np.float64))
        data.create_dataset("indices", data=matrix.indices.astype(np.int32))
        data.create_dataset("indptr", data=matrix.indptr.astype(np.int32))
        handle.create_dataset("assays/SCT/features", data=np.array([b"AAA"], dtype="S3"))
        column = handle.create_group("meta.data/gene")
        column.create_dataset("levels", data=np.array([b"GONE", b"NO-TARGET"], dtype="S9"))
        column.create_dataset("values", data=np.array([2, 2, 2], dtype=np.int32))
    with pytest.raises(KeyError, match="no cell carrying its guides survived"):
        cohorts(path, "GONE")
