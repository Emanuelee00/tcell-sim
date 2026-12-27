import sys
from pathlib import Path

import h5py
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "data"))

from gene_in_library import guided_genes, read_features, verdict  # noqa: E402

# The shape of GSE314342 in miniature: TNFRSF1A has guides and is measured; PLEKHG6 is only measured;
# PLEKHG5 is measured too, because the library holds PLEKHG1-G5 and not G6, which is the whole point.
MEASURED = ["TNFRSF1A", "PLEKHG6", "PLEKHG5", "IL2"]
GUIDES = ["TNFRSF1A-1", "TNFRSF1A-2", "PLEKHG5-1", "IL2-1", "NO-TARGET-1"]


def write_h5(path: Path, group: str = "matrix") -> Path:
    """Write a 10x-shaped .h5 holding MEASURED as genes and GUIDES as guide features."""
    names = MEASURED + GUIDES
    kinds = ["Gene Expression"] * len(MEASURED) + ["CRISPR Guide Capture"] * len(GUIDES)
    with h5py.File(path, "w") as h5:
        features = h5.create_group(f"{group}/features")
        features.create_dataset("name", data=np.array(names, dtype="S32"))
        features.create_dataset("feature_type", data=np.array(kinds, dtype="S32"))
    return path


def test_reads_both_feature_types(tmp_path):
    features = read_features(str(write_h5(tmp_path / "m.h5")))
    assert features["Gene Expression"] == MEASURED
    assert features["CRISPR Guide Capture"] == GUIDES


def test_keeps_the_order_the_file_stores(tmp_path):
    # A model consumes these positionally, so the order is the contract, not a detail.
    features = read_features(str(write_h5(tmp_path / "m.h5")))
    assert features["Gene Expression"][0] == "TNFRSF1A"
    assert features["Gene Expression"][1] == "PLEKHG6"


def test_reads_the_older_layout_without_a_matrix_group(tmp_path):
    features = read_features(str(write_h5(tmp_path / "old.h5", group="GRCh38")))
    assert features["Gene Expression"] == MEASURED


def test_guide_names_lose_their_numeric_suffix(tmp_path):
    features = read_features(str(write_h5(tmp_path / "m.h5")))
    assert guided_genes(features) == {"TNFRSF1A", "PLEKHG5", "IL2", "NO-TARGET"}


def test_tnfrsf1a_is_perturbed_and_measured(tmp_path):
    features = read_features(str(write_h5(tmp_path / "m.h5")))
    assert verdict("TNFRSF1A", features) == {"perturbed": True, "measured": True}


def test_plekhg6_is_measured_but_not_perturbed(tmp_path):
    # The real asymmetry of GSE314342: PLEKHG6 can be read as an outcome, never set as a cause.
    features = read_features(str(write_h5(tmp_path / "m.h5")))
    assert verdict("PLEKHG6", features) == {"perturbed": False, "measured": True}


def test_a_gene_the_library_does_not_hold_is_neither(tmp_path):
    features = read_features(str(write_h5(tmp_path / "m.h5")))
    assert verdict("HLA-DRB1", features) == {"perturbed": False, "measured": False}


def test_the_match_ignores_case(tmp_path):
    features = read_features(str(write_h5(tmp_path / "m.h5")))
    assert verdict("tnfrsf1a", features)["perturbed"] is True


def test_a_file_that_is_not_a_10x_matrix_raises(tmp_path):
    # A failure must never be readable as an absence: it raises instead of returning "not found".
    path = tmp_path / "empty.h5"
    with h5py.File(path, "w") as h5:
        h5.create_dataset("something", data=np.array([1]))
    with pytest.raises(KeyError):
        read_features(str(path))
