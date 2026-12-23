#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
"""Put a GSI into Samsung's stock super image, changing only the system slot.

The partition table, Samsung's header at the start of super, vendor, product and
odm stay byte for byte the same. The GSI must fit in the stock system slot.

Usage: lz4 -dc super.img.lz4 | make-gsi-super.py GSI.img OUTPUT.img
       lz4 -dc super.img.lz4 | make-gsi-super.py --check GSI.img OUTPUT.img
"""
import hashlib
import os
import struct
import sys

SPARSE_MAGIC = 0xED26FF3A
RAW, DONT_CARE = 0xCAC1, 0xCAC3
BLOCK = 4096
MAX_CHUNK = 16384          # blocks; the largest chunk in Samsung's own image
LP_HEADER = 0x3000         # first copy of the logical partition table
SECTOR = 512


def read_exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        sys.exit("error: input ended too early")
    return data


def sparse_blocks(stream):
    """Yield (block number, data) for all stored blocks, then (total, None)."""
    header = struct.unpack("<IHHHHIIII", read_exact(stream, 28))
    if header[0] != SPARSE_MAGIC or header[3:6] != (28, 12, BLOCK):
        sys.exit("error: not the expected sparse format")
    block = 0
    for _ in range(header[7]):
        kind, _, count, _ = struct.unpack("<HHII", read_exact(stream, 12))
        if kind == RAW:
            for done in range(0, count, 256):
                step = min(256, count - done)
                yield block + done, read_exact(stream, step * BLOCK)
        elif kind != DONT_CARE:
            sys.exit(f"error: unexpected chunk type {kind:#x}")
        block += count
    if block != header[6]:
        sys.exit("error: wrong number of blocks")
    yield block, None


def system_slot(head):
    """Return (first block, block count) of system from the partition table."""
    if head[LP_HEADER:LP_HEADER + 4] != b"0PLA":
        sys.exit("error: partition table not found")
    header_size = struct.unpack_from("<I", head, LP_HEADER + 8)[0]
    tables = LP_HEADER + header_size
    parts = struct.unpack_from("<III", head, LP_HEADER + 80)
    extents = struct.unpack_from("<III", head, LP_HEADER + 92)
    for i in range(parts[1]):
        name, _, first, count, _ = struct.unpack_from(
            "<36sIIII", head, tables + parts[0] + i * parts[2])
        if name.rstrip(b"\0") == b"system":
            if count != 1:
                sys.exit("error: system is split into several pieces")
            sectors, kind, start, _ = struct.unpack_from(
                "<QIQI", head, tables + extents[0] + first * extents[2])
            if kind or start * SECTOR % BLOCK or sectors * SECTOR % BLOCK:
                sys.exit("error: unexpected system slot")
            return start * SECTOR // BLOCK, sectors * SECTOR // BLOCK
    sys.exit("error: no system partition")


def merged(stock, gsi_path):
    """Yield the stock blocks with the system slot replaced by the GSI."""
    gsi_blocks, rest = divmod(os.path.getsize(gsi_path), BLOCK)
    if rest:
        sys.exit("error: GSI size is not a multiple of 4096")
    head, slot, written = b"", None, False

    def gsi():
        with open(gsi_path, "rb") as image:
            for block in range(0, gsi_blocks, 256):
                step = min(256, gsi_blocks - block)
                yield slot[0] + block, read_exact(image, step * BLOCK)

    for block, data in stock:
        if slot is None:
            if data is None or block != len(head) // BLOCK:
                sys.exit("error: partition table not at the start")
            head += data
            if len(head) >= 16 * BLOCK:
                slot = system_slot(head)
                print(f"system slot: block {slot[0]}, {slot[1]} blocks; "
                      f"GSI: {gsi_blocks} blocks", file=sys.stderr)
                if gsi_blocks > slot[1]:
                    sys.exit("error: the GSI does not fit")
                if len(head) // BLOCK > slot[0]:
                    sys.exit("error: system starts too early")
                yield 0, head
            continue
        end = slot[0] + slot[1]
        if not written and block >= slot[0]:
            yield from gsi()
            written = True
        if data is None:
            yield block, None
            return
        # Keep only the parts of this piece that lie outside the system slot.
        before = max(0, min(len(data) // BLOCK, slot[0] - block))
        if before:
            yield block, data[:before * BLOCK]
        after = max(0, end - block)
        if block + len(data) // BLOCK > end:
            yield block + after, data[after * BLOCK:]


def write_sparse(pieces, path):
    with open(path, "wb") as out:
        out.write(bytes(28))
        chunks, position, start, buffer = 0, 0, 0, bytearray()

        def flush():
            nonlocal chunks, buffer
            for i in range(0, len(buffer), MAX_CHUNK * BLOCK):
                part = buffer[i:i + MAX_CHUNK * BLOCK]
                out.write(struct.pack("<HHII", RAW, 0, len(part) // BLOCK,
                                      len(part) + 12))
                out.write(part)
                chunks += 1
            buffer = bytearray()

        for block, data in pieces:
            if block < position:
                sys.exit("error: blocks out of order")
            if block > position or data is None:
                flush()
            if block > position:
                out.write(struct.pack("<HHII", DONT_CARE, 0, block - position, 12))
                chunks += 1
                position = block
            if data is None:
                break
            buffer += data
            position += len(data) // BLOCK
            if len(buffer) >= MAX_CHUNK * BLOCK:
                keep = buffer[MAX_CHUNK * BLOCK:]
                buffer = buffer[:MAX_CHUNK * BLOCK]
                flush()
                buffer = keep
        out.seek(0)
        out.write(struct.pack("<IHHHHIIII", SPARSE_MAGIC, 1, 0, 28, 12, BLOCK,
                              position, chunks, 0))


def digests(pieces, slot):
    """Hash the contents of system, and everything else with its position."""
    system, other, total = hashlib.sha256(), hashlib.sha256(), 0
    for block, data in pieces:
        if data is None:
            total = block
            break
        for i in range(0, len(data), BLOCK):
            number = block + i // BLOCK
            page = data[i:i + BLOCK]
            if slot[0] <= number < slot[0] + slot[1]:
                system.update(page)
            else:
                other.update(number.to_bytes(8, "little") + page)
    return system.hexdigest(), other.hexdigest(), total


def check(stock, gsi_path, path):
    with open(path, "rb") as image:
        head = b""
        for _, data in sparse_blocks(image):
            head += data
            if len(head) >= 16 * BLOCK:
                break
    slot = system_slot(head)
    with open(path, "rb") as image:
        new = digests(sparse_blocks(image), slot)
        if image.read(1):
            sys.exit("error: extra data at the end")
    old = digests(sparse_blocks(stock), slot)
    with open(gsi_path, "rb") as image:
        gsi = hashlib.file_digest(image, "sha256").hexdigest()
    results = {"system is exactly the GSI": new[0] == gsi,
               "everything else is stock": new[1] == old[1],
               "same total size": new[2] == old[2]}
    for name, good in results.items():
        print("OK  " if good else "FAIL", name)
    return 0 if all(results.values()) else 1


def main():
    args = sys.argv[1:]
    checking = args[:1] == ["--check"]
    if checking:
        args = args[1:]
    if len(args) != 2:
        sys.exit(__doc__)
    if checking:
        return check(sys.stdin.buffer, *args)
    if os.path.exists(args[1]):
        sys.exit("error: the output file already exists")
    write_sparse(merged(sparse_blocks(sys.stdin.buffer), args[0]), args[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
