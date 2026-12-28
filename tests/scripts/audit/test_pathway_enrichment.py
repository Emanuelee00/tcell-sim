"""Testing a gene set against a sweep, and refusing to overread the answer.

The script was written because an impression needed checking and the check came back negative. So
the tests are mostly about what it declines to say: that too few members is not a result, that
"not supported" is not "refuted", and that an empty side is reported rather than skipped.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "audit"))

import pathway_enrichment as audit  # noqa: E402

GMT = "TCR signaling\tR-HSA-202403\tCD247\tLAT\tLCP2\nEmpty set\tR-HSA-0\tNOTHING\n"


def _gmt(tmp_path: Path) -> Path:
    path = tmp_path / "sets.gmt"
    path.write_text(GMT, encoding="utf-8")
    return path


def test_a_gmt_is_read_as_name_then_identifier_then_genes(tmp_path: Path) -> None:
    sets = audit.gene_sets(_gmt(tmp_path))
    assert sets["TCR signaling"] == {"CD247", "LAT", "LCP2"}
    assert "R-HSA-202403" not in sets["TCR signaling"], "the identifier is not a gene"


def test_the_sweep_is_split_into_members_and_the_rest() -> None:
    values = {"CD247": -0.17, "LAT": -0.01, "ZZZ": 0.2}
    inside, outside = audit.split(values, {"CD247", "LAT"})
    assert sorted(inside) == [-0.17, -0.01]
    assert outside == [0.2]


def test_a_clear_shift_is_detected() -> None:
    inside = [-0.5, -0.4, -0.45, -0.6, -0.55, -0.52, -0.48, -0.51, -0.49]
    outside = [0.0, 0.1, -0.05, 0.02, 0.03, -0.01, 0.04, 0.05, 0.0]
    assert audit.test(inside, outside) < 0.001


def test_an_empty_side_gives_nan_and_not_a_number_that_looks_like_an_answer() -> None:
    import math

    assert math.isnan(audit.test([], [0.1, 0.2]))


def test_too_few_members_is_reported_as_absence_of_evidence() -> None:
    # The real case: five of fifty-nine genes, p = 0.33, which says nothing either way.
    sink = io.StringIO()
    code = audit.report("TCR signaling", [-0.17, -0.01, -0.03, 0.02, -0.04], [0.01] * 54, out=sink)
    assert code == 1
    assert "absence of evidence and not evidence of absence" in sink.getvalue()


def test_a_large_set_that_is_not_shifted_is_not_supported_rather_than_refuted() -> None:
    sink = io.StringIO()
    audit.report("Immune System", [0.0] * 26, [0.0] * 33, out=sink)
    text = sink.getvalue()
    assert "not supported" in text
    assert "refuted" not in text


def test_an_empty_side_is_said_out_loud_and_not_skipped() -> None:
    # A test silently skipped reads exactly like a test passed.
    sink = io.StringIO()
    assert audit.report("Empty set", [], [0.1, 0.2], out=sink) == 1
    assert "one side is empty" in sink.getvalue()


def test_a_set_the_file_does_not_hold_is_named_and_the_run_goes_on(tmp_path: Path) -> None:
    table = tmp_path / "sweep.csv"
    table.write_text("gene,pearson\nCD247,-0.17\nLAT,-0.01\nZZZ,0.2\n", encoding="utf-8")
    sink = io.StringIO()
    audit.main([str(table), "--sets", str(_gmt(tmp_path)), "--pathway", "Nonesuch"], out=sink)
    assert "no such set" in sink.getvalue()


def test_a_missing_gene_set_file_says_where_the_data_came_from(tmp_path: Path) -> None:
    table = tmp_path / "sweep.csv"
    table.write_text("gene,pearson\nCD247,-0.17\n", encoding="utf-8")
    sink = io.StringIO()
    assert audit.main([str(table), "--sets", str(tmp_path / "absent.gmt")], out=sink) == 2
    assert "docs/dati.md" in sink.getvalue()


def test_the_exit_code_is_the_best_of_the_sets_tested(tmp_path: Path) -> None:
    # One supported set among several is still something, and the code should not hide it.
    table = tmp_path / "sweep.csv"
    rows = ["gene,pearson"]
    rows += [f"IN{i},{-0.5 - i * 0.01}" for i in range(9)]
    rows += [f"OUT{i},{0.01 * i}" for i in range(20)]
    table.write_text("\n".join(rows) + "\n", encoding="utf-8")
    gmt = tmp_path / "sets.gmt"
    gmt.write_text("Shifted\tR-1\t" + "\t".join(f"IN{i}" for i in range(9)) + "\n", encoding="utf-8")
    sink = io.StringIO()
    assert audit.main([str(table), "--sets", str(gmt), "--pathway", "Shifted"], out=sink) == 0
    assert "supported" in sink.getvalue()


@pytest.mark.parametrize("members", [7, 8])
def test_the_threshold_for_enough_members_is_where_the_constant_says(members: int) -> None:
    inside = [-0.5] * members
    outside = [0.1] * 30
    sink = io.StringIO()
    code = audit.report("S", inside, outside, out=sink)
    assert (code == 0) == (members >= audit.ENOUGH)
