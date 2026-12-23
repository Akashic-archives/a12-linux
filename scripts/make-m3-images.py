#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Make the M3 test images from stock images. Works on PC files only.

Usage: make-m3-images.py STOCK_VBMETA STOCK_BOOT OUTPUT_DIR

vbmeta-noverify.img  stock vbmeta with the two AVB "do not verify" flags set
boot-label.img       stock boot with one extra kernel command line word, which
                     Android shows as the property ro.boot.a12test
boot-padding.img     stock boot with one byte changed in the unused space after
                     the header; kernel, ramdisk and command line stay identical
"""
import pathlib
import struct
import sys

# AvbVBMetaImageHeader (external/avb/libavb): big-endian 32-bit flags at 120
AVB_MAGIC, AVB_FLAGS_OFFSET = b"AVB0", 120
HASHTREE_DISABLED, VERIFICATION_DISABLED = 1, 2

# boot_img_hdr_v2 (system/tools/mkbootimg): cmdline is 512 bytes at offset 64
BOOT_MAGIC, VERSION_OFFSET, CMDLINE_OFFSET, CMDLINE_SIZE = b"ANDROID!", 40, 64, 512
LABEL = b" androidboot.a12test=1"

# The header is padded with zeros to one page; nothing reads the padding
PAGE_SIZE_OFFSET, HEADER_SIZE_OFFSET = 36, 1644


def patch_vbmeta(stock):
    if stock[:4] != AVB_MAGIC:
        sys.exit("not a vbmeta image")
    image = bytearray(stock)
    if struct.unpack_from(">I", image, AVB_FLAGS_OFFSET)[0] != 0:
        sys.exit("vbmeta flags are not 0: this is not the stock image")
    struct.pack_into(">I", image, AVB_FLAGS_OFFSET, HASHTREE_DISABLED | VERIFICATION_DISABLED)
    return bytes(image)


def patch_boot(stock):
    if stock[:8] != BOOT_MAGIC or struct.unpack_from("<I", stock, VERSION_OFFSET)[0] != 2:
        sys.exit("not a version 2 boot image")
    old = stock[CMDLINE_OFFSET:CMDLINE_OFFSET + CMDLINE_SIZE].rstrip(b"\0")
    new = old + LABEL
    if LABEL.strip() in old or len(new) >= CMDLINE_SIZE:
        sys.exit("command line already labelled or too long")
    image = bytearray(stock)
    image[CMDLINE_OFFSET:CMDLINE_OFFSET + CMDLINE_SIZE] = new.ljust(CMDLINE_SIZE, b"\0")
    return bytes(image)


def patch_boot_padding(stock):
    if stock[:8] != BOOT_MAGIC or struct.unpack_from("<I", stock, VERSION_OFFSET)[0] != 2:
        sys.exit("not a version 2 boot image")
    page_size = struct.unpack_from("<I", stock, PAGE_SIZE_OFFSET)[0]
    header_size = struct.unpack_from("<I", stock, HEADER_SIZE_OFFSET)[0]
    if any(stock[header_size:page_size]):
        sys.exit("header padding is not empty")
    image = bytearray(stock)
    image[page_size - 1] = 1
    return bytes(image)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for source, name, patch in ((sys.argv[1], "vbmeta-noverify.img", patch_vbmeta),
                                (sys.argv[2], "boot-label.img", patch_boot),
                                (sys.argv[2], "boot-padding.img", patch_boot_padding)):
        stock = pathlib.Path(source).read_bytes()
        image = patch(stock)
        assert len(image) == len(stock)
        (out / name).write_bytes(image)
        changed = [i for i in range(len(stock)) if stock[i] != image[i]]
        print(f"{name}: {len(image)} bytes, {len(changed)} changed, "
              f"offsets {changed[0]}-{changed[-1]}")


if __name__ == "__main__":
    main()
