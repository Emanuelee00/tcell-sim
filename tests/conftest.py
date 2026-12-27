"""Fixtures shared by the tests, chiefly a .h5ad shaped like the real one but 2 KB instead of 16.79 GB.

No test touches the network or the real dataset (CLAUDE.md rule 7). Everything these tests know about
`GWCD4i.DE_stats.h5ad` is in `de_stats` below: an AnnData file whose `obs` columns are categorical
(codes plus categories) and whose layers are plain 2-D float arrays, which is the shape the readers
depend on. If the real file ever changes shape, this builder is where that is noticed.
"""

from __future__ import annotations

import sys
from pathlib import Path

import h5py
import numpy as np
import pytest


def _project_root() -> Path:
    """Walk up to the nearest pyproject.toml, instead of counting `.parent` levels.

    Counting levels is how this broke once already: regrouping `scripts/` into subfolders silently
    moved every test one level further from the root, and each file had to be found and fixed. The
    root is a fact about the repository, so it is asked for once, here.
    """
    here = Path(__file__).resolve()
    for folder in (here, *here.parents):
        if (folder / "pyproject.toml").exists():
            return folder
    raise RuntimeError("no pyproject.toml above the tests")


# The scripts are run as files, not installed as a package, so their folders go on the path once
# here rather than in each test that imports one.
_ROOT = _project_root()
for _folder in ("scripts/data", "scripts/colab", "scripts/checks", "studies/vecoli-reproduction"):
    sys.path.insert(0, str(_ROOT / _folder))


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


@pytest.fixture
def de_stats(tmp_path: Path):
    """A factory for DE-stats files: call it with the rows and numbers a test needs."""

    def build(**kwargs) -> str:
        name = kwargs.pop("name", "de.h5ad")
        return str(make_de_stats(tmp_path / name, **kwargs))

    return build
