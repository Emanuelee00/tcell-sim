#!/usr/bin/env python3
"""Say whether this machine can run what the current phase needs, and name exactly what is missing.

Why a script and not a test: half of what phase 0 needs lives OUTSIDE this repository -- vEcoli has its own
checkout, its own virtual environment and its own Python, because it pins `==3.14.11` while this project runs
3.12, so the two can never share one. A pytest case that reached out to a sibling folder would fail on a fresh
clone for a reason that is not a fault, and rule 7 keeps tests away from anything outside the repository.

So the probing is a script (`make env`) and the verdict logic is what the tests cover, with the probes handed
in. The exit status is deliberate: **only this project's own environment can fail the command.** Something
missing outside it is reported and does not fail, because not having cloned vEcoli yet is a state, not a break.
"""

from __future__ import annotations

import argparse
import importlib.util
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
#: What this project's own code imports. Missing one of these means `uv sync` was never run.
OURS = ("h5py", "fsspec")
#: vEcoli pins this exact version in its pyproject.toml, so its venv must report it.
VECOLI_PYTHON = "3.14.11"
#: vEcoli's uv.lock holds 293 packages, counted on the file. A site-packages far below that is a sync
#: that is still running or that stopped: the threshold is deliberately loose, it only has to beat "a few".
VECOLI_PACKAGES = 200


@dataclass(frozen=True)
class Probe:
    """One thing looked for: whether it is there, and what was seen.

    Attributes:
        name: What was looked for, as a reader would name it.
        found: Whether it is usable.
        detail: What was seen, or what to do about it. Never empty.
        ours: True when it belongs to this repository, and so may fail the command.
    """

    name: str
    found: bool
    detail: str
    ours: bool = False


def our_python() -> list[Probe]:
    """This project's own interpreter and the packages its code imports.

    Returns:
        One probe for the interpreter, one for each package in OURS.
    """
    version = ".".join(str(n) for n in sys.version_info[:3])
    right = sys.version_info[:2] == (3, 12)
    probes = [
        Probe(
            "tcell-sim Python 3.12",
            right,
            f"{version} at {sys.executable}" if right else f"{version}: run `uv sync`, which pins 3.12",
            ours=True,
        )
    ]
    for package in OURS:
        there = importlib.util.find_spec(package) is not None
        probes.append(Probe(f"tcell-sim {package}", there, "importable" if there else "run `uv sync`", ours=True))
    return probes


def vecoli(root: Path) -> list[Probe]:
    """The sibling vEcoli checkout, its virtual environment and the tools its workflow needs.

    Args:
        root: Where vEcoli was cloned, usually a sibling of this repository.

    Returns:
        A probe for the checkout, one for its venv and its pinned Python, and one per outside tool. None of
        them belongs to this repository, so none of them can fail the command.
    """
    if not (root / "pyproject.toml").is_file():
        return [Probe("vEcoli checkout", False, f"not at {root}: `git clone --filter=blob:none <its url> {root}`")]
    probes = [Probe("vEcoli checkout", True, str(root))]
    python = root / ".venv" / "bin" / "python"
    if not python.is_file():
        probes.append(Probe("vEcoli venv", False, f"no {python}: run `uv sync --frozen --extra dev` in {root}"))
    else:
        # Read the version from the venv's own marker rather than running it: a probe must not execute code
        # from another project to find out whether that project is installed.
        found = next((p.name for p in (root / ".venv" / "lib").glob("python*")), "unknown")
        wanted = f"python{VECOLI_PYTHON.rsplit('.', 1)[0]}"
        probes.append(
            Probe(f"vEcoli venv on {VECOLI_PYTHON}", found == wanted, f"{found} (expected {wanted})", ours=False)
        )
        # The folder appears the moment `uv sync` starts and the packages land over the following minutes, so
        # a probe that stops at the folder says "ready" while 293 packages are still downloading. Measured
        # 2026-12-27: it reported 7/7 mid-install. Count what is actually in there.
        packages = root / ".venv" / "lib" / found / "site-packages"
        installed = len([p for p in packages.iterdir() if not p.name.startswith("_")]) if packages.is_dir() else 0
        probes.append(
            Probe(
                "vEcoli packages installed",
                installed >= VECOLI_PACKAGES,
                f"{installed} in site-packages"
                + (
                    ""
                    if installed >= VECOLI_PACKAGES
                    else f", expected about {VECOLI_PACKAGES}: `uv sync` is unfinished or failed"
                ),
            )
        )
    for tool, why in (("java", "Nextflow runs on it"), ("nextflow", "it runs vEcoli's workflow")):
        where = shutil.which(tool)
        probes.append(Probe(f"vEcoli needs {tool}", where is not None, where or f"not on PATH, and {why}"))
    return probes


def report(probes: list[Probe], out=sys.stdout) -> int:
    """Print every probe and return the exit status.

    Args:
        probes: Everything looked for, in the order to print it.
        out: Where to write.

    Returns:
        1 when something belonging to THIS repository is missing, otherwise 0. A missing outside tool is
        reported and forgiven: not having cloned vEcoli yet is a state of the work, not a broken environment.
    """
    broken = [p for p in probes if not p.found and p.ours]
    missing_outside = [p for p in probes if not p.found and not p.ours]
    for probe in probes:
        print(f"  {'ok  ' if probe.found else 'MISS'}  {probe.name:32} {probe.detail}", file=out)
    print(
        f"\nenvironments: {sum(p.found for p in probes)}/{len(probes)} present, "
        f"{len(broken)} missing here, {len(missing_outside)} missing outside this repository",
        file=out,
    )
    return 1 if broken else 0


def main(argv: list[str] | None = None) -> int:
    """Probe this project's environment and vEcoli's, and report what is missing."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--vecoli", type=Path, default=ROOT.parent / "vecoli", help="the vEcoli checkout")
    args = parser.parse_args(argv)
    return report(our_python() + vecoli(args.vecoli))


if __name__ == "__main__":
    sys.exit(main())
