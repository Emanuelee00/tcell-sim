"""Writing and reading a result as Parquet, with the provenance of every value on every row.

This is the file ms-contradictions reads. It is a file and not an import on purpose (CLAUDE.md,
"Where this project ends up"): a neurologist checking a verdict opens a file, and a function call
leaves nothing to open. Nothing here reads that project, and nothing there imports this one.

Every row carries `provenance`, one of `measured`, `learned` or `simulated` (CLAUDE.md rule 11). It
is a column and not a note in a README because a result travels: the moment two rows of different
provenance sit in one table, a label that lives anywhere but the row is a label that will be lost.

The format is Parquet because the result is columnar, typed and read by other tools -- vEcoli writes
its results the same way, and that is one of the few things taken from it. Written with pyarrow, the
reference implementation, Apache-2.0 like this project.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

#: The only values `provenance` may take. A number whose provenance is unknown does not enter a result.
PROVENANCE = ("measured", "learned", "simulated")

#: The columns every result carries, in this order.
SCHEMA = pa.schema(
    [
        pa.field("perturbed_gene", pa.string(), nullable=False),
        pa.field("condition", pa.string(), nullable=False),
        pa.field("responding_gene", pa.string(), nullable=False),
        pa.field("log2_fold_change", pa.float64(), nullable=False),
        pa.field("adjusted_p_value", pa.float64(), nullable=False),
        pa.field("provenance", pa.string(), nullable=False),
    ]
)


def rows(perturbed_gene: str, condition: str, effects, provenance: str = "measured") -> pa.Table:
    """Turn the effects of one perturbation into the table that gets written.

    Args:
        perturbed_gene: The gene that was perturbed.
        condition: The culture condition it was perturbed in.
        effects: What `tcell_sim.expression.effect` returned.
        provenance: Where these numbers come from; one of PROVENANCE.

    Returns:
        A pyarrow Table matching SCHEMA, one row per responding gene.

    Raises:
        ValueError: If `provenance` is not one of PROVENANCE, or `effects` is empty. An empty result
            is refused rather than written: a file of nothing read later looks like a gene with no
            effect, which is a different claim from a query that returned nothing.
    """
    if provenance not in PROVENANCE:
        raise ValueError(f"provenance must be one of {PROVENANCE}, not {provenance!r}")
    if not effects:
        raise ValueError(f"no effects to write for {perturbed_gene} in {condition}")
    return pa.table(
        {
            "perturbed_gene": [perturbed_gene] * len(effects),
            "condition": [condition] * len(effects),
            "responding_gene": [e.gene for e in effects],
            "log2_fold_change": [e.log_fc for e in effects],
            "adjusted_p_value": [e.adj_p_value for e in effects],
            "provenance": [provenance] * len(effects),
        },
        schema=SCHEMA,
    )


def write(table: pa.Table, path: Path, source: str, fdr: float) -> Path:
    """Write a result, carrying what is needed to judge it later.

    Args:
        table: What `rows` returned.
        path: Where to write. Its parent is created if missing.
        source: The URL or citation the numbers came from, stored in the file's own metadata so it
            travels with it: a result whose source lives only in a chat log has no source.
        fdr: The threshold the rows were filtered at, stored the same way. Without it, a count of
            rows cannot be compared with anyone else's.

    Returns:
        The path written.

    Raises:
        ValueError: If the table does not match SCHEMA.
    """
    if table.schema != SCHEMA:
        raise ValueError("this table does not match the result schema")
    path.parent.mkdir(parents=True, exist_ok=True)
    stamped = table.replace_schema_metadata(
        {
            "source": source,
            "fdr": str(fdr),
            "written": datetime.now(UTC).isoformat(timespec="seconds"),
            "tool": "tcell-sim",
        }
    )
    pq.write_table(stamped, path)
    return path


def read(path: Path) -> tuple[pa.Table, dict[str, str]]:
    """Read a result back, with the metadata that says where it came from.

    Args:
        path: A file `write` produced.

    Returns:
        The table, and its metadata as plain strings.

    Raises:
        ValueError: If the file does not match SCHEMA, which means it was not written by `write`
            or the schema has changed since. Either way the reader should not guess.
    """
    table = pq.read_table(path)
    if table.schema.remove_metadata() != SCHEMA:
        raise ValueError(f"{path} does not match the result schema")
    meta = table.schema.metadata or {}
    return table, {k.decode(): v.decode() for k, v in meta.items()}
