"""Pull one large member out of a remote zip archive, a piece at a time, so a kill loses nothing.

`activation.fetch` reads a 210 KB table out of the Zenodo archive with `zipfile.read`, which holds
the whole member in memory. That is right for a table and wrong for the two matrices in the same
archive: `HuTcellsCRISPRaPerturbSeq_Re-stimulated.h5Seurat` is 1,413.38 MB uncompressed and
1,364.11 MB deflated, and the machine this runs on has 8.73 GB of RAM.

A deflate stream cannot be restarted in the middle, so the resumable unit is **the compressed bytes**,
not the decompressed ones. This module fetches them by HTTP range into `<out>.raw.partial`, appending
and flushing as it goes and resuming from whatever that file already holds, and only then inflates
them into `<out>.partial` and renames it. A finished name therefore means a finished file
(CLAUDE.md rule 14), and a dropped connection costs the last chunk, not the last hour.

Why not `fsspec` here, as everywhere else: its file object buffers and seeks for a caller that wants
random access, and what this wants is the opposite -- one forward pass whose position on disk is the
only state worth keeping.
"""

from __future__ import annotations

import struct
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

import fsspec

#: How many bytes to ask for in one range request. Large enough that the per-request cost is noise,
#: small enough that a failure throws away seconds, not minutes.
CHUNK = 8 * 1024 * 1024

#: The deflate method, the only one these archives use for a member worth streaming.
DEFLATED = 8


@dataclass(frozen=True)
class Member:
    """Where one member's bytes sit in the archive, and how they are packed.

    Attributes:
        name: The member's path inside the archive.
        offset: The byte offset of the member's *data*, past its local header.
        compressed: How many bytes of data there are.
        size: How many bytes they inflate to.
        method: The zip compression method: 0 stored, 8 deflated.
        crc: The CRC-32 the archive claims for the inflated bytes.
    """

    name: str
    offset: int
    compressed: int
    size: int
    method: int
    crc: int


def locate(url: str, name: str) -> Member:
    """Find one member in a remote archive without reading its data.

    Reads the central directory over range requests, then the member's local header, because the
    local header's extra field has its own length and the data begin after it.

    Args:
        url: The archive. Must be served by something that answers range requests.
        name: The member's path inside the archive.

    Returns:
        Where that member's data begin and how they are packed.

    Raises:
        KeyError: If the archive does not hold that member.
        OSError: If the archive cannot be read.
        ValueError: If the local header is not a local header, which means the offset is wrong.
    """
    with fsspec.filesystem("https").open(url, "rb") as remote:
        with zipfile.ZipFile(remote) as archive:
            info = archive.getinfo(name)
        remote.seek(info.header_offset)
        header = remote.read(30)
        signature, _, _, _, _, _, crc, compressed, size, name_len, extra_len = struct.unpack("<IHHHHHIIIHH", header)
        if signature != 0x04034B50:
            raise ValueError(f"no local header at offset {info.header_offset} for {name}")
    return Member(
        name=name,
        offset=info.header_offset + 30 + name_len + extra_len,
        # The local header may carry zeros and defer the real sizes to the data descriptor; the
        # central directory's copy is the one that is always filled in.
        compressed=info.compress_size,
        size=info.file_size,
        method=info.compress_type,
        crc=crc if crc else info.CRC,
    )


def download(url: str, member: Member, out: Path, chunk: int = CHUNK) -> Path:
    """Fetch a member's compressed bytes, resuming, then inflate them into `out`.

    Writes `<out>.raw.partial` as it goes and resumes from its length, so a killed run re-asks only
    for what it never received. `out` itself appears only once the whole member is inflated and its
    CRC-32 matches, so nothing downstream can read a half file as a whole one.

    Args:
        url: The archive.
        member: The member to pull, as `locate` returns it.
        out: Where the inflated bytes go. Returned unchanged if it is already there and the right
            size, so a second call costs nothing.
        chunk: Bytes per range request.

    Returns:
        The path the inflated member now sits at.

    Raises:
        NotImplementedError: If the member is compressed by anything but deflate or stored.
        OSError: If the archive cannot be read or the disk cannot be written.
        ValueError: If the inflated bytes do not match the archive's CRC-32 or its stated length.
    """
    if member.method not in (0, DEFLATED):
        raise NotImplementedError(f"{member.name} uses zip method {member.method}")
    if out.is_file() and out.stat().st_size == member.size:
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.with_name(out.name + ".raw.partial")
    _pull(url, member, raw, chunk)
    _inflate(raw, member, out)
    raw.unlink()
    return out


def _pull(url: str, member: Member, raw: Path, chunk: int) -> None:
    """Append the member's compressed bytes to `raw` until it holds all of them."""
    have = raw.stat().st_size if raw.is_file() else 0
    if have > member.compressed:
        raise ValueError(f"{raw} is longer than {member.name}: delete it and start again")
    filesystem = fsspec.filesystem("https")
    while have < member.compressed:
        end = min(have + chunk, member.compressed)
        block = filesystem.cat_file(url, start=member.offset + have, end=member.offset + end)
        if not block:
            raise OSError(f"empty range {have}-{end} of {member.name}")
        # Opened, written and closed each time: the file on disk is the only progress record, so it
        # must be true after every chunk and not only after the loop (CLAUDE.md rule 14).
        with raw.open("ab") as handle:
            handle.write(block)
        have += len(block)


def _inflate(raw: Path, member: Member, out: Path) -> None:
    """Decompress `raw` into `out`, checking the archive's CRC-32 before the final name is used."""
    partial = out.with_name(out.name + ".partial")
    engine = zlib.decompressobj(-zlib.MAX_WBITS) if member.method == DEFLATED else None
    checksum = 0
    written = 0
    with raw.open("rb") as source, partial.open("wb") as sink:
        while block := source.read(CHUNK):
            plain = engine.decompress(block) if engine else block
            checksum = zlib.crc32(plain, checksum)
            written += len(plain)
            sink.write(plain)
        if engine:
            plain = engine.flush()
            checksum = zlib.crc32(plain, checksum)
            written += len(plain)
            sink.write(plain)
    if written != member.size:
        partial.unlink()
        raise ValueError(f"{member.name} inflated to {written} bytes, not {member.size}")
    if checksum != member.crc:
        partial.unlink()
        raise ValueError(f"{member.name} inflated to CRC {checksum:#x}, not {member.crc:#x}")
    partial.rename(out)
