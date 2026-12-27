"""The perturbation reader, against .h5ad files this test builds. Never the network (rule 7)."""

import io
import sys
from pathlib import Path

import h5py
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "data"))

from perturbation_effect import Effect, effect, main, perturbations, report  # noqa: E402


def write_categorical(parent: h5py.Group, name: str, values: list[str]) -> None:
    """An AnnData categorical column: a group of codes plus the categories they index."""
    categories = sorted(set(values))
    group = parent.create_group(name)
    group.create_dataset("categories", data=np.array(categories, dtype=h5py.string_dtype()))
    group.create_dataset("codes", data=np.array([categories.index(v) for v in values], dtype="i1"))


def make_de_stats(
    path: Path,
    rows: list[tuple[str, str]] | None = None,
    measured: list[str] | None = None,
    log_fc: np.ndarray | None = None,
    adj_p: np.ndarray | None = None,
) -> Path:
    """A file shaped like GWCD4i.DE_stats.h5ad, small enough to build in a test."""
    rows = rows or [("TNFRSF1A", "Rest"), ("TNFRSF1A", "Stim8hr"), ("GATA3", "Rest")]
    measured = measured or ["TNFRSF1A", "TNFAIP3", "BIRC3", "QUIET"]
    if log_fc is None:
        log_fc = np.zeros((len(rows), len(measured)))
        log_fc[0] = [-2.5, -1.0, -0.8, 0.01]
    if adj_p is None:
        adj_p = np.ones((len(rows), len(measured)))
        adj_p[0] = [1e-30, 1e-4, 1e-3, 0.9]
    with h5py.File(path, "w") as f:
        obs = f.create_group("obs")
        write_categorical(obs, "target_contrast_gene_name", [r[0] for r in rows])
        write_categorical(obs, "culture_condition", [r[1] for r in rows])
        write_categorical(f.create_group("var"), "gene_name", measured)
        layers = f.create_group("layers")
        layers.create_dataset("log_fc", data=log_fc)
        layers.create_dataset("adj_p_value", data=adj_p)
    return path


def test_every_perturbation_is_found_with_its_row(tmp_path):
    index = perturbations(str(make_de_stats(tmp_path / "de.h5ad")))
    assert index[("TNFRSF1A", "Rest")] == 0
    assert index[("GATA3", "Rest")] == 2
    assert len(index) == 3


def test_only_genes_under_the_threshold_come_back(tmp_path):
    found = effect("TNFRSF1A", "Rest", url=str(make_de_stats(tmp_path / "de.h5ad")))
    assert [e.gene for e in found] == ["TNFRSF1A", "TNFAIP3", "BIRC3"]
    assert "QUIET" not in [e.gene for e in found]


def test_the_strongest_change_comes_first(tmp_path):
    found = effect("TNFRSF1A", "Rest", url=str(make_de_stats(tmp_path / "de.h5ad")))
    sizes = [abs(e.log_fc) for e in found]
    assert sizes == sorted(sizes, reverse=True)


def test_a_strong_change_upwards_outranks_a_weak_one_downwards(tmp_path):
    # Ordering is by absolute size: a gene that doubles matters as much as one that halves.
    log_fc = np.zeros((3, 4))
    log_fc[0] = [-0.2, +3.0, -0.5, 0.0]
    adj_p = np.ones((3, 4))
    adj_p[0] = [0.01, 0.01, 0.01, 0.9]
    path = make_de_stats(tmp_path / "de.h5ad", log_fc=log_fc, adj_p=adj_p)
    assert [e.gene for e in effect("TNFRSF1A", "Rest", url=str(path))][0] == "TNFAIP3"


def test_the_perturbed_gene_is_kept_in_its_own_result(tmp_path):
    # Its knockdown is the evidence the guide worked; dropping it would hide a failed perturbation.
    found = effect("TNFRSF1A", "Rest", url=str(make_de_stats(tmp_path / "de.h5ad")))
    assert any(e.gene == "TNFRSF1A" for e in found)


def test_a_gene_that_was_never_perturbed_raises(tmp_path):
    with pytest.raises(KeyError, match="PLEKHG6"):
        effect("PLEKHG6", "Rest", url=str(make_de_stats(tmp_path / "de.h5ad")))


def test_the_wrong_condition_raises_too(tmp_path):
    with pytest.raises(KeyError, match="Stim48hr"):
        effect("TNFRSF1A", "Stim48hr", url=str(make_de_stats(tmp_path / "de.h5ad")))


def test_the_threshold_is_obeyed(tmp_path):
    path = str(make_de_stats(tmp_path / "de.h5ad"))
    assert len(effect("TNFRSF1A", "Rest", url=path, fdr=1e-20)) == 1
    assert len(effect("TNFRSF1A", "Rest", url=path, fdr=1.0)) == 4


def test_a_perturbation_that_did_not_take_hold_fails(tmp_path):
    # No on-target knockdown means nothing in the table can be read as that gene's effect.
    out = io.StringIO()
    code = report("TNFRSF1A", [Effect("TNFAIP3", -1.0, 1e-4)], out=out)
    assert code == 1
    assert "NO on-target knockdown" in out.getvalue()


def test_a_perturbation_that_worked_passes(tmp_path):
    out = io.StringIO()
    code = report("TNFRSF1A", [Effect("TNFRSF1A", -2.5, 1e-30)], out=out)
    assert code == 0
    assert "on target" in out.getvalue()


def test_the_command_reports_a_missing_gene_without_a_traceback(tmp_path, capsys):
    path = str(make_de_stats(tmp_path / "de.h5ad"))
    assert main(["--gene", "PLEKHG6", "--url", path]) == 2
    assert "PLEKHG6" in capsys.readouterr().err


def test_the_command_runs_end_to_end(tmp_path, capsys):
    path = str(make_de_stats(tmp_path / "de.h5ad"))
    assert main(["--gene", "TNFRSF1A", "--condition", "Rest", "--url", path]) == 0
    assert "TNFAIP3" in capsys.readouterr().out
