"""The perturbation reader, against .h5ad files this test builds. Never the network (rule 7).

The fixture builder lives in `tests/conftest.py`, because the command-line tests need the same one.
"""

import numpy as np
import pytest

from tcell_sim.expression import effect, perturbations, responders


def test_every_perturbation_is_found_with_its_row(de_stats):
    index = perturbations(de_stats())
    assert index[("TNFRSF1A", "Rest")] == 0
    assert index[("GATA3", "Rest")] == 2
    assert len(index) == 3


def test_only_genes_under_the_threshold_come_back(de_stats):
    found = effect("TNFRSF1A", "Rest", url=de_stats())
    assert [e.gene for e in found] == ["TNFRSF1A", "TNFAIP3", "BIRC3"]
    assert "QUIET" not in [e.gene for e in found]


def test_the_strongest_change_comes_first(de_stats):
    found = effect("TNFRSF1A", "Rest", url=de_stats())
    sizes = [abs(e.log_fc) for e in found]
    assert sizes == sorted(sizes, reverse=True)


def test_a_strong_change_upwards_outranks_a_weak_one_downwards(de_stats):
    # Ordering is by absolute size: a gene that doubles matters as much as one that halves.
    log_fc = np.zeros((3, 4))
    log_fc[0] = [-0.2, +3.0, -0.5, 0.0]
    adj_p = np.ones((3, 4))
    adj_p[0] = [0.01, 0.01, 0.01, 0.9]
    path = de_stats(log_fc=log_fc, adj_p=adj_p)
    assert [e.gene for e in effect("TNFRSF1A", "Rest", url=path)][0] == "TNFAIP3"


def test_the_perturbed_gene_is_kept_in_its_own_result(de_stats):
    # Its knockdown is the evidence the guide worked; dropping it would hide a failed perturbation.
    found = effect("TNFRSF1A", "Rest", url=de_stats())
    assert any(e.gene == "TNFRSF1A" for e in found)


def test_a_gene_that_was_never_perturbed_raises(de_stats):
    with pytest.raises(KeyError, match="PLEKHG6"):
        effect("PLEKHG6", "Rest", url=de_stats())


def test_the_wrong_condition_raises_too(de_stats):
    with pytest.raises(KeyError, match="Stim48hr"):
        effect("TNFRSF1A", "Stim48hr", url=de_stats())


def test_the_threshold_is_obeyed(de_stats):
    path = de_stats()
    assert len(effect("TNFRSF1A", "Rest", url=path, fdr=1e-20)) == 1
    assert len(effect("TNFRSF1A", "Rest", url=path, fdr=1.0)) == 4


def test_responders_counts_without_returning_the_genes(de_stats):
    # The baseline needs hundreds of these counts and none of the gene names.
    path = de_stats()
    assert responders([0, 2], url=path) == {0: 3, 2: 0}


def test_responders_obeys_the_same_threshold(de_stats):
    path = de_stats()
    assert responders([0], url=path, fdr=1e-20) == {0: 1}
    assert responders([0], url=path, fdr=1.0) == {0: 4}


def test_responders_asked_for_nothing_returns_nothing(de_stats):
    assert responders([], url=de_stats()) == {}


def test_responders_writes_each_count_before_asking_the_next(de_stats, tmp_path):
    # The failure this guards against: 15 minutes of requests lost to one timeout.
    from tcell_sim.resuming import resume_from

    out = tmp_path / "counts.csv"
    responders([0, 2], url=de_stats(), progress=out)
    rows, asked = resume_from(out)
    # responders() records as it goes and does not clear up: only a finished read drops the
    # partial files, and that is standing()'s call to make, not this function's.
    assert asked == {"0": True, "2": True}
    assert [r["responders"] for r in rows] == ["3", "0"]


def test_responders_skips_a_row_already_counted(de_stats, tmp_path):
    from tcell_sim.resuming import note

    out = tmp_path / "counts.csv"
    note(out, [{"row": 0, "responders": 999}], "0", failed=False)
    # 999 is impossible for this file, so if it comes back the row was read from disk, not the wire.
    assert responders([0, 2], url=de_stats(), progress=out)[0] == 999


def test_responders_asks_a_failed_row_again(de_stats, tmp_path):
    from tcell_sim.resuming import note

    out = tmp_path / "counts.csv"
    note(out, [], "0", failed=True)
    assert responders([0], url=de_stats(), progress=out)[0] == 3


def test_at_rows_yields_each_row_before_reading_the_next(de_stats):
    """A generator and not a dict: one refused read must not throw away the rows already read."""
    from tcell_sim.expression.measured import at_rows, perturbations

    url = de_stats()
    index = perturbations(url)
    wanted = {f"{gene}/{condition}": row for (gene, condition), row in list(index.items())[:2]}
    stream = at_rows(wanted, url=url, fdr=1.1)
    seen = [label for label, _ in (next(stream), next(stream))]
    assert seen == list(wanted)
    with pytest.raises(StopIteration):
        next(stream)


def test_at_rows_gives_the_same_numbers_as_effect(de_stats):
    """The cheap path and the expensive one must not disagree, or there would be two truths."""
    from tcell_sim.expression.measured import at_rows, effect, perturbations

    url = de_stats()
    index = perturbations(url)
    (gene, condition), row = next(iter(index.items()))
    one = dict(at_rows({gene: row}, url=url, fdr=1.1))[gene]
    other = effect(gene, condition, url=url, fdr=1.1)
    assert [(e.gene, e.log_fc, e.adj_p_value) for e in one] == [(e.gene, e.log_fc, e.adj_p_value) for e in other]
