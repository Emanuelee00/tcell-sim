#!/usr/bin/env python3
"""Say whether a gene is in a Perturb-seq library, reading a 10x .h5 without downloading it.

Why this exists: GSE314342_RAW.tar is 160 GB, and the question "is TNFRSF1A in the library?" needs a few
kilobytes of it. HDF5 reads by chunk, so h5py over an fsspec HTTP file pulls only the chunks that hold the
feature names -- a few MB, about a minute -- and the answer is exact rather than inferred from a paper.

Two things a caller must know. A 10x .h5 stores BOTH the measured genes and, when the run captured guides,
the guide features; they live in the same `features` group and are told apart by `feature_type`. A gene can
therefore be MEASURED and not PERTURBED, which is exactly the case of PLEKHG6 in GSE314342. And the guide
names are not gene names: they carry a suffix, as in `TNFRSF1A-1`, so a guide is matched by prefix.

A failure to read is never reported as an absence: the network raises, and the caller sees the error.
"""

from __future__ import annotations

import argparse
import re
import sys

import fsspec
import h5py

# 10x v3 writes `matrix/features`. Older files write `<genome>/features`, and the genome is whatever the run
# was aligned against, so it cannot be listed here: it is searched for instead.
FEATURE_PATHS = ("matrix/features", "features")
# A guide for gene X is named X-1, X-2, ...: the gene, a separator, a number.
GUIDE_SUFFIX = re.compile(r"^(?P<gene>.+?)[-_]\d+$")


def _decode(values: object) -> list[str]:
    """Turn an HDF5 array of bytes into a list of str."""
    return [v.decode() if isinstance(v, bytes) else str(v) for v in values]


def _feature_group(h5: h5py.File, source: str) -> h5py.Group:
    """The group holding the feature names, wherever this file's 10x version put it.

    Args:
        h5: the open file.
        source: its path, named in the error so a failure says which file.

    Returns:
        The group, which holds at least a `name` dataset.

    Raises:
        KeyError: no such group, so the file is not a 10x matrix.
    """
    for path in FEATURE_PATHS:
        if path in h5:
            return h5[path]
    # Older layout: <genome>/features, the genome being whatever the run was aligned against.
    for key in h5:
        candidate = h5[key]
        if isinstance(candidate, h5py.Group) and "features" in candidate:
            return candidate["features"]
    raise KeyError(f"no feature group in {source}: looked for {', '.join(FEATURE_PATHS)} and <genome>/features")


def read_features(source: str) -> dict[str, list[str]]:
    """Read a 10x .h5's feature names, grouped by feature type.

    Args:
        source: a local path, or an https URL read with range requests.

    Returns:
        Feature type (as the file writes it, e.g. "Gene Expression", "CRISPR Guide Capture") to the names
        under it, in the order the file stores them, which is the order a model consumes positionally.

    Raises:
        KeyError: the file holds no feature group this function knows, so it is not a 10x matrix.
        OSError: the file could not be read or fetched. Never read this as the gene being absent.
    """
    opener = fsspec.open(source, "rb") if "://" in source else open(source, "rb")  # noqa: SIM115
    with opener as handle, h5py.File(handle, "r") as h5:
        group = _feature_group(h5, source)
        names = _decode(group["name"][:])
        kinds = _decode(group["feature_type"][:]) if "feature_type" in group else ["unknown"] * len(names)
        grouped: dict[str, list[str]] = {}
        for name, kind in zip(names, kinds, strict=True):
            grouped.setdefault(kind, []).append(name)
        return grouped


def guided_genes(features: dict[str, list[str]]) -> set[str]:
    """The genes a guide targets, with the guide's numeric suffix stripped.

    Args:
        features: what read_features returned.

    Returns:
        The gene names behind every feature whose type mentions a guide. A feature with no numeric suffix is
        kept whole, because some libraries name a guide after the gene alone.
    """
    genes: set[str] = set()
    for kind, names in features.items():
        if "guide" not in kind.lower() and "crispr" not in kind.lower():
            continue
        for name in names:
            match = GUIDE_SUFFIX.match(name)
            genes.add(match.group("gene") if match else name)
    return genes


def verdict(gene: str, features: dict[str, list[str]]) -> dict[str, bool]:
    """Whether a gene is perturbed by the library, and whether it is measured as a readout.

    Args:
        gene: the gene symbol, matched case-insensitively.
        features: what read_features returned.

    Returns:
        {"perturbed": ..., "measured": ...}. Both can be False, and they are independent: a gene that is
        measured but not perturbed can be read as an outcome and not as a cause.
    """
    wanted = gene.upper()
    perturbed = wanted in {g.upper() for g in guided_genes(features)}
    measured = any(
        wanted in {n.upper() for n in names}
        for kind, names in features.items()
        if "guide" not in kind.lower() and "crispr" not in kind.lower()
    )
    return {"perturbed": perturbed, "measured": measured}


def main() -> int:
    """Read a 10x .h5 and print, for each gene asked, whether it is perturbed and whether it is measured."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, help="a local .h5 path, or an https URL")
    parser.add_argument("--gene", required=True, action="append", help="gene symbol; repeat for more")
    args = parser.parse_args()

    features = read_features(args.source)
    print(f"{args.source}: " + ", ".join(f"{kind} {len(names)}" for kind, names in sorted(features.items())))
    for gene in args.gene:
        said = verdict(gene, features)
        print(f"  {gene}: perturbed={said['perturbed']} measured={said['measured']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
