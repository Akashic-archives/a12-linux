# Flash log

One entry per flash attempt: date, image SHA-256, command, what the screen
showed, result.

## Flash 1 (M2): restore stock firmware

- Date: 2026-12-23
- Purpose: prove that stock firmware can be restored before trying anything custom
- Image: complete, unmodified A125FXXS6CXJ5 / A125FOJM6CXJ5 (region MWD)
- PIT: not sent. `HOME_CSC` has none, and all 54 entries of the phone's own PIT
  match Samsung's stock PIT.
- Not flashed: `param`, `omr` and `userdata` (not in Samsung's `download-list.txt`)
- Undo: repeat the same flash from Download mode; this is already stock firmware

| Package | Bytes | SHA-256 |
|---|---|---|
| BL | 1884348 | `61422af2879905d946ee90cbf05224c1b05a1397ebc7405d4d75ab0405cbc64e` |
| AP | 4757668046 | `c29f05b6f1c932c856e87579a6337d7b5036336fd50fd289aa710b153a7e9245` |
| CP | 40059080 | `d31605bd9fe8f6b5e45c01abd7dda300b44fa1d251d5caa255ba79fcac2fc03c` |
| HOME_CSC | 94771399 | `5c00faee14eff7315624479411ca304b2618f2058370a1e8468a665a9485b0ff` |

Unpacked images against partition sizes. `super` is a sparse image, so its size
here is the file's size and samloader checks the expanded size itself.

| Image | Bytes | Partition | Partition bytes |
|---|---|---|---|
| preloader.img | 4194304 | bootloader | 4194304 |
| lk-verified.img | 2097152 | lk | 2097152 |
| up_param.bin | 983552 | up_param | 4194304 |
| vbmeta.img | 8128 | vbmeta | 65536 |
| efuse.img | 1024 | efuse | 524288 |
| boot.img | 33554432 | boot | 33554432 |
| recovery.img | 33554432 | recovery | 33554432 |
| dtbo.img | 528320 | dtbo | 8388608 |
| super.img | 5429916828 | super | 5679087616 |
| scp-verified.img | 152288 | scp1 | 1048576 |
| spmfw-verified.img | 64592 | spmfw | 1048576 |
| sspm-verified.img | 436960 | sspm_1 | 1048576 |
| tee-verified.img | 2097152 | tee1 | 2097152 |
| tzar.img | 1049600 | tzar | 4194304 |
| vbmeta_samsung.img | 3392 | vbmeta_samsung | 65536 |
| md1img.img | 59743600 | md1img | 104857600 |
| cache.img | 65684 | cache | 209715200 |
| prism.img | 123253004 | prism | 838860800 |
| optics.img | 1409160 | optics | 25165824 |

- Command: `samloader flash -b BL -a AP -c CP -s HOME_CSC` (full file names above
  are in `docs/firmware-MWD-A125FXXS6CXJ5.sha256`)
- Output: `flash successful` for every partition in the part of the output that was
  kept (`scp1` to `optics`), then `Ending session...` and `Rebooting device...`
- Screen: not recorded; the phone restarted into Android by itself
- Result: **success**. See [docs/M2-stock-restore.md](docs/M2-stock-restore.md).
