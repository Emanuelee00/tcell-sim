"""The Parquet result: the one file another project reads, so its shape is a contract.

These tests are deliberately strict about things that look pedantic. A column renamed, a provenance
label invented, a source lost -- each of those is silent at write time and only shows up in another
repository, weeks later, as a number nobody can trace.
"""

import pytest

from tcell_sim.expression import Effect
from tcell_sim.results import PROVENANCE, read, rows, write

EFFECTS = [Effect("TNFRSF1A", -2.554, 6.22e-30), Effect("TNFAIP3", -1.009, 8.68e-05)]


def test_one_row_per_responding_gene():
    table = rows("TNFRSF1A", "Rest", EFFECTS)
    assert table.num_rows == 2
    assert table.column("responding_gene").to_pylist() == ["TNFRSF1A", "TNFAIP3"]


def test_the_perturbed_gene_and_condition_repeat_on_every_row():
    # A row has to stand alone: the join reads rows, not files.
    table = rows("TNFRSF1A", "Rest", EFFECTS)
    assert set(table.column("perturbed_gene").to_pylist()) == {"TNFRSF1A"}
    assert set(table.column("condition").to_pylist()) == {"Rest"}


def test_every_row_carries_its_provenance():
    table = rows("TNFRSF1A", "Rest", EFFECTS)
    assert set(table.column("provenance").to_pylist()) == {"measured"}


def test_an_invented_provenance_is_refused():
    with pytest.raises(ValueError, match="provenance"):
        rows("TNFRSF1A", "Rest", EFFECTS, provenance="probably")


def test_every_allowed_provenance_is_accepted():
    for label in PROVENANCE:
        assert rows("X", "Rest", EFFECTS, provenance=label).num_rows == 2


def test_writing_nothing_is_refused():
    # An empty file read later looks like a gene with no effect, which is a different claim.
    with pytest.raises(ValueError, match="no effects"):
        rows("TNFRSF1A", "Rest", [])


def test_a_written_result_reads_back_unchanged(tmp_path):
    path = write(rows("TNFRSF1A", "Rest", EFFECTS), tmp_path / "r.parquet", source="http://x", fdr=0.1)
    table, _ = read(path)
    assert table.column("log2_fold_change").to_pylist() == [-2.554, -1.009]


def test_the_source_travels_inside_the_file(tmp_path):
    # A result whose source lives only in a chat log has no source.
    url = "https://genome-scale-tcell-perturb-seq.s3.amazonaws.com/marson2025_data/GWCD4i.DE_stats.h5ad"
    path = write(rows("TNFRSF1A", "Rest", EFFECTS), tmp_path / "r.parquet", source=url, fdr=0.1)
    _, meta = read(path)
    assert meta["source"] == url


def test_the_threshold_travels_too(tmp_path):
    # Without it, a count of rows cannot be compared with anyone else's.
    path = write(rows("TNFRSF1A", "Rest", EFFECTS), tmp_path / "r.parquet", source="x", fdr=0.05)
    _, meta = read(path)
    assert meta["fdr"] == "0.05"


def test_the_file_says_when_it_was_written(tmp_path):
    path = write(rows("TNFRSF1A", "Rest", EFFECTS), tmp_path / "r.parquet", source="x", fdr=0.1)
    _, meta = read(path)
    assert meta["written"].startswith("20")


def test_a_missing_folder_is_created(tmp_path):
    path = write(rows("X", "Rest", EFFECTS), tmp_path / "a" / "b" / "r.parquet", source="x", fdr=0.1)
    assert path.exists()


def test_a_table_of_the_wrong_shape_is_refused(tmp_path):
    import pyarrow as pa

    wrong = pa.table({"gene": ["A"]})
    with pytest.raises(ValueError, match="schema"):
        write(wrong, tmp_path / "r.parquet", source="x", fdr=0.1)


def test_reading_a_foreign_parquet_is_refused(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    path = tmp_path / "foreign.parquet"
    pq.write_table(pa.table({"gene": ["A"]}), path)
    with pytest.raises(ValueError, match="schema"):
        read(path)
