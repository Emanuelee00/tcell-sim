"""Placing one perturbation's effect among all the others.

The audit exists because a significant number invites a story, and two stories were already
available for the same one: TNFRSF1A activation raises PLEKHG6 either because the signalling does
it or because the activator sits next door on the locus. Neither is needed if every perturbation
raises PLEKHG6, and that third possibility is the cheap one to rule out. These tests are about the
placing, not about the biology: the arithmetic that decides "specific" from "ordinary".
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "data"))
sys.path.insert(0, str(ROOT / "scripts" / "audit"))

import neighbour_lift as audit  # noqa: E402


def test_a_lone_effect_is_placed_above_everything_else() -> None:
    found = {"TNFRSF1A": 0.078, "A": 0.007, "B": -0.004, "C": 0.001}
    own, others, median, percentile = audit.place(found, "TNFRSF1A")
    assert own == pytest.approx(0.078)
    assert others == 3
    assert percentile == pytest.approx(100.0)


def test_placing_is_by_absolute_size_because_a_big_drop_is_not_a_small_effect() -> None:
    # A perturbation that halves the readout is as specific as one that doubles it.
    found = {"X": -0.5, "A": 0.1, "B": -0.05, "C": 0.2}
    _own, _others, _median, percentile = audit.place(found, "X")
    assert percentile == pytest.approx(100.0)


def test_an_ordinary_effect_sits_in_the_middle() -> None:
    found = {"X": 0.05, "A": 0.09, "B": -0.08, "C": 0.01}
    _own, _others, _median, percentile = audit.place(found, "X")
    assert percentile == pytest.approx(100.0 / 3, abs=0.1)


def test_the_median_of_an_even_number_of_others_is_the_mean_of_the_middle_two() -> None:
    found = {"X": 0.5, "A": 0.0, "B": 0.2, "C": 0.4, "D": 0.6}
    _own, _others, median, _percentile = audit.place(found, "X")
    assert median == pytest.approx(0.3)


def test_placing_something_that_was_never_measured_is_an_error() -> None:
    # Returning nan here would look like an answer; it is the absence of one.
    with pytest.raises(KeyError):
        audit.place({"A": 0.1}, "TNFRSF1A")


def test_a_specific_effect_passes_and_says_so() -> None:
    sink = io.StringIO()
    found = {"TNFRSF1A": 0.078, **{f"G{i}": 0.001 * i for i in range(20)}}
    assert audit.report("PLEKHG6", "TNFRSF1A", found, out=sink) == 0
    text = sink.getvalue()
    assert "specific" in text
    assert "PLEKHG6 under 21 perturbations" in text, text


def test_an_ordinary_effect_fails_and_says_the_number_means_little() -> None:
    sink = io.StringIO()
    found = {"TNFRSF1A": 0.01, **{f"G{i}": 0.05 for i in range(20)}}
    assert audit.report("PLEKHG6", "TNFRSF1A", found, out=sink) == 1
    assert "moves under many perturbations" in sink.getvalue()


def test_the_threshold_is_the_top_tenth_and_not_merely_above_the_median() -> None:
    # Above the median is a coin toss among a hundred perturbations; the claim needs more.
    found = {"X": 0.051, **{f"G{i}": 0.001 * i for i in range(100)}}
    sink = io.StringIO()
    code = audit.report("R", "X", found, out=sink)
    _own, _others, _median, percentile = audit.place(found, "X")
    assert 50 < percentile < 90
    assert code == 1, "more than half is not enough"


def test_the_finished_table_is_written_before_the_partial_files_are_deleted(tmp_path: Path) -> None:
    # The same order that cost this project a full sweep's results once.
    import csv

    from tcell_sim.resuming import finish, note, partial_of

    out = tmp_path / "lift.csv"
    note(out, [{"gene": "AKAP12", "log_fc": 0.007}], "AKAP12", failed=False)
    audit._save(out, {"AKAP12": 0.007})
    finish(out)
    assert not partial_of(out)[0].exists()
    assert list(csv.DictReader(out.open(encoding="utf-8")))[0]["gene"] == "AKAP12"
