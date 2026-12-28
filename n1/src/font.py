#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (c) 2026 Akashic-archives
"""Turn a monospace BDF font (up to 16 pixels wide) into a C header.

Usage: font.py FONT.bdf > font.h
"""
import sys

width = height = code = rows = None
glyphs = {}
for line in open(sys.argv[1], encoding="latin-1"):
    word, *rest = line.split() or [""]
    if word == "FONTBOUNDINGBOX":
        width, height = int(rest[0]), int(rest[1])
    elif word == "ENCODING":
        code = int(rest[0])
    elif word == "BITMAP":
        rows = []
    elif word == "ENDCHAR":
        if len(rows) != height:
            sys.exit(f"error: character {code} does not fill the whole box")
        if 32 <= code <= 0xFFFF:
            glyphs[code] = rows
        rows = None
    elif rows is not None:
        # Every line is stored as 16 bits, the first pixel in the highest bit.
        rows.append(int(word, 16) << (16 - 4 * len(word)))
if not glyphs or width > 16:
    sys.exit("error: no usable characters, or too wide")

print("// Made by font.py. Font: Terminus, SIL Open Font License 1.1.")
print(f"enum {{ FONT_W = {width}, FONT_H = {height}, FONT_COUNT = {len(glyphs)} }};")
print("static const struct { uint16_t code, rows[FONT_H]; } font[FONT_COUNT] = {")
for code in sorted(glyphs):
    print(f"  {{{code}, {{{','.join(map(str, glyphs[code]))}}}}},")
print("};")
