"""The CRISPRa reader, against tables this test writes. Never the network (rule 7).

The one thing worth being strict about here is the difference between "not tested" and "tested and
unchanged". This file covers 173 cytokine readouts and nothing else, so a reader that cannot tell
those two apart will eventually report a gene as unaffected when nobody ever looked at it.
"""

import sys
from pathlib import Path

import pytest

from tcell_sim.expression.activation import (
    Activation,
    activated,
    activation,
    fetch,
    readouts,
)
from tcell_sim.expression.activation import _table as table_text

ROWS = [
    Activation("TNFRSF1A", "IFNG", 1.148, 1.01e-34),
    Activation("TNFRSF1A", "LTB", -0.899, 1.39e-24),
    Activation("TNFRSF1A", "GZMB", 0.607, 3.17e-10),
    Activation("TNFRSF1A", "IL10", -0.169, 1.0),
    Activation("GATA3", "IFNG", -0.500, 1e-5),
]


@pytest.fixture
def de_table(tmp_path: Path) -> Path:
    path = tmp_path / "de.txt"
    path.write_text(table_text(ROWS), encoding="utf-8")
    return path


def test_only_the_significant_readouts_come_back(de_table):
    found = activation("TNFRSF1A", de_table)
    assert [r.readout for r in found] == ["IFNG", "LTB", "GZMB"]
    assert "IL10" not in [r.readout for r in found]


def test_the_strongest_change_comes_first(de_table):
    sizes = [abs(r.log_fc) for r in activation("TNFRSF1A", de_table)]
    assert sizes == sorted(sizes, reverse=True)


def test_a_change_downwards_is_ranked_by_its_size_not_its_sign(de_table):
    # LTB falls by 0.899 and outranks GZMB's rise of 0.607.
    assert [r.readout for r in activation("TNFRSF1A", de_table)][1] == "LTB"


def test_only_this_gene_s_rows_are_returned(de_table):
    assert {r.gene for r in activation("TNFRSF1A", de_table)} == {"TNFRSF1A"}


def test_a_gene_never_activated_raises(de_table):
    with pytest.raises(KeyError, match="PLEKHG6"):
        activation("PLEKHG6", de_table)


def test_the_threshold_is_obeyed(de_table):
    assert len(activation("TNFRSF1A", de_table, fdr=1e-20)) == 2
    assert len(activation("TNFRSF1A", de_table, fdr=1.0)) == 4


def test_the_readouts_are_everything_measured_not_just_the_significant(de_table):
    # IL10 is in here even though it changed nothing: it was tested, which is the point.
    assert readouts(de_table) == {"IFNG", "LTB", "GZMB", "IL10"}


def test_a_gene_outside_the_readouts_was_not_tested(de_table):
    # NFKB2 is a CRISPRi hit and is NOT a cytokine: this file never looked at it.
    assert "NFKB2" not in readouts(de_table)


def test_the_activated_genes_are_listed_separately(de_table):
    assert activated(de_table) == {"TNFRSF1A", "GATA3"}


def test_fetch_keeps_a_table_that_is_already_there(tmp_path):
    # No network: if fetch tried to reach Zenodo this test would hang or fail.
    cache = tmp_path / "de.txt"
    cache.write_text(table_text(ROWS), encoding="utf-8")
    assert fetch(cache) == cache


def test_fetch_does_not_trust_an_empty_file(tmp_path, monkeypatch):
    # A zero-byte cache is a failed earlier run, not a result.
    cache = tmp_path / "de.txt"
    cache.write_text("")
    calls = []

    class Refuse:
        def open(self, *args, **kwargs):
            calls.append(args)
            raise OSError("would have gone to the network")

    # sys.modules and not an import: `from tcell_sim.expression import activation` gives the
    # re-exported function, not the module it lives in.
    module = sys.modules["tcell_sim.expression.activation"]
    monkeypatch.setattr(module.fsspec, "filesystem", lambda _: Refuse())
    with pytest.raises(OSError):
        fetch(cache)
    assert calls, "an empty cache must be refetched, not returned"
