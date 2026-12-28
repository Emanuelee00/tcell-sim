"""The audit that decides whether a flat comparison is a nothing or a failure to look.

The distinction these tests defend is the one the whole audit exists for: a correlation of zero
over ten thousand genes rules out -0.48, and the same zero over thirty rules out nothing at all.
Reading the second as evidence of absence is how a project talks itself into a conclusion.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "audit"))

import stimulation_power as audit  # noqa: E402


def _cache(tmp_path: Path, gene: str, rows: dict[str, tuple[float, float, int]]) -> Path:
    """Write one cached CRISPRi table a condition, in the shape direction_agreement.py leaves."""
    cache = tmp_path / "crispri"
    cache.mkdir()
    for condition, (log_fc, adj_p, filler) in rows.items():
        lines = ["gene\tlog2_fold_change\tadjusted_p_value", f"{gene}\t{log_fc}\t{adj_p}"]
        lines += [f"FILLER{i}\t0.1\t0.5" for i in range(filler)]
        (cache / f"{gene}_{condition}.tsv").write_text("\n".join(lines), encoding="utf-8")
    return cache


def test_the_knockdown_strength_is_read_per_condition(tmp_path: Path) -> None:
    cache = _cache(tmp_path, "TNFRSF1A", {"Rest": (-2.554, 6.2e-30, 9), "Stim8hr": (-2.472, 3.8e-42, 19)})
    found = audit.strengths(cache, "TNFRSF1A")
    assert [one.condition for one in found] == ["Rest", "Stim8hr"]
    assert found[0].log_fc == pytest.approx(-2.554)
    assert found[0].estimated == 10, "the gene's own row counts among the estimated genes"
    assert found[1].estimated == 20


def test_a_gene_the_comparison_never_ran_on_is_an_error_and_not_an_empty_answer(tmp_path: Path) -> None:
    # Silence here would read as 'nothing wrong', which is the opposite of 'nothing was measured'.
    (tmp_path / "crispri").mkdir()
    with pytest.raises(FileNotFoundError):
        audit.strengths(tmp_path / "crispri", "TNFRSF1A")


def test_a_correlation_over_many_pairs_is_pinned_tightly() -> None:
    low, high = audit.interval(0.0647, 10_107)
    assert low == pytest.approx(0.0453, abs=5e-4)
    assert high == pytest.approx(0.0841, abs=5e-4)
    assert low > -0.2, "it excludes anything like the resting -0.48"


def test_the_same_correlation_over_few_pairs_excludes_nothing() -> None:
    low, high = audit.interval(0.0647, 20)
    assert low < -0.2 < high, "over twenty genes a zero is not evidence of absence"


def test_the_interval_is_asymmetric_because_a_correlation_is_bounded() -> None:
    # Fisher's transformation, not a symmetric band: around -0.9 a symmetric one would run past -1.
    low, high = audit.interval(-0.9, 50)
    assert low > -1.0
    assert abs(-0.9 - low) != pytest.approx(abs(high - (-0.9)), abs=1e-6)


def test_too_few_pairs_for_an_interval_is_refused_rather_than_approximated() -> None:
    with pytest.raises(ValueError, match="no usable interval"):
        audit.interval(0.5, 3)


def test_a_condition_where_the_knockdown_failed_fails_the_audit() -> None:
    sink = io.StringIO()
    found = [audit.Strength("Stim8hr", log_fc=-0.2, adj_p=0.4, estimated=10_282)]
    assert audit.report(found, {"Stim8hr": (0.06, 10_107)}, out=sink) == 1
    assert "did not work in: Stim8hr" in sink.getvalue()


def test_a_flat_condition_measured_over_too_few_genes_fails_the_audit() -> None:
    sink = io.StringIO()
    found = [audit.Strength("Stim8hr", log_fc=-2.47, adj_p=1e-42, estimated=30)]
    assert audit.report(found, {"Stim8hr": (0.06, 30)}, out=sink) == 1
    assert "too vague to be evidence of absence" in sink.getvalue()


def test_the_real_numbers_pass_the_audit() -> None:
    sink = io.StringIO()
    found = [
        audit.Strength("Rest", -2.554, 6.22e-30, 3148),
        audit.Strength("Stim8hr", -2.472, 3.78e-42, 10_282),
        audit.Strength("Stim48hr", -2.232, 1.24e-38, 10_282),
    ]
    flat = {"Stim8hr": (0.0647, 10_107), "Stim48hr": (-0.0137, 10_107)}
    assert audit.report(found, flat, out=sink) == 0
    assert "a measurement, not a shrug" in sink.getvalue()


def test_the_cli_reads_the_flat_conditions_from_its_argument(tmp_path: Path) -> None:
    cache = _cache(tmp_path, "TNFRSF1A", {"Stim8hr": (-2.472, 3.8e-42, 10_281)})
    sink = io.StringIO()
    code = audit.main(["--gene", "TNFRSF1A", "--cache", str(cache), "--flat", "Stim8hr=0.0647:10107"], out=sink)
    assert code == 0
    assert "Stim8hr: r = +0.0647 over 10107 genes" in sink.getvalue()
