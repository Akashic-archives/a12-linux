# M3: GO / NO-GO for a modified boot image

Date: 2026-12-23. The owner ran every flash. Full per-flash records, with hashes
and sizes, are in [LOG.md](../LOG.md), flashes 2 to 8.

Claims are **[device]** (read over adb or from the phone's own bootloader log),
**[source]** (read from the firmware) or **[forum]** (community reports that we did
not verify).

## Result: NO-GO for a custom kernel by the means this project allows

- An altered `vbmeta` (AVB verification off) boots, as long as KnoxGuard is
  satisfied. [device]
- Any change to `boot`, even one byte in unused padding, causes a restart loop.
  [device]
- So Samsung's own kernel can run with verification off, but a **custom** kernel
  cannot be booted without methods this project forbids.

## Why

What the phone's log of a **successful** start shows [device]:

1. Android Verified Boot (AVB) runs first and reports the altered `vbmeta`.
2. The bootloader (`lk`) then checks a separate Samsung signature:
   `Signature verification failed (vbmeta)`, `succeed (boot)`.
3. For `vbmeta` it sets the warranty bit and continues.

No log of a failed start could be read, so the cause of the restart is not proven
here. The best explanation is from someone who analysed the revision 4 bootloader
of this model in [Magisk issue 7254](https://github.com/topjohnwu/Magisk/issues/7254)
[forum]: when the Samsung signature after `SEANDROIDENFORCE` in `boot` is wrong,
`lk` calls the secure system (TEE), and the phone restarts before the kernel is
started, even with an unlocked bootloader. Our results on revision 6 fit this.

The known ways around it replace `lk` or use a BROM exploit, usually after opening
the phone. This project's safety rules forbid both, so they were not attempted.
Some revision 6 owners reported success with only a special `vbmeta`, but others
got restart loops, and the author later withdrew that guide [forum].

## What this rules in and out

- Blocked: a custom kernel (M4, M8) and any Linux image that needs its own `boot`
  (M5, M6, M7 as planned).
- Probably blocked: custom recovery. Not tested here; others report the same
  restart loop [forum].
- Still open: a generic Android image (GSI), which keeps Samsung's `boot`.
  - Started temporarily with DSU: reported to work on this model, including
    LineageOS 19.1 on revision 6; one older report on revision 4 failed [forum].
  - Flashed into `super`: reported to cause restart loops on revision 3 and up
    [forum].

## Practical notes for other A12 owners

- A modified phone only starts while KG STATE is `Checking` (or `Completed` /
  `Broken`). After a factory reset, connect to the internet before rebooting, or
  KnoxGuard can fall back to `Prenormal` and the phone refuses to start. [device]
- Returning to stock `boot` and `vbmeta` recovers the phone every time; the
  bootloader stays unlocked. [device]
- The phone exposes its bootloader log to adb without root:
  `adb shell dumpsys dropbox` lists tags, `--print <tag>` prints one. These
  contain device identifiers; do not publish them whole.
