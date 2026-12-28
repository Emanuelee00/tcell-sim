"""Describing a distribution without overstating it.

The audit's whole value is the ranking below the top gene, and its whole risk is that a ranking
reads as an enrichment. These tests cover the arithmetic and the two refusals: it shows both ends,
never only the one being argued for, and it says in words that nothing was tested.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "audit"))

import agreement_spread as audit  # noqa: E402

REAL = {
    "TNFRSF1A": -0.4847,
    "SLA2": -0.3177,
    "TBX21": -0.2585,
    "CD247": -0.1687,
    "VAV1": -0.1175,
    "GRAP": 0.3105,
    "FOXQ1": 0.2443,
    "A": 0.0,
}


def test_the_shape_uses_the_population_deviation_because_these_are_all_the_genes() -> None:
    shape = audit.spread({"a": 0.0, "b": 2.0, "c": 0.0, "d": 2.0})
    assert shape["mean"] == pytest.approx(1.0)
    assert shape["sd"] == pytest.approx(1.0), "population, not sample: n and not n-1"


def test_too_few_genes_have_no_shape_rather_than_a_misleading_one() -> None:
    with pytest.raises(ValueError, match="too few"):
        audit.spread({"a": 0.1, "b": 0.2, "c": 0.3})


def test_both_ends_are_shown_and_each_is_ordered_outward() -> None:
    low, high = audit.ends(REAL, shown=3)
    assert [gene for gene, _ in low] == ["TNFRSF1A", "SLA2", "TBX21"]
    assert [gene for gene, _ in high] == ["GRAP", "FOXQ1", "A"]


def test_the_report_prints_both_ends_even_when_only_one_is_interesting() -> None:
    # A ranking shown from one side is a ranking chosen to persuade.
    sink = io.StringIO()
    audit.report(REAL, of="TNFRSF1A", out=sink)
    text = sink.getvalue()
    assert "most anti-correlated" in text
    assert "most positively correlated" in text
    assert "GRAP" in text, "the gene that goes the wrong way is still printed"


def test_the_report_refuses_to_call_a_ranking_an_enrichment() -> None:
    sink = io.StringIO()
    audit.report(REAL, out=sink)
    assert "not an enrichment test" in sink.getvalue()


def test_the_named_gene_is_placed_in_standard_deviations() -> None:
    sink = io.StringIO()
    audit.report(REAL, of="TNFRSF1A", out=sink)
    assert "sd from the mean" in sink.getvalue()


def test_naming_a_gene_the_table_does_not_hold_is_an_error_not_a_silent_skip() -> None:
    sink = io.StringIO()
    assert audit.report(REAL, of="PLEKHG6", out=sink) == 2
    assert "not in this table" in sink.getvalue()


def test_a_sweep_that_has_not_finished_is_said_to_be_missing(tmp_path: Path) -> None:
    # Only the .partial exists while a sweep runs, and half a sweep has no shape worth printing.
    sink = io.StringIO()
    assert audit.main([str(tmp_path / "nothing.csv")], out=sink) == 2
    assert ".partial" in sink.getvalue()


def test_the_cli_reads_a_real_table(tmp_path: Path) -> None:
    table = tmp_path / "baseline.csv"
    table.write_text("gene,pearson\n" + "".join(f"{g},{v}\n" for g, v in REAL.items()), encoding="utf-8")
    sink = io.StringIO()
    assert audit.main([str(table), "--of", "TNFRSF1A"], out=sink) == 0
    assert "n=8" in sink.getvalue()
