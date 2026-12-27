"""The snapshot builder, against folders the test makes. No VM, no network (rule 7)."""

import io
import os
import sys
import tarfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "colab"))

from colab_snapshot import MAX_FILE, main, pack, produced, report  # noqa: E402


def make(path: Path, text: str = "x", age_s: float = 0.0) -> Path:
    """A file with a chosen age, so the mtime rule can be tested without waiting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    when = time.time() - age_s
    os.utime(path, (when, when))
    return path


def test_a_file_older_than_the_run_is_left_out(tmp_path):
    # It was in the checkout before the run began: it is not a result.
    make(tmp_path / "old.csv", age_s=3600)
    make(tmp_path / "new.csv")
    found = produced([tmp_path], since=time.time() - 60)
    assert [p.name for p in found] == ["new.csv"]


def test_a_file_named_directly_is_always_taken(tmp_path):
    # The log is what a caller follows: its age must not decide whether it travels.
    log = make(tmp_path / "run.log", age_s=99999)
    assert produced([log], since=time.time()) == [log]


def test_an_intermediate_too_large_is_left_out(tmp_path):
    make(tmp_path / "huge.csv", text="x" * (MAX_FILE + 1))
    make(tmp_path / "small.csv")
    assert [p.name for p in produced([tmp_path], since=0)] == ["small.csv"]


def test_only_kinds_worth_keeping_travel(tmp_path):
    for name in ("a.csv", "b.png", "c.parquet", "d.so", "e.json"):
        make(tmp_path / name)
    assert sorted(p.name for p in produced([tmp_path], since=0)) == ["a.csv", "b.png", "e.json"]


def test_the_folders_never_worth_packing_are_skipped(tmp_path):
    make(tmp_path / ".git" / "config.json")
    make(tmp_path / ".venv" / "thing.json")
    make(tmp_path / "__pycache__" / "x.json")
    make(tmp_path / ".nextflow" / "history.json")
    make(tmp_path / "real.json")
    assert [p.name for p in produced([tmp_path], since=0)] == ["real.json"]


def test_the_order_is_stable(tmp_path):
    for name in ("z.csv", "a.csv", "m.csv"):
        make(tmp_path / name)
    assert produced([tmp_path], since=0) == produced([tmp_path], since=0)


def test_the_archive_keeps_the_absolute_layout(tmp_path):
    kept = make(tmp_path / "out" / "result.csv", text="value")
    out = tmp_path / "snap.tar.gz"
    assert pack([kept], out) == out.stat().st_size
    with tarfile.open(out) as tar:
        assert tar.getnames() == [str(kept).lstrip("/")]
        assert tar.extractfile(tar.getnames()[0]).read() == b"value"


def test_the_report_shows_the_end_of_the_newest_log(tmp_path):
    make(tmp_path / "old.log", text="vecchio\n", age_s=600)
    make(tmp_path / "new.log", text="riga uno\nriga due\n")
    out = io.StringIO()
    report(produced([tmp_path], since=0), 123, out=out)
    said = out.getvalue()
    assert "riga due" in said
    assert "vecchio" not in said


def test_nothing_produced_yet_is_not_an_empty_archive(tmp_path):
    # An empty archive downloaded over a good one would destroy the last known state.
    assert main([str(tmp_path), "--since", str(time.time()), "--out", str(tmp_path / "s.tar.gz")]) == 1
    assert not (tmp_path / "s.tar.gz").exists()


def test_the_command_writes_the_archive(tmp_path):
    make(tmp_path / "out" / "r.csv")
    out = tmp_path / "s.tar.gz"
    assert main([str(tmp_path), "--since", "0", "--out", str(out)]) == 0
    assert out.stat().st_size > 0
