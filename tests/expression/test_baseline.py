"""The baseline: where one perturbation sits among the others. Never the network (rule 7).

The point of these tests is that the comparison is honest -- the right condition, the gene itself
left out of its own baseline, and a seed that makes a reported percentile repeat.
"""

import io

import numpy as np
import pytest

from tcell_sim.expression import standing
from tcell_sim.expression.baseline import _median, report, sample_rows


def _index(pairs):
    return {pair: i for i, pair in enumerate(pairs)}


def test_the_sample_stays_inside_one_condition():
    # Responders depend on the condition as much as on the gene: mixing them compares nothing.
    index = _index([("A", "Rest"), ("B", "Stim8hr"), ("C", "Rest"), ("D", "Stim8hr")])
    assert sorted(sample_rows(index, "Rest", 10, seed=0)) == [0, 2]


def test_the_same_seed_draws_the_same_rows():
    index = _index([(chr(65 + i), "Rest") for i in range(50)])
    assert sample_rows(index, "Rest", 10, seed=7) == sample_rows(index, "Rest", 10, seed=7)


def test_a_different_seed_draws_differently():
    index = _index([(chr(65 + i), "Rest") for i in range(50)])
    assert sample_rows(index, "Rest", 10, seed=7) != sample_rows(index, "Rest", 10, seed=8)


def test_asking_for_more_rows_than_exist_returns_them_all():
    index = _index([("A", "Rest"), ("B", "Rest")])
    assert sample_rows(index, "Rest", 999, seed=0) == [0, 1]


def test_a_condition_nothing_was_tested_in_is_an_error():
    with pytest.raises(ValueError, match="Stim48hr"):
        sample_rows(_index([("A", "Rest")]), "Stim48hr", 5, seed=0)


def test_the_rows_come_back_sorted():
    # Sorted is also the order that reads them fastest: the file is one long row-major slab.
    index = _index([(chr(65 + i), "Rest") for i in range(50)])
    rows = sample_rows(index, "Rest", 20, seed=3)
    assert rows == sorted(rows)


def _spread(de_stats, mine: int, others: list[int], measured: int = 10):
    """A file where the first row has `mine` responders and the rest have what `others` says."""
    names = [f"G{i}" for i in range(measured)]
    rows = [("TARGET", "Rest")] + [(f"OTHER{i}", "Rest") for i in range(len(others))]
    log_fc = np.full((len(rows), measured), 1.0)
    adj_p = np.ones((len(rows), measured))
    for row, count in enumerate([mine, *others]):
        adj_p[row, :count] = 0.01
    return de_stats(rows=rows, measured=names, log_fc=log_fc, adj_p=adj_p)


def test_a_gene_above_everything_else_is_at_the_top(de_stats):
    path = _spread(de_stats, mine=9, others=[1, 1, 1, 1])
    where = standing("TARGET", "Rest", url=path, size=10)
    assert where.responders == 9
    assert where.percentile == 100.0
    assert where.sample_size == 4


def test_a_gene_below_everything_else_is_at_the_bottom(de_stats):
    path = _spread(de_stats, mine=1, others=[5, 6, 7, 8])
    where = standing("TARGET", "Rest", url=path, size=10)
    assert where.percentile == 0.0


def test_the_gene_is_not_part_of_its_own_baseline(de_stats):
    # Four other rows exist, so the sample is four, never five.
    path = _spread(de_stats, mine=9, others=[1, 1, 1, 1])
    assert standing("TARGET", "Rest", url=path, size=99).sample_size == 4


def test_the_median_of_the_sample_is_reported(de_stats):
    path = _spread(de_stats, mine=9, others=[2, 4, 6, 8])
    assert standing("TARGET", "Rest", url=path, size=10).sample_median == 5.0


def test_a_gene_not_in_the_file_raises(de_stats):
    with pytest.raises(KeyError, match="MISSING"):
        standing("MISSING", "Rest", url=_spread(de_stats, mine=1, others=[1, 1]))


def test_the_seed_travels_with_the_result(de_stats):
    path = _spread(de_stats, mine=5, others=[1, 1, 1])
    assert standing("TARGET", "Rest", url=path, size=2, seed=42).seed == 42


def test_report_fails_a_gene_that_does_not_beat_the_median(de_stats):
    out = io.StringIO()
    path = _spread(de_stats, mine=2, others=[4, 5, 6, 7])
    assert report(standing("TARGET", "Rest", url=path, size=10), out=out) == 1
    assert "NOT above the median" in out.getvalue()


def test_report_passes_a_gene_that_stands_out(de_stats):
    out = io.StringIO()
    path = _spread(de_stats, mine=9, others=[1, 1, 1, 1])
    assert report(standing("TARGET", "Rest", url=path, size=10), out=out) == 0
    assert "above the median" in out.getvalue()


def test_a_gene_exactly_at_the_median_does_not_pass(de_stats):
    # Equal to the usual perturbation is not standing out, and the boundary has to fall somewhere.
    out = io.StringIO()
    path = _spread(de_stats, mine=4, others=[2, 4, 4, 6])
    assert report(standing("TARGET", "Rest", url=path, size=10), out=out) == 1


def test_median_of_an_even_count_is_the_middle_pair():
    assert _median([1, 2, 3, 4]) == 2.5


def test_median_of_an_odd_count_is_the_middle_value():
    assert _median([1, 2, 30]) == 2.0


def test_median_of_nothing_is_an_error():
    with pytest.raises(ValueError):
        _median([])


def test_a_finished_standing_leaves_no_partial_files(de_stats, tmp_path):
    # Only a finished read wears the final name; nothing downstream should have to ask.
    from tcell_sim.resuming import partial_of

    out = tmp_path / "baseline.csv"
    path = _spread(de_stats, mine=9, others=[1, 1, 1, 1])
    standing("TARGET", "Rest", url=path, size=10, progress=out)
    assert not any(p.exists() for p in partial_of(out))


def test_standing_resumes_from_what_a_killed_run_left(de_stats, tmp_path):
    from tcell_sim.resuming import note

    out = tmp_path / "baseline.csv"
    path = _spread(de_stats, mine=9, others=[1, 1, 1, 1])
    # Row 1 is recorded as having 500 responders, which this file cannot produce. Without the
    # resume the four others all have 1 and TARGET's 9 beats every one of them; with it, one of
    # them beats TARGET, so the percentile drops. The median does not move, because one outlier
    # out of four cannot move a median -- which is why the percentile is what this asserts.
    note(out, [{"row": 1, "responders": 500}], "1", failed=False)
    assert standing("TARGET", "Rest", url=path, size=10, progress=out).percentile == 75.0
