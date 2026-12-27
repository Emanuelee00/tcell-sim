"""Writing and reading results as Parquet: the one file other projects read.

A result leaves this project as a file, never as an import. That boundary is in CLAUDE.md and it is
the reason this package exists: ms-contradictions reads what is written here, and a person can open
the same file before any code does.

Every row carries its provenance -- `measured`, `learned` or `simulated` -- and every file carries,
in its own metadata, the source the numbers came from and the threshold they were filtered at.
"""

from tcell_sim.results.table import PROVENANCE, SCHEMA, read, rows, write

__all__ = ["PROVENANCE", "SCHEMA", "read", "rows", "write"]
