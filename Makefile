# The project's commands. `make` alone lists them.
# Every rule a CLAUDE.md states and a command can decide is checked here, so a rule is never only an intention.

.PHONY: help check lint env structure rules findings test audit data-sets data data-size data-clean

help:  # list the commands
	@grep -hE '^[a-z][a-z-]*:.*#' $(MAKEFILE_LIST) | sed 's/:.*#/\t/' | expand -t24

check: lint structure rules findings test  # everything that must pass before a commit

lint:  # the lockfile is in step, and the code is linted and formatted
	uv lock --check
	uv run ruff check
	uv run ruff format --check

env:  # can this machine run what the current phase needs, and what is missing
	uv run python scripts/checks/check_environments.py

structure:  # folders, public surface and depth, against the rules of CLAUDE.md
	python3 scripts/checks/structure_check.py

rules:  # every path and target a CLAUDE.md names still exists
	python3 scripts/checks/rules_check.py

findings:  # every entry of the notebook is whole and its source resolves
	python3 scripts/checks/findings.py check

test:  # the project's own tests
	uv run pytest -q

audit:  # ask of the results already on disk what is questionable about them
	uv run python scripts/audit/stimulation_power.py --gene TNFRSF1A
	uv run python scripts/audit/neighbour_lift.py --readout PLEKHG6 --of TNFRSF1A \
	  --progress data/phase1/plekhg6_lift.csv
	uv run python scripts/audit/agreement_spread.py data/phase1/agreement_baseline_resting.csv
	uv run python scripts/audit/pathway_enrichment.py data/phase1/agreement_baseline_resting.csv

data-sets:  # the gene sets the audits test against: 296 KB from Reactome, CC0, not committed
	mkdir -p data/reactome
	curl -sL -o data/reactome/ReactomePathways.gmt.zip \
	  https://reactome.org/download/current/ReactomePathways.gmt.zip
	cd data/reactome && unzip -o -q ReactomePathways.gmt.zip

data:  # fetch the large files a phase needs, resuming; nothing is fetched twice
	uv run python scripts/data/activation_matrix.py --condition re-stimulated
	uv run python scripts/data/activation_matrix.py --condition resting

data-size:  # what data/ is costing right now, largest first
	@du -h -d 2 data 2>/dev/null | sort -rh | head -15 || echo "no data/ yet"

data-clean:  # give the disk back: delete only what `make data` can fetch again
	@find data -name '*.h5Seurat' -o -name '*.raw.partial' | xargs -r du -h
	@find data -name '*.h5Seurat' -o -name '*.raw.partial' | xargs -r rm -f
	@echo 'gone. make data fetches them again, resuming and CRC-checked.'
