"""Run the repo's snapshot builder on the VM, taking the run's start from the setup script's own mtime."""

import pathlib
import runpy
import sys

start = pathlib.Path("/content/setup_vecoli.sh").stat().st_mtime
sys.argv = [
    "colab_snapshot.py",
    "/content/vecoli/out",
    "/content/vecoli/configs",
    "/content/vecoli-setup.log",
    "--since",
    str(start),
    "--out",
    "/content/snapshot.tar.gz",
]
try:
    runpy.run_path("/content/colab_snapshot.py", run_name="__main__")
except SystemExit as done:
    print("exit", done.code)
