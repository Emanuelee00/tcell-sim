# The project's commands. `make` alone lists them.
# Every rule a CLAUDE.md states and a command can decide is checked here, so a rule is never only an intention.

.PHONY: help check lint structure rules findings test

help:  # list the commands
	@grep -hE '^[a-z][a-z-]*:.*#' $(MAKEFILE_LIST) | sed 's/:.*#/\t/' | expand -t24

check: lint structure rules findings test  # everything that must pass before a commit

lint:  # the lockfile is in step, and the code is linted and formatted
	uv lock --check
	uv run ruff check
	uv run ruff format --check

structure:  # folders, public surface and depth, against the rules of CLAUDE.md
	python3 scripts/structure_check.py

rules:  # every path and target a CLAUDE.md names still exists
	python3 scripts/rules_check.py

findings:  # every entry of the notebook is whole and its source resolves
	python3 scripts/findings.py check

test:  # the project's own tests
	@echo "no tests yet: phase 0 ends with a test that the environments work (TECH_DEBT.md)"
