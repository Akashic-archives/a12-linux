#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
"""Turn the phone's screen memory into a PNG picture.

Usage: ssh ... root@172.16.42.1 'head -c 4710400 /dev/fb0' | screenshot.py OUTPUT.png
"""
import struct
import sys
import zlib

WIDTH, HEIGHT, LINE = 720, 1600, 2944       # measured on the phone with fbtest

data = sys.stdin.buffer.read(LINE * HEIGHT)
if len(data) != LINE * HEIGHT:
    sys.exit(f"error: got {len(data)} bytes, expected {LINE * HEIGHT}")
picture = bytearray()
for y in range(HEIGHT):
    line = data[y * LINE:y * LINE + WIDTH * 4]
    rgb = bytearray(WIDTH * 3)
    for part in range(3):
        rgb[part::3] = line[part::4]
    picture += b"\0" + rgb


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


with open(sys.argv[1], "wb") as out:
    out.write(b"\x89PNG\r\n\x1a\n")
    out.write(chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)))
    out.write(chunk(b"IDAT", zlib.compress(bytes(picture))) + chunk(b"IEND", b""))
