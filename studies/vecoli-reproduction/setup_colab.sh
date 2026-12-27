#!/bin/bash
# Build vEcoli on a fresh Colab CPU VM and run the two_generations workflow.
#
# This is the exact recipe that produced results.md on 27 December 2026, kept here because the VM
# it ran on no longer exists and a result nobody can rebuild is not a result.
#
#   colab new -s vecoli
#   colab upload -s vecoli studies/vecoli-reproduction/setup_colab.sh /content/setup_vecoli.sh
#   # then, from a colab exec, detach it so the websocket closing does not kill the run:
#   #   nohup bash /content/setup_vecoli.sh > /content/vecoli-setup.log 2>&1 &
#
# It takes about 25 minutes to install and 88 minutes to run. Pull results while it goes with
# scripts/colab/colab_pull.sh -- a Colab VM can disappear at any moment.
set -x
cd /content

echo "=== 1. uv self update (Colab ships 0.13.17, which does not know Python 3.14.11) ==="
uv self update || pip install -U uv
uv --version

echo "=== 2. nextflow launcher ==="
# get.nextflow.io IS the launcher: it downloads the jar on first run and re-executes itself.
curl -fsSL https://get.nextflow.io -o /usr/local/bin/nextflow
chmod +x /usr/local/bin/nextflow
export NXF_VER=25.10.4
nextflow -version

echo "=== 3. clone vEcoli ==="
[ -d /content/vecoli ] || git clone --filter=blob:none https://github.com/CovertLab/vEcoli.git /content/vecoli
cd /content/vecoli
git rev-parse --short HEAD
du -sh /content/vecoli

echo "=== 4. uv sync (293 packages, Python 3.14.11 exactly) ==="
uv sync --frozen --extra dev
ls .venv/lib/python3.14/site-packages | wc -l

echo "=== 5. only 2 cores here, and parca asks for 3 ==="
# Nextflow compares a task's declared cpus with the machine and fails the task if it asks for more.
python3 - <<'PY'
import json

path = "/content/vecoli/configs/two_generations.json"
config = json.load(open(path))
before = dict(config["parca_options"])
config["parca_options"]["cpus"] = 2
json.dump(config, open(path, "w"), indent=4)
print("parca_options before:", before, "-> after:", config["parca_options"])
PY

echo "=== 6. run ==="
date -Is
export PATH=/usr/local/bin:$PATH
uv run --env-file .env runscripts/workflow.py --config configs/two_generations.json
echo "EXIT=$?"
date -Is
echo "=== FINITO ==="
