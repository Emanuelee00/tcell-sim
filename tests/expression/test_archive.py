"""The streaming extractor: it must resume, and it must refuse a file that does not check out."""

from __future__ import annotations

import random
import sys
import zipfile
import zlib
from pathlib import Path

import pytest

from tcell_sim.expression.archive import DEFLATED, Member, download, locate

#: Deliberately hard to compress, so the deflated member stays long enough to need several chunks
#: and to be resumable half way: a repeating string would deflate to under a hundred bytes and the
#: resumption test would silently test nothing.
BIG = random.Random(0).randbytes(32768)


@pytest.fixture
def archive(tmp_path: Path) -> Path:
    """A real zip holding one deflated member and one stored member."""
    path = tmp_path / "small.zip"
    with zipfile.ZipFile(path, "w") as handle:
        handle.writestr("folder/big.bin", BIG, compress_type=zipfile.ZIP_DEFLATED)
        handle.writestr("folder/plain.txt", b"no compression here", compress_type=zipfile.ZIP_STORED)
    return path


def _url(path: Path) -> str:
    """fsspec reads a local file through the same interface as a remote one."""
    return str(path)


@pytest.fixture(autouse=True)
def _local_filesystem(monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the module's `https` filesystem at the local one, so no test touches the network."""
    import fsspec

    module = sys.modules["tcell_sim.expression.archive"]
    local = fsspec.filesystem("file")
    monkeypatch.setattr(module.fsspec, "filesystem", lambda _protocol: local)


def test_locate_finds_the_data_offset_past_the_local_header(archive: Path) -> None:
    member = locate(_url(archive), "folder/big.bin")
    assert member.name == "folder/big.bin"
    assert member.method == DEFLATED
    assert member.size == len(BIG)
    assert member.compressed > 0
    raw = archive.read_bytes()[member.offset : member.offset + member.compressed]
    assert zlib.decompress(raw, -zlib.MAX_WBITS) == BIG


def test_locate_refuses_a_member_the_archive_does_not_hold(archive: Path) -> None:
    with pytest.raises(KeyError):
        locate(_url(archive), "folder/absent.bin")


def test_download_inflates_a_deflated_member(archive: Path, tmp_path: Path) -> None:
    member = locate(_url(archive), "folder/big.bin")
    out = download(_url(archive), member, tmp_path / "out" / "big.bin")
    assert out.read_bytes() == BIG


def test_download_copies_a_stored_member(archive: Path, tmp_path: Path) -> None:
    member = locate(_url(archive), "folder/plain.txt")
    out = download(_url(archive), member, tmp_path / "plain.txt")
    assert out.read_bytes() == b"no compression here"


def test_download_leaves_no_partial_behind(archive: Path, tmp_path: Path) -> None:
    member = locate(_url(archive), "folder/big.bin")
    out = download(_url(archive), member, tmp_path / "big.bin")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["big.bin", "small.zip"]
    assert out.is_file()


def test_download_writes_the_raw_bytes_chunk_by_chunk(archive: Path, tmp_path: Path) -> None:
    """A kill between chunks must leave the chunks already received on disk, not in memory."""
    member = locate(_url(archive), "folder/big.bin")
    out = tmp_path / "big.bin"
    raw = tmp_path / "big.bin.raw.partial"
    seen: list[int] = []

    import fsspec

    local = fsspec.filesystem("file")
    original = local.cat_file

    def watched(url: str, start: int, end: int) -> bytes:
        seen.append(raw.stat().st_size if raw.is_file() else 0)
        return original(url, start=start, end=end)

    local.cat_file = watched  # type: ignore[method-assign]
    try:
        download(_url(archive), member, out, chunk=64)
    finally:
        local.cat_file = original  # type: ignore[method-assign]
    # Every request after the first saw the previous one already on disk.
    assert seen[0] == 0
    assert seen == sorted(seen)
    assert seen[-1] > 0
    assert out.read_bytes() == BIG


def test_download_resumes_from_what_a_killed_run_left(archive: Path, tmp_path: Path) -> None:
    member = locate(_url(archive), "folder/big.bin")
    out = tmp_path / "big.bin"
    raw = tmp_path / "big.bin.raw.partial"
    whole = archive.read_bytes()[member.offset : member.offset + member.compressed]
    raw.write_bytes(whole[: member.compressed // 2])
    asked: list[tuple[int, int]] = []

    import fsspec

    local = fsspec.filesystem("file")
    original = local.cat_file

    def watched(url: str, start: int, end: int) -> bytes:
        asked.append((start, end))
        return original(url, start=start, end=end)

    local.cat_file = watched  # type: ignore[method-assign]
    try:
        download(_url(archive), member, out, chunk=1024)
    finally:
        local.cat_file = original  # type: ignore[method-assign]
    assert asked[0][0] == member.offset + member.compressed // 2
    assert out.read_bytes() == BIG


def test_download_returns_at_once_when_the_file_is_already_there(archive: Path, tmp_path: Path) -> None:
    member = locate(_url(archive), "folder/big.bin")
    out = tmp_path / "big.bin"
    out.write_bytes(BIG)

    import fsspec

    local = fsspec.filesystem("file")
    original = local.cat_file
    local.cat_file = lambda *a, **k: pytest.fail("asked for bytes it already had")  # type: ignore[method-assign]
    try:
        assert download(_url(archive), member, out) == out
    finally:
        local.cat_file = original  # type: ignore[method-assign]


def test_download_refuses_a_raw_file_longer_than_the_member(archive: Path, tmp_path: Path) -> None:
    member = locate(_url(archive), "folder/big.bin")
    raw = tmp_path / "big.bin.raw.partial"
    raw.write_bytes(b"\x00" * (member.compressed + 1))
    with pytest.raises(ValueError, match="longer than"):
        download(_url(archive), member, tmp_path / "big.bin")


def test_download_refuses_a_member_whose_crc_does_not_match(archive: Path, tmp_path: Path) -> None:
    found = locate(_url(archive), "folder/big.bin")
    member = Member(
        name=found.name,
        offset=found.offset,
        compressed=found.compressed,
        size=found.size,
        method=found.method,
        crc=found.crc ^ 0xFFFF,
    )
    with pytest.raises(ValueError, match="CRC"):
        download(_url(archive), member, tmp_path / "big.bin")
    assert not (tmp_path / "big.bin").exists()
    assert not (tmp_path / "big.bin.partial").exists()


def test_download_refuses_a_member_whose_length_does_not_match(archive: Path, tmp_path: Path) -> None:
    found = locate(_url(archive), "folder/big.bin")
    member = Member(
        name=found.name,
        offset=found.offset,
        compressed=found.compressed,
        size=found.size + 1,
        method=found.method,
        crc=found.crc,
    )
    with pytest.raises(ValueError, match="not"):
        download(_url(archive), member, tmp_path / "big.bin")
    assert not (tmp_path / "big.bin").exists()


def test_download_refuses_a_method_it_cannot_undo(archive: Path, tmp_path: Path) -> None:
    found = locate(_url(archive), "folder/big.bin")
    member = Member(
        name=found.name,
        offset=found.offset,
        compressed=found.compressed,
        size=found.size,
        method=12,
        crc=found.crc,
    )
    with pytest.raises(NotImplementedError, match="method 12"):
        download(_url(archive), member, tmp_path / "big.bin")
