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

## Flash 2 (M3, test A): vbmeta with verification off

- Date: 2026-12-23
- Purpose: does the bootloader accept an altered `vbmeta` when everything else is
  stock? One change only.
- Image: `vbmeta-noverify.img`, made by `scripts/make-m3-images.py`; 1 byte differs
  from stock (flags 0 to 3)
- SHA-256: `571eed38648f008e2284480b82e700b29e46ac4f11a44f4d186f3b9fd732c9f6`
- Size: 8128 bytes. Partition `vbmeta`: 65536 bytes.
- Expected side effect: the Knox warranty bit changes to 0x1 permanently
- Undo: flash the stock `vbmeta.img`
  (`19ec6201f161615ab4bb633a2729fdc9f06d758ee01762b49e925df77e12ef86`), or repeat
  flash 1
- Command: `samloader flash -p vbmeta vbmeta-noverify.img`
- Output: `vbmeta flash successful`, then `Ending session...`, `Rebooting device...`
- Screen: stock recovery with "can't load Android system, your data may be corrupt";
  reboot recovery cause "unknown", reason `[R]`. No warranty bit message was seen.
- Fix: one **Factory data reset** from that menu, then Android started first time.
  Likely cause: the old data's encryption keys were tied to the previous verified
  boot state [assumption].
- Result: **success**. Read over adb afterwards: warranty bit 0 to 1, bootloader
  still unlocked, `ro.boot.vbmeta.*` and `ro.boot.veritymode` empty, and Android's
  partitions mounted without the extra dm-verity layer (`dm-0` to `dm-3`, before
  `dm-4` to `dm-7`).

### What went wrong after flash 2

1. After the factory reset, the phone was set up without internet.
2. On the next visit to Download mode, KG STATE was `Prenormal` and CURRENT BINARY
   was Samsung Official. Test B was stopped before flashing.
3. Leaving Download mode, the phone refused to start: "Only official released
   binaries are allowed to be flashed: vbmeta" and "Security error: this phone
   flashed unauthorized software & locked".

So a modified phone only starts while KnoxGuard is satisfied. **After any factory
reset, connect to the internet before restarting.**

## Flash 3 (M3): restore stock vbmeta

- Date: 2026-12-23
- Purpose: recover from the refusal above
- Image: untouched stock `vbmeta.img`, 8128 bytes; partition 65536 bytes
- SHA-256: `19ec6201f161615ab4bb633a2729fdc9f06d758ee01762b49e925df77e12ef86`
- Undo: not needed, this is stock
- Command: `samloader flash -p vbmeta vbmeta-stock.img`
- Factory reset: the owner thinks none was needed (not certain)
- Result: **success**, Android starts. **OEM unlocking** was missing from Developer
  options while offline (checked 3 times) and came back, on and greyed out, after
  connecting to Wi-Fi. The bootloader is still unlocked.
- KnoxGuard then logged `rlcState : Checking`. To read this without Download mode,
  open Developer options on the phone, then run
  `adb logcat -d | grep rlcState`.

## Flash 4 (M3, test A again): vbmeta with verification off

- Date: 2026-12-23
- Image, hash, sizes and undo: same as flash 2
- Purpose: return to the state test B needs, this time with KG STATE `Checking`
- Before flashing: KG STATE must be `Checking`, `Completed` or `Broken`
- Expected: a factory reset is needed; connect to Wi-Fi during setup
- Command: `samloader flash -p vbmeta vbmeta-noverify.img`
- Screen: KG STATE `Checking` in Download mode before flashing. Android then
  started directly, with data and Wi-Fi intact and **no factory reset**.
- Result: **success**. Over adb: `ro.boot.vbmeta.*` empty, Android's partitions
  mounted without dm-verity, OEM unlocking on, `rlcState : Checking`.
- Correction: this makes the encryption key explanation under flash 2 doubtful. Why
  only flash 2 needed a factory reset is unknown.

## Flash 5 (M3, test B): boot image with a harmless label

- Date: 2026-12-23
- Purpose: does the phone start a modified `boot` image? One change only; the
  altered `vbmeta` from flash 4 stays in place.
- Image: `boot-label.img`, made by `scripts/make-m3-images.py`. Stock kernel and
  ramdisk, with ` androidboot.a12test=1` added to the command line (22 bytes).
- SHA-256: `c8c70c74f95a41b5b80cefdcf2e19f61794a4a1997eb7ca16f599cd1b28419d1`
- Size: 33554432 bytes. Partition `boot`: 33554432 bytes.
- Before flashing: KG STATE must be `Checking`, `Completed` or `Broken`
- Pass condition: Android starts and `getprop ro.boot.a12test` prints `1`
- Undo: flash the stock `boot.img`
  (`98f7e7b32717d198cd6affa07be6b5c9aad0ae3b52eab351c0dcf374b8a3f571`), or repeat
  flash 1
- Command: `samloader flash -p boot boot-label.img`
- Screen: a message about the warranty bit and `vbmeta`, then endless restarts
- Result: **failed**, restart loop. The flash itself was accepted.
- Open question: the label may not be harmless. The bootloader contains the messages
  "CMDLINE parameter modified" and "CMDLINE include invalid parameter".

## Flash 6 (M3): restore stock boot

- Date: 2026-12-23
- Image: untouched stock `boot.img`, 33554432 bytes; partition 33554432 bytes
- SHA-256: `98f7e7b32717d198cd6affa07be6b5c9aad0ae3b52eab351c0dcf374b8a3f571`
- Undo: not needed, this is stock
- Command: `samloader flash -p boot boot-stock.img`
- Result: **success**. Android starts with data, Wi-Fi and OEM unlocking intact, and
  `rlcState : Checking`. The altered `vbmeta` is still in place.

### What the bootloader does (log of this successful start)

Android keeps bootloader logs that adb can read without root: list the tags with
`adb shell dumpsys dropbox`, then add `--print SYSTEM_LAST_KMSG_...`. They contain
device identifiers, so do not publish them whole.

- Even with AVB verification off, the bootloader checks a separate Samsung signature:
  `Signature verification failed (vbmeta)` and `succeed (boot)`.
- For `vbmeta` it only sets the warranty bit and continues.
- No saved log shows what it does when `boot` fails this check.

## Flash 7 (M3, test C): boot image with one unused byte changed

- Date: 2026-12-23
- Purpose: separate the two suspects. Kernel, ramdisk and command line are identical
  to stock, so only a signature or hash check can notice the difference.
- Image: `boot-padding.img`, made by `scripts/make-m3-images.py`; the byte at offset
  2047, in the empty space after the header, is 1 instead of 0
- SHA-256: `27a44a7246463120af672c2bdde1048d50a689cfd632655cb2b315a58e9fee97`
- Size: 33554432 bytes. Partition `boot`: 33554432 bytes.
- Before flashing: KG STATE must be `Checking`, `Completed` or `Broken`
- If Android starts: modified `boot` images work, and the label caused the failure
- If it restarts: any unsigned `boot` is rejected, whatever the change
- Undo: same as flash 6
- Command: `samloader flash -p boot boot-padding.img`
- Screen: warning about the unlocked bootloader, `Set Warranty Bit : vbmeta`, Samsung
  logo, logo disappears, screen black but apparently backlit, restart. It is off for
  less than 2 seconds, then the cycle repeats. `boot` was not named in the message.
- Result: **failed**, restart loop
- Conclusion: the label in flash 5 was not needed to cause the failure. One unused
  byte is enough, so something checks the whole `boot` image.
- Not known: which part restarts the phone. Analysis of an older bootloader for this
  model points to `lk` and the secure system, before the kernel starts [forum]. See
  [docs/M3-boot-test.md](docs/M3-boot-test.md).

## Flash 8 (M3): restore stock boot

- Date: 2026-12-23
- Image, hash, sizes and command: same as flash 6
- Result: **success**. Android starts, Wi-Fi and OEM unlocking are intact,
  `rlcState : Checking`. The saved log shows `Signature verification succeed (boot)`.

## M3 status: not passed

- Works: altered `vbmeta` with stock `boot`, while KnoxGuard is satisfied
- Fails: any change to `boot` tried so far (flashes 5 and 7)
- M4 must not start until this is solved or the plan is changed.

## DSU 1 (G1): LineageOS 19.1 started temporarily

- Date: 2026-12-23
- Purpose: does another Android system start on Samsung's `boot` and `vendor`?
- Not a flash: DSU stores the system in `userdata` and leaves the partitions alone
- Image: `lineage-19.1-20250606-UNOFFICIAL-arm64_bvN.img.gz` by AndyYan, from
  <https://sourceforge.net/projects/andyyan-gsi/files/lineage-19.x/>
- Size: 942439829 bytes; unpacked 2120945664 bytes (raw ext4, not sparse)
- MD5 (published): `e2abb11154602aedc6773b164ab1fb8f`, matches
- SHA-256 (ours): `c3d4e8c2034c9acd272c5551e30f2b0791d2c7121df56fcc2dbda720fc0ac997`
- Contents: Android 12L, security patch 2025-03-05, no Google apps, no root.
  Unofficial `userdebug` build signed with public test keys: do not use it for
  private accounts.
- Before starting: `rlcState : Checking`, `gsi_tool status` says `normal`
- Undo: restart the phone; then **Discard** in the DSU notification
- Screen: LineageOS started and showed its setup. Touch stopped after the screen timed
  out and woke up again.
- Fix: "Force allow Always-On Display" in Phh Treble Settings, then a restart into
  Lineage. Touch then worked after the screen had been off for about 50 seconds.
- Result: **success**. See [docs/G1-lineage-dsu.md](docs/G1-lineage-dsu.md).

## Flash 9 (G3): LineageOS 19.1 in super

- Date: 2026-12-23
- Image: `super-lineage-19.1.img`, made by `scripts/make-gsi-super.py` from the stock
  `super.img` and the GSI of DSU 1. Only the `system` slot differs.
- Image size: 3808052044 bytes (sparse), 5679087616 bytes unpacked
- Partition size: `super`, 5679087616 bytes
- SHA-256: `eca54ddf3670d8e77453902c1975752b81bb0f4bfa79de7baa556c46436ccd0d`
- Command, from `firmware/g3-super`:

      ../../tools/samloader-3.0.0/samloader flash -p super super-lineage-19.1.img

- Undo: full stock firmware as in flash 1. This is allowed with any KG STATE.
- Then: data wiped in Samsung's recovery before the first start of Lineage
- Screen: LineageOS started. It came back by itself after a normal restart.
- Result: **success**. KG STATE stayed `CHECKING`. See
  [docs/G3-super-install.md](docs/G3-super-install.md).

## Flash 10 (G4): the same LineageOS with su

- Date: planned
- Image: `super-lineage-19.1-su.img`, made by `scripts/make-gsi-super.py` from
  `lineage-19.1-20250606-UNOFFICIAL-arm64_bvS.img.gz` (942756055 bytes,
  MD5 `159b9a38e4c916c2d238845328fd27ff`, matches the publisher,
  SHA-256 `a70b6b05176ed72713d055222427054930b77cac51a89740c0ab623206cb6807`)
- Image size: 3808564044 bytes (sparse), 5679087616 bytes unpacked
- Partition size: `super`, 5679087616 bytes
- SHA-256: `02b1ba8acef4abd6ffc4fc02bdfff3b0a52f7f22ea503cd867be66e417c4cb54`
- Command, from `firmware/g3-super`:

      ../../tools/samloader-3.0.0/samloader flash -p super super-lineage-19.1-su.img

- Undo: flash the image of flash 9 the same way, or the full stock firmware
- Result: pending

## Flash 11 (G5): LineageOS 21 signed with our own keys

- Date: 2026-12-26
- Image: `super-lineage-21-signed.img`, made by `scripts/sign-gsi.py` and
  `scripts/make-gsi-super.py` from `lineage-21.0-20261220-UNOFFICIAL-arm64_bvN.img.gz`
  (1152548929 bytes, MD5 `fd058d2c680917b3ecfe15a9fba5df98`, matches the publisher,
  SHA-256 `466edaa14aa87b7187839ced6d656ab945e2a3ba3a9ad317eb167589889e26f1`)
- Image size: 5060613168 bytes (sparse), 5679087616 bytes unpacked
- Partition size: `super`, 5679087616 bytes
- SHA-256: `11e3d80cb86fc6cb03c552ca418e6a1a1293fed226a3b42e8d7049d0538e7fc7`
- KG STATE before: `CHECKING`
- Command, from `firmware/g3-super`:

      ../../tools/samloader-3.0.0/samloader flash -p super super-lineage-21-signed.img

- Then: wipe data in recovery. Tried directly without DSU, decided by the owner.
- Undo: flash 9's image the same way and wipe, or the full stock firmware
- Screen: LineageOS started, no error reported [owner]
- Result: **works**. Android 14, security patch 2026-12-01, `release-keys`, SELinux
  enforcing, `ro.adb.secure=1` and KG `CHECKING` [device]. It first started with the old
  19.1 data, then the data was wiped. Touch works after locking, with the touch fix and one
  more restart [owner]. Bluetooth crashes, see [signing.md](docs/signing.md)

## Flash 12 (N1, step 1): our own tiny Linux

- Date: 2026-12-27
- Image: `super-n1-step1.img`, made by `n1/build.sh` and `scripts/make-gsi-super.py`.
  It contains `n1-step1.img`, SHA-256
  `377a20faaf74e1e0dfbd8d8efbe14f111e4999bb36c11d13bb4110a99c14fc0b`
- Image size: 1720660440 bytes (sparse), 5679087616 bytes unpacked
- Partition size: `super`, 5679087616 bytes
- SHA-256: `c608d6dc74e028ff64f482fd670fe6521cbf4b7cdf2ce253a5c6d7f440449a3e`
- KG STATE before: not reported
- Command, from `firmware/n1`:

      ../../tools/samloader-3.0.0/samloader flash -p super super-n1-step1.img

- No wipe. The system does not use `userdata`.
- Undo: flash `super-lineage-21-signed.img` (flash 11) the same way. Lineage's data should
  still be there [assumption]
- Screen: 6 buzzes and blinks (1 + 2 + 3), so the start script ran to the end [owner]
- Result: **works**, after two fixes in the running system. At first SSH timed out. The USB
  serial port showed a healthy system whose network packets were held back or damaged. With
  RNDIS instead of NCM and `sg` off, SSH works [device]. See
  [N1](docs/N1-tiny-linux.md#result-on-the-phone). Both fixes are lost at a restart

## Flash 13 (N1, step 1b): USB network fixes built in

- Date: 2026-12-27
- Image: `super-n1-step1b.img`, made like flash 12. It contains `n1-step1b.img`, SHA-256
  `9b2e571765731e0e9600809166bf807ca5c995fabf84764e9132614aa3511a25`
- Image size: 1720660440 bytes (sparse), 5679087616 bytes unpacked
- Partition size: `super`, 5679087616 bytes
- SHA-256: `37ae4ec38b4c4a110bd8372153bb30373d938ae9b6f010d9026bf4da9fa4f86f`
- KG STATE before: `CHECKING` [owner]
- Command, from `firmware/n1`:

      ../../tools/samloader-3.0.0/samloader flash -p super super-n1-step1b.img

- No wipe
- Undo: flash `super-lineage-21-signed.img` (flash 11) the same way
- Screen: 6 buzzes [owner]
- Result: **works**. SSH connects without any setup by hand, 50 MB arrived complete, and all
  52 storage entries are read-only [device]

## Flash 14 (N1, step 2): a terminal on the screen

- Date: planned
- Image: `super-n1-step2.img`, made like flash 12. It contains `n1-step2.img`, SHA-256
  `a41396079d331dd9353d8b4c8a61d47a5267f655e46366cc63e9f364356a35e1`
- Image size: 1720660440 bytes (sparse), 5679087616 bytes unpacked
- Partition size: `super`, 5679087616 bytes
- SHA-256: `5e2766379f215dad2415294056b66578a28975561142f52eb4ad81f22a99462c`
- KG STATE before: check in Download mode
- Command, from `firmware/n1`:

      ../../tools/samloader-3.0.0/samloader flash -p super super-n1-step2.img

- No wipe
- Undo: flash `super-n1-step1b.img` (flash 13) or `super-lineage-21-signed.img` (flash 11)
  the same way
- Screen: pending
- Result: pending
